"""Fare quotes for Pelican Coast Airlines (fictional). Implements FQ-1 .. FQ-6 in docs/fare_rules.md."""
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

BASE_FARES_USD = {"basic": 89.0, "standard": 149.0, "flex": 229.0}
CHILD_SHARE = 0.75
INFANT_SHARE = 0.10
PROMO_CODE = "SPRING10"
PROMO_SHARE = 0.10
PROMO_MIN_DAYS = 21
GROUP_MIN = 10
GROUP_SHARE = 0.05
SEGMENT_TAX_USD = 5.60
TICKET_TAX_SHARE = 0.075
ZERO_DECIMAL = {"JPY"}


def age_on(birth: date, day: date) -> int:
    return day.year - birth.year - ((day.month, day.day) < (birth.month, birth.day))


def category(birth: date, departure: date) -> str:
    age = age_on(birth, departure)
    if age < 2:
        return "infant"
    if age < 12:
        return "child"
    return "adult"


def quote(fare_family: str, birthdates: list, departure: date, booked: date, segments: int,
          currency: str = "USD", rate: float = 1.0, promo: str | None = None) -> dict:
    cats = [category(b, departure) for b in birthdates]
    seats = sum(1 for c in cats if c != "infant")
    base = BASE_FARES_USD[fare_family]
    promo_ok = promo == PROMO_CODE and (departure - booked).days >= PROMO_MIN_DAYS
    total_usd = 0.0
    for c in cats:
        fare = base * {"adult": 1.0, "child": CHILD_SHARE, "infant": INFANT_SHARE}[c]
        if c == "adult" and promo_ok:
            fare *= 1 - PROMO_SHARE
        if seats >= GROUP_MIN:
            fare *= 1 - GROUP_SHARE
        tax = fare * TICKET_TAX_SHARE
        if c != "infant":
            tax += SEGMENT_TAX_USD * segments
        total_usd += fare + tax
    places = Decimal("1") if currency in ZERO_DECIMAL else Decimal("0.01")
    total = Decimal(repr(total_usd * rate)).quantize(places, rounding=ROUND_HALF_UP)
    return {"currency": currency, "total": float(total), "seats": seats}
