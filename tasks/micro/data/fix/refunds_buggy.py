"""Self-service refunds v1. Implements RF-1 .. RF-5 in docs/refunds.md."""
from datetime import date

CEILING_CENTS = {"regular": 50_000, "silver": 50_000, "gold": 70_000}
BONUS_PERCENT = 5
EU_AIRPORTS = {"CDG", "FRA", "AMS", "MAD", "FCO", "DUB", "LIS"}
WINDOW_DAYS = 28


def decide_refund(booking: dict, request_day: date, method: str) -> dict:
    """Decide one refund request.

    booking: {"amount_cents": int, "cancelled_on": date, "tier": "none"|"silver"|"gold",
              "departure_airport": str, "arrival_airport": str}
    method: "card" or "travel_credit"
    Returns {"route": "auto"|"agent"|"reject", "refund_cents": int}.
    """
    if booking["arrival_airport"] in EU_AIRPORTS:
        return {"route": "agent", "refund_cents": 0}

    age = (request_day - booking["cancelled_on"]).days
    if age < 0 or age >= WINDOW_DAYS:
        return {"route": "reject", "refund_cents": 0}

    amount = booking["amount_cents"]
    ceiling = CEILING_CENTS.get(booking["tier"], 70_000)
    if amount > ceiling:
        return {"route": "agent", "refund_cents": 0}

    if method == "travel_credit":
        amount += amount * BONUS_PERCENT // 100
    return {"route": "auto", "refund_cents": amount}
