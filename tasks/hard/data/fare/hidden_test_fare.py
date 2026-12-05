"""Hidden acceptance tests (never shown to the model). Expected values are computed here independently with
exact Decimal arithmetic from the rules; rates are chosen so no total lies on a rounding tie."""
from datetime import date
from decimal import ROUND_HALF_UP, Decimal as D

from fare_quote import quote

BASE = {"basic": D("89"), "standard": D("149"), "flex": D("229")}


def expected(fam, cats, segments, rate, promo_ok=False, currency="USD"):
    seats = sum(1 for c in cats if c != "infant")
    tot = D(0)
    for c in cats:
        f = BASE[fam] * {"adult": D(1), "child": D("0.75"), "infant": D("0.10")}[c]
        if c == "adult" and promo_ok:
            f *= D("0.90")
        if seats >= 10:
            f *= D("0.95")
        t = f * D("0.075") + (D("5.60") * segments if c != "infant" else 0)
        tot += f + t
    q = D(1) if currency == "JPY" else D("0.01")
    return float((tot * D(str(rate))).quantize(q, rounding=ROUND_HALF_UP))


DEP = date(2027, 3, 20)
ADULT = date(1990, 5, 5)


def test_twelve_year_old_pays_adult_fare():
    r = quote("standard", [date(2015, 3, 1)], DEP, date(2027, 1, 5), 1, "EUR", 0.9137)
    assert r["total"] == expected("standard", ["adult"], 1, 0.9137, currency="EUR")


def test_age_counted_on_departure_date():
    kid = date(2025, 3, 19)  # 1 at booking, 2 on departure -> child
    r = quote("flex", [ADULT, kid], DEP, date(2027, 1, 10), 1, "EUR", 0.9137)
    assert r["total"] == expected("flex", ["adult", "child"], 1, 0.9137, currency="EUR")
    assert r["seats"] == 2


def test_infant_pays_no_segment_tax():
    r = quote("standard", [ADULT, date(2026, 6, 1)], DEP, date(2027, 1, 5), 2, "EUR", 0.9137)
    assert r["total"] == expected("standard", ["adult", "infant"], 2, 0.9137, currency="EUR")
    assert r["seats"] == 1


def test_yen_has_no_decimals():
    r = quote("flex", [ADULT, ADULT], DEP, date(2027, 1, 5), 2, "JPY", 151.37)
    assert r["total"] == expected("flex", ["adult", "adult"], 2, 151.37, currency="JPY")
    assert float(r["total"]).is_integer()


def test_group_total_rounded_once():
    pax = [ADULT] * 12 + [date(2018, 1, 1)] * 3
    r = quote("flex", pax, DEP, date(2027, 1, 5), 3, "EUR", 0.9137, promo="SPRING10")
    assert r["total"] == expected("flex", ["adult"] * 12 + ["child"] * 3, 3, 0.9137, promo_ok=True, currency="EUR")


def test_promo_never_applies_to_children():
    r = quote("standard", [ADULT, date(2018, 1, 1)], DEP, date(2027, 1, 5), 1, "EUR", 0.9137, promo="SPRING10")
    assert r["total"] == expected("standard", ["adult", "child"], 1, 0.9137, promo_ok=True, currency="EUR")


def test_promo_21_day_boundary():
    on = quote("basic", [ADULT], DEP, date(2027, 2, 27), 1, "EUR", 0.9137, promo="SPRING10")
    off = quote("basic", [ADULT], DEP, date(2027, 2, 28), 1, "EUR", 0.9137, promo="SPRING10")
    assert on["total"] == expected("basic", ["adult"], 1, 0.9137, promo_ok=True, currency="EUR")
    assert off["total"] == expected("basic", ["adult"], 1, 0.9137, promo_ok=False, currency="EUR")


def test_group_threshold_counts_non_infants():
    nine = quote("basic", [ADULT] * 9 + [date(2026, 6, 1)], DEP, date(2027, 1, 5), 1, "EUR", 0.9137)
    ten = quote("basic", [ADULT] * 10, DEP, date(2027, 1, 5), 1, "EUR", 0.9137)
    assert nine["total"] == expected("basic", ["adult"] * 9 + ["infant"], 1, 0.9137, currency="EUR")
    assert ten["total"] == expected("basic", ["adult"] * 10, 1, 0.9137, currency="EUR")
