"""Einkommensteuererklärung E1 and Beilage E1b: which fields apply, their values and the filled official PDF.

Values come from saved answers (store.answers, shared by both forms and reused in later years) or from the
app's own calculation (AfA, Anschaffungskosten, Ergebnis Vermietung). The field list per form and year is
rules/<form>_<year>.yaml. Nothing here calls a model.
"""

import io
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

import yaml
from pypdf import PdfReader, PdfWriter

from . import afa, bookings, family, overview, store
from .checkliste import Profile, facts

RULES_DIR = Path(__file__).parent.parent / "rules"


FORMS = ("e1", "e1b")


def spec(year: int, form: str = "e1") -> dict | None:
    f = RULES_DIR / f"{form}_{year}.yaml"
    return yaml.safe_load(f.read_text(encoding="utf-8")) if f.exists() else None


def template(year: int, form: str = "e1") -> Path | None:
    """The official empty form the user saved in the data folder (E1.pdf, E1b_2025.pdf …), if it is for this year."""
    s = spec(year, form)
    if s is None:
        return None
    for f in (store.data_dir() / f"{s['form']}_{year}.pdf", store.data_dir() / f"{s['form']}.pdf"):
        title = (PdfReader(f).metadata or {}).get("/Title", "") if f.exists() else ""
        if s["pdf_title_contains"] in title and str(year) in title:
            return f
    return None


def vuv_result(einnahmen: Decimal, werbungskosten: Decimal, afa_amount: Decimal) -> Decimal:
    """Ergebnis Vermietung (E1b, KZ 370 in the E1): Einnahmen minus Werbungskosten incl. AfA. Negative = Verlust."""
    return einnahmen - werbungskosten - afa_amount


def building_percent(land_share: Decimal) -> tuple[str, str]:
    """Gebäudeanteil for the E1b: (checkbox 1/2/3 for 60/70/80 %, '') or ('', other percent)."""
    pct = (100 - land_share * 100).normalize()
    box = {Decimal(60): "1", Decimal(70): "2", Decimal(80): "3"}.get(pct, "")
    return box, "" if box else f"{pct:f}"


def parse(field: dict, raw: str) -> str:
    """User input -> stored value (canonical string). Raises ValueError with a German message."""
    raw = raw.strip()
    if not raw:
        return ""
    t = field["type"]
    if t == "digits":
        d = "".join(c for c in raw if c.isdigit())
        if len(d) != field["digits"]:
            raise ValueError(f"{field['label']}: {field['digits']} Ziffern erwartet, {len(d)} eingegeben")
        return d
    if t == "date":
        try:
            return datetime.strptime(raw, "%d.%m.%Y").strftime("%d.%m.%Y")
        except ValueError:
            raise ValueError(f"{field['label']}: Datum als TT.MM.JJJJ eingeben") from None
    if t == "eur":
        try:
            return str(afa.parse_eur(raw))
        except InvalidOperation:
            raise ValueError(f"{field['label']}: „{raw}“ ist kein Betrag") from None
    if t == "count":
        if not raw.isdigit():
            raise ValueError(f"{field['label']}: eine ganze Zahl eingeben")
        return str(int(raw))
    if t == "choice" and raw not in field["choices"]:
        raise ValueError(f"{field['label']}: ungültige Auswahl")
    return raw


def display(field: dict, value: str) -> str:
    """Stored value -> how it is shown and copied (German number format)."""
    if not value:
        return ""
    if field["type"] == "eur":
        return f"{Decimal(value):,.2f}".replace(",", " ").replace(".", ",").replace(" ", ".")
    if field["type"] == "choice":
        return field["choices"][value]
    return value


def pdf_values(field: dict, value: str) -> dict[str, str]:
    """Stored value -> {pdf field: value}."""
    if not value or "pdf" not in field:
        return {}
    names = field["pdf"] if isinstance(field["pdf"], list) else [field["pdf"]]
    if "split" in field:  # one value over several boxes, e.g. Steuernummer 12 / 345 / 6789
        out, i = {}, 0
        for name, n in zip(names, field["split"], strict=True):
            out[name], i = value[i:i + n], i + n
        return out
    if field["type"] == "choice":
        return {names[0]: f"/{value}"}  # checkbox group: the on-state of the chosen box
    if field["type"] == "eur":  # as the form shows amounts: 1234,56 (viewers without JavaScript show it as stored)
        value = f"{Decimal(value):.2f}".replace(".", ",")
    return dict.fromkeys(names, value)


