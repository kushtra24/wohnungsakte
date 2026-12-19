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
    return lambda imgs, options, *_: llm.Classification(item_id=item_id, confidence=0.9, reason="Test")


def test_good_document_pauses_for_review_then_confirms(env, monkeypatch):
    db, graph = env
    monkeypatch.setattr(llm, "check_quality", fake_quality(True))
    monkeypatch.setattr(llm, "classify", fake_classify("grundsteuerbescheid"))
    doc = store.add_document(db, 2026, [b"p1", b"p2"])

    intake.start(graph, db, doc)
    assert store.get(db, doc)["status"] == "review"
    assert store.get(db, doc)["item_id"] == "grundsteuerbescheid"

    intake.resume(graph, db, doc, {"accept": True, "item_id": "mietvertrag"})  # user corrected the type
    d = store.get(db, doc)
    assert (d["status"], d["item_id"], d["fields_status"]) == ("confirmed", "mietvertrag", None)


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
        {"status": "confirmed", "item_id": "kaufvertrag", "year": 2025, "fields_status": "confirmed"},  # permanent
        {"status": "confirmed", "item_id": "mieteingaenge", "year": 2025, "fields_status": None},  # yearly, other year
        {"status": "confirmed", "item_id": "betriebskostenabrechnung", "year": 2026, "fields_status": None},
        {"status": "review", "item_id": "mietvertrag", "year": 2026, "fields_status": None},       # type not confirmed
        {"status": "confirmed", "item_id": "kaufnebenkosten", "year": 2025, "fields_status": "review"},  # values not
    ]
    assert store.ticked(items, docs, 2026) == {"kaufvertrag", "betriebskostenabrechnung"}


def test_todo_lists_what_waits_for_the_user():
    docs = [
        {"id": 1, "status": "confirmed", "fields_status": "review"},
        {"id": 2, "status": "retake", "fields_status": None},
        {"id": 3, "status": "confirmed", "fields_status": "confirmed"},
        {"id": 4, "status": "review", "fields_status": None},
        {"id": 5, "status": "confirmed", "fields_status": "error"},
        {"id": 6, "status": "rejected", "fields_status": None},
    ]
    assert {k: [d["id"] for d in v] for k, v in store.todo(docs).items()} == {
        "values": [1], "type": [4], "retake": [2], "error": [5]}


def fake_extract(values: dict):
    return lambda imgs, spec: [
        llm.Field(name=k, value=values.get(k, ""), page=1 if k in values else 0, quote=f"... {values.get(k, '')} ...")
        for k in spec
    ]


def add_confirmed(db, graph, monkeypatch, item_id, values, corrections=None):
    monkeypatch.setattr(llm, "check_quality", fake_quality(True))
    monkeypatch.setattr(llm, "classify", fake_classify(item_id))
    monkeypatch.setattr(llm, "extract", fake_extract(values))
    doc = store.add_document(db, 2025, [b"p1"])
    intake.start(graph, db, doc)
    intake.resume(graph, db, doc, {"accept": True, "item_id": item_id})
    assert store.get(db, doc)["fields_status"] == "review"
    intake.resume(graph, db, doc, {"values": corrections or {}})
    assert store.get(db, doc)["fields_status"] == "confirmed"
    return doc


def test_kaufvertrag_values_flow_into_afa(env, monkeypatch):
    from datetime import date
    from decimal import Decimal as D

    from wohnungsakte.checkliste import Profile
    from wohnungsakte.overview import afa_overview

    db, graph = env
    # made-up numbers; the model misread the price, the user corrects it in the review
    add_confirmed(db, graph, monkeypatch, "kaufvertrag", {"kaufpreis": "25.000,-"}, {"kaufpreis": "250.000,-"})
    add_confirmed(db, graph, monkeypatch, "kaufnebenkosten",
                  {"grunderwerbsteuer": "8.750,00", "eintragungsgebuehr": "2.750,00", "notar": "3.000,00"})
    add_confirmed(db, graph, monkeypatch, "kaufnebenkosten", {"makler": "9.000,00"})

    p = Profile(purchase_date=date(2025, 11, 15), rental_start=date(2025, 12, 1),
                large_municipality=True, building_units=8)
    o = afa_overview(db, p, 2026)
    assert o["missing"] == []
    assert o["basis"]["building"] == D("164100.00")
    assert o["schedule"][2025] == D("7384.50") and o["schedule"][2026] == D("4923.00")


def test_extraction_error_keeps_type_and_can_be_retried(env, monkeypatch):
    db, graph = env
    monkeypatch.setattr(llm, "check_quality", fake_quality(True))
    monkeypatch.setattr(llm, "classify", fake_classify("kaufvertrag"))

    def boom(*a):
        raise RuntimeError("API down")

    monkeypatch.setattr(llm, "extract", boom)
    doc = store.add_document(db, 2025, [b"p1"])
    intake.start(graph, db, doc)
    intake.resume(graph, db, doc, {"accept": True, "item_id": "kaufvertrag"})
    d = store.get(db, doc)
    assert (d["status"], d["fields_status"]) == ("confirmed", "error")

    monkeypatch.setattr(llm, "extract", fake_extract({"kaufpreis": "1,00"}))
    intake.start(graph, db, doc, retry=True)
    assert store.get(db, doc)["fields_status"] == "review"


