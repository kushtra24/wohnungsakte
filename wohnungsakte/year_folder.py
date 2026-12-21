"""Everything that belongs to one tax year as a ZIP: overview, entries, filled forms, receipts sorted by type."""

import csv
import io
import re
import tempfile
import zipfile
from datetime import date
from decimal import Decimal
from pathlib import Path

from . import bookings, e1, store
from .checkliste import Profile, checklist, document_types


def _eur(amount) -> str:
    return f"{Decimal(amount):,.2f}".translate(str.maketrans(",.", ".,"))


def _cell(text: str) -> str:
    """Bank references come from other people: a spreadsheet must not run them as a formula."""
    return f"'{text}" if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text


def _entries_csv(rows: list) -> str:
    out = io.StringIO()
    w = csv.writer(out, delimiter=";")
    w.writerow(["Datum", "Art", "Betrag in EUR", "Zählt als", "Notiz", "Beleg"])
    groups = {"income": "Einnahme", "cost": "Ausgabe", "none": "zählt nicht"}
    for b in reversed(rows):  # oldest first
        c = bookings.categories()[b["category"]]
        w.writerow([f"{date.fromisoformat(b['date']):%d.%m.%Y}", c["label"], _eur(b["amount"]).replace(".", ""),
                    groups[c["group"]], _cell(b["text"]), f"Dokument {b['document_id']}" if b["document_id"] else ""])
    return "\ufeff" + out.getvalue()  # with the mark Excel reads the umlauts


def create(db, profile: Profile, year: int) -> Path:
    """Writes the ZIP to a temporary file (only readable by this user); the caller deletes it."""
    items, docs, entries = checklist(profile, year), store.all_documents(db), bookings.all_of(db, year)
    done, titles, linked = store.ticked(items, docs, year), document_types(), {b["document_id"] for b in entries}
    total = bookings.totals(db, year)
    kinds = {i.id: i.kind for i in items}

    folders: dict[str, list] = {}  # item id -> its documents
    waiting = []
    for d in sorted(docs, key=lambda d: d["id"]):
        if d["status"] == "confirmed":
            if d["id"] in linked or kinds.get(d["item_id"]) == "permanent" or (d["item_id"] in kinds and d["year"] == year):
                folders.setdefault(d["item_id"], []).append(d)
        elif d["status"] != "rejected" and d["year"] == year:
            waiting.append(d)

    text = [f"Jahresordner {year}", f"Erstellt am {date.today():%d.%m.%Y} mit Woonaktis", "",
            f"Einnahmen: {_eur(total['income'])} EUR", f"Ausgaben: {_eur(total['cost'])} EUR (ohne AfA)", "", "UNTERLAGEN"]
    text += [f"[{'x' if i.id in done else ' '}] {i.title}{' (freiwillig)' if i.optional else ''}" for i in items]
    if waiting:
        text += ["", "NOCH NICHT BESTÄTIGT, deshalb nicht enthalten: " + ", ".join(f"Dokument {d['id']}" for d in waiting)]

    with tempfile.NamedTemporaryFile(prefix="wohnungsakte-", suffix=".zip", delete=False) as out:
        target = Path(out.name)
    try:
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
            for form in ("e1b", "e1"):
                spec, template = e1.spec(year, form), e1.template(year, form)
                if spec is None:
                    text += ["", f"{form.upper()}: Die Formularfelder für {year} kennt die App noch nicht."]
                    continue
                rows = e1.rows(db, profile, year, form)
                text += ["", f"{spec['form']} {year}"]
                text += [f"{r['label']}{f' (KZ {kz})' if (kz := r.get('kz')) else ''}: {r['shown'] or '-'}" for r in rows if not r.get("helper")]
                if template:
                    z.writestr(f"{spec['form']}_{year}_vorausgefuellt.pdf", e1.fill_pdf(template, year, rows, form))
                else:
                    text.append("Das PDF ist nicht dabei, weil das leere Formular im Datenordner fehlt.")
            z.writestr("Uebersicht.txt", "\r\n".join(text) + "\r\n")
            z.writestr(f"Einnahmen_Ausgaben_{year}.csv", _entries_csv(entries))
            order = [i.id for i in items]
            for n, item in enumerate(sorted(folders, key=lambda i: order.index(i) if i in order else 99), 1):
                name = re.sub(r'[\\/:*?"<>|]+|\s+', " ", titles.get(item, item)).split(" (")[0][:60].strip(" .")
                for d in folders[item]:
                    for p in range(d["pages"]):
                        path = store.page_path(d["id"], p)
                        if path.exists():
                            page = f" - Seite {p + 1}" if d["pages"] > 1 else ""
                            z.write(path, f"Belege/{n:02} {name}/Dokument {d['id']}{page}{path.suffix}")
    except BaseException:
        target.unlink(missing_ok=True)
        raise
    return target
