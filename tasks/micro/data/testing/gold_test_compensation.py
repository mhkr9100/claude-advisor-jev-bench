"""Gold test suite (author-written) used only to validate that every mutant is detectable."""
import pytest

from compensation import compute_compensation


def case(**kw):
    base = dict(is_cancelled=False, arrival_delay_minutes=0, notice_days=None, rebooked_arrival_delay_minutes=None,
                cause="technical", distance_km=1000, fare_family="standard", loyalty_tier="none", booking_channel="direct")
    base.update(kw)
    return compute_compensation(base)


def canc(**kw):
    return case(is_cancelled=True, arrival_delay_minutes=None, **kw)


@pytest.mark.parametrize("delay,cash", [(179, 0), (180, 250)])
def test_delay_threshold(delay, cash):
    assert case(arrival_delay_minutes=delay)["cash_compensation_usd"] == cash


@pytest.mark.parametrize("km,cash", [(1500, 250), (1501, 400), (3500, 400), (3501, 600)])
def test_tiers(km, cash):
    assert case(arrival_delay_minutes=300, distance_km=km)["cash_compensation_usd"] == cash


@pytest.mark.parametrize("delay,cash", [(239, 300), (240, 600)])
def test_long_haul_reduction(delay, cash):
    assert case(arrival_delay_minutes=delay, distance_km=4000)["cash_compensation_usd"] == cash


def test_no_reduction_at_3500():
    assert case(arrival_delay_minutes=200, distance_km=3500)["cash_compensation_usd"] == 400


@pytest.mark.parametrize("cause,paid", [("strike_staff", True), ("strike_external", False), ("weather", False),
                                        ("crew", True)])
def test_causes(cause, paid):
    assert (case(arrival_delay_minutes=200, cause=cause)["cash_compensation_usd"] > 0) == paid


@pytest.mark.parametrize("notice,delay,cash", [(14, 300, 0), (13, 120, 250), (13, 119, 0), (7, 119, 0), (7, 120, 250),
                                               (6, 60, 250), (6, 59, 0)])
def test_cancellation(notice, delay, cash):
    assert canc(notice_days=notice, rebooked_arrival_delay_minutes=delay)["cash_compensation_usd"] == cash


def test_vouchers():
    assert case(arrival_delay_minutes=150)["goodwill_voucher_usd"] == 50
    assert case(arrival_delay_minutes=150, loyalty_tier="gold")["goodwill_voucher_usd"] == 100
    assert case(arrival_delay_minutes=150, loyalty_tier="silver")["goodwill_voucher_usd"] == 50
    assert case(arrival_delay_minutes=150, fare_family="basic")["goodwill_voucher_usd"] == 0
    assert case(arrival_delay_minutes=119)["goodwill_voucher_usd"] == 0
    assert case(arrival_delay_minutes=120)["goodwill_voucher_usd"] == 50
    assert case(arrival_delay_minutes=200)["goodwill_voucher_usd"] == 0
    assert canc(notice_days=13, rebooked_arrival_delay_minutes=0)["goodwill_voucher_usd"] == 50
    assert canc(notice_days=14, rebooked_arrival_delay_minutes=0)["goodwill_voucher_usd"] == 0


def test_meal():
    assert case(arrival_delay_minutes=120)["meal_voucher"] is True
    assert case(arrival_delay_minutes=119)["meal_voucher"] is False
    assert canc(notice_days=0, rebooked_arrival_delay_minutes=0)["meal_voucher"] is True
    assert canc(notice_days=1, rebooked_arrival_delay_minutes=0)["meal_voucher"] is False


def test_auto_rebook():
    assert case(arrival_delay_minutes=180)["auto_rebook"] is True
    assert case(arrival_delay_minutes=179)["auto_rebook"] is False
    assert case(arrival_delay_minutes=180, booking_channel="agency")["auto_rebook"] is False
    assert case(arrival_delay_minutes=180, fare_family="basic")["auto_rebook"] is False
    assert canc(notice_days=20, rebooked_arrival_delay_minutes=0)["auto_rebook"] is True
