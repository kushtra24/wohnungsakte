"""JSON endpoints of the Vue frontend."""

import io
import json
import sqlite3

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from wohnungsakte import evaluation, intake, llm, store

PROFILE = "purchase_date: 2025-01-15\nrental_start: 2025-02-01\n"


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setenv("WOHNUNGSAKTE_DATA", str(tmp_path))
    from wohnungsakte import app as app_mod

    db = store.connect()
    monkeypatch.setattr(app_mod, "db", db)
    monkeypatch.setattr(app_mod, "graph", intake.build(db, sqlite3.connect(":memory:", check_same_thread=False)))
    monkeypatch.setattr(llm, "check_quality", lambda images: llm.Quality(pages=[]))
    monkeypatch.setattr(llm, "classify", lambda *a: llm.Classification(
        item_id="kaufvertrag", confidence=0.9, reason="Titel Kaufvertrag"))
    monkeypatch.setattr(llm, "extract", lambda images, spec: [
        llm.Field(name=n, value="1", page=1, quote="Zitat") for n in spec])
    (tmp_path / "profile.yaml").write_text(PROFILE)
    return app_mod, TestClient(app_mod.app)


def _jpg() -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (900, 1200), "white").save(out, "JPEG")
    return out.getvalue()


def test_dashboard_states_todo_and_ticks(api):
    app_mod, client = api
    ok, values, rejected = (store.add_document(app_mod.db, 2025, [b"p"]) for _ in range(3))
    store.update(app_mod.db, ok, status="confirmed", item_id="kaufvertrag")
    store.update(app_mod.db, values, status="confirmed", item_id="kaufnebenkosten", fields_status="review",
                 fields=json.dumps([{"name": "notar", "value": "1"}]))
    store.update(app_mod.db, rejected, status="rejected")

    r = client.get("/api/dashboard", params={"year": 2025}).json()
    assert {d["id"]: d["state"] for d in r["documents"]} == {ok: "confirmed", values: "values", rejected: "rejected"}
    assert [(d["id"], d["values"]) for d in r["todo"]] == [(values, 1)]
    done = {i["id"]: i["done"] for i in r["items"]}
    assert {i["id"]: i["help"]["page"] for i in r["items"]}["beilage_e1b"] == "e1b"
    assert done["kaufvertrag"] and not done["kaufnebenkosten"]


def test_dashboard_without_profile(api, tmp_path):
    (tmp_path / "profile.yaml").unlink()
    assert api[1].get("/api/dashboard").json()["profile_missing"]


def test_upload_keeps_page_order_and_checks_input(api, monkeypatch):
    app_mod, client = api
    monkeypatch.setattr(app_mod.intake, "start", lambda *a: None)
    files = [("pages", ("a.jpg", b"first")), ("pages", ("b.jpg", b"second"))]
    r = client.post("/api/documents", data={"year": 2025}, files=files)
    assert r.status_code == 201
    assert [store.page_path(r.json()["id"], n).read_bytes() for n in (0, 1)] == [b"first", b"second"]
    assert client.post("/api/documents", data={"year": 25}, files=files).status_code == 422
    assert client.post("/api/documents", data={"year": 2025}, files=[("pages", ("a.jpg", b""))]).status_code == 400


def test_thumb_is_small_and_missing_for_pdf(api):
    app_mod, client = api
    photo = store.add_document(app_mod.db, 2025, [_jpg()])
    pdf = store.add_document(app_mod.db, 2025, [b"%PDF-1.4"])
    assert max(Image.open(io.BytesIO(client.get(f"/api/documents/{photo}/thumb").content)).size) == 400
    assert client.get(f"/api/documents/{pdf}/thumb").status_code == 404
    assert client.get("/api/documents/999/thumb").status_code == 404


def _upload(client) -> str:
    r = client.post("/api/documents", data={"year": 2025}, files=[("pages", ("a.jpg", _jpg()))])
    return f"/api/documents/{r.json()['id']}"


def test_document_from_upload_to_corrected_values(api):
    _, client = api
    url = _upload(client)
    d = client.get(url).json()
    assert (d["state"], d["type"], d["note"]) == ("type", "Kaufvertrag", "Titel Kaufvertrag")
    assert "sonstiges" in {o["id"] for o in d["options"]}

    assert client.post(f"{url}/type", json={"item_id": "gibtsnicht", "year": 2025}).status_code == 400
    assert client.post(f"{url}/type", json={"item_id": "kaufvertrag", "year": 25}).status_code == 422
    d = client.post(f"{url}/type", json={"item_id": "kaufvertrag", "year": 2024}).json()
    assert (d["state"], d["year"], d["fields"][0]["label"]) == ("values", 2024, "Kaufpreis in EUR")
    assert client.post(f"{url}/type", json={"item_id": "kaufvertrag", "year": 2025}).status_code == 409
    assert client.get(url).json()["year"] == 2024  # the refused call changed nothing

    d = client.post(f"{url}/values", json={"values": {"kaufpreis": " 200.000,00 "}}).json()
    assert (d["state"], d["fields"][0]["value"], d["fields"][0]["corrected"]) == ("confirmed", "200.000,00", True)
    d = client.post(f"{url}/values", json={"values": {"kaufpreis": "210.000,00"}}).json()  # later correction
    assert d["fields"][0]["value"] == "210.000,00"