def test_existing_text_is_reused_not_transcribed_again(env, monkeypatch):
    db, graph = env
    monkeypatch.setattr(llm, "check_quality", fake_quality(True))
    monkeypatch.setattr(llm, "classify", fake_classify("versicherung"))
    monkeypatch.setattr(llm, "transcribe", lambda data: pytest.fail("must not transcribe again"))
    doc = store.add_document(db, 2026, [b"p1"])
    store.update(db, doc, text="Prämie 184,20 aus dem Chat")

    intake.start(graph, db, doc)
    assert store.get(db, doc)["status"] == "review"
    assert db.execute("SELECT text FROM chunks WHERE source = 'doc'").fetchone()[0] == "Prämie 184,20 aus dem Chat"


def test_upload_without_text_is_transcribed(env, monkeypatch):
    db, graph = env
    monkeypatch.setattr(llm, "check_quality", fake_quality(True))
    monkeypatch.setattr(llm, "classify", fake_classify("versicherung"))
    doc = store.add_document(db, 2026, [b"p1"])

    intake.start(graph, db, doc)
    assert store.get(db, doc)["text"] == "Transkript"  # from the fake in conftest


def test_values_can_be_read_later_for_a_document_confirmed_without_them(env, monkeypatch):
    """Documents confirmed before extraction existed: the finished run restarts at extract."""
    db, graph = env
    monkeypatch.setattr(llm, "check_quality", fake_quality(True))
    monkeypatch.setattr(llm, "classify", fake_classify("kaufvertrag"))
    monkeypatch.setattr(llm, "extract", fake_extract({"kaufpreis": "250.000,-"}))
    doc = store.add_document(db, 2025, [b"p1"])
    intake.start(graph, db, doc)
    intake.resume(graph, db, doc, {"accept": True, "item_id": "mietvertrag"})  # run ends without values
    store.update(db, doc, item_id="kaufvertrag")  # as an old run left it
    assert intake.can_read_values(store.get(db, doc))

    intake.read_values(graph, db, doc)
    assert store.get(db, doc)["fields_status"] == "review" and not intake.can_read_values(store.get(db, doc))
    intake.resume(graph, db, doc, {"values": {}})
    assert store.get(db, doc)["fields_status"] == "confirmed"


def test_tax_year_of_a_document_can_be_changed(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    monkeypatch.setenv("WOHNUNGSAKTE_DATA", str(tmp_path))
    from wohnungsakte import app as app_mod

    monkeypatch.setattr(app_mod, "db", store.connect())
    doc = store.add_document(app_mod.db, 2025, [b"p1"])
    client = TestClient(app_mod.app)
    assert client.post(f"/documents/{doc}/year", data={"year": 2026}, follow_redirects=False).status_code == 303
    assert store.get(app_mod.db, doc)["year"] == 2026
    assert client.post(f"/documents/{doc}/year", data={"year": 26}).status_code == 400


def test_any_document_can_be_rejected(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    monkeypatch.setenv("WOHNUNGSAKTE_DATA", str(tmp_path))
    from wohnungsakte import app as app_mod

    monkeypatch.setattr(app_mod, "db", store.connect())
    doc = store.add_document(app_mod.db, 2025, [b"p1"])
    store.update(app_mod.db, doc, status="confirmed", item_id="mietvertrag", fields_status="review")
    client = TestClient(app_mod.app)
    assert "/reject" in client.get(f"/documents/{doc}").text
    assert client.post(f"/documents/{doc}/reject", follow_redirects=False).status_code == 303
    assert store.get(app_mod.db, doc)["status"] == "rejected"
    assert store.todo(store.all_documents(app_mod.db)) == {}
    assert "/reject" not in client.get(f"/documents/{doc}").text


def test_confirmed_values_can_be_corrected_later(env, monkeypatch):
    import json

    db, graph = env
    # made-up: the model read the total of all flats instead of the owner's flat
    doc = add_confirmed(db, graph, monkeypatch, "versteigerung", {"meistbot": "340.000,00", "zuschlagsdatum": "1.10.2025"})
    intake.save_values(db, doc, {"meistbot": "88.000,00", "zuschlagsdatum": "1.10.2025"})
    fields = {f["name"]: f for f in json.loads(store.get(db, doc)["fields"])}
    assert fields["meistbot"]["value"] == "88.000,00" and fields["meistbot"].get("corrected")
    assert not fields["zuschlagsdatum"].get("corrected") and store.get(db, doc)["fields_status"] == "confirmed"
