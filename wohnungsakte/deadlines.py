"""Dates of a tax year from rules/fristen.yaml and their export as a calendar file (.ics)."""

from calendar import monthrange
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlencode

import yaml

from . import store
from .checkliste import RULES_FILE, Profile, checklist, facts

FILE = RULES_FILE.with_name("fristen.yaml")
PREPAYMENTS = "frist.vorauszahlungen"  # answer for every year: the user pays quarterly
SOON = 60  # days


def rules() -> list[dict]:
    return yaml.safe_load(FILE.read_text(encoding="utf-8"))["deadlines"]


def easter(year: int) -> date:
    """Gregorian calendar (Meeus/Jones/Butcher)."""
    a, b, c = year % 19, year // 100, year % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    k = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * k) // 451
    month, day = divmod(h + k - 7 * m + 114, 31)
    return date(year, month, day + 1)


def working_day(day: date) -> date:
    """The day itself or the next one that is no weekend, Austrian holiday, Good Friday or 24 December."""
    while True:
        fixed = {(1, 1), (1, 6), (5, 1), (8, 15), (10, 26), (11, 1), (12, 8), (12, 24), (12, 25), (12, 26)}
        moving = {easter(day.year) + timedelta(n) for n in (-2, 1, 39, 50, 60)}
        if day.weekday() < 5 and (day.month, day.day) not in fixed and day not in moving:
            return day
        day += timedelta(1)


def _day(rule: dict, year: int) -> date:
    (month, day), y = rule["date"], year + rule["plus"]
    d = date(y, month, day) if day else date(y + month // 12, month % 12 + 1, 1) - timedelta(1)
    return working_day(d) if rule.get("shift") else d


def of_year(db, profile: Profile, year: int, today: date | None = None) -> list[dict]:
    """The dates of a tax year, earliest first. state: done | overdue | soon | open | past (nothing to do)."""
    today, f, saved = today or date.today(), facts(profile, year), store.answers(db, year)
    if not f["rented"]:
        return []
    ticked = store.ticked(checklist(profile, year), store.all_documents(db), year)
    out = []
    for r in rules():
        if any(f[k] != v for k, v in r.get("when", {}).items()):
            continue
        if r.get("group") == "prepayment" and not saved.get(PREPAYMENTS):
            continue
        day, todo = _day(r, year), r.get("todo", False)
        by_document = r.get("document") in ticked
        days = (day - today).days
        if by_document or saved.get(f"frist.{r['id']}"):
            state = "done"
        elif days < 0:
            state = "overdue" if todo else "past"
        else:
            state = "soon" if days <= SOON else "open"
        out.append({"id": r["id"], "year": year, "title": r["title"].format(year=year), "why": r["why"],
                    "source": r["source"], "date": day, "days": days, "todo": todo, "by_document": by_document,
                    "state": state})
    return sorted(out, key=lambda d: d["date"])


def urgent(db, profile: Profile, today: date | None = None) -> list[dict]:
    """What has to be done soon or is overdue, over all years since the flat is rented out."""
    today = today or date.today()
    found = [d for y in range(profile.rental_start.year, today.year + 1) for d in of_year(db, profile, y, today)
             if d["todo"] and d["state"] in ("overdue", "soon")]
    return sorted(found, key=lambda d: d["date"])


def tick(db, deadline_id: str, year: int, done: bool) -> None:
    if not any(r["id"] == deadline_id and r.get("todo") for r in rules()):
        raise ValueError("Diese Frist kann man nicht abhaken")
    store.save_answer(db, f"frist.{deadline_id}", year, "1" if done else "")


def _line(name: str, text: str) -> str:
    """A content line, escaped and folded at 75 bytes without cutting a character (RFC 5545)."""
    for a, b in (("\\", "\\\\"), (";", "\\;"), (",", "\\,"), ("\n", "\\n")):
        text = text.replace(a, b)
    lines, size = [""], 0
    for ch in f"{name}:{text}":
        n = len(ch.encode())
        if size + n > 75:
            lines.append(" ")
            size = 1
        lines[-1] += ch
        size += n
    return "\r\n".join(lines)


def _months_before(day: date, n: int) -> date:
    y, m = divmod(day.year * 12 + day.month - 1 - n, 12)
    return date(y, m + 1, min(day.day, monthrange(y, m + 1)[1]))


def reminders(db, profile: Profile, today: date | None = None) -> list[dict]:
    """Calendar entries that repeat every year, so they are added only once: on the date and months before it.
    They use the date from the law without the move to the next working day, which is never too late."""
    today = today or date.today()
    known = [facts(profile, y) for y in (today.year - 1, today.year)]
    prepays = store.answers(db, today.year).get(PREPAYMENTS)
    out = []
    for r in rules():
        if "calendar" not in r or (r.get("group") == "prepayment" and not prepays) \
                or not any(all(f[k] == v for k, v in r.get("when", {}).items()) for f in known):
            continue
        entries = []
        for months in [*r["remind"], 0]:
            # in no leap year, so 29 February never becomes a yearly entry
            days = [_months_before(_day({**r, "shift": False, "plus": 0}, y), months) for y in range(today.year, today.year + 3)]
            first = next(d for d in (d.replace(day=28) if (d.month, d.day) == (2, 29) else d for d in days) if d >= today)
            label = "1 Monat vorher" if months == 1 else f"{months} Monate vorher" if months else "am Tag selbst"
            title = r["calendar"] if not months else f"Noch {'1 Monat' if months == 1 else f'{months} Monate'}: {r['calendar']}"
            entries.append({"id": f"{r['id']}-{months}", "label": label, "title": title, "date": first,
                            "text": f"{r['why']}\n{r['source']}"})
        out.append({"id": r["id"], "title": r["calendar"], "day": entries[-1]["date"], "entries": [
            {**e, "google": google_url(e)} for e in entries]})
    return out


def google_url(entry: dict) -> str:
    """Opens Google Calendar with the entry filled in; the user only has to save it."""
    return "https://calendar.google.com/calendar/render?" + urlencode({
        "action": "TEMPLATE", "text": entry["title"], "details": entry["text"], "recur": "RRULE:FREQ=YEARLY",
        "dates": f"{entry['date']:%Y%m%d}/{entry['date'] + timedelta(1):%Y%m%d}"})


def calendar(items: list[dict]) -> str:
    """All reminders as one file, with an alert at 9:00. The UIDs stay the same: importing again adds nothing twice."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Woonaktis//Fristen//DE"]
    for e in (e for i in items for e in i["entries"]):
        out += ["BEGIN:VEVENT", f"UID:{e['id']}@woonaktis", f"DTSTAMP:{stamp}",
                f"DTSTART;VALUE=DATE:{e['date']:%Y%m%d}", f"DTEND;VALUE=DATE:{e['date'] + timedelta(1):%Y%m%d}",
                "RRULE:FREQ=YEARLY", _line("SUMMARY", e["title"]), _line("DESCRIPTION", e["text"]), "TRANSP:TRANSPARENT",
                "BEGIN:VALARM", "ACTION:DISPLAY", _line("DESCRIPTION", e["title"]), "TRIGGER:PT9H", "END:VALARM",
                "END:VEVENT"]
    return "\r\n".join([*out, "END:VCALENDAR", ""])