def _calc(db, profile: Profile, year: int, answers: dict[str, str]) -> dict[str, tuple[str, str]]:
    """Values the app works out itself: key -> (value, origin or what is missing)."""
    calc: dict[str, tuple[str, str]] = {}
    o = overview.afa_overview(db, profile, year)
    afa_year = o.get("schedule", {}).get(year)
    calc["afa"] = (str(afa_year), "berechnet (Seite AfA)") if afa_year is not None else \
        ("", "AfA noch nicht berechenbar: " + "; ".join(o["missing"]))
    # beschleunigte Gebäudeabschreibung (acquired after the cut-off in rules/afa.yaml) -> KZ 9135, else KZ 9500
    accelerated = profile.purchase_date > afa.load_rules()["accelerated"]["acquired_after"]
    calc["afa_9135"] = calc["afa"] if accelerated else ("", "")
    calc["afa_9500"] = ("", "") if accelerated else calc["afa"]
    no_basis = ("", "AfA-Basis noch nicht berechenbar (Seite AfA)")
    b = o.get("basis")
    calc["ak_total"] = (str(b["total"]), "berechnet (Seite AfA)") if b else no_basis
    calc["ak_building"] = (str(b["building"]), "berechnet (Seite AfA)") if b else no_basis
    box, other = building_percent(o["share"]) if o.get("share") is not None else ("", "")
    calc["building_pct"] = (box, "aus dem Profil (Grundanteil)") if box else ("", "")
    calc["building_pct_other"] = (other, "aus dem Profil (Grundanteil)") if other else ("", "")

    costs = [Decimal(answers[k]) for k in ("vuv.werbungskosten", "vuv.instandhaltung", "vuv.zinsen") if answers.get(k)]
    if "vuv.einnahmen" not in answers or "vuv.werbungskosten" not in answers:
        calc["vuv_result"] = calc["wk_total"] = ("", "fehlt: Einnahmen und übrige Werbungskosten (Seite E1b)")
    elif afa_year is None:
        calc["vuv_result"] = calc["wk_total"] = ("", "fehlt: AfA")
    else:
        wk = sum(costs, Decimal(0))
        calc["wk_total"] = (str(wk + afa_year), "berechnet: Werbungskosten inkl. AfA")
        calc["vuv_result"] = (str(vuv_result(Decimal(answers["vuv.einnahmen"]), wk, afa_year)),
                              "berechnet: Einnahmen − Werbungskosten − AfA")
    if rules := (spec(year) or {}).get("familie"):
        calc |= family.calc(rules, answers)
    return calc


def years(form: str = "e1") -> list[int]:
    """Tax years with a field list."""
    return sorted(int(f.stem.removeprefix(f"{form}_")) for f in RULES_DIR.glob(f"{form}_*.yaml"))


def answers_with_bookings(db, year: int) -> dict[str, str]:
    """Saved answers; fields without one get the sum of the entries in Einnahmen & Ausgaben.
    A typed answer wins, so a list that is not complete yet never changes the tax return unnoticed."""
    return {k: str(total) for k, (total, _) in bookings.sums(db, year).items()} | store.answers(db, year)


def rows(db, profile: Profile, year: int, form: str = "e1", optional: bool = False) -> list[dict]:
    """Every field of the form that applies this year, with its value and where the value comes from.
    optional=True also returns the fields that only an answer (only_if) could bring in, marked applies=False."""
    s = spec(year, form)
    if s is None:
        return []
    typed, booked = store.answers(db, year), bookings.sums(db, year)
    answers = answers_with_bookings(db, year)
    f = facts(profile, year)
    calc = _calc(db, profile, year, answers)

    out = []
    for field in s["fields"]:
        if any(f.get(k) != v for k, v in field.get("when", {}).items()):
            continue
        applies = all(answers.get(k) in v for k, v in field.get("only_if", {}).items())
        if not applies and not optional:
            continue
        if "const" in field:
            value, origin = field["const"], "fest"
        elif "computed" in field:
            value, origin = calc[field["computed"]]
        else:
            value = answers.get(field["key"], "")
            origin = "deine Angabe" if value else ""
            if value and field["key"] not in typed:
                origin = f"Summe aus {booked[field['key']][1]} Einträgen (Einnahmen & Ausgaben)"
        total = booked.get(field["key"], (None, 0))[0]
        out.append({**field, "booked": None if total is None else display(field, str(total)), "value": value, "shown": display(field, value), "origin": origin, "applies": applies,
                    "missing": applies and field.get("required", False) and not value})
    return out


def save(db, year: int, form: dict[str, str], form_name: str = "e1") -> dict[str, str]:
    """Save the submitted answers (a_<key>); returns key -> error message of the values that were not saved."""
    errors = {}
    typed, booked = store.answers(db, year), bookings.sums(db, year)
    for field in spec(year, form_name)["fields"]:
        name = f"a_{field['key']}"
        if name not in form or "computed" in field or "const" in field:
            continue
        try:
            value = parse(field, form[name])
            if value and field["key"] not in typed and field["key"] in booked and Decimal(value) == booked[field["key"]][0]:
                continue  # the sum of the entries as it was shown, not an answer of the user
            store.save_answer(db, field["key"], year if field.get("per_year") else 0, value)
        except ValueError as e:
            errors[field["key"]] = str(e)
    return errors


def fill_pdf(path: Path, year: int, fields: list[dict], form: str = "e1") -> bytes:
    """The official form with all known values filled in."""
    values = {k: f"/{v}" for k, v in spec(year, form).get("fixed", {}).items()}
    for field in fields:
        values |= pdf_values(field, field["value"])
    writer = PdfWriter(clone_from=PdfReader(path))
    for page in writer.pages:
        writer.update_page_form_field_values(page, values, auto_regenerate=False)
    writer.set_need_appearances_writer(True)  # the viewer draws the values with the form's own formatting
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def chat_text(db, year: int) -> str:
    """Saved answers for the chat context, without private ones (tax number, SV number, phone)."""
    answers = answers_with_bookings(db, year)
    fields = {f["key"]: f for form in FORMS for f in (spec(year, form) or {}).get("fields", [])}
    lines = [f"- {f['label']}: {display(f, answers[k])}" for k, f in fields.items()
             if not f.get("private") and "computed" not in f and "const" not in f and answers.get(k)]
    return "\n".join(lines)
