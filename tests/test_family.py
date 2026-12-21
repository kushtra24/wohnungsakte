"""Absetzbeträge and Familienbonus Plus for different families. Made-up cases."""

import pytest

from test_e1 import P, db  # noqa: F401  fixture
from wohnungsakte import e1, family, store

R = e1.spec(2025)["familie"]


def run(**a):
    return family.calc(R, {f"fam.{k}": v for k, v in a.items()})


@pytest.mark.parametrize("answers, result, word", [
    (dict(zusammen="ja", kinder_7="1", partner_einkuenfte="bis"), "Ja", "Alleinverdienerabsetzbetrag, 601 €"),
    (dict(zusammen="ja", kinder_7="3", partner_einkuenfte="bis"), "Ja", "1081 €"),
    (dict(zusammen="nein", kinder_7="2", beihilfe="ich"), "Ja", "Alleinerzieherabsetzbetrag, 813 €"),
    (dict(zusammen="nein", kinder_7="1", beihilfe="anderer"), "Nein", "andere Elternteil"),
    (dict(zusammen="ja", kinder_7="1", partner_einkuenfte="ueber"), "Nein", "zu hoch"),
    (dict(kinder_7="0"), "Nein", "7 Monaten"),  # born in the second half of the year
    (dict(zusammen="ja", kinder_7="1"), "", "fehlen"),
])
def test_avab(answers, result, word):
    value, why = run(**answers)["avab_check"]
    assert value == result and word in why


def test_bonus_for_a_child_born_in_october():
    r = run(monate_u18="3", l1k="halb", l1k_partner="halb", arbeitgeber="0.00", arbeitgeber_partner="500.04",
            beihilfe="anderer", zusammen="ja")
    assert r["fabo_total"][0] == "500.04" and r["fabo_me"][0] == r["fabo_me_diff"][0] == "250.02"
    assert r["fabo_partner_diff"] == ("-250.02", "voraussichtlich zurückzuzahlen")  # the employer gave the whole bonus
    assert r["l1k_line"][0] == "3.1" and "Partner*in bezieht" in r["l1k_line"][1] and "halben" in r["l1k_line"][1]


def test_bonus_shares():
    r = run(monate_u18="12", monate_ab18="2", l1k="ganz", l1k_partner="kein")
    assert r["fabo_total"][0] == r["fabo_me"][0] == "2116.84" and r["fabo_me_diff"] == ("", "")
    assert "jedem die Hälfte" in run(monate_u18="12", l1k="ganz", l1k_partner="halb")["fabo_me"][1]
    assert run(monate_u18="12", l1k="ganz", l1k_partner="halb")["fabo_me"][0] == "1000.08"
    assert "niemandem" in run(monate_u18="12", l1k="halb", l1k_partner="kein")["fabo_me"][1]
    r = run(monate_u18="12", l1k="kein", l1k_partner="ganz")
    assert r["fabo_me"][0] == "0.00" and r["l1k_line"][0] == "keine"
    assert run(monate_u18="12", l1k="ganz", l1k_partner="kein", zusammen="nein")["l1k_line"][0] == "3.2"
    assert set(family.calc(R, {"personenstand": "3"}).values()) == {("", "")}


def test_only_with_children_and_not_in_the_pdf(db):  # noqa: F811
    def helpers(p):
        return [r for r in e1.rows(db, p, 2025) if r.get("helper")]

    assert helpers(P) == []  # no child in 2025
    store.save_answer(db, "fam.kinder_7", 2025, "0")
    for born in (2025, 2007):  # 2007: turns 18 in 2025
        rows = helpers(P.model_copy(update={"children_birth_years": [born]}))
        assert next(r for r in rows if r["key"] == "fam.avab_check")["value"] == "Nein"
        assert all("pdf" not in r and r.get("per_year", True) for r in rows)
