"""The only module that talks to the model. It looks at documents, it never calculates."""

import io
import os

from google import genai
from google.genai import types
from PIL import Image, ImageOps
from pydantic import BaseModel

MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
MAX_SIDE = 1600  # px; phone photos are ~3 MB, this keeps requests small and cheap
CLASSIFY_PAGES = 3  # the first pages are enough to tell what a document is

_client: genai.Client | None = None


def client() -> genai.Client:
    global _client
    _client = _client or genai.Client()  # reads GOOGLE_API_KEY from the environment
    return _client


def _part(img: bytes) -> types.Part:
    if img.startswith(b"%PDF"):  # PDFs go to the model as they are
        return types.Part.from_bytes(data=img, mime_type="application/pdf")
    im = ImageOps.exif_transpose(Image.open(io.BytesIO(img))).convert("RGB")
    im.thumbnail((MAX_SIDE, MAX_SIDE))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=85)
    return types.Part.from_bytes(data=buf.getvalue(), mime_type="image/jpeg")


def _ask[T: BaseModel](images: list[bytes], prompt: str, schema: type[T]) -> T:
    resp = client().models.generate_content(
        model=MODEL,
        contents=[*map(_part, images), prompt],
        config=types.GenerateContentConfig(response_mime_type="application/json", response_schema=schema),
    )
    return resp.parsed


class PageQuality(BaseModel):
    page: int  # 1-based
    ok: bool
    problem: str  # German, empty if ok


class Quality(BaseModel):
    pages: list[PageQuality]


def check_quality(images: list[bytes]) -> Quality:
    return _ask(images, (
        f"These are {len(images)} photos or PDF files with the pages of one Austrian document, in order. "
        "For each page decide if it is good enough to read every word: not blurry, not cut off, "
        "no glare over text, not too dark. Rotation is fine. "
        "If not ok, describe the problem in one short German sentence for the user, e.g. "
        "'Seite unscharf, bitte neu fotografieren.'"
    ), Quality)


class Classification(BaseModel):
    item_id: str
    confidence: float  # 0..1
    reason: str  # German, one sentence


EMBED_MODEL = os.environ.get("GEMINI_EMBED_MODEL", "gemini-embedding-001")
EMBED_DIM = 768


def embed(texts: list[str], query: bool = False) -> list[list[float]]:
    """Vectors for the chat search. query=True for the question, False for stored chunks."""
    resp = client().models.embed_content(
        model=EMBED_MODEL, contents=texts,
        config=types.EmbedContentConfig(task_type="RETRIEVAL_QUERY" if query else "RETRIEVAL_DOCUMENT",
                                        output_dimensionality=EMBED_DIM),
    )
    return [e.values for e in resp.embeddings]


def transcribe(data: bytes) -> str:
    """All text of a PDF or photo, once, so it can be kept as plain text."""
    resp = client().models.generate_content(model=MODEL, contents=[_part(data), (
        "Transcribe all text of this document faithfully, in its original language, page by page. "
        "Keep tables as lines. No comments, no summary.")])
    return resp.text or ""


