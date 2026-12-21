"""Bank CSV export -> payments the user picks from, then entries in Einnahmen & Ausgaben.

Everything happens here on the computer: no model sees the payments, and only the chosen ones are stored.
"""

import csv
import hashlib
import io
import re
from collections import Counter
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from . import bookings

# TODO(bank): only N26 works. The others are placeholders in the list: to add one, get the header line of its CSV
# export, write its columns like N26_COLUMNS and register it in READERS.
BANKS = {
    "n26": "N26",
    "erste": "Erste Bank / Sparkasse (George)",
    "raiffeisen": "Raiffeisen",
    "bank_austria": "Bank Austria",
    "bawag": "BAWAG",
    "ing": "ING",
}

# Header names of the N26 exports: since 2024, before that, and the older German one
N26_COLUMNS = {
    "date": ("Booking Date", "Date", "Datum"),
    "partner": ("Partner Name", "Payee", "Empfänger"),
    "iban": ("Partner Iban", "Account number", "Kontonummer"),
    "reference": ("Payment Reference", "Payment reference", "Verwendungszweck"),
    "amount": ("Amount (EUR)", "Betrag (EUR)"),
}

# First guess for a partner that was never imported before: (word in name or reference, money comes in, category)
WORDS = (
    (r"\bkaution", True, "kaution"),
    (r"miet", True, "miete"),
    (r"hausverwaltung|betriebskosten|\bBK\b", False, "betriebskosten"),
    (r"grundsteuer", False, "grundsteuer"),
)


def _decimal(raw: str) -> Decimal:
    """'-1234.56', '1,234.56' or '1.234,56': the last separator is the decimal one."""
    s = re.sub(r"[^\d,.\-]", "", raw)
    if s.rfind(",") > s.rfind("."):
        s = s.replace(".", "").replace(",", ".")
    return Decimal(s.replace(",", "")).quantize(Decimal("0.01"))


def _day(raw: str) -> date:
    return datetime.strptime(raw.strip(), "%d.%m.%Y" if "." in raw else "%Y-%m-%d").date()


def _read_n26(text: str) -> list[dict]:
    first = text.partition("\n")[0]
    rows = csv.DictReader(io.StringIO(text), delimiter=";" if first.count(";") > first.count(",") else ",")
    header = [h.strip() for h in rows.fieldnames or []]
    rows.fieldnames = header
    cols = {k: next((n for n in names if n in header), None) for k, names in N26_COLUMNS.items()}
    if not (cols["date"] and cols["partner"] and cols["amount"]):
        raise ValueError("Das sieht nicht wie ein CSV-Export von N26 aus. Gefundene Spalten: "
                         + (", ".join(header)[:200] or "keine"))
    out = []
    for n, r in enumerate(rows, 2):
        get = lambda k: (r.get(cols[k]) or "").strip() if cols[k] else ""  # noqa: E731, B023
        try:
            out.append({"date": _day(get("date")), "amount": _decimal(get("amount")), "partner": get("partner"),
                        "iban": get("iban").replace(" ", ""), "reference": get("reference")})
        except (ValueError, InvalidOperation):
            raise ValueError(f"Zeile {n} der Datei hat kein lesbares Datum oder keinen Betrag.") from None
    return out


READERS = {"n26": _read_n26}


def read(bank: str, data: bytes) -> list[dict]:
    """The payments of the file, newest first, each with an id that stays the same in a later export."""
    if bank not in READERS:
        raise ValueError(f"{BANKS.get(bank, bank)} wird noch nicht unterstützt.")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp1252", errors="replace")
    seen: Counter = Counter()
    out = []
    for p in READERS[bank](text):
        if not p["amount"]:
            continue
        key = "|".join(str(p[k]) for k in ("date", "amount", "partner", "iban", "reference"))
        seen[key] += 1  # two equal payments on one day are two payments
        out.append({**p, "source": f"{bank}:" + hashlib.sha256(f"{key}|{seen[key]}".encode()).hexdigest()[:32]})
    return sorted(out, key=lambda p: p["date"], reverse=True)


def _partner(p: dict) -> str:
    return p["iban"] or p["partner"].casefold()


