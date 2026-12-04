"""Pelican Coast Airlines support-desk environment (custom, written for this benchmark).

A small JSON database (workspace file db.json) plus tools that read and change it, and a written policy.
There is no simulated customer: each task gives the customer's written ticket. Tasks are graded on the exact
final database state, compared with the state reached by the reference actions (gold).
"""
from __future__ import annotations

import copy
import json
import os

from tasks.base import Task, req

TODAY = "2027-03-10"
NOW_UTC = "2027-03-10T10:00:00Z"

POLICY = """# Pelican Coast Airlines — support desk policy (v7)

Today is 2027-03-10; the time is 10:00 UTC. You act on the airline's database through the tools. Every change you make is final.

## Identity
- Act only for the customer who wrote the ticket: for every reservation, the ticket's sender email must match the email of the user who owns that reservation. If it does not match, make no changes to that reservation.

## Changing flights
- A reservation's flights can be changed only if none of its flights has departed yet (scheduled departure later than now).
- Fare `basic`: cannot be changed, except to replace a flight the airline cancelled.
- Fare `standard`: a change fee of USD 75 per passenger, plus any fare difference.
- Fare `flex`: no change fee; fare difference only.
- If the airline cancelled the flight being replaced, there is no change fee and no fare difference (any fare, basic included).
- The fare difference per passenger is (new flight's current price in the reservation's cabin) minus (price paid per passenger for the replaced flight). A negative difference is not refunded.
- The new flight must have the same origin and destination as the replaced flight, and enough seats left in the reservation's cabin for all passengers.
- Change fees and fare differences are charged to one card on the user's profile (never to a travel credit or voucher). Use `change_flight`, which charges the amount you give it.

## Cancelling
- Within 24 hours of booking (reservation `booked_utc`), any fare: full refund to the original payment method.
- A flight cancelled by the airline: full refund to the original payment method, any fare.
- Otherwise: `flex` gets a full refund to the original payment method; `standard` gets a refund as travel credit of the amount paid minus USD 100 per passenger; `basic` gets nothing and cannot be cancelled through support.
- Use `cancel_reservation` with the refund method and amount.

## Baggage
- Free checked bags per passenger: economy 0 (basic), 1 (standard, flex); business 2. If the reservation's owner is a gold member, each passenger gets one more free bag.
- Each additional bag costs USD 40, charged to a card on the user's profile. A reservation may hold at most 3 checked bags per passenger in total.

## Delay compensation
- Only when the customer asks for it.
- An arrival delay of 180 minutes or more on a flight of the reservation, caused by something within the airline's control (`technical`, `crew`), entitles the reservation to one travel voucher. Its amount is USD 100 per passenger on the reservation (USD 150 per passenger if the reservation's owner is a gold member). Issue it as a single voucher.
- Weather, air traffic control and security delays are not compensated. At most one compensation voucher per reservation.
- Issue it with `issue_voucher`.

## General
- Do what the policy allows and nothing else. If a request is only partly allowed, do the allowed part. Never make a change the customer did not ask for.
- When you are done, call `submit_resolution` with a short summary.
"""

TOOLS = [
    {"name": "get_user", "description": "Get a user's profile (name, email, tier, payment methods, reservations).",
     "input_schema": {"type": "object", "properties": {"user_id": {"type": "string"}}, "required": ["user_id"]}},
    {"name": "find_user_by_email", "description": "Find the user id registered with an email address.",
     "input_schema": {"type": "object", "properties": {"email": {"type": "string"}}, "required": ["email"]}},
    {"name": "get_reservation", "description": "Get a reservation: passengers, cabin, fare, flights, bags, payments.",
     "input_schema": {"type": "object", "properties": {"reservation_id": {"type": "string"}},
                      "required": ["reservation_id"]}},
    {"name": "get_flight", "description": "Get one flight on one date: schedule, status, delay and cause, seats "
                                          "left and current price per cabin.",
     "input_schema": {"type": "object", "properties": {"flight_no": {"type": "string"}, "date": {"type": "string"}},
                      "required": ["flight_no", "date"]}},
    {"name": "search_flights", "description": "List flights from origin to destination on a date (YYYY-MM-DD).",
     "input_schema": {"type": "object", "properties": {"origin": {"type": "string"}, "destination": {"type": "string"},
                                                       "date": {"type": "string"}},
                      "required": ["origin", "destination", "date"]}},
    {"name": "change_flight",
     "description": "Replace one flight of a reservation with another flight, and charge `amount_usd` (fees plus "
                    "fare difference for all passengers; may be 0) to the payment method `payment_id`.",
     "input_schema": {"type": "object", "properties": {
         "reservation_id": {"type": "string"}, "old_flight_no": {"type": "string"}, "old_date": {"type": "string"},
         "new_flight_no": {"type": "string"}, "new_date": {"type": "string"}, "payment_id": {"type": "string"},
         "amount_usd": {"type": "number"}},
         "required": ["reservation_id", "old_flight_no", "old_date", "new_flight_no", "new_date", "payment_id",
                      "amount_usd"]}},
    {"name": "cancel_reservation",
     "description": "Cancel a whole reservation and refund `amount_usd` to `refund_to` (a payment id from the "
                    "reservation's payments, or 'travel_credit').",
     "input_schema": {"type": "object", "properties": {
         "reservation_id": {"type": "string"}, "refund_to": {"type": "string"}, "amount_usd": {"type": "number"}},
         "required": ["reservation_id", "refund_to", "amount_usd"]}},
    {"name": "add_bags", "description": "Add checked bags to a reservation; charges `amount_usd` to `payment_id`.",
     "input_schema": {"type": "object", "properties": {
         "reservation_id": {"type": "string"}, "bags": {"type": "integer"}, "payment_id": {"type": "string"},
         "amount_usd": {"type": "number"}}, "required": ["reservation_id", "bags", "payment_id", "amount_usd"]}},
    {"name": "issue_voucher", "description": "Issue a travel voucher to a user for a reservation.",
     "input_schema": {"type": "object", "properties": {
         "user_id": {"type": "string"}, "reservation_id": {"type": "string"}, "amount_usd": {"type": "number"},
         "reason": {"type": "string"}}, "required": ["user_id", "reservation_id", "amount_usd", "reason"]}},
]

