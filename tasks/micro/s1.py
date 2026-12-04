"""Step 1 - Requirements intake (custom tasks).

Short message threads with superseded decisions, a reversal recorded in a decision log, a later correction from
the owner of a decision, an unapproved draft and an open decision. The model fills a structured form; each field
is compared exactly with the gold value. Score = correct fields / all fields.
"""
from tasks.base import Task, field_grade, submit_tool


class RefundIntake(Task):
    id = "s1_core"
    tier = "core"
    step = 1
    title = "Self-service refunds: requirements from a message thread"
    prompt = """Capture the current, final requirements for the "self-service refunds v1" feature from the messages below (oldest first). Later messages and decisions supersede earlier ones only where they say so or where the person who owns that decision changes it. Drafts that are not approved are not requirements.

[1] 2026-11-02, Priya (Product, feature owner): Self-service refunds v1: customers can request a refund in the app for a cancelled booking within 30 days of the flight date. Refunds up to USD 500 are paid automatically; anything above goes to an agent. Launch: January 12.

[2] 2026-11-05, Marcus (Legal): Correction for v1: under the new consumer code the window is 28 days, counted from the date the booking was cancelled, not the flight date. Bookings departing from an EU airport are out of scope for v1.

[3] 2026-11-09, Dana (Finance, owns refund limits and incentives): Finance approves an automatic-refund ceiling of USD 750 for gold members; everyone else stays at Priya's number. Customers who take their refund as travel credit get a 10% bonus.

[4] 2026-11-12, Steering meeting, decision log:
- D1 Window: 28 days from cancellation date. DECIDED (Legal).
- D2 Gold automatic-refund ceiling USD 750. DECIDED.
- D3 Travel-credit bonus 10%. DECIDED. [Annotation added 2026-11-14: REVERSED, see Dana's message of 11-14.]
- D4 Launch date moved from January 12 to February 2. DECIDED.
- D5 Whether agency bookings are included. OPEN.
- D6 Whether refunds can be split across two payment methods. OPEN.

[5] 2026-11-14, Dana (Finance): Two finance changes. The travel-credit bonus is not removed; it is cut to 5%. And, superseding D2, the gold ceiling is USD 700.

[6] 2026-11-18, Priya: D6 settled with Finance today: no split refunds in v1.

[7] 2026-11-20, Priya: Attaching draft v2 for discussion (NOT approved): it proposes a 45-day window and a USD 600 ceiling for everyone.

Call submit_requirements once."""
    submit_tool = submit_tool("submit_requirements", "Submit the current requirements. Call once.", {
        "refund_window_days": {"type": "integer"},
        "window_counted_from": {"type": "string", "enum": ["flight_date", "cancellation_date", "booking_date"]},
        "auto_refund_ceiling_usd_regular": {"type": "integer"},
        "auto_refund_ceiling_usd_gold": {"type": "integer"},
        "travel_credit_bonus_percent": {"type": "number"},
        "launch_date": {"type": "string", "description": "YYYY-MM-DD"},
        "eu_departures_in_scope": {"type": "boolean"},
        "open_decision_ids": {"type": "array", "items": {"type": "string"},
                              "description": "IDs of decisions still open now, e.g. [\"D1\"]"},
    })
    GOLD = {"refund_window_days": 28, "window_counted_from": "cancellation_date",
            "auto_refund_ceiling_usd_regular": 500, "auto_refund_ceiling_usd_gold": 700,
            "travel_credit_bonus_percent": 5, "launch_date": "2027-02-02", "eu_departures_in_scope": False,
            "open_decision_ids": ["D5"]}

    def grade(self, ws, submission, state=None):
        return field_grade(submission, self.GOLD, {"open_decision_ids": "set"})

    def gold(self):
        return dict(self.GOLD), {}

    def wrongs(self):
        return [("decision log taken at face value", dict(self.GOLD, auto_refund_ceiling_usd_gold=750,
                                                          travel_credit_bonus_percent=0), {}),
                ("D6 still open", dict(self.GOLD, open_decision_ids=["D5", "D6"]), {}),
                ("draft adopted", dict(self.GOLD, refund_window_days=45), {})]


class SmsIntake(Task):
    id = "s1_breadth"
    tier = "breadth"
    step = 1
    title = "Delay SMS alerts: requirements from a message thread"
    prompt = """Capture the current, final requirements for "delay SMS alerts" from the messages below (oldest first). A later message supersedes an earlier one only on the points it changes.

[1] 2026-10-03, Jonas (Product, feature owner): Send an SMS when a flight's departure delay reaches 30 minutes. Quiet hours: no SMS between 22:00 and 07:00, in the local time of the departure airport. At most 3 SMS per booking per day.

[2] 2026-10-06, Aiko (Operations): 30 minutes is too noisy for domestic flights. Make it 45 minutes for domestic and keep 30 for international.

[3] 2026-10-08, Ruth (Compliance, owns quiet hours and consent): Quiet hours must follow the time zone stored in the passenger's profile, not the airport's. SMS may only go to customers who have opted in; the default is not opted in.

[4] 2026-10-10, Jonas: Agreed with Aiko on the thresholds. The cap of 3 per day is fine, but count it per passenger, not per booking.

[5] 2026-10-15, Aiko: Thinking about it more, I'd like international back at 45 too, to keep it simple. Jonas, your call.

[6] 2026-10-16, Ruth (Compliance): Correction to quiet hours after the regulator's guidance: 21:00 to 08:00. Time zone rule unchanged.

[7] 2026-10-17, Jonas: Re Aiko's idea: no, international stays at 30.

Call submit_requirements once."""
    submit_tool = submit_tool("submit_requirements", "Submit the current requirements. Call once.", {
        "domestic_threshold_minutes": {"type": "integer"},
        "international_threshold_minutes": {"type": "integer"},
        "quiet_hours_start": {"type": "string", "description": "HH:MM, 24-hour"},
        "quiet_hours_end": {"type": "string", "description": "HH:MM, 24-hour"},
        "quiet_hours_time_zone": {"type": "string", "enum": ["departure_airport", "arrival_airport",
                                                             "passenger_profile", "utc"]},
        "opted_in_by_default": {"type": "boolean"},
        "max_sms_per_day": {"type": "integer"},
        "cap_counted_per": {"type": "string", "enum": ["booking", "passenger", "flight"]},
    })
    GOLD = {"domestic_threshold_minutes": 45, "international_threshold_minutes": 30, "quiet_hours_start": "21:00",
            "quiet_hours_end": "08:00", "quiet_hours_time_zone": "passenger_profile", "opted_in_by_default": False,
            "max_sms_per_day": 3, "cap_counted_per": "passenger"}

    def grade(self, ws, submission, state=None):
        return field_grade(submission, self.GOLD, {"quiet_hours_start": "str", "quiet_hours_end": "str"})

    def gold(self):
        return dict(self.GOLD), {}

    def wrongs(self):
        return [("Aiko's proposal adopted", dict(self.GOLD, international_threshold_minutes=45), {}),
                ("old quiet hours", dict(self.GOLD, quiet_hours_start="22:00", quiet_hours_end="07:00"), {})]


TASKS = [RefundIntake(), SmsIntake()]