def _signed(category: str, amount: Decimal) -> Decimal:
    """Costs are entered as positive amounts, so money going out (negative in the export) changes its sign."""
    return amount if bookings.categories()[category]["group"] == "income" or category == "kaution" else -amount


def preview(db, bank: str, data: bytes, year: int) -> dict:
    """The year's payments with a suggested category. Stores nothing."""
    payments = read(bank, data)
    imported = {r["source"] for r in db.execute("SELECT source FROM bookings WHERE source IS NOT NULL")}
    # typed in by hand before: same day and amount
    by_hand = {(r["date"], abs(Decimal(r["amount"]))) for r in
               db.execute("SELECT date, amount FROM bookings WHERE source IS NULL")}
    known: dict[str, dict] = {}  # partner -> the latest import from them
    for r in db.execute("SELECT partner, category, amount, source FROM bookings WHERE partner IS NOT NULL ORDER BY id"):
        k = known.setdefault(r["partner"], {})
        if k.get("source") != r["source"]:
            k.clear()
        k.update(source=r["source"], total=k.get("total", Decimal(0)) + Decimal(r["amount"]))
        k["reserve" if r["category"] == "ruecklage" and k.get("category") else "category"] = \
            r["amount"] if r["category"] == "ruecklage" and k.get("category") else r["category"]
    out, vs = [], bookings.vorschreibungen(db)
    for p in payments:
        if p["date"].year != year:
            continue
        before = known.get(_partner(p), {})
        text = f"{p['partner']} {p['reference']}"
        category = before.get("category") or next(
            (c for word, comes_in, c in WORDS if comes_in == (p["amount"] > 0) and re.search(word, text, re.I)), "")
        same_total = category and before.get("total") == _signed(category, p["amount"])
        # the Vorschreibung of that month has exactly this amount: its Rücklage part is known
        v = bookings.vorschreibung_for(vs, p["date"].year, p["date"].month) if category == "betriebskosten" else None
        from_doc = str(v["reserve"]) if v and v["reserve"] and v["total"] == -p["amount"] else ""
        out.append({"source": p["source"], "date": p["date"].isoformat(), "partner": p["partner"],
                    "partner_key": _partner(p), "reference": p["reference"], "amount": str(p["amount"]),
                    "category": category, "reserve": from_doc or (before.get("reserve", "") if same_total else ""),
                    "imported": p["source"] in imported,
                    "by_hand": (p["date"].isoformat(), abs(p["amount"])) in by_hand})
    return {"payments": out, "other_years": len(payments) - len(out)}


def save(db, payments: list[dict]) -> int:
    """Store the chosen payments as entries, all or none. What was imported before is skipped. Returns how many.
    reserve: the part of a payment to the Hausverwaltung that goes into the Rücklage and does not count as a cost."""
    entries = []
    for p in payments:
        if db.execute("SELECT 1 FROM bookings WHERE source = ?", (p["source"],)).fetchone():
            continue
        day, category = p["date"], p["category"]
        bookings.check(db, day, day.year, category, None)
        amount = _signed(category, bookings.amount(p["amount"], exact=True))
        text = ": ".join(t for t in (p["partner"].strip(), p["reference"].strip()) if t)[:300]
        parts = [(category, amount)]
        if p["reserve"].strip():
            reserve = bookings.amount(p["reserve"])
            if category != "betriebskosten" or not 0 < reserve < amount:
                raise ValueError(f"Rücklage bei {p['partner']} am {day:%d.%m.%Y}: Der Anteil muss kleiner als die Zahlung sein.")
            parts = [(category, amount - reserve), ("ruecklage", reserve)]
        entries.append([(day.isoformat(), day.year, c, str(a), text, p["source"], p["partner_key"]) for c, a in parts])
    now = datetime.now().isoformat(timespec="seconds")
    db.executemany("INSERT INTO bookings (created, date, year, category, amount, text, source, partner) "
                   "VALUES (?, ?, ?, ?, ?, ?, ?, ?)", [(now, *row) for parts in entries for row in parts])
    db.commit()
    return len(entries)
