"""Gold test suite (author-written) used only to validate that every baggage mutant is detectable."""
from baggage import bag_fee


def f(cabin="economy", fare="standard", tier="none", intl=False, bags=(), mil=False):
    return bag_fee(cabin, fare, tier, intl, list(bags), mil)


def test_allowances():
    assert f(fare="basic", bags=[10])["fee_usd"] == 35
    assert f(fare="standard", bags=[10])["fee_usd"] == 0
    assert f(fare="flex", bags=[10, 10])["fee_usd"] == 35
    assert f(cabin="business", bags=[10, 10])["fee_usd"] == 0


def test_loyalty():
    assert f(fare="basic", tier="silver", intl=False, bags=[10])["fee_usd"] == 35
    assert f(fare="basic", tier="silver", intl=True, bags=[10])["fee_usd"] == 0
    assert f(fare="basic", tier="gold", bags=[10])["fee_usd"] == 0


def test_paid_bag_prices():
    assert f(fare="basic", bags=[10, 10, 10, 10])["fee_usd"] == 35 + 45 + 100 + 100


def test_weights():
    assert f(bags=[23])["fee_usd"] == 0
    assert f(bags=[24])["fee_usd"] == 75
    assert f(bags=[32]) == {"refused_bags": 0, "fee_usd": 75}
    assert f(bags=[33]) == {"refused_bags": 1, "fee_usd": 0}
    assert f(fare="basic", bags=[33, 10]) == {"refused_bags": 1, "fee_usd": 35}
    assert f(cabin="business", bags=[30])["fee_usd"] == 0


def test_military():
    assert f(fare="basic", bags=[30, 30], mil=True) == {"refused_bags": 0, "fee_usd": 0}
