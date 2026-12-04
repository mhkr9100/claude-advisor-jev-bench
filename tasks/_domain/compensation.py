"""Disruption compensation rules for Pelican Coast Airlines (fictional).

Implements requirements CMP-1 .. CMP-9 in docs/compensation_requirements.md.
"""

EXTRAORDINARY_CAUSES = {"weather", "air_traffic_control", "security", "strike_external"}
ALL_CAUSES = EXTRAORDINARY_CAUSES | {"technical", "crew", "strike_staff"}
FARE_FAMILIES = ("basic", "standard", "flex", "business")
LOYALTY_TIERS = ("none", "silver", "gold")
BOOKING_CHANNELS = ("direct", "agency")


class InvalidCase(ValueError):
    pass


def _int(case, key, minimum=0):
    v = case.get(key)
    if isinstance(v, bool) or not isinstance(v, int) or v < minimum:
        raise InvalidCase(f"{key} must be an integer >= {minimum}")
    return v


def compute_compensation(case: dict) -> dict:
    """Return the passenger's entitlements for one disrupted flight segment."""
    cancelled = case.get("is_cancelled")
    if not isinstance(cancelled, bool):
        raise InvalidCase("is_cancelled must be a boolean")
    cause = case.get("cause")
    if cause not in ALL_CAUSES:
        raise InvalidCase("unknown cause")
    distance = _int(case, "distance_km", 1)
    fare = case.get("fare_family")
    tier = case.get("loyalty_tier")
    channel = case.get("booking_channel")
    if fare not in FARE_FAMILIES or tier not in LOYALTY_TIERS or channel not in BOOKING_CHANNELS:
        raise InvalidCase("unknown fare family, loyalty tier or booking channel")

    if cancelled:
        notice = _int(case, "notice_days")
        delay = _int(case, "rebooked_arrival_delay_minutes")
        if notice >= 14:
            eligible = False
        elif notice >= 7:
            eligible = delay >= 120
        else:
            eligible = delay >= 60
        disrupted = notice < 14
    else:
        delay = _int(case, "arrival_delay_minutes")
        eligible = delay >= 180
        disrupted = delay >= 120

    cash = 0
    if eligible and cause not in EXTRAORDINARY_CAUSES:
        if distance <= 1500:
            cash = 250
        elif distance <= 3500:
            cash = 400
        else:
            cash = 600
            if delay < 240:
                cash = 300

    voucher = 0
    if cash == 0 and disrupted and fare != "basic":
        voucher = 100 if tier == "gold" else 50

    if cancelled:
        meal = notice == 0
    else:
        meal = delay >= 120

    auto_rebook = (cancelled or delay >= 180) and fare != "basic" and channel == "direct"
    return {
        "cash_compensation_usd": cash,
        "goodwill_voucher_usd": voucher,
        "meal_voucher": meal,
        "auto_rebook": auto_rebook,
    }
