"""Einnahmen & Ausgaben: one entry per payment; the sums of a year fill the E1b (see e1.answers).

What counts is the day of the payment (Zufluss-Abfluss-Prinzip). `year` can differ from it by one, because
regular payments around New Year can belong to the neighbouring year. Nothing here calls a model.
"""

import calendar
import json
import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from functools import cache
from pathlib import Path

import yaml

from . import afa, store
from .checkliste import Profile, document_types

RULES_FILE = Path(__file__).parent.parent / "rules" / "buchungen.yaml"


@cache
def rules() -> dict:
    return yaml.safe_load(RULES_FILE.read_text(encoding="utf-8"))


def categories() -> dict[str, dict]:
    return {c["id"]: c for c in rules()["categories"]}


def amount(raw: str, exact: bool = False) -> Decimal:
    """exact: a plain decimal like '-780.50' from the app itself, not typed by a person."""
    try:
        v = Decimal(raw) if exact else afa.parse_eur(raw)
    except InvalidOperation:
        v = None
    if v is None or not v.is_finite() or v == 0 or v != round(v, 2):
        raise ValueError(f"„{raw}“ ist kein Betrag. Beispiel: 780,50")
    return v.quantize(Decimal("0.01"))


def check(db, day: date, year: int, category: str, document_id: int | None) -> None:
    if category not in categories():
        raise ValueError("Bitte eine Kategorie wählen.")
    if day.year < 2000:
        raise ValueError("Bitte das Jahr im Datum prüfen.")
    if day > date.today():
        raise ValueError(f"{day:%d.%m.%Y} liegt in der Zukunft. Trag nur ein, was schon bezahlt ist.")
    if abs(year - day.year) > 1:
        raise ValueError("Das Steuerjahr passt nicht zum Datum.")
    if document_id is not None and store.get(db, document_id) is None:
        raise ValueError(f"Dokument #{document_id} gibt es nicht.")


def _months_later(day: date, n: int) -> date:
    y, m = divmod(day.month - 1 + n, 12)
    y, m = day.year + y, m + 1
    return date(y, m, min(day.day, calendar.monthrange(y, m)[1]))


def add(db, day: date, category: str, raw_amount: str, text: str = "", year: int | None = None,
        document_id: int | None = None, months: int = 1) -> None:
    """months > 1: the same payment every month, one entry each, in the year of its date. All or nothing."""
    value = amount(raw_amount)
    days = [_months_later(day, n) for n in range(months)]
    entries = [(d, year if year and months == 1 else d.year) for d in days]
    for d, y in entries:
        check(db, d, y, category, document_id)
    db.executemany(
        "INSERT INTO bookings (created, date, year, category, amount, text, document_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
        [(datetime.now().isoformat(timespec="seconds"), d.isoformat(), y, category, str(value), text.strip(), document_id)
         for d, y in entries])
    db.commit()


def change(db, booking_id: int, day: date, category: str, raw_amount: str, text: str, year: int,
           document_id: int | None) -> None:
    check(db, day, year, category, document_id)
    db.execute("UPDATE bookings SET date = ?, year = ?, category = ?, amount = ?, text = ?, document_id = ? WHERE id = ?",
               (day.isoformat(), year, category, str(amount(raw_amount)), text.strip(), document_id, booking_id))
    db.commit()


def delete(db, booking_id: int) -> None:
    db.execute("DELETE FROM bookings WHERE id = ?", (booking_id,))
    db.commit()


def all_of(db, year: int) -> list:
    return db.execute("SELECT * FROM bookings WHERE year = ? ORDER BY date DESC, id DESC", (year,)).fetchall()


def sums(db, year: int) -> dict[str, tuple[Decimal, int]]:
    """E1b field -> (sum, number of entries), only fields that have entries."""
    out: dict[str, tuple[Decimal, int]] = {}
    for b in all_of(db, year):
        if key := categories()[b["category"]].get("key"):
            total, n = out.get(key, (Decimal(0), 0))
            out[key] = (total + Decimal(b["amount"]), n + 1)
    return out


def totals(db, year: int) -> dict[str, Decimal]:
    out = {"income": Decimal(0), "cost": Decimal(0), "none": Decimal(0)}
    for b in all_of(db, year):
        out[categories()[b["category"]]["group"]] += Decimal(b["amount"])
    return out


def rent_gaps(db, profile: Profile, year: int, today: date | None = None) -> list[int]:
    """Finished months of the tenancy without a rent entry; empty while no rent was entered at all."""
    today = today or date.today()
    paid = {date.fromisoformat(b["date"]).month for b in all_of(db, year)
            if b["category"] == "miete" and b["date"].startswith(str(year))}
    start = (profile.rental_start.year, profile.rental_start.month)
    return [m for m in range(1, 13)
            if start <= (year, m) < (today.year, today.month) and m not in paid] if paid else []


