"""E1: input checks, values for the PDF, which fields apply, the Vermietung result. Made-up data only."""

from datetime import date
from decimal import Decimal as D

import pytest

from wohnungsakte import e1, overview, store
from wohnungsakte.checkliste import Profile

P = Profile(purchase_date=date(2025, 11, 15), rental_start=date(2025, 12, 1), employed_years=[2025],
            children_birth_years=[2026], large_municipality=True, building_units=8)


def field(key):
    return next(f for form in e1.FORMS for f in e1.spec(2025, form)["fields"] if f["key"] == key)


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setenv("WOHNUNGSAKTE_DATA", str(tmp_path))
    return store.connect()


@pytest.mark.parametrize("year", e1.years())
@pytest.mark.parametrize("form", e1.FORMS)
def test_every_field_is_complete(form, year):
    s = e1.spec(year, form)
    assert s["year"] == year and str(year) in s["title"]
    assert all(v.startswith("https://") for k, v in s.items() if k.endswith("source"))
    for f in s["fields"]:
        assert {"key", "section", "label", "type"} <= f.keys(), f
        assert "pdf" in f or "computed" in f or f.get("helper"), f
        if f["type"] == "choice":
            assert f["choices"]
    assert len({f["key"] for f in s["fields"]}) == len(s["fields"])


@pytest.mark.parametrize("form", e1.FORMS)
def test_2024_has_the_same_fields_as_2025(form):
    """The 2024 forms only number points 13-17 differently (checked against the official PDFs)."""
    def keys(year):
        return [(f["key"], f.get("pdf"), f.get("kz"), f["type"]) for f in e1.spec(year, form)["fields"]]
    assert keys(2024) == keys(2025)
    if form == "e1":
        assert e1.spec(2024)["familie"]["avab"] == [572, 774, 255]
        assert [f["label"] for f in e1.spec(2024)["fields"] if f.get("kz") == "370"] == ["18.1 Ergebnis aus der Beilage E1b"]


def test_input_is_checked_and_normalised():
    assert e1.parse(field("person.svnr"), "1234 010190") == "1234010190"
    with pytest.raises(ValueError, match="10 Ziffern"):
        e1.parse(field("person.svnr"), "123")
    assert e1.parse(field("personenstand_seit"), "1.6.2020") == "01.06.2020"
    with pytest.raises(ValueError):
        e1.parse(field("personenstand_seit"), "2020-06-01")
    assert e1.parse(field("vuv.einnahmen"), "1.234,50") == "1234.50"
    with pytest.raises(ValueError):
        e1.parse(field("person.geschlecht"), "x")
    assert e1.parse(field("person.titel"), "  ") == ""


def test_values_for_the_pdf():
    assert e1.pdf_values(field("person.steuernummer"), "123456789") == {"Zahl03": "12", "Zahl02_1": "345", "Zahl02_2": "6789"}
    assert e1.pdf_values(field("personenstand"), "4") == {"Checkbox508": "/4"}
    assert e1.pdf_values(field("vuv.ergebnis"), "-8194.57") == {"Zahl123": "-8194,57", "Zahl131": "-8194,57"}
    assert e1.pdf_values(field("vuv.einnahmen"), "100") == {"Zahl49a": "100,00"}  # E1b, KZ 9460
    assert e1.display(field("vuv.einnahmen"), "12345.6") == "12.345,60"


def test_vuv_result_is_income_minus_costs_minus_afa():
    assert e1.vuv_result(D("780.00"), D("120.00"), D("8194.57")) == D("-7534.57")


def test_answers_are_kept_per_year_or_for_every_year(db):
    errors = e1.save(db, 2025, {"a_person.nachname": "Muster", "a_arbeitgeber_anzahl": "1", "a_person.svnr": "12"})
    assert "Ziffern" in errors["person.svnr"]
    assert store.answers(db, 2025) == {"person.nachname": "Muster", "arbeitgeber_anzahl": "1"}
    assert store.answers(db, 2026) == {"person.nachname": "Muster"}  # personal data carries over, yearly not
    e1.save(db, 2025, {"a_person.nachname": ""})
    assert "person.nachname" not in store.answers(db, 2026)


def test_rows_apply_conditions_and_compute_the_result(db, monkeypatch):
    monkeypatch.setattr(overview, "afa_overview", lambda db, p, y: {"schedule": {2025: D("8194.57")}, "missing": []})
    e1.save(db, 2025, {"a_personenstand": "5"})
    e1.save(db, 2025, {"a_vuv.einnahmen": "780", "a_vuv.werbungskosten": "120"}, "e1b")
    keys = {r["key"]: r for r in e1.rows(db, P, 2025)}
    assert "partner.nachname" not in keys  # ledig: no partner questions
    assert "avab" not in keys  # child born 2026: not in 2025
    assert keys["vuv.ergebnis"]["value"] == "-7534.57" and keys["vuv.afa"]["shown"] == "8.194,57"
    assert keys["person.svnr"]["missing"]

    e1.save(db, 2025, {"a_personenstand": "4"})
    assert "partner.nachname" in {r["key"] for r in e1.rows(db, P, 2025)}


def test_chat_gets_answers_without_private_ones(db):
    e1.save(db, 2025, {"a_person.svnr": "1234010190", "a_person.ort": "Wien", "a_arbeitgeber_anzahl": "1"})
    text = e1.chat_text(db, 2025)
    assert "Wien" in text and "1234010190" not in text


def test_building_percent_for_the_e1b():
    assert e1.building_percent(D("0.30")) == ("2", "")  # 70 % box
    assert e1.building_percent(D("0.20")) == ("3", "")
    assert e1.building_percent(D("0.25")) == ("", "75")  # other ratio: written as a number


def test_e1b_rows(db, monkeypatch):
    monkeypatch.setattr(overview, "afa_overview", lambda db, p, y: {
        "schedule": {2025: D("1000.00")}, "missing": [], "share": D("0.40"),
        "basis": {"total": D("100000.00"), "land": D("40000.00"), "building": D("60000.00")}})
    e1.save(db, 2025, {"a_vuv.einnahmen": "780", "a_vuv.werbungskosten": "120", "a_vuv.instandhaltung": "30",
                       "a_vuv.neuvermoegen": "x"}, "e1b")
    keys = {r["key"]: r for r in e1.rows(db, P, 2025, "e1b")}
    assert keys["vuv.afa_9135"]["value"] == "1000.00" and keys["vuv.afa_9500"]["value"] == ""  # bought after 30.6.2020
    assert keys["vuv.wk_summe"]["value"] == "1150.00" and keys["vuv.ergebnis"]["value"] == "-370.00"
    assert keys["vuv.ak_gesamt"]["value"] == "100000.00" and keys["vuv.ak_gebaeude"]["value"] == "60000.00"
    assert keys["vuv.gebaeudeanteil"]["value"] == "1" and keys["vuv.neuvermoegen"]["value"] == "1"
    assert "vuv.neuvermoegen" not in store.answers(db, 2025)  # fixed values are not saved as answers
    # the E1 uses the same answers for KZ 370
    assert {r["key"]: r for r in e1.rows(db, P, 2025)}["vuv.ergebnis"]["value"] == "-370.00"
    # acquisition data only in the year the rental starts
    later = P.model_copy(update={"rental_start": date(2024, 12, 1)})
    assert "vuv.ak_gesamt" not in {r["key"] for r in e1.rows(db, later, 2025, "e1b")}
