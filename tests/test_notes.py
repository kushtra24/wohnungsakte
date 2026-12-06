"""Akte chat with a fake model: no API calls, made-up data only."""

from datetime import date

import pytest

from wohnungsakte import llm, notes, store
from wohnungsakte.checkliste import Profile

P = Profile(purchase_date=date(2025, 11, 15), rental_start=date(2025, 12, 1),
            large_municipality=True, building_units=8)

EML = b"""From: Hausverwaltung Beispiel <office@hv.example>
To: max@example.com
Subject: Vorschreibung 2027
Date: Mon, 30 Nov 2026 09:00:00 +0100
Content-Type: text/plain; charset=utf-8

Sehr geehrter Herr Mustermann, ab 1.1.2027 steigt die Ruecklage auf 1,20 EUR/m2.
"""


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setenv("WOHNUNGSAKTE_DATA", str(tmp_path))
    return store.connect()


def test_eml_becomes_text():
    t = notes.attachment_text("mail.eml", EML)
    assert "Subject: Vorschreibung 2027" in t and "Ruecklage auf 1,20" in t


def test_unsupported_file_stores_nothing(db):
    with pytest.raises(ValueError):
        notes.send(db, P, "hier", ("tabelle.xlsx", b"x"))
    assert store.messages(db) == []


def test_send_keeps_history_and_gives_model_the_akte(db, monkeypatch):
    calls = []
    monkeypatch.setattr(llm, "chat", lambda akte, history: calls.append((akte, history)) or "Gemerkt.")

    c = notes.send(db, P, "Mail von der HV", ("mail.eml", EML))
    assert notes.send(db, P, "Was ändert sich 2027?", conversation_id=c) == c

    akte, history = calls[-1]
    assert "CHECKLISTE" in akte and "Kaufvertrag" in akte
    assert [r for r, _ in history] == ["user", "assistant", "user"]
    assert "Ruecklage auf 1,20" in history[0][1]  # the attachment's text is part of the note
    msgs = store.messages(db)
    assert len(msgs) == 4 and store.db_has_file(db, msgs[0]["file"])
    assert (store.data_dir() / "notes" / msgs[0]["file"]).read_bytes() == EML


def test_photo_or_pdf_goes_to_intake_email_does_not(db, monkeypatch):
    monkeypatch.setattr(llm, "chat", lambda akte, history: "ok")
    monkeypatch.setattr(llm, "transcribe", lambda data: "Prämienvorschreibung 2026")
    sent = []

    def to_intake(data, text):
        sent.append((data, text))
        return store.add_document(db, 2026, [data])

    notes.send(db, P, "Versicherung", ("polizze.pdf", b"%PDF-1.4 fake"), to_intake)
    notes.send(db, P, "Mail", ("mail.eml", EML), to_intake)

    assert sent == [(b"%PDF-1.4 fake", "Prämienvorschreibung 2026")]  # text handed over, not transcribed again
    m = store.messages(db)
    assert m[0]["document_id"] == 1 and m[2]["document_id"] is None
    assert store.page_path(1, 0).suffix == ".pdf"


def test_no_intake_when_not_asked(db, monkeypatch):
    monkeypatch.setattr(llm, "chat", lambda akte, history: "ok")
    monkeypatch.setattr(llm, "transcribe", lambda data: "Foto der Therme")
    notes.send(db, P, "Therme", ("therme.jpg", b"\xff\xd8 fake"))
    assert store.messages(db)[0]["document_id"] is None and store.all_documents(db) == []


def test_answer_gets_matching_excerpts_and_recent_turns_only(db, monkeypatch):
    seen = []
    monkeypatch.setattr(llm, "chat", lambda system, history: seen.append((system, history)) or "ok")
    notes.send(db, P, "Notiz: Die Hausverwaltung heißt Beispiel GmbH, Tel. 01 234.")
    for i in range(4):
        notes.send(db, P, f"Unwichtige Notiz Nummer {i} über Blumen.")
    notes.send(db, P, "Wie ist die Telefonnummer der Hausverwaltung?")

    system, history = seen[-1]
    assert "Beispiel GmbH, Tel. 01 234" in system.rsplit("RELEVANTE AUSZÜGE", 1)[1]  # found by search
    assert len(history) <= notes.RECENT_TURNS and not any("Beispiel GmbH" in t for _, t in history)


def test_new_conversation_gets_no_old_turns_but_old_notes_are_found(db, monkeypatch):
    seen = []
    monkeypatch.setattr(llm, "chat", lambda system, history: seen.append((system, history)) or "ok")
    old = notes.send(db, P, "Notiz: Der Rauchfangkehrer kommt jedes Jahr im März.")
    new = notes.send(db, P, "Wann kommt der Rauchfangkehrer?")

    system, history = seen[-1]
    assert new != old and history == [("user", "Wann kommt der Rauchfangkehrer?")]
    assert "jedes Jahr im März" in system.rsplit("RELEVANTE AUSZÜGE", 1)[1]  # pulled from the old conversation
    assert [c["title"] for c in store.conversations(db)] == ["Wann kommt der Rauchfangkehrer?",
                                                             "Notiz: Der Rauchfangkehrer kommt jedes Jahr im März."]
    assert [m["role"] for m in store.messages(db, old)] == ["user", "assistant"]


def test_search_finds_questions_and_answers_with_all_words(db, monkeypatch):
    monkeypatch.setattr(llm, "chat", lambda system, history:
                        "Die Übergabe war am 1.12.2025." if "Übergabe" in history[-1][1] else "Notiert.")
    c = notes.send(db, P, "Wann war die Übergabe der Wohnung?")
    notes.send(db, P, "Wohnung: Fenster klemmt.")

    assert [m["role"] for m in store.search_messages(db, "übergabe")] == ["assistant", "user"]
    assert [m["text"] for m in store.search_messages(db, "Wohnung Übergabe")] == ["Wann war die Übergabe der Wohnung?"]
    assert store.search_messages(db, "übergabe")[0]["conversation_id"] == c
    assert store.search_messages(db, "  ") == []


def test_messages_from_before_conversations_become_one(db):
    store.add_message(db, "user", "alte Frage")
    store.add_message(db, "assistant", "alte Antwort")
    db2 = store.connect()  # next app start migrates
    (conv,) = store.conversations(db2)
    assert conv["title"] == "Bisheriger Chat" and conv["n"] == 2
