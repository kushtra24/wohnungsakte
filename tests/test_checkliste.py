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
    assert all(r.help.where and link.url.startswith("https://") for r in rules for link in r.help.links)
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


def test_empty_data_env_means_default_folder(monkeypatch):
    from pathlib import Path

    from wohnungsakte import store

    monkeypatch.setenv("WOHNUNGSAKTE_DATA", "")
    assert store.data_dir() == Path("~/work/wohnungsakte-data").expanduser()


def test_after_an_auction_no_purchase_contract_can_be_the_owners():
    from wohnungsakte.checkliste import document_types, owner_hint

    bought = document_types(P)
    assert "kaufvertrag" in bought and "fremder_kaufvertrag" in bought and "versteigerung" not in bought
    auctioned = document_types(P.model_copy(update={"auction": True}))
    assert "kaufvertrag" not in auctioned and {"fremder_kaufvertrag", "versteigerung"} <= auctioned.keys()
    assert "kaufvertrag" in document_types()  # for showing documents labelled earlier
    assert "15.11.2025" in owner_hint(P) and "Zwangsversteigerung" in owner_hint(P.model_copy(update={"auction": True}))
