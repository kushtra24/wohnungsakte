"""Search and answer routing with fake models: no API calls, made-up data only."""

import pytest

from wohnungsakte import answer, llm, rag, store


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setenv("WOHNUNGSAKTE_DATA", str(tmp_path))
    return store.connect()


def fake_embed(texts, query=False):
    """Tiny 'meaning' vector: which topic words occur. Enough to test the vector half."""
    topics = ("kauf", "miete", "therme")
    return [[float(t in s.lower()) for t in topics] + [0.01] for s in texts]


def test_chunk_packs_paragraphs_and_splits_long_ones():
    parts = rag.chunk("a\n\nb\n\n" + "x" * 3000, size=1200, overlap=200)
    assert parts[0].startswith("a\n\nb")
    assert all(len(p) <= 1200 for p in parts)
    assert len(parts) == 4


def test_keyword_search_finds_german_terms_even_without_vectors(db, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("no embeddings")

    monkeypatch.setattr(llm, "embed", boom)
    m1 = store.add_message(db, "user", "Die Rücklage steigt 2027 auf 110 Euro.")
    m2 = store.add_message(db, "user", "Mieter meldet: Therme tropft.")
    rag.index(db, "msg", m1, "Die Rücklage steigt 2027 auf 110 Euro.")
    rag.index(db, "msg", m2, "Mieter meldet: Therme tropft.")

    hits = rag.search(db, "Wie hoch ist die Rücklage?")
    assert [h["source_id"] for h in hits] == [m1]
    assert hits[0]["label"].startswith("Notiz vom")


def test_vector_search_finds_meaning_without_shared_words(db, monkeypatch):
    monkeypatch.setattr(llm, "embed", fake_embed)
    doc = store.add_document(db, 2025, [b"p"])
    store.update(db, doc, status="confirmed", item_id="kaufnebenkosten")
    rag.index(db, "doc", doc, "Grunderwerbsteuer 8.750,00 laut Kaufabrechnung")
    other = store.add_message(db, "user", "Mieter zahlt die Miete pünktlich.")
    rag.index(db, "msg", other, "Mieter zahlt die Miete pünktlich.")

    hits = rag.search(db, "Was hat der Kauf gekostet?", k=1)  # no keyword overlap with 'Grunderwerbsteuer'
    assert hits[0]["label"] == f"Dokument #{doc} (kaufnebenkosten, Steuerjahr 2025)"


def test_rejected_documents_are_not_found(db, monkeypatch):
    monkeypatch.setattr(llm, "embed", fake_embed)
    doc = store.add_document(db, 2025, [b"p"])
    store.update(db, doc, status="rejected")
    rag.index(db, "doc", doc, "Rücklage 99 Euro")
    assert rag.search(db, "Rücklage") == []


def test_reindex_replaces_old_chunks(db, monkeypatch):
    monkeypatch.setattr(llm, "embed", fake_embed)
    m = store.add_message(db, "user", "x")
    rag.index(db, "msg", m, "alter Text Rücklage")
    rag.index(db, "msg", m, "neuer Text Therme")
    assert [h["text"] for h in rag.search(db, "Rücklage")] == ["neuer Text Therme"]  # only via vector, old text gone
    assert rag._keyword_ranks(db, "Rücklage") == []
    assert db.execute("SELECT count(*) FROM chunks").fetchone()[0] == 1


def ok(model):
    return lambda system, history: (f"Antwort von {model}", model)


def fail(reason):
    def f(system, history):
        raise RuntimeError(reason)
    return f


def test_order_skips_providers_without_key(monkeypatch):
    assert answer.order() == ["gemini"]
    monkeypatch.setenv("DEEP_SEEK_API_KEY", "x")
    assert answer.order() == ["deepseek", "gemini"]
    monkeypatch.setenv("CLAUDE_API_KEY", "x")
    assert answer.order() == ["anthropic", "deepseek", "gemini"]
    monkeypatch.setenv("ANSWER_ORDER", "deepseek,gemini")
    assert answer.order() == ["deepseek", "gemini"]


def test_unknown_provider_in_order_is_an_error(monkeypatch):
    monkeypatch.setenv("ANSWER_ORDER", "gpt,gemini")
    with pytest.raises(ValueError):
        answer.order()


def test_claude_answers_first(monkeypatch):
    monkeypatch.setenv("CLAUDE_API_KEY", "x")
    monkeypatch.setenv("DEEP_SEEK_API_KEY", "x")
    monkeypatch.setitem(answer.PROVIDERS, "anthropic", ok("claude-opus-5-5"))
    monkeypatch.setitem(answer.PROVIDERS, "deepseek", fail("must not be called"))
    assert answer.answer("sys", [("user", "Frage")]) == ("Antwort von claude-opus-5-5", "claude-opus-5-5")


def test_falls_back_to_deepseek_when_claude_fails(monkeypatch):
    monkeypatch.setenv("CLAUDE_API_KEY", "x")
    monkeypatch.setenv("DEEP_SEEK_API_KEY", "x")
    monkeypatch.setitem(answer.PROVIDERS, "anthropic", fail("credit balance is too low"))
    monkeypatch.setitem(answer.PROVIDERS, "deepseek", ok("deepseek-v4-pro"))
    text, label = answer.answer("sys", [("user", "Frage")])
    assert text == "Antwort von deepseek-v4-pro"
    assert label == "deepseek-v4-pro · Claude nicht verfügbar: credit balance is too low"


def test_all_failing_raises(monkeypatch):
    monkeypatch.setenv("CLAUDE_API_KEY", "x")
    monkeypatch.setenv("ANSWER_ORDER", "anthropic")
    with pytest.raises(RuntimeError, match="Kein Antwortmodell"):
        answer.answer("sys", [("user", "Frage")])


def test_answer_drops_leading_assistant_turns(monkeypatch):
    seen = []
    monkeypatch.setattr(llm, "chat", lambda system, history: seen.append(history) or "ok")
    answer.answer("sys", [("assistant", "alt"), ("user", "Frage")])
    assert seen == [[("user", "Frage")]]


class FakeBlock:
    def __init__(self, type, text="", citations=None):
        self.type, self.text, self.citations = type, text, citations


class FakeCitation:
    def __init__(self, url, title):
        self.url, self.title = url, title


class FakeResp:
    def __init__(self, stop_reason, content):
        self.stop_reason, self.content, self.model = stop_reason, content, "claude-opus-5-5"


def test_claude_searches_only_official_sites_and_lists_sources(monkeypatch):
    monkeypatch.setenv("CLAUDE_API_KEY", "x")
    monkeypatch.setitem(answer.PROVIDERS, "anthropic", answer._claude)
    calls = []
    replies = [
        FakeResp("pause_turn", [FakeBlock("server_tool_use")]),
        FakeResp("end_turn", [FakeBlock("text", "Laut § 16 MRG ...", [FakeCitation("https://ris.bka.gv.at/x", "MRG")]),
                              FakeBlock("text", " Mehr.", [FakeCitation("https://ris.bka.gv.at/x", "MRG")])]),
    ]

    class FakeClient:
        def __init__(self, api_key, max_retries):
            assert api_key == "x"  # explicit key, never a login profile
            self.beta = self
            self.messages = self

        def create(self, **kw):
            calls.append(kw)
            return replies[len(calls) - 1]

    monkeypatch.setattr(answer.anthropic, "Anthropic", FakeClient)
    text, label = answer.answer("sys", [("user", "Darf ich die Miete erhöhen?")])

    assert label == "claude-opus-5-5"
    assert text == "Laut § 16 MRG ... Mehr.\n\nQuellen:\n- MRG: https://ris.bka.gv.at/x"
    assert calls[0]["tools"][0]["allowed_domains"] == answer.domains()
    assert "ris.bka.gv.at" in answer.domains()
    # pause_turn: the paused turn goes back unchanged so the server continues
    assert calls[1]["messages"][-1]["role"] == "assistant"
    assert len(calls) == 2
