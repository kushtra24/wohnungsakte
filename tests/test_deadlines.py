"""Deadlines, calendar export and the year folder. Made-up data only."""

import io
import zipfile
from datetime import date
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi.testclient import TestClient

from test_api import api  # noqa: F401  fixture
from wohnungsakte import bookings, deadlines, store
from wohnungsakte.checkliste import Profile, load_rules

P = Profile(purchase_date=date(2025, 1, 15), rental_start=date(2025, 2, 1), employed_years=[2025])


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setenv("WOHNUNGSAKTE_DATA", str(tmp_path))
    return store.connect()


def test_working_day():
    assert [deadlines.easter(y) for y in (2024, 2025, 2026, 2038)] == [
        date(2024, 3, 31), date(2025, 4, 20), date(2026, 4, 5), date(2038, 4, 25)]
    for day, moved in (((2026, 6, 30), (2026, 6, 30)), ((2024, 6, 30), (2024, 7, 1)),  # Sunday
                       ((2025, 8, 15), (2025, 8, 18)),    # holiday on a Friday
                       ((2026, 4, 3), (2026, 4, 7)),      # Good Friday to after Easter Monday
                       ((2026, 5, 14), (2026, 5, 15)),    # Ascension Day
                       ((2025, 12, 24), (2025, 12, 29))):
        assert deadlines.working_day(date(*day)) == date(*moved)


def test_rules_have_sources_and_known_documents():
    items = {i.id for i in load_rules()}
    for r in deadlines.rules():
        assert r["source"].startswith("https://") and ".gv.at/" in r["source"] and r["why"]
        assert r.get("document", "e1") in items | {"e1"}


def test_dates_and_states(db):
    def states(today, year=2025):
        return {d["id"]: (d["date"], d["state"]) for d in deadlines.of_year(db, P, year, today)}

    s = states(date(2026, 6, 1))
    assert s == {"zahlungen": (date(2025, 12, 31), "past"), "lohnzettel": (date(2026, 2, 28), "past"),
                 "e1": (date(2026, 6, 30), "soon"), "hv_abrechnung": (date(2026, 6, 30), "soon"),
                 "zinsen": (date(2026, 10, 1), "open"), "aufbewahren": (date(2032, 12, 31), "open")}
    assert states(date(2026, 6, 30))["e1"][1] == "soon" and states(date(2026, 7, 1))["e1"][1] == "overdue"
    assert states(date(2026, 6, 1), 2024) == {}  # not rented yet
    assert "lohnzettel" not in states(date(2026, 6, 1), 2026)  # not employed in 2026
    assert deadlines._day({"date": [2, 0], "plus": 0}, 2028) == date(2028, 2, 29)

    deadlines.tick(db, "e1", 2025, True)
    doc = store.add_document(db, 2025, [b"x"])
    store.update(db, doc, status="confirmed", item_id="betriebskostenabrechnung")
    s = states(date(2026, 12, 1))
    assert s["e1"][1] == s["hv_abrechnung"][1] == "done"
    assert deadlines.urgent(db, P, date(2026, 12, 1)) == []
    deadlines.tick(db, "e1", 2025, False)
    assert [(d["id"], d["year"]) for d in deadlines.urgent(db, P, date(2026, 12, 1))] == [("e1", 2025)]
    with pytest.raises(ValueError):
        deadlines.tick(db, "zinsen", 2025, True)


def test_reminders_repeat_every_year_and_come_before_the_date(db):
    r = {i["id"]: i for i in deadlines.reminders(db, P, date(2026, 12, 20))}
    assert [(e["date"], e["label"]) for e in r["e1"]["entries"]] == [
        (date(2027, 4, 30), "2 Monate vorher"), (date(2027, 5, 30), "1 Monat vorher"), (date(2027, 6, 30), "am Tag selbst")]
    # 31 December: this year's reminders are over, the day itself is still ahead
    assert [e["date"] for e in r["zahlungen"]["entries"]] == [date(2027, 10, 31), date(2027, 11, 30), date(2026, 12, 31)]
    assert "aufbewahren" not in r and "vorauszahlung_1" not in r and "lohnzettel" in r


