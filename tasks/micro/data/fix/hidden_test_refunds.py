"""Hidden acceptance tests (never shown to the model)."""
from datetime import date

from refunds import decide_refund

D0 = date(2027, 3, 1)


def bk(**kw):
    b = {"amount_cents": 20_000, "cancelled_on": D0, "tier": "silver", "departure_airport": "SEA",
         "arrival_airport": "SAN"}
    b.update(kw)
    return b


def test_day_28_accepted():
    assert decide_refund(bk(), date(2027, 3, 29), "card")["route"] == "auto"


def test_day_29_and_before_cancellation_rejected():
    assert decide_refund(bk(), date(2027, 3, 30), "card")["route"] == "reject"
    assert decide_refund(bk(), date(2027, 2, 28), "card")["route"] == "reject"


def test_non_member_ceiling_is_500():
    assert decide_refund(bk(tier="none", amount_cents=65_000), date(2027, 3, 2), "card")["route"] == "agent"
    assert decide_refund(bk(tier="none", amount_cents=50_000), date(2027, 3, 2), "card") == {
        "route": "auto", "refund_cents": 50_000}


def test_gold_ceiling_inclusive():
    assert decide_refund(bk(tier="gold", amount_cents=70_000), date(2027, 3, 2), "card")["route"] == "auto"


def test_eu_departure_goes_to_agent():
    assert decide_refund(bk(departure_airport="CDG", arrival_airport="SEA"), date(2027, 3, 2), "card")["route"] == "agent"


def test_eu_arrival_is_in_scope():
    assert decide_refund(bk(departure_airport="SEA", arrival_airport="CDG"), date(2027, 3, 2), "card") == {
        "route": "auto", "refund_cents": 20_000}


def test_eu_overrides_expired_window():
    assert decide_refund(bk(departure_airport="FRA"), date(2027, 5, 1), "card")["route"] == "agent"


def test_credit_bonus_rounds_down():
    assert decide_refund(bk(amount_cents=33_333), date(2027, 3, 2), "travel_credit") == {
        "route": "auto", "refund_cents": 34_999}
