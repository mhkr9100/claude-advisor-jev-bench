from datetime import date

from refunds import decide_refund


def bk(**kw):
    b = {"amount_cents": 20_000, "cancelled_on": date(2027, 3, 1), "tier": "silver",
         "departure_airport": "SEA", "arrival_airport": "SAN"}
    b.update(kw)
    return b


def test_simple_card_refund():
    assert decide_refund(bk(), date(2027, 3, 5), "card") == {"route": "auto", "refund_cents": 20_000}


def test_gold_above_ceiling_goes_to_agent():
    assert decide_refund(bk(tier="gold", amount_cents=70_001), date(2027, 3, 5), "card")["route"] == "agent"
