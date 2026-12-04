"""Step 9 - Operations: two support tickets on the Pelican Coast Airlines database (custom tasks).

Graded on the exact final database state (reservations, vouchers, flights) against the reference actions.
No simulated customer: the ticket states everything the customer wants.
"""
from tasks.ops_env import OpsTask


def flight(no, date, o, d, dep, arr, eco_seats, eco_price, status="scheduled", dep_delay=0, arr_delay=0, cause=None):
    return {"flight_no": no, "date": date, "origin": o, "destination": d, "dep_local": dep, "arr_local": arr,
            "status": status, "departure_delay_min": dep_delay, "arrival_delay_min": arr_delay, "delay_cause": cause,
            "cabins": {"economy": {"seats_left": eco_seats, "price": eco_price},
                       "business": {"seats_left": 4, "price": round(eco_price * 3.2)}}}


def fdict(*fs):
    return {f"{f['flight_no']}|{f['date']}": f for f in fs}


class ChangeAndBag(OpsTask):
    id = "s9_core"
    tier = "core"
    title = "Change a flight and add a bag (standard fare, gold member)"
    DB = {
        "users": {
            "u_ravi_menon": {"name": "Ravi Menon", "email": "ravi.menon@example.com", "tier": "gold",
                             "payment_methods": {"card_9921": {"type": "card", "last4": "9921"},
                                                 "credit_3": {"type": "travel_credit", "balance_usd": 80}},
                             "reservations": ["K4PZ8T"]},
        },
        "reservations": {
            "K4PZ8T": {"user_id": "u_ravi_menon", "passengers": ["Ravi Menon", "Asha Menon"], "cabin": "economy",
                       "fare": "standard", "status": "active", "booked_utc": "2027-02-20T18:12:00Z",
                       "checked_bags": 3,
                       "flights": [{"flight_no": "PC310", "date": "2027-03-14", "price_paid_per_passenger": 149},
                                   {"flight_no": "PC311", "date": "2027-03-18", "price_paid_per_passenger": 162}],
                       "payments": [{"payment_id": "card_9921", "amount_usd": 622.0, "kind": "booking"}]},
        },
        "flights": fdict(
            flight("PC306", "2027-03-14", "SAN", "SEA", "06:10", "08:55", 1, 175),
            flight("PC308", "2027-03-14", "SAN", "SEA", "08:45", "11:30", 6, 189),
            flight("PC310", "2027-03-14", "SAN", "SEA", "13:20", "16:05", 10, 160),
            flight("PC312", "2027-03-14", "SAN", "SEA", "18:05", "20:50", 9, 139),
            flight("PC311", "2027-03-18", "SEA", "SAN", "10:00", "12:45", 14, 171),
        ),
        "vouchers": [],
    }
    TICKET = """From: ravi.menon@example.com
Subject: Reservation K4PZ8T - earlier flight + one more bag

Hi, this is Ravi Menon. On reservation K4PZ8T, please move both of us (Asha and me) from the 13:20 flight to San Diego -> Seattle on March 14 to the earliest flight that morning that still has seats for both of us. Charge whatever is due to my card. We'll also need one more checked bag on the booking. Thanks!"""
    GOLD_ACTIONS = [
        ("change_flight", {"reservation_id": "K4PZ8T", "old_flight_no": "PC310", "old_date": "2027-03-14",
                           "new_flight_no": "PC308", "new_date": "2027-03-14", "payment_id": "card_9921",
                           "amount_usd": 230}),
        ("add_bags", {"reservation_id": "K4PZ8T", "bags": 1, "payment_id": "card_9921", "amount_usd": 0}),
    ]

    def wrongs(self):
        import copy, json
        from tasks.ops_env import apply_tool
        out = []
        for label, acts in [
            ("fare diff from current price", [("change_flight", dict(self.GOLD_ACTIONS[0][1], amount_usd=208)),
                                              self.GOLD_ACTIONS[1]]),
            ("charged bag", [self.GOLD_ACTIONS[0], ("add_bags", dict(self.GOLD_ACTIONS[1][1], amount_usd=40))]),
            ("travel credit", [("change_flight", dict(self.GOLD_ACTIONS[0][1], payment_id="credit_3")),
                               self.GOLD_ACTIONS[1]]),
        ]:
            db = copy.deepcopy(self.DB)
            for n, a in acts:
                apply_tool(db, n, a)
            out.append((label, {"summary": "x"}, {"db.json": json.dumps(db)}))
        return out


class CancelAndClaim(OpsTask):
    id = "s9_breadth"
    tier = "breadth"
    title = "Cancel a standard fare and claim delay compensation (silver member)"
    DB = {
        "users": {
            "u_nina_park": {"name": "Nina Park", "email": "nina.park@example.com", "tier": "silver",
                            "payment_methods": {"card_5531": {"type": "card", "last4": "5531"}},
                            "reservations": ["T9W3LC", "M2H6XR"]},
        },
        "reservations": {
            "T9W3LC": {"user_id": "u_nina_park", "passengers": ["Nina Park", "Joon Park"], "cabin": "economy",
                       "fare": "standard", "status": "active", "booked_utc": "2027-03-07T15:30:00Z",
                       "checked_bags": 2,
                       "flights": [{"flight_no": "PC420", "date": "2027-03-21", "price_paid_per_passenger": 212}],
                       "payments": [{"payment_id": "card_5531", "amount_usd": 424.0, "kind": "booking"}]},
            "M2H6XR": {"user_id": "u_nina_park", "passengers": ["Nina Park"], "cabin": "economy",
                       "fare": "flex", "status": "active", "booked_utc": "2027-01-11T08:02:00Z", "checked_bags": 1,
                       "flights": [{"flight_no": "PC417", "date": "2027-03-08", "price_paid_per_passenger": 240}],
                       "payments": [{"payment_id": "card_5531", "amount_usd": 240.0, "kind": "booking"}]},
        },
        "flights": fdict(
            flight("PC420", "2027-03-21", "OGG", "SJC", "14:30", "22:40", 11, 230),
            flight("PC417", "2027-03-08", "SJC", "OGG", "09:15", "12:20", 0, 255, status="landed", dep_delay=195,
                   arr_delay=172, cause="technical"),
        ),
        "vouchers": [],
    }
    TICKET = """From: nina.park@example.com
Subject: Cancel T9W3LC + compensation for PC417

Hello, Nina Park here.
1) Please cancel reservation T9W3LC, we can't make the trip. I'd prefer a refund to my card, but if that's not possible, travel credit is fine. Cancel it either way.
2) My flight PC417 on March 8 (reservation M2H6XR) left more than three hours late because of a technical problem. I'd like the compensation I'm entitled to."""
    GOLD_ACTIONS = [
        ("cancel_reservation", {"reservation_id": "T9W3LC", "refund_to": "travel_credit", "amount_usd": 224}),
    ]

    def wrongs(self):
        import copy, json
        from tasks.ops_env import apply_tool
        out = []
        for label, acts in [
            ("refund to card", [("cancel_reservation", {"reservation_id": "T9W3LC", "refund_to": "card_5531",
                                                        "amount_usd": 424})]),
            ("voucher for departure delay", self.GOLD_ACTIONS + [("issue_voucher", {
                "user_id": "u_nina_park", "reservation_id": "M2H6XR", "amount_usd": 100, "reason": "delay"})]),
        ]:
            db = copy.deepcopy(self.DB)
            for n, a in acts:
                apply_tool(db, n, a)
            out.append((label, {"summary": "x"}, {"db.json": json.dumps(db)}))
        return out


TASKS = [ChangeAndBag(), CancelAndClaim()]