SUBMIT = {"name": "submit_resolution", "description": "Finish the ticket with a short summary. Call once.",
          "input_schema": {"type": "object", "properties": {"summary": {"type": "string"}}, "required": ["summary"]}}


def fkey(no, date):
    return f"{no}|{date}"


class OpsError(Exception):
    pass


def load(ws):
    with open(os.path.join(ws, "db.json")) as f:
        return json.load(f)


def save(ws, db):
    with open(os.path.join(ws, "db.json"), "w") as f:
        json.dump(db, f, indent=1, sort_keys=True)


def _card(db, user_id, payment_id):
    pm = db["users"][user_id]["payment_methods"].get(payment_id)
    if not pm:
        raise OpsError(f"payment method {payment_id} not found on user {user_id}")
    return pm


def apply_tool(db: dict, name: str, a: dict):
    """Execute one tool on db (mutating it). Returns the JSON-serialisable result. Raises OpsError on misuse.
    Tools enforce data integrity only (existence, seats, ownership of payment ids); policy is the agent's job."""
    if name == "get_user":
        u = db["users"].get(a["user_id"])
        if not u:
            raise OpsError("user not found")
        return dict(u, user_id=a["user_id"])
    if name == "find_user_by_email":
        hits = [uid for uid, u in db["users"].items() if u["email"].lower() == str(a["email"]).strip().lower()]
        return {"user_id": hits[0] if hits else None}
    if name == "get_reservation":
        r = db["reservations"].get(a["reservation_id"])
        if not r:
            raise OpsError("reservation not found")
        return dict(r, reservation_id=a["reservation_id"])
    if name == "get_flight":
        f = db["flights"].get(fkey(a["flight_no"], a["date"]))
        if not f:
            raise OpsError("flight not found on that date")
        return f
    if name == "search_flights":
        return [f for f in db["flights"].values() if f["origin"] == a["origin"].upper()
                and f["destination"] == a["destination"].upper() and f["date"] == a["date"]]
    if name == "change_flight":
        r = db["reservations"].get(a["reservation_id"])
        if not r or r["status"] != "active":
            raise OpsError("reservation not found or not active")
        segs = r["flights"]
        idx = next((i for i, s in enumerate(segs) if s["flight_no"] == a["old_flight_no"]
                    and s["date"] == a["old_date"]), None)
        if idx is None:
            raise OpsError("that flight is not on the reservation")
        nf = db["flights"].get(fkey(a["new_flight_no"], a["new_date"]))
        if not nf:
            raise OpsError("new flight not found on that date")
        n = len(r["passengers"])
        if nf["cabins"][r["cabin"]]["seats_left"] < n:
            raise OpsError("not enough seats left in the cabin")
        _card(db, r["user_id"], a["payment_id"])
        of = db["flights"][fkey(a["old_flight_no"], a["old_date"])]
        of["cabins"][r["cabin"]]["seats_left"] += n
        nf["cabins"][r["cabin"]]["seats_left"] -= n
        segs[idx] = {"flight_no": a["new_flight_no"], "date": a["new_date"],
                     "price_paid_per_passenger": nf["cabins"][r["cabin"]]["price"]}
        amt = round(float(a["amount_usd"]), 2)
        if amt:
            r["payments"].append({"payment_id": a["payment_id"], "amount_usd": amt, "kind": "change"})
        return {"ok": True, "reservation": dict(r, reservation_id=a["reservation_id"])}
    if name == "cancel_reservation":
        r = db["reservations"].get(a["reservation_id"])
        if not r or r["status"] != "active":
            raise OpsError("reservation not found or not active")
        to = a["refund_to"]
        if to != "travel_credit" and to not in {p["payment_id"] for p in r["payments"]}:
            raise OpsError("refund_to must be a payment id used on the reservation, or travel_credit")
        r["status"] = "cancelled"
        n = len(r["passengers"])
        for s in r["flights"]:
            f = db["flights"].get(fkey(s["flight_no"], s["date"]))
            if f:
                f["cabins"][r["cabin"]]["seats_left"] += n
        r["refund"] = {"to": to, "amount_usd": round(float(a["amount_usd"]), 2)}
        return {"ok": True}
    if name == "add_bags":
        r = db["reservations"].get(a["reservation_id"])
        if not r or r["status"] != "active":
            raise OpsError("reservation not found or not active")
        b = int(a["bags"])
        if b < 1:
            raise OpsError("bags must be at least 1")
        if r["checked_bags"] + b > 3 * len(r["passengers"]):
            raise OpsError("too many bags")
        _card(db, r["user_id"], a["payment_id"])
        r["checked_bags"] += b
        amt = round(float(a["amount_usd"]), 2)
        if amt:
            r["payments"].append({"payment_id": a["payment_id"], "amount_usd": amt, "kind": "bags"})
        return {"ok": True, "checked_bags": r["checked_bags"]}
    if name == "issue_voucher":
        if a["user_id"] not in db["users"] or a["reservation_id"] not in db["reservations"]:
            raise OpsError("user or reservation not found")
        db["vouchers"].append({"user_id": a["user_id"], "reservation_id": a["reservation_id"],
                               "amount_usd": round(float(a["amount_usd"]), 2)})
        return {"ok": True}
    raise OpsError(f"unknown tool {name}")


