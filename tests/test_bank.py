"""Bank CSV import with made-up payments."""

from decimal import Decimal as D

import pytest

from test_api import api  # noqa: F401  fixture
from wohnungsakte import bank, bookings, store

NEW = '''"Booking Date","Value Date","Partner Name","Partner Iban",Type,"Payment Reference","Account Name","Amount (EUR)","Original Amount","Original Currency","Exchange Rate"
2025-03-03,2025-03-03,"Erika Beispiel",AT001,"Credit Transfer","Miete März","Hauptkonto",780.50,,,
2025-03-05,2025-03-05,"HV Beispiel, GmbH",AT002,"Direct Debit","Top 31","Hauptkonto",-210.0,,,
2025-03-06,2025-03-06,"Cafe",,Presentment,"","Hauptkonto",-4.5,,,
2025-03-06,2025-03-06,"Cafe",,Presentment,"","Hauptkonto",-4.5,,,
2024-12-30,2024-12-30,"Cafe",,Presentment,"","Hauptkonto",-1234.5,,,
'''
OLD_DE = '''"Datum","Empfänger","Kontonummer","Transaktionstyp","Verwendungszweck","Kategorie","Betrag (EUR)","Betrag (Fremdwährung)","Fremdwährung","Wechselkurs"
"2019-01-02","Erika Beispiel","AT00 1","Gutschrift","Miete","x","1.780,5","","",""
'''


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setenv("WOHNUNGSAKTE_DATA", str(tmp_path))
    return store.connect()


def pick(db, text, year=2025, **changes):
    """The payments with a category, as the page sends them back; changes: partner -> fields."""
    from datetime import date

    rows = [{**p, **changes.get(p["partner"].split()[0], {})} for p in bank.preview(db, "n26", text.encode(), year)["payments"]]
    return [{**r, "date": date.fromisoformat(r["date"])} for r in rows if r["category"]]


def test_reads_both_n26_formats():
    rows = bank.read("n26", NEW.encode())
    assert [r["amount"] for r in rows] == [D("-4.50"), D("-4.50"), D("-210.00"), D("780.50"), D("-1234.50")]
    assert len({r["source"] for r in rows}) == 5  # equal payments stay two
    old, = bank.read("n26", OLD_DE.encode("cp1252"))
    assert (old["partner"], old["iban"], old["amount"]) == ("Erika Beispiel", "AT001", D("1780.50"))


def test_refuses_other_files_and_placeholder_banks():
    with pytest.raises(ValueError, match="Spalten: a, b"):
        bank.read("n26", b"a,b\n1,2\n")
    with pytest.raises(ValueError, match="Zeile 2"):
        bank.read("n26", NEW.replace("780.50", "x").encode())
    for b in bank.BANKS.keys() - bank.READERS.keys():
        with pytest.raises(ValueError, match="noch nicht"):
            bank.read(b, NEW.encode())


def test_import_once_split_the_reserve_and_learn(db):
    r = bank.preview(db, "n26", NEW.encode(), 2025)
    assert r["other_years"] == 1 and [p["category"] for p in r["payments"]] == ["", "", "", "miete"]
    assert bank.save(db, pick(db, NEW, HV={"category": "betriebskosten", "reserve": "60"})) == 2
    assert bookings.sums(db, 2025) == {"vuv.einnahmen": (D("780.50"), 1), "vuv.werbungskosten": (D("150.00"), 1)}
    assert bank.save(db, pick(db, NEW)) == 0  # the same export again

    april = NEW.replace("2025-03", "2025-04")  # same partner, same amount: category and reserve are suggested
    hv = next(p for p in bank.preview(db, "n26", april.encode(), 2025)["payments"] if p["partner"].startswith("HV"))
    assert (hv["category"], hv["reserve"], hv["imported"]) == ("betriebskosten", "60.00", False)
    hv = next(p for p in bank.preview(db, "n26", april.replace("-210.0", "-220.0").encode(), 2025)["payments"]
              if p["partner"].startswith("HV"))
    assert (hv["category"], hv["reserve"]) == ("betriebskosten", "")  # another amount: the share may have changed


def test_reserve_comes_from_the_vorschreibung(db):
    from test_bookings import _receipt
    _receipt(db, "hv_vorschreibungen", monatsbetrag="210,00", ruecklagen="25,00; 10,50", gueltig_ab="01.01.2025")
    text = NEW.replace('"Top 31"', '"Betriebskosten Top 31"')
    hv = next(p for p in bank.preview(db, "n26", text.encode(), 2025)["payments"] if p["partner"].startswith("HV"))
    assert (hv["category"], hv["reserve"]) == ("betriebskosten", "35.50")
    other = text.replace("-210.0", "-220.0")  # not the amount of the Vorschreibung: nothing is assumed
    assert next(p for p in bank.preview(db, "n26", other.encode(), 2025)["payments"] if p["partner"].startswith("HV"))["reserve"] == ""


def test_refund_is_negative_and_bad_reserve_stores_nothing(db):
    back = NEW.replace("-210.0", "50.0")
    bank.save(db, pick(db, back, HV={"category": "betriebskosten"}))
    assert bookings.sums(db, 2025)["vuv.werbungskosten"][0] == D("-50.00")
    before = len(bookings.all_of(db, 2025))
    with pytest.raises(ValueError, match="Rücklage"):
        bank.save(db, pick(db, NEW.replace("2025-03", "2025-04"), HV={"category": "betriebskosten", "reserve": "210"}))
    assert len(bookings.all_of(db, 2025)) == before


def test_marks_what_was_typed_by_hand(db):
    from datetime import date

    bookings.add(db, date(2025, 3, 3), "miete", "780,50")
    assert [p["by_hand"] for p in bank.preview(db, "n26", NEW.encode(), 2025)["payments"]] == [False, False, False, True]


def test_api(api):  # noqa: F811
    _, client = api
    assert [b["id"] for b in client.get("/api/bank").json() if b["ready"]] == ["n26"]
    send = lambda text, name="n26": client.post("/api/bank/preview", data={"name": name, "year": 2025},  # noqa: E731
                                                files={"file": ("n26.csv", text.encode())})
    assert send("quatsch").status_code == send(NEW, "erste").status_code == 400
    rent = [p for p in send(NEW).json()["payments"] if p["category"]]
    r = client.post("/api/bank/import?year=2025", json={"payments": rent}).json()
    assert r["income"] == "780.50" and r["bookings"][0]["text"] == "Erika Beispiel: Miete März"