def suggestions(db, year: int, today: date | None = None) -> list[dict]:
    """Confirmed receipts of the year that have an amount but no entry yet. The payment date is left to the user:
    the receipt only has its own date. Then the months a Vorschreibung covers but nothing was entered for."""
    booked = {r["document_id"] for r in db.execute("SELECT document_id FROM bookings WHERE document_id IS NOT NULL")}
    titles = document_types()
    out = []
    for item_id, rule in rules()["documents"].items():
        for doc_id, fields in store.confirmed_fields(db, item_id):
            if doc_id in booked or store.get(db, doc_id)["year"] != year:
                continue
            value = lambda name: (fields.get(name) or {}).get("value", "")  # noqa: E731, B023
            try:
                total = afa.parse_eur(value(rule["amount"])) or Decimal(0)
                total -= afa.parse_eur(value(rule.get("minus"))) or Decimal(0)
            except InvalidOperation:
                continue  # not an amount: the value has to be corrected in the document first
            if total:
                out.append({"document_id": doc_id, "title": titles[item_id], "category": rule["category"],
                            "amount": str(total), "date": "", "months": 1,
                            "text": ", ".join(v for n in rule["text"] if (v := value(n)))})
    return sorted(out, key=lambda s: s["document_id"]) + _monthly_suggestions(db, year, today or date.today())


def can_book(d) -> bool:
    return d["item_id"] in rules()["documents"] | rules()["monthly"] and bool(json.loads(d["fields"] or "[]"))


MONTHS = {"jän": 1, "jan": 1, "feb": 2, "mär": 3, "mar": 3, "apr": 4, "mai": 5, "may": 5, "jun": 6, "jul": 7,
          "aug": 8, "sep": 9, "okt": 10, "oct": 10, "nov": 11, "dez": 12, "dec": 12}


def month_of(raw: str) -> tuple[int, int] | None:
    """'01.03.2025', '2025-03-01', '03/2025', 'ab März 2025' -> (2025, 3); None if there is no month."""
    s = (raw or "").casefold()
    if m := re.search(r"\b(\d{4})-(\d{1,2})-\d{1,2}\b", s):
        year, month = int(m[1]), int(m[2])
    elif m := re.search(r"\b\d{1,2}\.\s*(\d{1,2})\.\s*(\d{4})\b", s) or re.search(r"\b(\d{1,2})\s*[./]\s*(\d{4})\b", s):
        month, year = int(m[1]), int(m[2])
    elif m := re.search(r"\b([a-zäö]{3})[a-zäö]*\.?\s+(\d{4})\b", s):
        month, year = MONTHS.get(m[1], 0), int(m[2])
    else:
        return None
    return (year, month) if 1 <= month <= 12 else None


def vorschreibungen(db) -> list[dict]:
    """Confirmed monthly documents (rules: monthly) that can be read, oldest start first.
    cost = total minus every Rücklage part."""
    out = []
    for item_id, r in rules()["monthly"].items():
        for doc_id, fields in store.confirmed_fields(db, item_id):
            value = lambda name: (fields.get(name) or {}).get("value", "")  # noqa: E731, B023
            try:
                total = afa.parse_eur(value(r["total"]))
                parts = [afa.parse_eur(p) for p in re.split(r"[;\n]", value(r["reserve"])) if p.strip()]
            except InvalidOperation:
                continue  # not an amount: the value has to be corrected in the document first
            if None in parts:
                continue  # a Rücklage without a number would be counted as a cost
            reserve = sum(parts, Decimal(0))
            start = month_of(value(r["start"]))
            if total and start and 0 <= reserve < total:
                out.append({"document_id": doc_id, "item_id": item_id, "category": r["category"], "start": start,
                            "total": total, "reserve": reserve, "cost": total - reserve})
    return sorted(out, key=lambda v: (v["start"], v["document_id"]))


def vorschreibung_for(vs: list[dict], year: int, month: int) -> dict | None:
    """The one in force in that month: the newest that started before or in it."""
    return next((v for v in reversed(vs) if v["start"] <= (year, month)), None)


def _monthly_suggestions(db, year: int, today: date) -> list[dict]:
    """Months of the year that a Vorschreibung covers and that have no entry of its category yet, as runs of months.
    The date is the 1st of the first month: the actual day of payment is left to the user."""
    vs = vorschreibungen(db)
    ids = {v["document_id"] for v in vs}
    # ponytail: any entry of the category without another receipt counts as that month's payment, e.g. one typed by
    # hand; a Nachzahlung typed without its Abrechnung therefore hides one month. Match by amount if that happens.
    paid = {(lambda d: d.month if d.year == year else 1 if d.year < year else 12)(date.fromisoformat(b["date"]))
            for b in all_of(db, year)
            if b["category"] in {v["category"] for v in vs} and (b["document_id"] is None or b["document_id"] in ids)}
    runs: list[dict] = []
    for m in range(1, 13):
        v = vorschreibung_for(vs, year, m)
        if (year, m) > (today.year, today.month) or v is None or m in paid:
            continue
        if runs and runs[-1]["v"] is v and runs[-1]["last"] == m - 1:
            runs[-1]["last"] = m
        else:
            runs.append({"v": v, "first": m, "last": m})
    titles = document_types()
    reserve = lambda v: f"{v['reserve']:.2f}".replace(".", ",")  # noqa: E731
    return [{"document_id": r["v"]["document_id"], "title": titles[r["v"]["item_id"]], "category": r["v"]["category"],
             "amount": str(r["v"]["cost"]), "date": f"{year}-{r['first']:02d}-01", "months": r["last"] - r["first"] + 1,
             "text": f"Vorschreibung ohne Rücklage ({reserve(r['v'])} €)" if r["v"]["reserve"] else "Vorschreibung"}
            for r in runs]
