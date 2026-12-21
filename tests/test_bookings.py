"""Einnahmen & Ausgaben and the backup. Made-up data only."""

import io
import json
import sqlite3
import zipfile
from datetime import date
from decimal import Decimal as D

import pytest
from fastapi.testclient import TestClient

from test_api import api  # noqa: F401  fixture
from wohnungsakte import bookings, e1, intake, store
from wohnungsakte.checkliste import Profile

P = Profile(purchase_date=date(2024, 11, 15), rental_start=date(2025, 2, 1))


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setenv("WOHNUNGSAKTE_DATA", str(tmp_path))
    return store.connect()


def test_rules_fit_the_form_and_the_intake():
    keys = {f["key"] for y in e1.years("e1b") for f in e1.spec(y, "e1b")["fields"] if f.get("per_year")}
    for c in bookings.categories().values():
        assert (c["group"] == "none") == ("key" not in c) and c.get("key", "vuv.einnahmen") in keys and c["why"]
    for item_id, r in bookings.rules()["documents"].items():
        names = {r["amount"], *r["text"], *([r["minus"]] if "minus" in r else [])}
        assert r["category"] in bookings.categories() and names <= intake.EXTRACT[item_id].keys()
    for item_id, r in bookings.rules()["monthly"].items():
        assert r["category"] in bookings.categories() and {r["total"], r["reserve"], r["start"]} <= intake.EXTRACT[item_id].keys()


def test_monthly_entries_and_sums(db):
    bookings.add(db, date(2024, 10, 31), "miete", "780,50", months=12)
    assert [b["date"] for b in bookings.all_of(db, 2024)] == ["2024-12-31", "2024-11-30", "2024-10-31"]
    assert bookings.sums(db, 2025) == {"vuv.einnahmen": (D("7024.50"), 9)}
    bookings.add(db, date(2025, 3, 1), "betriebskosten", "1.200")
    bookings.add(db, date(2025, 6, 1), "betriebskosten", "-200,00", "Guthaben")
    bookings.add(db, date(2025, 3, 1), "ruecklage", "300")  # noted, but not in the tax return
    assert bookings.sums(db, 2025)["vuv.werbungskosten"] == (D("1000.00"), 2)
    assert bookings.totals(db, 2025) == {"income": D("7024.50"), "cost": D("1000.00"), "none": D("300.00")}


def test_bad_input_stores_nothing(db):
    nxt = date.today().year + 1
    for args in ((date(2025, 1, 1), "miete", "abc"), (date(2025, 1, 1), "miete", "0"), (date(2025, 1, 1), "miete", "1,234"),
                 (date(2025, 1, 1), "quatsch", "1"), (date(nxt, 1, 1), "miete", "1"),
                 (date(2025, 1, 1), "miete", "1", "", 2023), (date(2025, 1, 1), "miete", "1", "", None, 99)):
        with pytest.raises(ValueError):
            bookings.add(db, *args)
    with pytest.raises(ValueError, match="Zukunft"):  # the last of the months is
        bookings.add(db, date(nxt - 1, 12, 1), "miete", "1", months=12)
    assert db.execute("SELECT count(*) FROM bookings").fetchone()[0] == 0


def test_payment_around_new_year_can_count_for_the_other_year(db):
    bookings.add(db, date(2026, 1, 2), "miete", "780", year=2025)
    assert bookings.sums(db, 2025) and not bookings.sums(db, 2026)


def test_rent_gaps(db):
    today = date(2025, 6, 10)
    assert bookings.rent_gaps(db, P, 2025, today) == []  # nothing entered yet: no nagging
    bookings.add(db, date(2025, 2, 3), "miete", "780")
    bookings.add(db, date(2025, 4, 3), "miete", "780")
    assert bookings.rent_gaps(db, P, 2025, today) == [3, 5]  # not January (before the rental) or June (still running)


def test_entries_fill_the_e1b_but_never_replace_a_typed_amount(db):
    bookings.add(db, date(2025, 3, 1), "miete", "780")
    row = lambda: next(r for r in e1.rows(db, P, 2025, "e1b") if r["key"] == "vuv.einnahmen")
    assert (row()["value"], row()["missing"]) == ("780.00", False) and "1 Eintr" in row()["origin"]
    e1.save(db, 2025, {"a_vuv.einnahmen": "780,00"}, "e1b")  # the page sends back what it showed
    assert "vuv.einnahmen" not in store.answers(db, 2025)
    e1.save(db, 2025, {"a_vuv.einnahmen": "9.360"}, "e1b")
    bookings.add(db, date(2025, 4, 1), "miete", "780")
    assert (row()["value"], row()["booked"], row()["origin"]) == ("9360", "1.560,00", "deine Angabe")
    e1.save(db, 2025, {"a_vuv.einnahmen": ""}, "e1b")
    assert row()["value"] == "1560.00"


def _receipt(db, item_id, year=2025, **values):
    i = store.add_document(db, year, [b"x"])
    store.update(db, i, status="confirmed", item_id=item_id, fields_status="confirmed",
                 fields=json.dumps([{"name": k, "value": v} for k, v in values.items()]))
    return i


