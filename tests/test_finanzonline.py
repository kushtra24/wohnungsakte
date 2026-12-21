"""FinanzOnline steps with the app's values. Made-up data only."""

from datetime import date

from test_api import api  # noqa: F401  fixture
from test_e1 import P, db  # noqa: F401  fixture
from wohnungsakte import e1, finanzonline, store

FIRST = P.model_copy(update={"rental_start": date(2024, 11, 1), "purchase_date": date(2024, 10, 2), "employed_years": [2024]})


def by_id(steps):
    return {s["id"]: s for s in steps}


def test_rules_are_complete():
    keys = {f["key"] for y in e1.years() for form in e1.FORMS for f in e1.spec(y, form)["fields"]}
    for s in finanzonline.rules():
        assert {"id", "title", "where", "what", "source"} <= s.keys() and s["source"].startswith("https://")
        for f in s.get("fields", []):
            assert isinstance(f, dict) and f["const"] or f in keys or f.startswith("app."), f


def test_steps_with_values_missing_and_ticks(db):  # noqa: F811
    e1.save(db, 2024, {"a_personenstand": "3", "a_arbeitgeber_anzahl": "1"})
    e1.save(db, 2024, {"a_vuv.einnahmen": "809,40", "a_vuv.werbungskosten": "152,90"}, "e1b")
    store.save_answer(db, "fo.oeffnen", 2024, "1")
    s = by_id(finanzonline.steps(db, FIRST, 2024))
    assert "kinder" not in s and "arbeit" in s and s["oeffnen"]["done"] and not s["e1b"]["done"]
    assert "Einkommensteuererklärung für 2024" in s["oeffnen"]["what"][0]
    shown = {v["key"]: v["shown"] for v in s["wechsel"]["values"]}
    assert shown["Wirtschaftszweig (ÖNACE)"] == "68.20-9" and shown["app.beginn"] == "01.11.2024"
    assert shown["app.umsatz"] == "809,40" and "app.gewinn" not in shown  # no AfA yet: no result
    assert "app.gewinn" in {m["key"] for m in s["wechsel"]["missing"]}
    assert {m["key"] for m in s["e1b"]["missing"]} >= {"objekt.ort", "vuv.ergebnis"}
    finanzonline.tick(db, "e1b", 2024, True)
    assert by_id(finanzonline.steps(db, FIRST, 2024))["e1b"]["done"]
    assert not by_id(finanzonline.steps(db, FIRST, 2025))["e1b"]["done"]  # ticks are per year


def test_a_loss_is_estimated_as_zero(db, monkeypatch):  # noqa: F811
    from decimal import Decimal as D

    from wohnungsakte import overview
    monkeypatch.setattr(overview, "afa_overview", lambda db, p, y: {"schedule": {2024: D("2783.97")}, "missing": []})
    e1.save(db, 2024, {"a_vuv.einnahmen": "809,40", "a_vuv.werbungskosten": "152,90"}, "e1b")
    s = by_id(finanzonline.steps(db, FIRST, 2024))
    assert {v["key"]: v["shown"] for v in s["wechsel"]["values"]}["app.gewinn"] == "0,00"
    assert {v["key"]: v["shown"] for v in s["kz370"]["values"]} == {"vuv.ergebnis": "-2.127,47"}


def test_api(api):  # noqa: F811
    _, client = api
    r = client.get("/api/finanzonline", params={"year": 2025}).json()
    assert r["available"] and r["steps"][0]["id"] == "wechsel"
    r = client.post("/api/finanzonline/senden", params={"year": 2025}, json={"done": True}).json()
    assert next(s for s in r["steps"] if s["id"] == "senden")["done"]
    assert client.post("/api/finanzonline/x", params={"year": 2025}, json={"done": True}).status_code == 400
    assert not client.get("/api/finanzonline", params={"year": 1999}).json()["available"]
