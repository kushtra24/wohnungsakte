"""Rent increase (Wertsicherung) under the Mieten-Wertsicherungsgesetz, rules in rules/miete.yaml.

The calculation is plain Python. Index values come from rules/miete.yaml and the file Statistik Austria publishes
(`update_index`, no model). Only `check` asks an answer model, for news and changes of the law, as text to read.
"""

import io
import json
import re
from datetime import date
from decimal import ROUND_HALF_DOWN, Decimal
from functools import cache
from pathlib import Path

import httpx
import yaml
from pypdf import PdfReader

from . import answer, store

FILE = Path(__file__).parent.parent / "rules" / "miete.yaml"
CHECK = "miete.check"  # answer of the year: the last news check as JSON


@cache
def rules() -> dict:
    return yaml.safe_load(FILE.read_text(encoding="utf-8"))


def _index_file() -> Path:
    return store.data_dir() / "vpi.json"


def index() -> dict[int, Decimal]:
    """VPI 2020 annual averages: rules/miete.yaml, plus newer ones fetched from Statistik Austria."""
    out = {int(y): Decimal(v) for y, v in rules()["vpi_2020"].items()}
    if _index_file().exists():
        out |= {int(y): Decimal(v) for y, v in json.loads(_index_file().read_text())["vpi_2020"].items()}
    return out


def parse_index(pdf: bytes) -> dict[int, str]:
    """Annual averages of the VPI 2020 from Statistik Austria's table 'Verbraucherpreisindizes ab 1990'."""
    return parse_index_text("\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(pdf)).pages))


def parse_index_text(text: str) -> dict[int, str]:
    columns = re.findall(r"VPI\s+(\d{4})", text.split("\nØ")[0])  # header, often over several lines
    if "2020" not in columns:
        raise ValueError("Die Tabelle von Statistik Austria hat keine Spalte VPI 2020 mehr")
    col = columns.index("2020")  # after "Ø", the year and "% zu Vorjahr"
    out = {}
    for ln in text.splitlines():
        t = ln.split()
        if len(t) > col + 3 and t[0] == "Ø" and re.fullmatch(r"\d{2}|\d{4}", t[1]) and re.fullmatch(r"\d+,\d", t[col + 3]):
            year = int(t[1]) if len(t[1]) == 4 else 2000 + int(t[1])
            out[year] = t[col + 3].replace(",", ".")
    if not out:
        raise ValueError("In der Tabelle von Statistik Austria wurden keine Jahreswerte gefunden")
    return out


def update_index() -> dict[int, str]:
    """Fetch the newest annual averages and keep them in the data folder. Returns the new ones."""
    r = httpx.get(rules()["vpi_source"], timeout=30, follow_redirects=True)
    r.raise_for_status()
    got = {y: v for y, v in parse_index(r.content).items() if y >= 2020}
    known = index()
    _index_file().write_text(json.dumps({"fetched": date.today().isoformat(), "vpi_2020": got}, indent=1))
    return {y: v for y, v in got.items() if y not in known}


def counted(rate: Decimal, year: int, capped: bool) -> Decimal:
    """§ 1 Abs. 2 Z 1 and Abs. 3 MieWeG: the share of a year's VPI change that may be passed on."""
    r = rules()
    limit = Decimal(str(r["full_up_to"]))
    if rate > limit:
        rate = limit + (rate - limit) * Decimal(str(r["above_counts"]))
    if capped and year in r["capped_years"]:
        rate = min(rate, Decimal(str(r["capped_years"][year])))
    return rate


def increase(rent: Decimal, base: tuple[int, int], on: int, capped: bool, idx: dict[int, Decimal] | None = None) -> dict:
    """New rent on 1 April of `on`. base = (year, month) of the contract or of the index month of the last increase:
    only the full months after it count (§ 1 Abs. 2 Z 2, § 4 Abs. 2 MieWeG). Before 2026 contracts may span
    several years, each with its own change."""
    idx = idx or index()
    years = []
    for y in range(base[0], on):
        months = 12 - base[1] if y == base[0] else 12
        if months == 0:
            continue
        if y not in idx or y - 1 not in idx:
            return {"missing": y}
        change = idx[y] / idx[y - 1] - 1
        share = counted(change, y, capped)
        years.append({"year": y, "change": change, "counted": share, "months": months,
                      "factor": 1 + share * months / 12})
    factor = Decimal(1)
    for y in years:
        factor *= y["factor"]
    # ponytail: several years are multiplied one after the other; the law only says that more than the last year
    # may count for old contracts (§ 4 Abs. 2). Check with an expert once such a case comes up.
    new = (rent * factor).quantize(Decimal("0.01"), ROUND_HALF_DOWN)
    return {"missing": None, "years": years, "factor": factor, "rent": rent, "new": new, "difference": new - rent}


SYSTEM = """Du prüfst für eine private Vermieterin bzw. einen privaten Vermieter einer Eigentumswohnung in Österreich
die Rechtslage zur Wertsicherung von Wohnungsmieten (Mieten-Wertsicherungsgesetz, MRG).
Schreib auf Deutsch, in einfachen, kurzen Sätzen, ohne Fachjargon (Fachwörter kurz erklären).
Rechne nichts aus: keine Prozentsätze oder Beträge für diese Wohnung, das macht die App selbst.
Nenne zu jeder Aussage die offizielle Quelle mit Link (RIS, Ministerien, Statistik Austria, Arbeiterkammer).
Sag klar, wenn du nichts Neues gefunden hast."""


def ask(year: int) -> str:
    r = rules()
    caps = ", ".join(f"{y}: höchstens {Decimal(str(c)) * 100:.0f} %" for y, c in r["capped_years"].items())
    return (f"Stand, mit dem die App rechnet: Anpassung am 1. April nach der durchschnittlichen Veränderung des VPI 2020 "
            f"im Vorjahr, bis 3 % voll, darüber zur Hälfte; Obergrenzen bei Mietzinsbeschränkung des MRG für die "
            f"Veränderung der Jahre {caps}. Quelle: {r['source']}\n\n"
            f"Fragen für die Anpassung am 1. April {year}:\n"
            f"1. Hat sich daran etwas geändert oder ist etwas beschlossen bzw. geplant (Gesetz, Novelle, Urteil des OGH)?\n"
            f"2. Wie hoch ist der veröffentlichte Jahresdurchschnitt des VPI 2020 für {year - 1}, falls schon da?\n"
            f"3. Was sollte eine Vermieterin vor der Erhöhung beachten (Ankündigung an den Mieter, Fristen)?\n"
            f"Antworte mit einer Überschrift je Frage und am Ende „Quellen“.")


def check(db, year: int) -> dict:
    """Ask the answer model (with web search where available) and keep the result for the year."""
    text, label = answer.answer(SYSTEM, [("user", ask(year))])
    result = {"date": date.today().isoformat(), "text": text, "model": label}
    store.save_answer(db, CHECK, year, json.dumps(result, ensure_ascii=False))
    return result


def last_check(db, year: int) -> dict | None:
    raw = db.execute("SELECT value FROM answers WHERE key = ? AND year = ?", (CHECK, year)).fetchone()
    return json.loads(raw["value"]) if raw else None
