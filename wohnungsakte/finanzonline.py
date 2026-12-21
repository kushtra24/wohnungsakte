"""Steps in FinanzOnline from rules/finanzonline.yaml, with the values of the E1/E1b pages to copy. Ticks are answers
`fo.<id>` per year. Nothing here calls a model."""

from decimal import Decimal
from functools import cache
from pathlib import Path

import yaml

from . import e1, store
from .checkliste import Profile, facts

FILE = Path(__file__).parent.parent / "rules" / "finanzonline.yaml"


@cache
def rules() -> list[dict]:
    return yaml.safe_load(FILE.read_text(encoding="utf-8"))["steps"]


def _app_values(profile: Profile, rows: dict[str, dict], year: int) -> dict[str, dict]:
    """Values the Erklärungswechsel asks for: estimates from this year's E1b."""
    eur = {"type": "eur"}
    income, result = rows.get("vuv.einnahmen", {}).get("value"), rows.get("vuv.ergebnis", {}).get("value")
    return {
        "app.beginn": {"label": "Beginn der Vermietung", "shown": f"{profile.rental_start:%d.%m.%Y}"},
        "app.umsatz": {"label": f"Voraussichtlicher Jahresumsatz (Einnahmen {year})",
                       "shown": e1.display(eur, income) if income else ""},
        # the form refuses a negative estimate; a loss is 0 here, the real result goes into the E1b
        "app.gewinn": {"label": f"Voraussichtlicher Gewinn ({year}, 0 bei Verlust)",
                       "shown": e1.display(eur, str(max(Decimal(result), Decimal(0)))) if result else ""},
    }


def steps(db, profile: Profile, year: int) -> list[dict]:
    rows = {r["key"]: {**r, "form": form} for form in e1.FORMS for r in e1.rows(db, profile, year, form)}
    have, app, answers = facts(profile, year), _app_values(profile, rows, year), store.answers(db, year)
    out = []
    for s in rules():
        if any(have.get(k) != v for k, v in s.get("when", {}).items()):
            continue
        values, missing = [], []
        for f in s.get("fields", []):
            if isinstance(f, dict):
                values.append({"key": f["label"], "label": f["label"], "kz": None, "shown": f["const"]})
            elif f in app:
                if app[f]["shown"]:
                    values.append({"key": f, "kz": None, **app[f]})
                else:  # an estimate from the E1b result, which is not there yet
                    missing.append({"key": f, "label": app[f]["label"], "form": "e1b"})
            elif r := rows.get(f):
                if r["shown"]:
                    values.append({"key": f, "label": r["label"], "kz": r.get("kz"),
                                   "shown": r["shown"]})
                elif r["missing"] or (r.get("computed") and r["origin"]):  # required, or the app can't work it out yet
                    missing.append({"key": f, "label": r["label"], "form": r["form"]})
        out.append({"id": s["id"], "title": s["title"], "where": s["where"],
                    "what": [w.replace("{year}", str(year)) for w in s["what"]], "source": s["source"],
                    "values": values, "missing": missing, "done": bool(answers.get(f"fo.{s['id']}"))})
    return out


def tick(db, step_id: str, year: int, done: bool) -> None:
    if not any(s["id"] == step_id for s in rules()):
        raise ValueError("Diesen Schritt gibt es nicht")
    store.save_answer(db, f"fo.{step_id}", year, "1" if done else "")
