"""Profile + tax year -> the checklist items that apply. No AI, just rules from rules/checkliste.yaml."""

from datetime import date
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel

RULES_FILE = Path(__file__).parent.parent / "rules" / "checkliste.yaml"
TYPES_FILE = Path(__file__).parent.parent / "rules" / "dokumenttypen.yaml"


class Profile(BaseModel):
    purchase_date: date
    rental_start: date
    vat_option: bool = False
    employed_years: list[int] = []
    children_birth_years: list[int] = []
    # for the land share (Grundanteil) of the AfA
    large_municipality: bool | None = None  # >= 100.000 inhabitants or Ø building land >= 400 €/m²
    building_units: int | None = None  # residential + business units in the whole building
    land_share_override: float | None = None  # only with an expert valuation (Gutachten)
    auction: bool = False  # bought at a court auction (Zwangsversteigerung): no Kaufvertrag, the Meistbot is the price


class Link(BaseModel):
    label: str
    url: str


class Help(BaseModel):
    """Behind the question mark of a checklist entry."""
    what: str
    need: str
    where: list[str]
    tip: str
    links: list[Link]
    page: Literal["e1", "e1b", "afa"] | None = None  # app page it belongs to


class Item(BaseModel):
    id: str
    title: str
    why: str
    when: dict[str, bool]
    kind: Literal["permanent", "yearly"]
    optional: bool = False
    source: str
    help: Help
    valid_from: int | None = None
    valid_to: int | None = None


def facts(p: Profile, year: int) -> dict[str, bool]:
    if p.vat_option:
        raise ValueError("VAT option (Vorsteuer) is out of scope, see SPEC.md")
    return {
        "rented": p.rental_start.year <= year,
        "first_rental_year": p.rental_start.year == year,
        "rented_before": p.rental_start.year < year,  # rent increases start in the full calendar year after
        "purchase_year": p.purchase_date.year == year,
        "auction": p.auction,
        "employed": year in p.employed_years,
        # Familienbonus Plus: child under 18 at some point in the year
        "has_children": any(0 <= year - b <= 18 for b in p.children_birth_years),
    }


def load_rules(path: Path = RULES_FILE) -> list[Item]:
    return [Item(**r) for r in yaml.safe_load(path.read_text(encoding="utf-8"))]


def document_types(p: Profile | None = None) -> dict[str, str]:
    """id -> title of every type a document can have: checklist items plus rules/dokumenttypen.yaml.
    With a profile only the types that can be the owner's: bought at auction means no own Kaufvertrag,
    so any purchase contract is someone else's (previous owners, other flats in the building)."""
    rules = [r for r in load_rules() if p is None or r.when.get("auction", p.auction) == p.auction]
    extra = yaml.safe_load(TYPES_FILE.read_text(encoding="utf-8"))
    return {r.id: r.title for r in rules} | {e["id"]: e["title"] for e in extra}


def owner_hint(p: Profile | None) -> str:
    """Tells the classifier whose documents these are, so other people's contracts are not taken as the owner's."""
    if p is None:
        return ""
    how = "in einer Zwangsversteigerung beim Bezirksgericht ersteigert" if p.auction else "gekauft"
    return (f"Der Eigentümer hat die Wohnung am {p.purchase_date:%d.%m.%Y} {how}. Kaufverträge mit anderen Käufern "
            "oder anderem Datum gehören Vorbesitzern oder anderen Wohnungen im Haus.")


def checklist(p: Profile, year: int, rules: list[Item] | None = None) -> list[Item]:
    f = facts(p, year)
    rules = load_rules() if rules is None else rules
    for r in rules:
        unknown = r.when.keys() - f.keys()
        if unknown:
            raise ValueError(f"rule {r.id}: unknown facts {unknown}")
    return [
        r for r in rules
        if all(f[k] == v for k, v in r.when.items())
        and (r.valid_from or year) <= year <= (r.valid_to or year)
    ]
