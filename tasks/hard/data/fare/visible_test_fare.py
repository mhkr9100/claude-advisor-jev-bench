from datetime import date

from fare_quote import quote


def test_single_adult_usd():
    r = quote("standard", [date(1990, 5, 5)], date(2027, 3, 20), date(2027, 1, 5), 1)
    assert r["currency"] == "USD" and r["seats"] == 1
    assert abs(r["total"] - (149 * 1.075 + 5.60)) < 0.011


def test_unknown_fare_family_fails():
    import pytest
    with pytest.raises(KeyError):
        quote("premium", [date(1990, 5, 5)], date(2027, 3, 20), date(2027, 1, 5), 1)