def test_receipts_are_suggested_until_entered(db):
    a = _receipt(db, "reparaturen", betrag="185,00 €", datum="18.01.2025", firma="Gruber")
    b = _receipt(db, "betriebskostenabrechnung", nachzahlung="", guthaben="50,00", datum="")
    _receipt(db, "reparaturen", betrag="unleserlich")
    _receipt(db, "reparaturen", year=2024, betrag="10")
    assert [(s["document_id"], s["amount"], s["text"]) for s in bookings.suggestions(db, 2025)] == [
        (a, "185.00", "Gruber, 18.01.2025"), (b, "-50.00", "")]
    bookings.add(db, date(2025, 1, 20), "reparatur", "185", document_id=a)
    assert [s["document_id"] for s in bookings.suggestions(db, 2025)] == [b]


@pytest.mark.parametrize("raw, month", [
    ("01.03.2025", (2025, 3)), ("ab 1. 3. 2025", (2025, 3)), ("2025-03-01", (2025, 3)), ("03/2025", (2025, 3)),
    ("ab März 2025", (2025, 3)), ("Jänner 2026", (2026, 1)), ("Dez. 2024", (2024, 12)), ("13/2025", None), ("", None),
    ("laufend", None)])
def test_month_of(raw, month):
    assert bookings.month_of(raw) == month


def test_vorschreibung_months_without_entries_are_suggested_without_the_reserve(db):
    vs = "hv_vorschreibungen"
    a = _receipt(db, vs, year=2024, monatsbetrag="150,00", ruecklagen="25,00; 10,50", gueltig_ab="01.11.2024")
    b = _receipt(db, vs, monatsbetrag="EUR 160,00", ruecklagen="25,00;10,50", gueltig_ab="April 2025")
    _receipt(db, vs, monatsbetrag="99", ruecklagen="unleserlich", gueltig_ab="01.01.2025")  # can't be read: ignored
    _receipt(db, vs, monatsbetrag="99", ruecklagen="", gueltig_ab="")
    abrechnung = _receipt(db, "betriebskostenabrechnung", nachzahlung="40", guthaben="", datum="")
    bookings.add(db, date(2025, 2, 5), "betriebskosten", "114,50")  # February paid, e.g. from the bank
    bookings.add(db, date(2025, 3, 20), "betriebskosten", "40", document_id=abrechnung)  # not a monthly payment
    june = date(2025, 6, 15)
    got = [(s["document_id"], s["amount"], s["date"], s["months"]) for s in bookings.suggestions(db, 2025, june)
           if s["document_id"] != abrechnung]
    assert got == [(a, "114.50", "2025-01-01", 1), (a, "114.50", "2025-03-01", 1), (b, "124.50", "2025-04-01", 3)]
    assert [(s["date"], s["months"]) for s in bookings.suggestions(db, 2024, june)] == [("2024-11-01", 2)]
    assert bookings.suggestions(db, 2025, june)[-1]["text"] == "Vorschreibung ohne Rücklage (35,50 €)"
    bookings.add(db, date(2025, 4, 1), "betriebskosten", "124,50", document_id=b, months=3)
    assert [s["date"] for s in bookings.suggestions(db, 2025, june) if s["document_id"] != abrechnung] == [
        "2025-01-01", "2025-03-01"]


def test_api_add_change_delete_and_use(api):  # noqa: F811
    app_mod, client = api
    url, new = "/api/bookings?year=2025", {"date": "2025-03-01", "category": "miete", "amount": "780"}
    store.save_answer(app_mod.db, "vuv.einnahmen", 2025, "9000")
    r = client.post(url, json=new).json()
    assert r["fields"] == [{"key": "vuv.einnahmen", "label": "Einnahmen", "kz": "9460", "sum": "780.00", "count": 1,
                            "typed": "9000"}]
    r = client.post("/api/bookings/use?year=2025&key=vuv.einnahmen").json()
    assert r["fields"][0]["typed"] is None
    assert client.post("/api/bookings/use?year=2025&key=person.svnr").status_code == 400
    i = r["bookings"][0]["id"]
    r = client.put(f"/api/bookings/{i}?year=2025", json=new | {"amount": "800", "text": "März"}).json()
    assert (r["income"], r["difference"], r["bookings"][0]["text"]) == ("800.00", "800.00", "März")
    assert client.put(f"/api/bookings/{i}?year=2025", json=new | {"amount": "x"}).status_code == 400
    assert client.delete(f"/api/bookings/{i}?year=2025").json()["bookings"] == []
    assert client.delete(f"/api/bookings/{i}?year=2025").status_code == 404


def test_backup_has_everything_and_only_works_on_this_computer(api, tmp_path):  # noqa: F811
    app_mod, client = api
    store.add_document(app_mod.db, 2025, [b"foto"])
    assert client.get("/api/backup").status_code == 403  # the test client is not 127.0.0.1
    local = TestClient(app_mod.app, client=("127.0.0.1", 1))
    assert local.get("/api/backup/info").json() == {"last": None, "allowed": True}
    z = zipfile.ZipFile(io.BytesIO(local.get("/api/backup").content))
    assert {"profile.yaml", "documents/1/0.jpg", "wohnungsakte.db", "WIEDERHERSTELLEN.txt"} <= set(z.namelist())
    copy = tmp_path / "copy.db"
    copy.write_bytes(z.read("wohnungsakte.db"))
    assert sqlite3.connect(copy).execute("SELECT count(*) FROM documents").fetchone()[0] == 1
    assert local.get("/api/backup/info").json()["last"]
