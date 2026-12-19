"""Confirmed document values + profile -> AfA overview for the web page. Calculation is in afa.py."""

from decimal import Decimal, InvalidOperation

from . import afa, store
from .checkliste import Profile


def _eur(field: dict | None, label: str, problems: list[str]) -> Decimal | None:
    if not field or not field["value"]:
        return None
    try:
        return afa.parse_eur(field["value"])
    except InvalidOperation:
        problems.append(f"{label}: „{field['value']}“ ist kein Betrag, bitte im Dokument korrigieren.")
        return None


def afa_overview(db, profile: Profile, year: int) -> dict:
    rules = afa.load_rules()
    missing, warnings = [], []

    # Kaufvertrag, or the court documents of an auction (rules/afa.yaml: purchase_price)
    item_id = "versteigerung" if profile.auction else "kaufvertrag"
    field = rules["purchase_price"][item_id]
    title = "Gerichtsunterlagen der Versteigerung" if profile.auction else "Kaufvertrag"
    kv = [(d, f) for d, f in store.confirmed_fields(db, item_id) if f.get(field, {}).get("value")] \
        or store.confirmed_fields(db, item_id)
    if len(kv) > 1:
        warnings.append(f"{len(kv)} Dokumente „{title}“ mit Preis bestätigt, verwendet wird das zuletzt hochgeladene.")
    kv_doc, kv_fields = max(kv) if kv else (None, {})
    price = _eur(kv_fields.get(field), field.capitalize(), warnings)
    furniture = _eur(kv_fields.get("inventar"), "Inventar", warnings) or Decimal(0)
    if not kv:
        missing.append(f"{title} hochladen, Typ bestätigen und Werte prüfen.")
    elif price is None:
        missing.append(f"{field.capitalize()} fehlt in „{title}“ (Dokument #{kv_doc}).")
    if furniture:
        warnings.append("Inventar im Kaufpreis: wird herausgerechnet, eigene AfA dafür ist noch nicht unterstützt.")

    costs: dict[str, Decimal] = {}
    cost_sources: dict[str, list[int]] = {}
    for doc_id, fields in store.confirmed_fields(db, "kaufnebenkosten"):
        for name, f in fields.items():
            v = _eur(f, rules["capitalised_costs"].get(name, name), warnings)
            if v:
                costs[name] = costs.get(name, Decimal(0)) + v
                cost_sources.setdefault(name, []).append(doc_id)
    if not costs:
        missing.append("Belege der Kaufnebenkosten hochladen (Notar, Grunderwerbsteuer, Eintragung, Makler).")

    if profile.land_share_override is None and (profile.large_municipality is None or profile.building_units is None):
        missing.append("Im Profil large_municipality und building_units eintragen (für den Grundanteil).")
        share = None
    else:
        share = afa.land_share(rules, profile.large_municipality or False, profile.building_units or 0,
                               profile.land_share_override)

    result = {"rules": rules, "missing": missing, "warnings": warnings, "price": price, "furniture": furniture,
              "costs": costs, "cost_sources": cost_sources, "kv_doc": kv_doc, "price_label": "Meistbot" if profile.auction else "Kaufpreis",
              "price_title": title, "price_docs": sorted(d for d, _ in kv), "share": share, "year": year}
    if price is not None and share is not None:
        b = afa.basis(price, costs, share, furniture)
        first = profile.rental_start.year
        result |= {"basis": b, "schedule": afa.schedule(
            rules, b["building"], profile.purchase_date, first, range(first, max(year, first) + 3)),
            "plan": afa.plan(rules, b["building"], profile.purchase_date, first)}
    return result