def test_reject_while_waiting_and_later(api):
    _, client = api
    waiting, confirmed = _upload(client), _upload(client)
    assert client.post(f"{waiting}/reject").json()["state"] == "rejected"
    client.post(f"{confirmed}/type", json={"item_id": "sonstiges", "year": 2025})
    assert client.get(confirmed).json()["type"] == "Sonstiges"
    assert client.post(f"{confirmed}/reject").json()["state"] == "rejected"
    assert client.get("/api/documents/999").status_code == 404


def test_failed_reading_can_be_retried(api, monkeypatch):
    _, client = api
    url = _upload(client)
    works = llm.extract
    monkeypatch.setattr(llm, "extract", lambda *a: 1 / 0)
    d = client.post(f"{url}/type", json={"item_id": "kaufvertrag", "year": 2025}).json()
    assert (d["state"], d["fields_status"]) == ("error", "error")
    monkeypatch.setattr(llm, "extract", works)
    assert client.post(f"{url}/retry").json()["state"] == "values"


def test_parallel_reads_return_the_right_document(api):
    """Requests share one connection; with sqlite3's statement cache threads got each other's rows."""
    from concurrent.futures import ThreadPoolExecutor

    db = api[0].db
    ids = [store.add_document(db, 2025, [b"p"]) for _ in range(8)] * 500
    with ThreadPoolExecutor(16) as ex:
        assert list(ex.map(lambda i: store.get(db, i)["id"], ids)) == ids


def _confirmed(db, item_id: str, values: dict[str, str]) -> int:
    doc = store.add_document(db, 2025, [b"p"])
    store.update(db, doc, status="confirmed", item_id=item_id, fields_status="confirmed",
                 fields=json.dumps([{"name": n, "value": v, "page": 1, "quote": ""} for n, v in values.items()]))
    return doc


def test_afa(api, tmp_path):
    app_mod, client = api
    r = client.get("/api/afa", params={"year": 2026}).json()
    assert r["result"] is None and r["missing"]

    (tmp_path / "profile.yaml").write_text(PROFILE + "large_municipality: true\nbuilding_units: 5\n")
    old = _confirmed(app_mod.db, "kaufvertrag", {"kaufpreis": "1", "inventar": ""})
    kv = _confirmed(app_mod.db, "kaufvertrag", {"kaufpreis": "255.000,-", "inventar": "5.000"})
    cost = _confirmed(app_mod.db, "kaufnebenkosten", {"notar": "23.500,00"})
    r = client.get("/api/afa", params={"year": 2026}).json()
    res = r["result"]
    assert (res["total"], res["land"], res["building"]) == ("273500.00", "109400.00", "164100.00")
    assert (res["land_share"], res["building_share"], res["amount"], float(res["rate"])) == ("0.4", "0.6", "4923.00", 0.03)
    assert [(c["amount"], [s["id"] for s in c["sources"]]) for c in res["costs"]] == [
        ("255000", [kv]), ("-5000", []), ("23500.00", [cost])]
    assert r["price_docs"] == [old, kv] and r["warnings"]
    assert "Beschleunigte AfA" in {n["title"] for n in r["rules"]}
    assert client.get("/api/afa", params={"year": 2024}).json()["result"]["amount"] == "0"  # before the rental


def test_afa_without_profile(api, tmp_path):
    (tmp_path / "profile.yaml").unlink()
    assert api[1].get("/api/afa").json()["profile_missing"]


def _fields(r: dict) -> dict[str, dict]:
    return {f["key"]: f for s in r["sections"] for f in s["fields"]}


