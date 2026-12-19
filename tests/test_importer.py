"""Import of labelled photos and e-mail folders, fake model, made-up data."""

import sqlite3
from email.message import EmailMessage

import pytest

from wohnungsakte import evaluation, importer, intake, llm, store


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("WOHNUNGSAKTE_DATA", str(tmp_path))
    db = store.connect()
    return db, intake.build(db, sqlite3.connect(":memory:", check_same_thread=False))


def fake_model(monkeypatch):
    monkeypatch.setattr(llm, "check_quality", lambda imgs: llm.Quality(
        pages=[llm.PageQuality(page=i + 1, ok=True, problem="") for i in range(len(imgs))]))
    monkeypatch.setattr(llm, "classify", lambda imgs, o, *_: llm.Classification(item_id="sonstiges", confidence=.3, reason="?"))
    monkeypatch.setattr(llm, "extract", lambda imgs, spec: [llm.Field(name=k, value="1,00", page=1, quote="q") for k in spec])


def test_labelled_photo_groups_become_confirmed_documents_once(env, monkeypatch, capsys):
    db, graph = env
    fake_model(monkeypatch)
    photos = evaluation.photos_dir()
    photos.mkdir()
    for n in ("a.jpg", "b.jpg", "c.jpg", "d.jpg"):
        (photos / n).write_bytes(b"\xff\xd8 " + n.encode())
    evaluation.save_labels([{"item_id": "kaufvertrag", "pages": ["a.jpg", "b.jpg"]},
                            {"item_id": "mietvertrag", "pages": ["c.jpg"]}])

    importer.import_photos(db, graph, 2025)
    k, m = store.all_documents(db)[::-1]
    assert (k["status"], k["item_id"], k["pages"], k["fields_status"]) == ("confirmed", "kaufvertrag", 2, "review")
    assert (m["status"], m["item_id"], m["fields_status"], m["text"]) == ("confirmed", "mietvertrag", None, "Transkript")
    assert "1 Fotos ohne Label" in capsys.readouterr().out  # d.jpg

    importer.import_photos(db, graph, 2025)
    assert len(store.all_documents(db)) == 2


def test_email_folder_becomes_searchable_notes_with_attachments_once(env, monkeypatch, tmp_path):
    db, _ = env
    monkeypatch.setattr(llm, "transcribe", lambda data: "Vorschreibung: Rücklage 1,20 EUR/m²")
    mail = EmailMessage()
    mail["From"], mail["Subject"] = "hv@example.com", "Vorschreibung 2027"
    mail.set_content("Anbei die neue Vorschreibung.")
    mail.add_attachment(b"%PDF-1.4 fake", maintype="application", subtype="pdf", filename="vorschreibung.pdf")
    folder = tmp_path / "mails"
    folder.mkdir()
    (folder / "hv.eml").write_bytes(mail.as_bytes())

    importer.import_emails(db, folder)
    (msg,) = store.messages(db)
    assert "Anbei die neue Vorschreibung" in msg["text"] and "Rücklage 1,20" in msg["text"]
    assert store.conversations(db)[0]["title"].startswith("E-Mail-Import")
    assert db.execute("SELECT count(*) FROM chunks WHERE source = 'msg'").fetchone()[0] == 1

    monkeypatch.setattr(llm, "transcribe", lambda data: pytest.fail("rerun must not transcribe"))
    importer.import_emails(db, folder)
    assert len(store.messages(db)) == 1
