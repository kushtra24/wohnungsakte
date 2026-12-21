"""Children and partner in the E1: which Absetzbetrag applies and what the Familienbonus Plus adds up to.

Works on the answers of the section "Kinder" (keys fam.*, helper fields that are not part of the official form).
Amounts and limits are under `familie` in rules/e1_<year>.yaml.
"""

from decimal import ROUND_HALF_UP, Decimal

SHARE = {"ganz": Decimal(1), "halb": Decimal("0.5"), "kein": Decimal(0)}
KEYS = ("avab_check", "fabo_total", "fabo_me", "fabo_me_diff", "fabo_partner_diff", "l1k_line")


def _avab(rules: dict, a: dict[str, str]) -> tuple[str, str]:
    """Alleinverdiener-/Alleinerzieherabsetzbetrag (§ 33 Abs. 4, § 106 EStG): (Ja/Nein, why)."""
    together, children = a.get("fam.zusammen"), a.get("fam.kinder_7")
    if children == "0":
        return "Nein", "kein Kind mit mindestens 7 Monaten Familienbeihilfe. Punkt 4 leer lassen"
    if together == "ja" and a.get("fam.partner_einkuenfte") == "ueber":
        return "Nein", "die Einkünfte von Partner*in sind zu hoch. Punkt 4 leer lassen"
    if together == "nein" and a.get("fam.beihilfe") == "anderer":
        return "Nein", "die Familienbeihilfe bezieht der andere Elternteil. Punkt 4 leer lassen"
    if not together or not children or (together == "ja" and not a.get("fam.partner_einkuenfte")) \
            or (together == "nein" and not a.get("fam.beihilfe")):
        return "", "dafür fehlen noch Antworten oben"
    n = int(children)
    one, two, more = (Decimal(str(v)) for v in rules["avab"])
    amount = one if n == 1 else two + (n - 2) * more
    name = "Alleinverdienerabsetzbetrag" if together == "ja" else "Alleinerzieherabsetzbetrag"
    only_one = ", nur für die Person mit den höheren Einkünften" if together == "ja" else ""
    return "Ja", f"{name}, {amount:.0f} € im Jahr{only_one}. Unter 4.1 auswählen"


def calc(rules: dict, a: dict[str, str]) -> dict[str, tuple[str, str]]:
    """key -> (value, origin or what is missing), like e1._calc. Empty while nothing was answered."""
    out = dict.fromkeys(KEYS, ("", ""))
    if not any(k.startswith("fam.") for k in a):
        return out
    out["avab_check"] = _avab(rules, a)

    cent = Decimal("0.01")
    months = [(a.get("fam.monate_u18"), rules["familienbonus"]["u18"]), (a.get("fam.monate_ab18"), rules["familienbonus"]["ab18"])]
    if not any(m for m, _ in months):
        return out
    total = sum((int(m) * Decimal(str(per)) for m, per in months if m), Decimal(0))
    out["fabo_total"] = (str(total), "Monate × Betrag pro Monat, für beide Eltern zusammen")
    mine, theirs = a.get("fam.l1k"), a.get("fam.l1k_partner")
    if not mine or not theirs:
        out["fabo_me"] = ("", "fehlt: wer welchen Teil beantragt")
        return out
    me, partner = SHARE[mine], SHARE[theirs]
    note = "dein Anteil, höchstens bis deine Steuer null ist"
    if me + partner > 1:
        me = partner = SHARE["halb"]
        note = "zusammen zu viel beantragt: Das Finanzamt gibt dann jedem die Hälfte"
    elif me + partner < 1:
        note += ". Achtung: Ein Teil wird von niemandem beantragt"
    parts = {"me": (total * me).quantize(cent, ROUND_HALF_UP), "partner": (total * partner).quantize(cent, ROUND_HALF_UP)}
    out["fabo_me"] = (str(parts["me"]), note)
    for who, key in (("me", "fam.arbeitgeber"), ("partner", "fam.arbeitgeber_partner")):
        if a.get(key):
            diff = parts[who] - Decimal(a[key])
            out[f"fabo_{who}_diff"] = (str(diff), "kommt voraussichtlich dazu" if diff > 0 else
                                       "voraussichtlich zurückzuzahlen" if diff < 0 else "passt genau")
    if a.get("fam.zusammen") == "nein":
        out["l1k_line"] = ("3.2", "wenn der Unterhalt voll bezahlt wurde, sonst die Beilage L1k-bF")
    elif mine == "kein":
        out["l1k_line"] = ("keine", "du beantragst nichts, Partner*in beantragt den Familienbonus Plus in der eigenen Erklärung")
    elif a.get("fam.beihilfe") and a.get("fam.zusammen"):
        who = "Ich beziehe die Familienbeihilfe und beantrage den" if a["fam.beihilfe"] == "ich" \
            else "Mein*e Partner*in bezieht die Familienbeihilfe und ich beantrage den"
        out["l1k_line"] = ("3.1", f"„{who} {mine}en Familienbonus Plus“")
    return out
