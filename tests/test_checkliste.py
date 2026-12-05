from datetime import date

import pytest

from wohnungsakte.checkliste import Profile, checklist, load_rules

# Made-up profile, never real data.
P = Profile(
    purchase_date=date(2025, 11, 15),
    rental_start=date(2025, 12, 1),
    employed_years=[2025, 2026],
    children_birth_years=[2026],
)


def ids(year, profile=P):
    return {i.id for i in checklist(profile, year)}


def test_rules_file_is_valid():
    rules = load_rules()
    assert len({r.id for r in rules}) == len(rules), "duplicate ids"
    assert all(r.source.startswith("https://") for r in rules)
    checklist(P, 2026, rules)  # raises on unknown facts in `when`


def test_before_rental_nothing_rental_related():
    assert "beilage_e1b" not in ids(2024)


def test_2025_rented_employed_no_child_yet():
    got = ids(2025)
    assert {"formular_e1", "beilage_e1b", "kaufvertrag", "lohnzettel"} <= got
    assert "beilage_l1k" not in got


def test_2026_child_born():
    assert "beilage_l1k" in ids(2026)


def test_2027_not_employed():
    assert "lohnzettel" not in ids(2027)


def test_vat_option_is_out_of_scope():
    with pytest.raises(ValueError):
        checklist(P.model_copy(update={"vat_option": True}), 2026)