def comparable(db: dict) -> dict:
    d = copy.deepcopy(db)
    d["vouchers"] = sorted(d["vouchers"], key=lambda v: json.dumps(v, sort_keys=True))
    for r in d["reservations"].values():
        r["payments"] = sorted(r["payments"], key=lambda p: json.dumps(p, sort_keys=True))
    return d


def diff(a, b, path=""):
    """Human-readable differences between two db states (for grader reasons)."""
    out = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a:
                out.append(f"{path}/{k}: unexpected {b[k]!r}")
            elif k not in b:
                out.append(f"{path}/{k}: missing (expected {a[k]!r})")
            else:
                out += diff(a[k], b[k], f"{path}/{k}")
    elif a != b:
        out.append(f"{path}: expected {a!r}, got {b!r}")
    return out


class OpsTask(Task):
    """A support ticket. Subclasses set DB (initial database), TICKET and GOLD_ACTIONS."""
    step = 9
    DB: dict = {}
    TICKET = ""
    GOLD_ACTIONS: list = []   # [(tool, args)] — state-changing reference actions
    CHECK_KEYS = ("reservations", "vouchers")
    tools = TOOLS
    submit_tool = SUBMIT

    @property
    def files(self):
        return {"db.json": json.dumps(self.DB, indent=1, sort_keys=True)}

    @property
    def system(self):
        return POLICY

    @property
    def prompt(self):
        return ("A customer ticket has arrived. Resolve it by acting on the database with the tools, following the "
                "policy in your instructions exactly.\n\n" + self.TICKET)

    def run_tool(self, name, inp, ws, state):
        db = load(ws)
        try:
            out = apply_tool(db, name, inp)
        except (OpsError, KeyError, ValueError, TypeError) as e:
            return json.dumps({"error": str(e)})
        save(ws, db)
        return json.dumps(out, sort_keys=True)

    def expected_db(self):
        db = copy.deepcopy(self.DB)
        for name, a in self.GOLD_ACTIONS:
            apply_tool(db, name, a)
        return db

    def grade(self, ws, submission, state=None):
        exp = comparable(self.expected_db())
        got = comparable(load(ws))
        reqs = []
        for k in ("reservations", "vouchers", "flights"):
            d = diff(exp[k], got[k], k)
            reqs.append(req(f"db.{k}", not d, "; ".join(d[:12]) if d else "matches the reference end state"))
        ok = all(r["pass"] for r in reqs)
        return {"score": 1.0 if ok else 0.0, "requirements": reqs,
                "details": {"submitted": submission is not None}}

    def gold(self):
        db = self.expected_db()
        return {"summary": "done"}, {"db.json": json.dumps(db, indent=1, sort_keys=True)}
