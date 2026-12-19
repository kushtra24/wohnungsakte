"""JSON endpoints of the Vue frontend."""

import io
import json

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from wohnungsakte import store

PROFILE = "purchase_date: 2025-01-15\nrental_start: 2025-02-01\n"


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setenv("WOHNUNGSAKTE_DATA", str(tmp_path))
    from wohnungsakte import app as app_mod

    monkeypatch.setattr(app_mod, "db", store.connect())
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
