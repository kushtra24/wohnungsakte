"""AfA basis and yearly AfA for the rented flat. Plain Python, rules from rules/afa.yaml. No LLM here."""

import math
import re
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import yaml

RULES_FILE = Path(__file__).parent.parent / "rules" / "afa.yaml"
CENT = Decimal("0.01")


def load_rules(path: Path = RULES_FILE) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def parse_eur(s: str | None) -> Decimal | None:
    """'250.000,-' / 'EUR 1.234,56' / '1234.56' -> Decimal. Empty -> None."""
    s = re.sub(r"[^\d,.\-]", "", s or "").rstrip("-").rstrip(",.")
    if not s:
        return None
    if "," in s:  # Austrian format: dots group thousands, comma is the decimal separator
        s = s.replace(".", "").replace(",", ".")
    elif s.count(".") > 1 or re.search(r"\.\d{3}$", s):  # '250.000' = thousands
        s = s.replace(".", "")
    return Decimal(s)


def land_share(rules: dict, large_municipality: bool, building_units: int,
               override: float | None = None) -> Decimal:
    if override is not None:
        return Decimal(str(override))
    ls = rules["land_share"]
    if not large_municipality:
        return Decimal(str(ls["small_municipality"]))
    key = "large_municipality_over_10_units" if building_units > 10 else "large_municipality_up_to_10_units"
    return Decimal(str(ls[key]))


def basis(price: Decimal, costs: dict[str, Decimal], share_land: Decimal,
          furniture: Decimal = Decimal(0)) -> dict:
    """Anschaffungskosten split into land and building. Furniture in the price is taken out
    (it has its own, shorter AfA, not supported yet)."""
    # ponytail: furniture is removed from the price only, purchase costs are not split onto it;
    # fine when furniture is small, split proportionally if it ever matters.
    total = price - furniture + sum(costs.values(), Decimal(0))
    land = (total * share_land).quantize(CENT, ROUND_HALF_UP)
    return {"total": total, "land": land, "building": total - land}


def schedule(rules: dict, building: Decimal, acquired: date, first_year: int, years: range) -> dict[int, Decimal]:
    """Yearly AfA from the year rental starts. Accelerated rates if acquired after the cut-off.
    Never depreciates more than the building value."""
    rate = Decimal(str(rules["rate"]["value"]))
    acc = rules["accelerated"]
    factors = acc["factors"] if acquired > acc["acquired_after"] else []
    out, left = {}, building
    for y in range(first_year, max(years.stop, first_year)):
        i = y - first_year
        amount = min(left, (building * rate * (factors[i] if i < len(factors) else 1)).quantize(CENT, ROUND_HALF_UP))
        left -= amount
        if y in years:
            out[y] = amount
    return {y: out.get(y, Decimal(0)) for y in years}


def plan(rules: dict, building: Decimal, acquired: date, first_year: int) -> list[dict]:
    """The whole schedule until nothing is left, years with the same amount as one row:
    [{"first", "last", "amount", "rate"}, ...]. The last year usually gets a smaller rest."""
    longest = math.ceil(1 / rules["rate"]["value"]) + 1
    rows: list[dict] = []
    for y, amount in schedule(rules, building, acquired, first_year, range(first_year, first_year + longest)).items():
        if not amount:
            break
        if rows and rows[-1]["amount"] == amount:
            rows[-1]["last"] = y
        else:
            rows.append({"first": y, "last": y, "amount": amount, "rate": amount / building})
    return rows