def test_form_saves_changes_and_reports_errors_per_field(api):
    _, client = api
    f = _fields(client.get("/api/forms/e1", params={"year": 2025}).json())
    assert f["person.svnr"]["required"] and not f["partner.nachname"]["applies"]
    assert f["vuv.ergebnis"]["readonly"] and f["vuv.ergebnis"]["origin"].startswith("fehlt")

    r = client.post("/api/forms/e1", params={"year": 2025}, json={"values": {
        "person.svnr": "12", "person.nachname": "Muster", "personenstand": "4", "pendlereuro": "1234,5",
        "vuv.ergebnis": "999"}}).json()  # a calculated value can't be set
    f = _fields(r)
    assert r["errors"].keys() == {"person.svnr"} and f["person.svnr"]["value"] == ""
    assert f["person.nachname"]["value"] == "Muster" and f["partner.nachname"]["applies"]
    assert (f["personenstand"]["value"], f["personenstand"]["shown"]) == ("4", "verheiratet/eingetragene Partnerschaft")
    assert f["vuv.ergebnis"]["value"] == ""
    # the other form knows the name too, and answers that were not sent stay
    r = client.post("/api/forms/e1b", params={"year": 2025}, json={"values": {"vuv.einnahmen": "9.600"}}).json()
    assert r["errors"] == {} and _fields(r)["person.nachname"]["value"] == "Muster"
    assert _fields(r)["vuv.einnahmen"]["value"] == "9.600,00"


def test_form_without_fields_profile_or_template(api, tmp_path):
    _, client = api
    r = client.get("/api/forms/e1", params={"year": 1999}).json()
    assert not r["available"] and {2024, 2025} <= set(r["years"])
    assert client.post("/api/forms/e1", params={"year": 1999}, json={"values": {}}).status_code == 404
    assert client.get("/api/forms/e9").status_code == 422
    assert not client.get("/api/forms/e1", params={"year": 2025}).json()["has_template"]
    assert client.get("/api/forms/e1/pdf", params={"year": 2025}).status_code == 404
    (tmp_path / "profile.yaml").unlink()
    assert client.get("/api/forms/e1", params={"year": 2025}).json()["profile_missing"]


def _photos(tmp_path, *names):
    (tmp_path / "photos").mkdir()
    for n in names:
        (tmp_path / "photos" / n).write_bytes(_jpg())


def _label(client, **types):
    """a="mietvertrag" labels a.jpg; a trailing + marks the first page of a new document."""
    return client.post("/api/eval/labels", json={"photos": [
        {"name": f"{n}.jpg", "type": t.rstrip("+"), "split": t.endswith("+")} for n, t in types.items()]})


def test_eval_labels_are_grouped_and_come_back(api, tmp_path):
    _, client = api
    _photos(tmp_path, "a.jpg", "b.jpg", "c.jpg", "d.jpg", "e.jpg")
    r = _label(client, a="mietvertrag", b="mietvertrag", c="mietvertrag+", d="ignorieren", e="").json()
    assert evaluation.load_labels() == [{"item_id": "mietvertrag", "pages": ["a.jpg", "b.jpg"]},
                                        {"item_id": "mietvertrag", "pages": ["c.jpg"]}]
    assert [(p["type"], p["split"]) for p in r["photos"]] == [
        ("mietvertrag", False), ("mietvertrag", False), ("mietvertrag", True), ("ignorieren", False), ("", False)]
    assert client.post("/api/eval/labels", json={"photos": [{"name": "a.jpg", "type": "quatsch"}]}).status_code == 400
    assert len(evaluation.load_labels()) == 2  # refused: nothing changed


def test_eval_open_photo_between_pages_does_not_split_the_document(api, tmp_path):
    _, client = api
    _photos(tmp_path, "a.jpg", "b.jpg", "c.jpg")
    r = _label(client, a="mietvertrag", b="", c="mietvertrag").json()
    assert not any(p["split"] for p in r["photos"])  # so labelling b later joins all three


def test_eval_suggestions_are_marked_and_old_types_stay(api, tmp_path):
    _, client = api
    _photos(tmp_path, "a.jpg", "b.jpg")
    (tmp_path / "profile.yaml").write_text(PROFILE + "auction: true\n")  # rules out "kaufvertrag"
    evaluation.save_labels([{"item_id": "kaufvertrag", "pages": ["a.jpg"]}])
    r = client.post("/api/eval/suggest").json()
    assert (r["suggested"], r["failed"]) == (1, 0)
    assert [(p["type"], p["suggested"]) for p in r["photos"]] == [("kaufvertrag", False), ("kaufvertrag", True)]
    assert evaluation.load_labels() == [{"item_id": "kaufvertrag", "pages": ["a.jpg"]}]  # a suggestion is no label
    assert _label(client, a="kaufvertrag", b="").status_code == 200


