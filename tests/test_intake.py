"""Intake flow with a fake model: no API calls, no real documents."""

import sqlite3

import pytest

from wohnungsakte import intake, llm, store
from wohnungsakte.checkliste import load_rules


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("WOHNUNGSAKTE_DATA", str(tmp_path))
    db = store.connect()
    graph = intake.build(db, sqlite3.connect(tmp_path / "cp.db", check_same_thread=False))
    return db, graph


def fake_quality(ok: bool):
    return lambda imgs: llm.Quality(pages=[
        llm.PageQuality(page=i + 1, ok=ok, problem="" if ok else "Seite unscharf.") for i in range(len(imgs))
    ])


def fake_classify(item_id: str):
    return lambda imgs, options: llm.Classification(item_id=item_id, confidence=0.9, reason="Test")


def test_good_document_pauses_for_review_then_confirms(env, monkeypatch):
    db, graph = env
    monkeypatch.setattr(llm, "check_quality", fake_quality(True))
    monkeypatch.setattr(llm, "classify", fake_classify("grundsteuerbescheid"))
    doc = store.add_document(db, 2026, [b"p1", b"p2"])

    intake.start(graph, db, doc)
    assert store.get(db, doc)["status"] == "review"
    assert store.get(db, doc)["item_id"] == "grundsteuerbescheid"

    intake.resume(graph, doc, accept=True, item_id="kaufvertrag")  # user corrected the type
    d = store.get(db, doc)
    assert (d["status"], d["item_id"]) == ("confirmed", "kaufvertrag")


def test_blurry_document_asks_for_retake_and_never_classifies(env, monkeypatch):
    db, graph = env
    monkeypatch.setattr(llm, "check_quality", fake_quality(False))
    monkeypatch.setattr(llm, "classify", lambda *a: pytest.fail("must not classify"))
    doc = store.add_document(db, 2026, [b"p1"])

    intake.start(graph, db, doc)
    assert store.get(db, doc)["status"] == "retake"


def test_model_error_can_be_retried(env, monkeypatch):
    db, graph = env
    monkeypatch.setattr(llm, "check_quality", fake_quality(True))

    def boom(*a):
        raise RuntimeError("API down")

    monkeypatch.setattr(llm, "classify", boom)
    doc = store.add_document(db, 2026, [b"p1"])
    intake.start(graph, db, doc)
    assert store.get(db, doc)["status"] == "error"

    monkeypatch.setattr(llm, "classify", fake_classify("mietvertrag"))
    intake.start(graph, db, doc, retry=True)
    assert store.get(db, doc)["status"] == "review"


def test_ticked_permanent_any_year_yearly_same_year():
    items = load_rules()
    docs = [
        {"status": "confirmed", "item_id": "kaufvertrag", "year": 2025},          # permanent
        {"status": "confirmed", "item_id": "mieteingaenge", "year": 2025},        # yearly, other year
        {"status": "confirmed", "item_id": "betriebskostenabrechnung", "year": 2026},
        {"status": "review", "item_id": "mietvertrag", "year": 2026},             # not confirmed
    ]
    assert store.ticked(items, docs, 2026) == {"kaufvertrag", "betriebskostenabrechnung"}
