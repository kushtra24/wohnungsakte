import pytest

from wohnungsakte import answer, llm


@pytest.fixture(autouse=True)
def no_real_models(monkeypatch):
    """No test ever calls a real API: no answer keys, fake transcription, embeddings fail
    (search falls back to keywords). Tests that need more patch over this."""
    for k in ("CLAUDE_API_KEY", "DEEP_SEEK_API_KEY", "ANSWER_ORDER", "GOOGLE_API_KEY", "GEMINI_API_KEY"):
        monkeypatch.delenv(k, raising=False)

    def no_embed(*a, **k):
        raise RuntimeError("no embeddings in tests")

    def unavailable(*a, **k):
        raise RuntimeError("not in tests")

    monkeypatch.setattr(llm, "embed", no_embed)
    # Belt and braces: a key exported in the shell must never make a test spend real credits.
    monkeypatch.setitem(answer.PROVIDERS, "anthropic", unavailable)
    monkeypatch.setitem(answer.PROVIDERS, "deepseek", unavailable)
    monkeypatch.setattr(llm, "transcribe", lambda data: "Transkript")
