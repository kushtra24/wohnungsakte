from datetime import date
from decimal import Decimal as D

import pytest

from wohnungsakte import afa

R = afa.load_rules()


@pytest.mark.parametrize("s, want", [
    ("250.000,-", D("250000")), ("EUR 1.234,56", D("1234.56")), ("1234.56", D("1234.56")),
    ("250.000", D("250000")), ("8750", D("8750")), ("", None), (None, None),
])
def test_parse_eur(s, want):
    assert afa.parse_eur(s) == want


def test_land_share():
    assert afa.land_share(R, large_municipality=False, building_units=50) == D("0.2")
    assert afa.land_share(R, large_municipality=True, building_units=10) == D("0.4")
    assert afa.land_share(R, large_municipality=True, building_units=11) == D("0.3")
    assert afa.land_share(R, large_municipality=True, building_units=11, override=0.25) == D("0.25")


# Made-up purchase: 250.000 price, 3,5 % GrESt, 1,1 % Eintragung, notary, agent.
COSTS = {"grunderwerbsteuer": D("8750"), "eintragungsgebuehr": D("2750"), "notar": D("3000"), "makler": D("9000")}


def test_basis():
    b = afa.basis(D("250000"), COSTS, D("0.4"))
    assert b == {"total": D("273500"), "land": D("109400.00"), "building": D("164100.00")}


def test_basis_without_furniture():
    assert afa.basis(D("250000"), {}, D("0.4"), furniture=D("10000"))["total"] == D("240000")


def test_accelerated_after_june_2020():
    s = afa.schedule(R, D("164100"), date(2025, 11, 15), first_year=2025, years=range(2025, 2029))
    assert s == {2025: D("7384.50"), 2026: D("4923.00"), 2027: D("2461.50"), 2028: D("2461.50")}


def test_regular_before_july_2020():
    s = afa.schedule(R, D("100000"), date(2019, 5, 1), first_year=2019, years=range(2019, 2021))
    assert s == {2019: D("1500.00"), 2020: D("1500.00")}


def test_before_rental_start_is_zero():
    assert afa.schedule(R, D("100000"), date(2025, 11, 1), first_year=2026, years=range(2025, 2027)) == {
        2025: D(0), 2026: D("4500.00")}


def test_never_more_than_building_value():
    s = afa.schedule(R, D("1000"), date(2019, 1, 1), first_year=2019, years=range(2019, 2090))
    assert sum(s.values()) == D("1000")


def test_plan_covers_the_whole_building_value():
    p = afa.plan(R, D("164100"), date(2025, 11, 15), first_year=2025)
    assert [(r["first"], r["last"], r["amount"]) for r in p] == [
        (2025, 2025, D("7384.50")), (2026, 2026, D("4923.00")), (2027, 2087, D("2461.50")), (2088, 2088, D("1641.00"))]
    assert p[0]["rate"] == D("0.045")
    for building in ("164100", "99999.99", "33.33"):  # also without the accelerated rates and with ugly rounding
        p = afa.plan(R, D(building), date(2019, 5, 1), first_year=2019)
        assert sum(r["amount"] * (r["last"] - r["first"] + 1) for r in p) == D(building)
    assert afa.plan(R, D(0), date(2025, 1, 1), first_year=2025) == []


def test_auction_uses_the_meistbot_and_needs_no_kaufvertrag(tmp_path, monkeypatch):
    import json
    from datetime import date

    from wohnungsakte import store
    from wohnungsakte.checkliste import Profile, checklist
    from wohnungsakte.overview import afa_overview

    monkeypatch.setenv("WOHNUNGSAKTE_DATA", str(tmp_path))
    db = store.connect()
    p = Profile(purchase_date=date(2025, 11, 15), rental_start=date(2025, 12, 1), auction=True,
                large_municipality=True, building_units=8)
    ids = {i.id for i in checklist(p, 2025)}
    assert "versteigerung" in ids and "kaufvertrag" not in ids

    def confirmed(item_id, values):
        d = store.add_document(db, 2025, [b"x"])
        fields = [{"name": k, "value": v, "page": 1, "quote": ""} for k, v in values.items()]
        store.update(db, d, status="confirmed", item_id=item_id, fields=json.dumps(fields), fields_status="confirmed")
        return d

    zuschlag = confirmed("versteigerung", {"meistbot": "200.000,00", "zuschlagsdatum": "15.11.2025"})
    confirmed("versteigerung", {"meistbot": "", "zuschlagsdatum": ""})  # e.g. a later court letter without price
    o = afa_overview(db, p, 2025)
    assert o["price"] == D("200000.00") and o["kv_doc"] == zuschlag and o["price_label"] == "Meistbot"
    assert not any("Meistbot" in m for m in o["missing"])
