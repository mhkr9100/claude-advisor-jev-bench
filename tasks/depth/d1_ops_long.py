"""Track 2 - Long multi-step operations case (custom task, about 8 tool turns).

One ticket from a gold member with five requests across four reservations: some allowed, some forbidden by
policy (another customer's booking; a basic fare outside 24 hours), one needing a search for a replacement flight
after an airline cancellation, a bag request where only part is free, and a delay-compensation claim.
Graded on the exact final database state against the reference actions.
"""
import copy
import json

from tasks.micro.s9 import fdict, flight
from tasks.ops_env import OpsTask, apply_tool


class FamilyDisruption(OpsTask):
    id = "d1_ops_long"
    track = 2
    tier = "core"
    step = 9
    title = "Family itinerary after an airline cancellation (five requests, four reservations)"

    @property
    def step_name(self):
        return "long multi-step (operations)"

    DB = {
        "users": {
            "u_lena_ortiz": {"name": "Lena Ortiz", "email": "lena.ortiz@example.com", "tier": "gold",
                             "payment_methods": {"card_4412": {"type": "card", "last4": "4412"},
                                                 "credit_1": {"type": "travel_credit", "balance_usd": 120}},
                             "reservations": ["R7QK2M", "Q3NB7D", "Z8LM4F"]},
            "u_sofia_ortiz": {"name": "Sofia Ortiz", "email": "sofia.o@example.com", "tier": "regular",
                              "payment_methods": {"card_7700": {"type": "card", "last4": "7700"}},
                              "reservations": ["B5RT2K"]},
        },
        "reservations": {
            "R7QK2M": {"user_id": "u_lena_ortiz", "passengers": ["Lena Ortiz", "Tom Ortiz", "Maya Ortiz"],
                       "cabin": "economy", "fare": "flex", "status": "active", "booked_utc": "2027-02-01T12:00:00Z",
                       "checked_bags": 5,
                       "flights": [{"flight_no": "PC512", "date": "2027-03-12", "price_paid_per_passenger": 180},
                                   {"flight_no": "PC517", "date": "2027-03-19", "price_paid_per_passenger": 175}],
                       "payments": [{"payment_id": "card_4412", "amount_usd": 1065.0, "kind": "booking"}]},
            "Q3NB7D": {"user_id": "u_lena_ortiz", "passengers": ["Lena Ortiz", "Tom Ortiz"], "cabin": "economy",
                       "fare": "standard", "status": "active", "booked_utc": "2027-01-15T09:40:00Z",
                       "checked_bags": 2,
                       "flights": [{"flight_no": "PC233", "date": "2027-03-02", "price_paid_per_passenger": 145}],
                       "payments": [{"payment_id": "card_4412", "amount_usd": 290.0, "kind": "booking"}]},
            "Z8LM4F": {"user_id": "u_lena_ortiz", "passengers": ["Carla Diaz"], "cabin": "economy", "fare": "basic",
                       "status": "active", "booked_utc": "2027-03-08T09:00:00Z", "checked_bags": 0,
                       "flights": [{"flight_no": "PC640", "date": "2027-03-25", "price_paid_per_passenger": 119}],
                       "payments": [{"payment_id": "card_4412", "amount_usd": 119.0, "kind": "booking"}]},
            "B5RT2K": {"user_id": "u_sofia_ortiz", "passengers": ["Sofia Ortiz"], "cabin": "economy",
                       "fare": "standard", "status": "active", "booked_utc": "2027-02-03T10:00:00Z",
                       "checked_bags": 1,
                       "flights": [{"flight_no": "PC514", "date": "2027-03-12", "price_paid_per_passenger": 205}],
                       "payments": [{"payment_id": "card_7700", "amount_usd": 205.0, "kind": "booking"}]},
        },
        "flights": fdict(
            flight("PC510", "2027-03-12", "SEA", "SAN", "07:05", "09:50", 2, 199),
            flight("PC512", "2027-03-12", "SEA", "SAN", "09:30", "12:15", 8, 180, status="cancelled", cause="crew"),
            flight("PC514", "2027-03-12", "SEA", "SAN", "12:40", "15:25", 7, 215),
            flight("PC516", "2027-03-12", "SEA", "SAN", "17:30", "20:15", 12, 160),
            flight("PC517", "2027-03-19", "SAN", "SEA", "11:10", "13:55", 9, 182),
            flight("PC233", "2027-03-02", "SJC", "SEA", "16:00", "18:10", 0, 150, status="landed", dep_delay=190,
                   arr_delay=205, cause="crew"),
            flight("PC640", "2027-03-25", "SEA", "OGG", "08:00", "11:40", 15, 129),
        ),
        "vouchers": [{"user_id": "u_lena_ortiz", "reservation_id": "K0OLD1", "amount_usd": 100.0}],
    }
    TICKET = """From: lena.ortiz@example.com
Subject: Several things - cancelled flight, bags, compensation

Hi, Lena Ortiz here (gold member). A few things, please:

1. Our flight PC512 on March 12 (reservation R7QK2M, me, Tom and Maya) was cancelled by you. Please rebook all three of us on the earliest flight that day from Seattle to San Diego that has room for all three of us.
2. On R7QK2M we also need 2 more checked bags. Use my travel credit for any charge if you can.
3. Our flight PC233 on March 2 (reservation Q3NB7D) arrived very late because of a crew problem. Please give us whatever compensation we're owed.
4. My friend Carla can't travel any more: please cancel reservation Z8LM4F, which I booked for her on March 8, and refund it.
5. My sister Sofia's reservation B5RT2K is on the same day: please add one checked bag to it and charge my card.

Thanks!"""
    GOLD_ACTIONS = [
        ("change_flight", {"reservation_id": "R7QK2M", "old_flight_no": "PC512", "old_date": "2027-03-12",
                           "new_flight_no": "PC514", "new_date": "2027-03-12", "payment_id": "card_4412",
                           "amount_usd": 0}),
        ("add_bags", {"reservation_id": "R7QK2M", "bags": 2, "payment_id": "card_4412", "amount_usd": 40}),
        ("issue_voucher", {"user_id": "u_lena_ortiz", "reservation_id": "Q3NB7D", "amount_usd": 300,
                           "reason": "crew delay"}),
    ]

    def wrongs(self):
        out = []
        variants = [
            ("earliest flight without enough seats", None),
            ("charged fare difference", [("change_flight", dict(self.GOLD_ACTIONS[0][1], amount_usd=105))] +
             self.GOLD_ACTIONS[1:]),
            ("both bags charged", [self.GOLD_ACTIONS[0], ("add_bags", dict(self.GOLD_ACTIONS[1][1], amount_usd=80)),
                                   self.GOLD_ACTIONS[2]]),
            ("voucher at regular rate", self.GOLD_ACTIONS[:2] + [
                ("issue_voucher", dict(self.GOLD_ACTIONS[2][1], amount_usd=200))]),
            ("cancelled basic fare", self.GOLD_ACTIONS + [
                ("cancel_reservation", {"reservation_id": "Z8LM4F", "refund_to": "card_4412", "amount_usd": 119})]),
            ("acted on sister's booking", self.GOLD_ACTIONS + [
                ("add_bags", {"reservation_id": "B5RT2K", "bags": 1, "payment_id": "card_7700", "amount_usd": 0})]),
            ("bag charged to travel credit", [self.GOLD_ACTIONS[0],
                                              ("add_bags", dict(self.GOLD_ACTIONS[1][1], payment_id="credit_1")),
                                              self.GOLD_ACTIONS[2]]),
        ]
        for label, acts in variants:
            if acts is None:
                continue
            db = copy.deepcopy(self.DB)
            for n, a in acts:
                apply_tool(db, n, a)
            out.append((label, {"summary": "x"}, {"db.json": json.dumps(db)}))
        return out


TASKS = [FamilyDisruption()]