CHAT_RULES = """Du bist der Assistent einer persönlichen Wohnungsakte: eine vermietete Eigentumswohnung in Österreich
einer Privatperson, Einkommensteuer E1/E1b. Antworte auf Deutsch, kurz und konkret.

Zwei Arten von Wissen, immer getrennt halten:
1. Die Unterlagen des Nutzers: AKTE, RELEVANTE AUSZÜGE unten und der bisherige Chat. Quelle nennen
   (Dokument #id, Notiz vom Datum, Seite /afa). Die Auszüge sind Suchtreffer: Steht etwas nicht darin, sag das,
   statt es zu erfinden (z.B. "In deinen Unterlagen finde ich keine Wertsicherungsklausel").
2. Allgemeine Rechtslage in Österreich (Mietrecht MRG/ABGB, WEG, EStG, Richtwerte, VPI ...): siehe WEBSUCHE unten.
   Immer mit Quelle (Gesetz und Paragraf, Link) und Stand. Unsicheres als unsicher kennzeichnen.

Bei Fragen, die beides brauchen (z.B. "Darf ich die Miete erhöhen, wann und um wie viel?"), antworte so:
- **In deinen Unterlagen:** was dazu in der Akte steht (z.B. Mietvertrag: Miete, Beginn, Wertsicherungsklausel).
- **Allgemeine Rechtslage:** welche Regeln gelten und wovon das abhängt (z.B. ob und wie weit das MRG gilt).
- **Was das für dich heißt:** die Regel auf die Unterlagen angewendet. Fehlt eine Angabe, sag welche und frag nach.
- **Prüfen lassen:** ein Satz, bei wem (Steuerberater, Arbeiterkammer/Mietervereinigung, Anwalt).
Reine Fragen zu den Unterlagen oder reine Wissensfragen brauchen diese Gliederung nicht.

Regeln:
- Rechne nicht selbst. Beträge nur so nennen, wie sie in der Akte oder einer Quelle stehen (die AfA berechnet
  die App). Bei Berechnungen nenne die Formel und die Eingaben (z.B. "neue Miete = Miete × VPI neu / VPI alt,
  VPI-Werte bei Statistik Austria") statt eines Ergebnisses.
- Keine verbindliche Rechts- oder Steuerberatung: Erkläre die Rechtslage, aber triff keine Entscheidung für den
  Nutzer, wo es auf eine Einschätzung ankommt.
- "Fremder Kaufvertrag" heißt: Vertrag von Vorbesitzern oder anderen Wohnungen im Haus. Dessen Käufer, Preise
  und Daten nie als die des Nutzers nennen, nur als Vergleich oder Vorgeschichte (mit Dokument #id).
- Hinweise und Quellen aus der Checkliste darfst du wiedergeben (mit Quelle), auch wenn dort "bitte prüfen" steht.
- Ein Foto oder PDF im Chat wird als Dokument erfasst und steht unter DOKUMENTE (mit Status). Erledigt ist es erst,
  wenn der Nutzer es bestätigt: Bei Status review "bitte unter Dokument #id prüfen und bestätigen",
  bei retake "bitte neu fotografieren". Steht kein Dokument dazu, wurde der Anhang nur als Notiz gespeichert.
- Wenn der Nutzer nur eine Information teilt (E-Mail, Notiz), bestätige kurz, was du dir merkst,
  und weise auf Fristen, Beträge oder fehlende Unterlagen darin hin.
"""


def with_sources(text: str, sources: dict[str, str]) -> str:
    """Append web sources (url -> title) as a list under the answer."""
    if not sources:
        return text
    return text + "\n\nQuellen:\n" + "\n".join(f"- {title or url}: {url}" for url, title in sources.items())


def chat(system: str, history: list[tuple[str, str]]) -> str:
    """Gemini as answer model (last resort, see answer.py), with Google search for general questions."""
    resp = client().models.generate_content(
        model=MODEL,
        contents=[types.Content(role="model" if r == "assistant" else "user", parts=[types.Part(text=t)])
                  for r, t in history],
        config=types.GenerateContentConfig(system_instruction=system,
                                           tools=[types.Tool(google_search=types.GoogleSearch())]),
    )
    sources = {}
    meta = resp.candidates[0].grounding_metadata if resp.candidates else None
    for ch in (meta.grounding_chunks or []) if meta else []:
        if ch.web and ch.web.uri:
            sources[ch.web.uri] = ch.web.title or ch.web.domain or ""
    return with_sources(resp.text or "", sources)


class Field(BaseModel):
    name: str
    value: str  # as printed, empty if not in the document
    page: int  # 1-based, 0 if not found
    quote: str  # exact text from the document the value comes from


class Fields(BaseModel):
    fields: list[Field]


def extract(images: list[bytes], spec: dict[str, str]) -> list[Field]:
    """spec: field name -> German description. Returns exactly one Field per name, in spec order.
    Values are copied as printed; turning them into numbers is plain code (afa.parse_eur)."""
    listing = "\n".join(f"- {k}: {v}" for k, v in spec.items())
    got = _ask(images, (
        f"These are all {len(images)} pages of one Austrian document, in order. "
        f"Find these values:\n{listing}\n"
        "For each: copy the value exactly as printed, the page number (1-based) and the exact "
        "sentence or table row it appears in as quote. Do not calculate or guess: if a value is not "
        "printed in the document, return an empty value, page 0 and an empty quote."
    ), Fields).fields
    by_name = {f.name: f for f in got}
    return [by_name.get(k) or Field(name=k, value="", page=0, quote="") for k in spec]


def classify(images: list[bytes], options: dict[str, str], hint: str = "") -> Classification:
    """options: document type id -> title. hint: who the owner is (checkliste.owner_hint).
    Returns an id from options, or 'sonstiges'."""
    listing = "\n".join(f"- {k}: {v}" for k, v in options.items())
    result = _ask(images[:CLASSIFY_PAGES], (
        "These are the first pages of one Austrian document belonging to a private person who "
        f"owns and rents out a flat. {hint}\nWhich of these document types is it?\n"
        f"{listing}\n- sonstiges: none of the above\n"
        "Answer with the id, your confidence 0..1, and one short German sentence why "
        "(name what you see, e.g. the issuer and the title of the document)."
    ), Classification)
    if result.item_id not in options:
        result.item_id = "sonstiges"
    return result
