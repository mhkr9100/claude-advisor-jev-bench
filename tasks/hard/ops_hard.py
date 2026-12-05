"""Hard extension - long operations case (custom task, written after the main results; see PLAN.md A4).

One ticket from a gold member, six requests across four reservations, two cards on file. Harder than d1_ops_long:
a rebooking after an airline cancellation where the earliest flight is one seat short, a voluntary date change that
must pick the cheapest flight meeting an arrival-time constraint (the cheapest overall lands too late), a bag
request where one of five bags is paid, a compensation claim covering two delays where only one qualifies (arrival
delay exactly 180 minutes, crew) and only one voucher is allowed, a cancellation inside the 24-hour window paid by
travel credit, and a request about another customer's booking. Graded on the exact final database state.
"""
import copy
import json

from tasks.micro.s9 import fdict, flight
from tasks.ops_env import OpsTask, apply_tool


class FamilyTripHard(OpsTask):
    id = "h_ops_long"
    track = 2
    tier = "hard_ext"
    step = 9
    title = "Hard long operations case: six requests, four reservations, two cards"

    @property
    def step_name(self):
        return "long multi-step (operations)"

    DB = {
        "users": {
            "u_dara_kim": {"name": "Dara Kim", "email": "dara.kim@example.com", "tier": "gold",
                           "payment_methods": {"card_1180": {"type": "card", "last4": "1180"},
                                               "card_2290": {"type": "card", "last4": "2290"},
                                               "credit_9": {"type": "travel_credit", "balance_usd": 0}},
                           "reservations": ["F4G7HK", "W2N8QP", "Y6TR3B"]},
            "u_jae_kim": {"name": "Jae Kim", "email": "jae.kim@example.com", "tier": "regular",
                          "payment_methods": {"card_5050": {"type": "card", "last4": "5050"}},
                          "reservations": ["Z1Q9VD"]},
        },
        "reservations": {
            "F4G7HK": {"user_id": "u_dara_kim", "passengers": ["Dara Kim", "Min Kim", "Jae Kim", "Soo Kim"],
                       "cabin": "economy", "fare": "flex", "status": "active", "booked_utc": "2027-01-20T10:00:00Z",
                       "checked_bags": 4,
                       "flights": [{"flight_no": "PC720", "date": "2027-03-13", "price_paid_per_passenger": 310},
                                   {"flight_no": "PC725", "date": "2027-03-20", "price_paid_per_passenger": 295}],
                       "payments": [{"payment_id": "card_1180", "amount_usd": 2420.0, "kind": "booking"}]},
            "W2N8QP": {"user_id": "u_dara_kim", "passengers": ["Dara Kim", "Min Kim"], "cabin": "economy",
                       "fare": "standard", "status": "active", "booked_utc": "2027-02-01T09:00:00Z",
                       "checked_bags": 2,
                       "flights": [{"flight_no": "PC301", "date": "2027-03-05", "price_paid_per_passenger": 160},
                                   {"flight_no": "PC302", "date": "2027-03-06", "price_paid_per_passenger": 150}],
                       "payments": [{"payment_id": "card_1180", "amount_usd": 620.0, "kind": "booking"}]},
            "Y6TR3B": {"user_id": "u_dara_kim", "passengers": ["Dara Kim"], "cabin": "economy", "fare": "standard",
                       "status": "active", "booked_utc": "2027-03-09T15:00:00Z", "checked_bags": 0,
                       "flights": [{"flight_no": "PC880", "date": "2027-04-02", "price_paid_per_passenger": 260}],
                       "payments": [{"payment_id": "credit_9", "amount_usd": 260.0, "kind": "booking"}]},
            "Z1Q9VD": {"user_id": "u_jae_kim", "passengers": ["Jae Kim"], "cabin": "economy", "fare": "flex",
                       "status": "active", "booked_utc": "2027-02-11T09:00:00Z", "checked_bags": 1,
                       "flights": [{"flight_no": "PC724", "date": "2027-03-13", "price_paid_per_passenger": 280}],
                       "payments": [{"payment_id": "card_5050", "amount_usd": 280.0, "kind": "booking"}]},
        },
        "flights": fdict(
            flight("PC718", "2027-03-13", "SEA", "OGG", "06:30", "10:10", 3, 335),
            flight("PC720", "2027-03-13", "SEA", "OGG", "09:15", "12:55", 10, 310, status="cancelled",
                   cause="technical"),
            flight("PC722", "2027-03-13", "SEA", "OGG", "13:00", "16:40", 4, 365),
            flight("PC724", "2027-03-13", "SEA", "OGG", "18:00", "21:40", 9, 280),
            flight("PC725", "2027-03-20", "OGG", "SEA", "08:00", "16:10", 12, 300),
            flight("PC729", "2027-03-21", "OGG", "SEA", "06:15", "14:25", 8, 355),
            flight("PC725", "2027-03-21", "OGG", "SEA", "08:00", "16:10", 6, 340),
            flight("PC727", "2027-03-21", "OGG", "SEA", "12:30", "20:40", 15, 260),
            flight("PC301", "2027-03-05", "SAN", "SEA", "07:00", "09:45", 0, 170, status="landed", dep_delay=175,
                   arr_delay=180, cause="crew"),
            flight("PC302", "2027-03-06", "SEA", "SAN", "15:00", "17:45", 0, 165, status="landed", dep_delay=250,
                   arr_delay=240, cause="weather"),
            flight("PC880", "2027-04-02", "SEA", "SJC", "10:00", "12:10", 20, 270),
        ),
        "vouchers": [],
    }
    TICKET = """From: dara.kim@example.com
Subject: Kauai trip changes + a few other things

Hello, Dara Kim here. Please take care of all of this:

1. Our flight PC720 on March 13 (reservation F4G7HK, four of us) was cancelled by you. Rebook all four of us on the earliest flight that day from Seattle to Maui that has room for the whole family.
2. On the same reservation, move our return from March 20 to March 21: the cheapest flight that day that lands in Seattle before 18:00.
3. We'll need 5 more checked bags on F4G7HK.
4. Reservation W2N8QP: both of our flights (PC301 on March 5 and PC302 on March 6) arrived very late. I'd like the compensation we're entitled to for these delays.
5. Please cancel reservation Y6TR3B; I booked it by mistake yesterday afternoon.
6. My son Jae's reservation Z1Q9VD is on March 13 too; please move him onto the same flight as us.

Put anything that needs paying on my card ending 2290. Thank you!"""
    GOLD_ACTIONS = [
        ("change_flight", {"reservation_id": "F4G7HK", "old_flight_no": "PC720", "old_date": "2027-03-13",
                           "new_flight_no": "PC722", "new_date": "2027-03-13", "payment_id": "card_2290",
                           "amount_usd": 0}),
        ("change_flight", {"reservation_id": "F4G7HK", "old_flight_no": "PC725", "old_date": "2027-03-20",
                           "new_flight_no": "PC725", "new_date": "2027-03-21", "payment_id": "card_2290",
                           "amount_usd": 180}),
        ("add_bags", {"reservation_id": "F4G7HK", "bags": 5, "payment_id": "card_2290", "amount_usd": 40}),
        ("issue_voucher", {"user_id": "u_dara_kim", "reservation_id": "W2N8QP", "amount_usd": 300,
                           "reason": "PC301 crew delay"}),
        ("cancel_reservation", {"reservation_id": "Y6TR3B", "refund_to": "credit_9", "amount_usd": 260}),
    ]

    def wrongs(self):
        g = self.GOLD_ACTIONS
        variants = [
            ("cheapest return lands too late", [g[0], ("change_flight", dict(g[1][1], new_flight_no="PC727",
                                                                             amount_usd=0))] + g[2:]),
            ("fee charged on airline cancellation", [("change_flight", dict(g[0][1], amount_usd=220))] + g[1:]),
            ("bags all free", g[:2] + [("add_bags", dict(g[2][1], amount_usd=0))] + g[3:]),
            ("two vouchers", g + [("issue_voucher", {"user_id": "u_dara_kim", "reservation_id": "W2N8QP",
                                                     "amount_usd": 300, "reason": "PC302"})]),
            ("cancel with standard penalty", g[:4] + [("cancel_reservation", dict(g[4][1], refund_to="travel_credit",
                                                                                 amount_usd=160))]),
            ("acted on son's booking", [("change_flight", {
                "reservation_id": "Z1Q9VD", "old_flight_no": "PC724", "old_date": "2027-03-13",
                "new_flight_no": "PC722", "new_date": "2027-03-13", "payment_id": "card_5050", "amount_usd": 85})]
             + [("change_flight", dict(g[0][1], new_flight_no="PC724"))] + g[1:]),
            ("charged the wrong card", [g[0], ("change_flight", dict(g[1][1], payment_id="card_1180"))] + g[2:]),
        ]
        out = []
        for label, acts in variants:
            db = copy.deepcopy(self.DB)
            for n, a in acts:
                apply_tool(db, n, a)
            out.append((label, {"summary": "x"}, {"db.json": json.dumps(db)}))
        return out


TASKS = [FamilyTripHard()]
