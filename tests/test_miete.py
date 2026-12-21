"""Rent increase under the MieWeG. Index values as published by Statistik Austria, rents made up."""

import json
from datetime import date
from decimal import Decimal as D

import pytest

from test_api import api  # noqa: F401  fixture
from test_bookings import _receipt
from wohnungsakte import deadlines, miete, store
from wohnungsakte.checkliste import Profile


def test_counted_share():
    change = D("128.2") / D("123.8") - 1  # 2025: 3.55 %, unrounded
    assert round(miete.counted(change, 2025, False), 6) == D("0.032771")  # 3 % plus half of the rest
    assert miete.counted(change, 2025, True) == D("0.01") and miete.counted(D("0.05"), 2026, True) == D("0.02")
    assert miete.counted(D("0.05"), 2027, True) == D("0.04")  # caps end
    assert miete.counted(D("-0.01"), 2027, False) == D("-0.01")  # the rent can also go down


def test_increase_full_year_part_year_and_old_contracts():
    assert miete.increase(D("800"), (2024, 12), 2026, False)["new"] == D("826.22")  # whole 2025
    r = miete.increase(D("800"), (2025, 3), 2026, False)  # last increase based on March 2025: 9 of 12 months
    assert [(y["year"], y["months"]) for y in r["years"]] == [(2025, 9)] and r["new"] == D("819.66")
    r = miete.increase(D("500"), (2024, 10), 2026, True)  # not increased since October 2024, rent-controlled
    assert [(y["year"], y["months"]) for y in r["years"]] == [(2024, 2), (2025, 12)]
    assert r["new"] == D("507.45")  # 500 × (1 + 2.91 % × 2/12) × 1.01
    assert miete.increase(D("500"), (2026, 3), 2026, False)["years"] == []  # signed this year: not yet
    assert miete.increase(D("500"), (2025, 12), 2027, False)["missing"] == 2026  # index not published yet


def test_index_from_the_table_of_statistik_austria(tmp_path, monkeypatch):
    text = ("Jahr / \nMonat\n% zu \nVorjahr\nVPI \n2025\nVPI \n2020\nVPI \n2015\nØ 2011 3,3 . . 103,3\n"
            "Ø 24 2,9 . 123,8 134,0\nDez.25 3,8 . 129,8 140,4\nØ 25 3,6 100,0 128,2 138,7\nØ 26 3,1 103,0 132,1 142,9\n")
    assert miete.parse_index_text(text) == {2024: "123.8", 2025: "128.2", 2026: "132.1"}
    with pytest.raises(ValueError, match="VPI 2020"):
        miete.parse_index_text(text.replace("2020", "2030"))
    monkeypatch.setenv("WOHNUNGSAKTE_DATA", str(tmp_path))
    (tmp_path / "vpi.json").write_text(json.dumps({"vpi_2020": {"2026": "132.1"}}))
    assert miete.index()[2026] == D("132.1") and miete.index()[2025] == D("128.2")


def test_news_check_is_kept_per_year(api, monkeypatch):  # noqa: F811
    app_mod, client = api
    asked = []
    monkeypatch.setattr(miete.answer, "answer", lambda system, h: asked.append(h[0][1]) or ("Nichts Neues.", "Claude"))
    r = client.post("/api/miete/check", params={"year": 2027}).json()
    assert r["check"]["text"] == "Nichts Neues." and "1. April 2027" in asked[0] and "VPI 2020 für 2026" in asked[0]
    assert client.get("/api/miete", params={"year": 2028}).json()["check"] is None


def test_api_settings_result_and_applied(api, monkeypatch):  # noqa: F811
    app_mod, client = api
    r = client.get("/api/miete", params={"year": 2026}).json()
    assert r["result"] is None and "fehlen" in r["problem"]
    _receipt(app_mod.db, "mietvertrag", hauptmietzins="500,00", abschluss="15.10.2024", wertsicherung="VPI 2020, Basis Oktober 2024")
    r = client.get("/api/miete", params={"year": 2026}).json()
    assert r["settings"]["miete.hauptmietzins"] == "500,00" and r["settings"]["miete.basis"] == "10.2024"
    assert r["settings"]["miete.klausel"] == "ja" and "Oktober 2024" in r["settings"]["clause"]
    body = {"values": {**{k: r["settings"][k] for k in app_mod.RENT}, "miete.art": "voll"}}
    r = client.post("/api/miete/settings", params={"year": 2026}, json=body).json()
    assert r["result"]["new"] == "507.45" and [y["counted"] for y in r["result"]["years"]] == ["2,91", "1,00"]
    assert client.post("/api/miete/settings", params={"year": 2026}, json={"values": {"miete.basis": "x"}}).status_code == 400
    r = client.post("/api/miete/applied", params={"year": 2026}).json()
    assert r["settings"]["miete.hauptmietzins"] == "507.45" and r["settings"]["miete.basis"] == "12.2025"
    assert r["result"] is None and "schon eingetragen" in r["problem"]
    body["values"]["miete.klausel"] = "nein"
    assert "nicht erhöht" in client.post("/api/miete/settings", params={"year": 2026}, json=body).json()["problem"]

    def offline():
        raise miete.httpx.ConnectError("offline")
    monkeypatch.setattr(miete.httpx, "get", lambda *a, **k: offline())
    assert client.post("/api/miete/index", params={"year": 2026}).status_code == 502


def test_reminder_on_the_deadlines_page(tmp_path, monkeypatch):
    monkeypatch.setenv("WOHNUNGSAKTE_DATA", str(tmp_path))
    p = Profile(purchase_date=date(2024, 10, 2), rental_start=date(2024, 11, 1))
    def ids(year):
        return {d["id"]: d["date"] for d in deadlines.of_year(store.connect(), p, year)}
    assert ids(2026)["wertsicherung"] == date(2026, 3, 1) and "wertsicherung" not in ids(2024)  # first year: none
