"""Which model answers in the chat. Only answering: reading, classifying, extracting, transcribing
and embedding stay on the cheap Gemini model (llm.py).

Tried in order, the next one only if the previous fails (no credits, rate limit, outage):
    1. Claude    if CLAUDE_API_KEY is set (ANTHROPIC_MODEL, default claude-opus-5-5),
                  with web search limited to rules/quellen.yaml
    2. DeepSeek  if DEEP_SEEK_API_KEY is set (DEEPSEEK_MODEL, default deepseek-v4-pro), no web search
    3. Gemini    (GEMINI_MODEL), last resort, with Google search
ANSWER_ORDER=deepseek,anthropic,gemini changes the order (leave a name out to skip it).
"""

import os
from pathlib import Path

import anthropic
import httpx
import yaml

from . import llm

DEFAULT_ORDER = ("anthropic", "deepseek", "gemini")
KEYS = {"anthropic": "CLAUDE_API_KEY", "deepseek": "DEEP_SEEK_API_KEY"}
DEEPSEEK_URL = "https://api.deepseek.com/chat/completions"
SOURCES_FILE = Path(__file__).parent.parent / "rules" / "quellen.yaml"
MAX_CONTINUATIONS = 5

WEB_ON = ("WEBSUCHE: verfügbar. Für allgemeine Fragen zur Rechtslage in Österreich suche in offiziellen Quellen "
          "und nenne sie mit Link.")
WEB_OFF = ("WEBSUCHE: nicht verfügbar. Allgemeine Rechtslage nur aus deinem Wissen: kennzeichne sie als "
           "\"nicht live geprüft, Stand deines Wissens\" und nenne, wo man es nachprüfen kann.")


def domains() -> list[str]:
    return yaml.safe_load(SOURCES_FILE.read_text(encoding="utf-8"))["domains"]


def order() -> list[str]:
    names = [n.strip().lower() for n in os.environ.get("ANSWER_ORDER", ",".join(DEFAULT_ORDER)).split(",") if n.strip()]
    unknown = set(names) - set(DEFAULT_ORDER)
    if unknown:
        raise ValueError(f"ANSWER_ORDER: unbekannt {sorted(unknown)} (erlaubt: {', '.join(DEFAULT_ORDER)})")
    return [n for n in names if n not in KEYS or os.environ.get(KEYS[n])]


def _claude(system: str, history: list[tuple[str, str]]) -> tuple[str, str]:
    # Explicit key only: never fall back to an `ant auth login` profile on this machine.
    client = anthropic.Anthropic(api_key=os.environ["CLAUDE_API_KEY"], max_retries=1)
    model = os.environ.get("ANTHROPIC_MODEL", "claude-opus-5-5")
    messages = [{"role": r, "content": t} for r, t in history]
    tools = [{"type": "web_search_20260209", "name": "web_search", "max_uses": 5, "allowed_domains": domains()}]
    for _ in range(MAX_CONTINUATIONS):
        resp = client.beta.messages.create(
            model=model,
            max_tokens=16000,
            system=f"{system}\n{WEB_ON}",
            messages=messages,
            tools=tools,
            output_config={"effort": "high"},  # thinking is always on for Opus 5.5; effort sets its depth
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",  # if a safety classifier declines, the API retries on a fallback model
        )
        if resp.stop_reason != "pause_turn":
            break
        # long server-side search turn: send it back unchanged and the server continues
        messages = [*messages, {"role": "assistant", "content": resp.content}]
    if resp.stop_reason == "refusal":
        return "Die Anfrage wurde vom Modell abgelehnt. Bitte anders formulieren.", resp.model
    text, sources = "", {}
    for b in resp.content:
        if b.type == "text":
            text += b.text
            for c in getattr(b, "citations", None) or []:
                if getattr(c, "url", None):
                    sources[c.url] = getattr(c, "title", "") or ""
    return llm.with_sources(text, sources), resp.model


def _deepseek(system: str, history: list[tuple[str, str]]) -> tuple[str, str]:
    model = os.environ.get("DEEPSEEK_MODEL", "deepseek-v4-pro")
    r = httpx.post(
        DEEPSEEK_URL,
        headers={"Authorization": f"Bearer {os.environ['DEEP_SEEK_API_KEY']}"},
        json={"model": model, "messages": [{"role": "system", "content": f"{system}\n{WEB_OFF}"}]
              + [{"role": r, "content": t} for r, t in history]},
        timeout=300,
    )
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"], model


def _gemini(system: str, history: list[tuple[str, str]]) -> tuple[str, str]:
    text = llm.chat(f"{system}\n{WEB_ON} Bevorzuge diese Seiten: {', '.join(domains())}.", history)
    return text, llm.MODEL


PROVIDERS = {"anthropic": _claude, "deepseek": _deepseek, "gemini": _gemini}
NAMES = {"anthropic": "Claude", "deepseek": "DeepSeek", "gemini": "Gemini"}


def answer(system: str, history: list[tuple[str, str]]) -> tuple[str, str]:
    """-> (answer text, label shown under the answer: the model, plus why earlier ones were skipped)."""
    while history and history[0][0] != "user":  # every provider wants the user to speak first
        history = history[1:]
    skipped = []
    for name in order():
        try:
            text, model = PROVIDERS[name](system, history)
        except Exception as e:  # try the next provider; the reason is shown under the answer
            skipped.append(f"{NAMES[name]} nicht verfügbar: {str(e)[:120]}")
            continue
        return text, " · ".join([model, *skipped])
    raise RuntimeError("Kein Antwortmodell erreichbar. " + " | ".join(skipped))