def test_eval_photos_and_runs(api, tmp_path):
    _, client = api
    _photos(tmp_path, "a.jpg")
    (tmp_path / "photos" / "kaputt.jpg").write_bytes(b"x")
    assert client.get("/api/eval/photos/a.jpg/thumb").status_code == client.get("/api/eval/photos/a.jpg").status_code == 200
    assert client.get("/api/eval/photos/kaputt.jpg/thumb").status_code == 404
    assert client.get("/api/eval/photos/..%2Fprofile.yaml").status_code == 404
    results = tmp_path / "eval" / "results"
    results.mkdir(parents=True, exist_ok=True)
    summary = {"documents": 2, "accuracy": 0.5, "false_retakes": 0, "confusions": {"kaufvertrag -> sonstiges": 1}}
    (results / "20260102-030405-m.json").write_text(json.dumps({"model": "m", "summary": summary}))
    run = client.get("/api/eval").json()["runs"][0]
    assert (run["when"], run["accuracy"]) == ("2026-01-02T03:04:05", 0.5)
    assert run["confusions"] == [{"expected": "Kaufvertrag", "predicted": "Sonstiges", "count": 1}]


def test_chat_stores_both_sides_and_continues(api, monkeypatch):
    _, client = api
    monkeypatch.setattr(llm, "chat", lambda system, history: f"Antwort {len(history)}")
    monkeypatch.setattr(llm, "transcribe", lambda data: "Rechnung Therme")
    r = client.post("/api/chat", data={"text": "Absetzbar?", "as_document": "true", "year": 2025},
                    files={"file": ("Rechnung #1.jpg", _jpg())}).json()
    question, answer = r["messages"]
    assert (question["text"], question["file"]["name"], question["file"]["text"]) == (
        "Absetzbar?", "Rechnung #1.jpg", "Rechnung Therme")
    assert client.get(question["file"]["url"]).status_code == 200
    assert question["document"] == {"id": 1, "state": "type"}
    assert client.get("/api/documents/1").json()["year"] == 2025
    assert (answer["role"], answer["text"], r["error"]) == ("assistant", "Antwort 1", "")

    r2 = client.post("/api/chat", data={"text": "Und 2026?", "conversation_id": r["id"]}).json()
    assert r2["id"] == r["id"] and len(r2["messages"]) == 4
    assert [(c["title"], c["messages"]) for c in client.get("/api/chat").json()["conversations"]] == [("Absetzbar?", 4)]


def test_chat_model_error_keeps_the_message_and_can_be_retried(api, monkeypatch):
    _, client = api
    def down(*a):
        raise RuntimeError("überlastet")
    monkeypatch.setattr(llm, "chat", down)
    r = client.post("/api/chat", data={"text": "Frage"}).json()
    assert len(r["messages"]) == 1 and "überlastet" in r["error"]
    monkeypatch.setattr(llm, "chat", lambda *a: "Da.")
    for _ in range(2):  # the second time there is nothing left to answer
        r = client.post(f"/api/chat/{r['id']}/answer").json()
        assert [m["text"] for m in r["messages"]] == ["Frage", "Da."]


def test_chat_refuses_bad_input_and_stores_nothing(api, monkeypatch):
    _, client = api
    def unreadable(data):
        raise RuntimeError("kaputt")
    monkeypatch.setattr(llm, "transcribe", unreadable)
    assert client.post("/api/chat", data={"text": " "}).status_code == 400
    assert client.post("/api/chat", files={"file": ("a.xlsx", b"x")}).status_code == 400
    assert client.post("/api/chat", files={"file": ("a.jpg", b"x")}).status_code == 502
    assert client.post("/api/chat", data={"text": "x", "conversation_id": 99}).status_code == 404
    assert client.get("/api/chat/99").status_code == 404
    assert client.get("/api/chat").json()["conversations"] == []


def test_chat_search(api, monkeypatch):
    _, client = api
    monkeypatch.setattr(llm, "chat", lambda *a: "Im März.")
    c = client.post("/api/chat", data={"text": "Wann kommt der Rauchfangkehrer?"}).json()["id"]
    hit, = client.get("/api/chat/search", params={"q": "rauchfang"}).json()
    assert hit["conversation_id"] == c and "Rauchfangkehrer" in hit["snippet"]
    assert client.get("/api/chat/search", params={"q": ""}).json() == []


def test_thumb_asked_for_twice_at_once_is_never_half_a_file(api, tmp_path):
    from concurrent.futures import ThreadPoolExecutor

    app_mod, _ = api
    src = tmp_path / "gross.jpg"
    Image.effect_noise((3000, 3000), 90).convert("RGB").save(src, "JPEG")

    def size(i):
        return len(app_mod._make_thumb(src, tmp_path / "t" / f"{i // 8}.jpg").read_bytes())

    with ThreadPoolExecutor(8) as pool:
        assert len(set(pool.map(size, range(40)))) == 1
    assert not list((tmp_path / "t").glob("*.tmp"))