def test_reminder_dates_never_move_later_and_skip_the_leap_day(db):
    store.save_answer(db, deadlines.PREPAYMENTS, 0, "1")
    p = P.model_copy(update={"employed_years": [2027, 2028]})
    r = {i["id"]: i["entries"][-1]["date"] for i in deadlines.reminders(db, p, date(2028, 1, 1))}
    assert r["lohnzettel"] == date(2028, 2, 28) and r["vorauszahlung_3"] == date(2028, 8, 15)


def test_calendar_file_and_google_link(db):
    items = deadlines.reminders(db, P, date(2026, 12, 20))
    text = deadlines.calendar(items)
    assert text.count("BEGIN:VEVENT") == text.count("RRULE:FREQ=YEARLY") == sum(len(i["entries"]) for i in items)
    assert "UID:e1-1@woonaktis" in text and "DTSTART;VALUE=DATE:20270530\r\nDTEND;VALUE=DATE:20270531" in text
    assert all(len(line.encode()) <= 75 for line in text.split("\r\n")) and "\n" not in text.replace("\r\n", "")
    assert "Über FinanzOnline bis Ende Juni\\, auf Papier" in text.replace("\r\n ", "")
    q = parse_qs(urlparse(next(i for i in items if i["id"] == "e1")["entries"][1]["google"]).query)
    assert q["text"] == ["Noch 1 Monat: Letzter Tag für die Abgabe von E1 und E1b fürs Vorjahr"]
    assert q["dates"] == ["20270530/20270531"] and q["recur"] == ["RRULE:FREQ=YEARLY"]


def test_api(api):  # noqa: F811
    _, client = api
    url = "/api/deadlines?year=2025"
    assert "vorauszahlung_1" not in {d["id"] for d in client.get(url).json()["deadlines"]}
    r = client.post("/api/deadlines/prepayments?year=2025", json={"done": True}).json()
    assert r["prepayments"] and r["deadlines"][0]["date"] == "2025-02-17"  # 15 February 2025 is a Saturday
    r = client.post("/api/deadlines/e1?year=2025", json={"done": True}).json()
    assert {d["id"]: d["state"] for d in r["deadlines"]}["e1"] == "done"
    assert client.post("/api/deadlines/person.svnr?year=2025", json={"done": True}).status_code == 400
    assert client.get("/api/deadlines/calendar").headers["content-type"].startswith("text/calendar")
    assert isinstance(client.get("/api/dashboard?year=2025").json()["deadlines"], list)


def test_year_folder(api):  # noqa: F811
    app_mod, client = api
    db = app_mod.db

    def doc(item, year=2025, status="confirmed", pages=1):
        i = store.add_document(db, year, [b"%PDF-x"] * pages)
        store.update(db, i, status=status, item_id=item)
        return i

    contract, repair = doc("kaufvertrag", 2024, pages=2), doc("reparaturen")
    other = doc("reparaturen", 2024)
    doc("fremder_kaufvertrag")
    doc("versicherung", status="rejected")
    waiting = doc("versicherung", status="review")
    late = doc("versicherung", 2026)  # receipt of another year, but paid in 2025
    bookings.add(db, date(2025, 3, 1), "miete", "1780,50", "=HYPERLINK(1)")
    bookings.add(db, date(2025, 12, 30), "versicherung", "90", "", document_id=late)

    assert client.get("/api/year-folder?year=2025").status_code == 403
    local = TestClient(app_mod.app, client=("127.0.0.1", 1))
    z = zipfile.ZipFile(io.BytesIO(local.get("/api/year-folder?year=2025").content))
    files = [n.split("/", 2)[-1] for n in z.namelist() if n.startswith("Belege/")]
    assert sorted(files) == sorted([f"Dokument {contract} - Seite 1.pdf", f"Dokument {contract} - Seite 2.pdf",
                                    f"Dokument {repair}.pdf", f"Dokument {late}.pdf"]) and other
    text = z.read("Uebersicht.txt").decode()
    assert "Einnahmen: 1.780,50 EUR" in text and "[x] Kaufvertrag" in text and f"Dokument {waiting}" in text
    assert "(KZ 9460): 1.780,50" in text
    rows = z.read("Einnahmen_Ausgaben_2025.csv").decode("utf-8-sig").splitlines()
    assert rows[1] == "01.03.2025;Miete;1780,50;Einnahme;'=HYPERLINK(1);" and rows[2].endswith(f"Dokument {late}")
    assert "noch nicht" in zipfile.ZipFile(io.BytesIO(
        local.get("/api/year-folder?year=2026").content)).read("Uebersicht.txt").decode()
