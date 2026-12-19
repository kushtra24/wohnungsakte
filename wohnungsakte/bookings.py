"""Einnahmen & Ausgaben: one entry per payment; the sums of a year fill the E1b (see e1.answers).

What counts is the day of the payment (Zufluss-Abfluss-Prinzip). `year` can differ from it by one, because
regular payments around New Year can belong to the neighbouring year. Nothing here calls a model.
"""

import calendar
import json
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


def suggestions(db, year: int) -> list[dict]:
    """Confirmed receipts of the year that have an amount but no entry yet. The payment date is left to the user:
    the receipt only has its own date."""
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
                            "amount": str(total), "text": ", ".join(v for n in rule["text"] if (v := value(n)))})
    return sorted(out, key=lambda s: s["document_id"])


def can_book(d) -> bool:
    return d["item_id"] in rules()["documents"] and bool(json.loads(d["fields"] or "[]"))
