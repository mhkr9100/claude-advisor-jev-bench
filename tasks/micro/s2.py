"""Step 2 - Data analysis (custom tasks).

Small seeded CSV extracts with a data dictionary and the usual traps: local vs UTC dates at a month boundary,
edited rows where only the latest version counts, foreign-exchange gaps on weekends, mixed currencies,
case/space variants of ids, and status values that must be excluded. Exact answers come from the reference code
below (never shown to the model). Score = correct answers / questions.
"""
import csv
import io
import random
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from tasks.base import RUN_TESTS, Task, field_grade, submit_tool  # noqa: F401
from harness.sandbox import TOOL_DEFS

TZ = {"SAN": "America/Los_Angeles", "SEA": "America/Los_Angeles", "OGG": "Pacific/Honolulu",
      "SJC": "America/Los_Angeles", "MEX": "America/Mexico_City", "NRT": "Asia/Tokyo", "LHR": "Europe/London"}
CUR = {"SAN": "USD", "SEA": "USD", "OGG": "USD", "SJC": "USD", "MEX": "MXN", "NRT": "JPY", "LHR": "GBP"}


def _csv(rows, header):
    b = io.StringIO()
    w = csv.writer(b, lineterminator="\n")
    w.writerow(header)
    w.writerows(rows)
    return b.getvalue()


# ----------------------------------------------------------------------------------------------- s2_core
def _claims_data():
    rng = random.Random(20261204)
    rows = []
    origins = list(TZ)
    cid = 1000
    base = datetime(2027, 2, 24, 0, 0, tzinfo=timezone.utc)
    for i in range(34):
        o = rng.choice(origins)
        dep = base + timedelta(hours=rng.randint(0, 24 * 9), minutes=rng.choice([0, 15, 30, 45]))
        ref = f"BK{rng.randint(10000, 99999)}"
        cur = CUR[o]
        amt = {"USD": rng.choice([250, 400, 600, 300]), "MXN": rng.choice([4300, 6900]),
               "JPY": rng.choice([37000, 59000, 89000]), "GBP": rng.choice([200, 320, 480])}[cur]
        status = rng.choices(["approved", "rejected", "pending"], [6, 2, 1])[0]
        upd = dep + timedelta(days=rng.randint(1, 5), hours=rng.randint(0, 20))
        cid += 1
        rows.append([f"CL{cid}", ref, f"PC{rng.randint(100, 899)}", dep.strftime("%Y-%m-%dT%H:%M:%SZ"), o, amt, cur,
                     status, upd.strftime("%Y-%m-%dT%H:%M:%SZ")])
    # hand-made edge rows: month boundary in local time, edits, weekend FX
    edge = [
        # departs 2027-03-01 05:30 UTC from SAN = 2027-02-28 21:30 local (February)
        ["CL2001", "BK70001", "PC310", "2027-03-01T05:30:00Z", "SAN", 400, "USD", "approved", "2027-03-03T10:00:00Z"],
        # departs 2027-02-28 16:00 UTC from NRT = 2027-03-01 01:00 local (March: excluded)
        ["CL2002", "BK70002", "PC802", "2027-02-28T16:00:00Z", "NRT", 59000, "JPY", "approved", "2027-03-02T09:00:00Z"],
        # edited claim: first approved 600, later edit reduces to 300 (latest counts)
        ["CL2003", "BK70003", "PC512", "2027-02-26T18:00:00Z", "SEA", 600, "USD", "approved", "2027-02-27T08:00:00Z"],
        ["CL2004", "BK70003", "PC512", "2027-02-26T18:00:00Z", "SEA", 300, "USD", "approved", "2027-03-01T12:00:00Z"],
        # edited claim: approved, then later rejected (latest counts -> excluded)
        ["CL2005", "BK70005", "PC640", "2027-02-25T16:00:00Z", "SEA", 250, "USD", "approved", "2027-02-26T10:00:00Z"],
        ["CL2006", "BK70005", "PC640", "2027-02-25T16:00:00Z", "SEA", 250, "USD", "rejected", "2027-02-28T10:00:00Z"],
        # GBP claim on a Saturday local date (FX gap -> previous business day's rate)
        ["CL2007", "BK70007", "PC901", "2027-02-27T09:00:00Z", "LHR", 480, "GBP", "approved", "2027-03-01T09:00:00Z"],
        # MXN claim, departure 2027-02-28 05:00 UTC = 2027-02-27 23:00 local (Saturday)
        ["CL2008", "BK70008", "PC720", "2027-02-28T05:00:00Z", "MEX", 6900, "MXN", "approved", "2027-03-02T09:00:00Z"],
    ]
    rows += edge
    rng.shuffle(rows)
    return rows


def _fx_data():
    rows = []
    d = date(2027, 2, 15)
    rates = {"EUR": 1.08, "GBP": 1.27, "JPY": 0.0067, "MXN": 0.058}
    rng = random.Random(7)
    while d <= date(2027, 3, 12):
        if d.weekday() < 5:  # no rates on weekends
            for c, r in rates.items():
                rows.append([d.isoformat(), c, round(r * (1 + rng.uniform(-0.01, 0.01)), 6)])
        d += timedelta(days=1)
    return rows


def _local_date(dep_utc, origin):
    return datetime.strptime(dep_utc, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).astimezone(
        ZoneInfo(TZ[origin])).date()


def claims_reference():
    claims = _claims_data()
    fx = {}
    for d, c, r in _fx_data():
        fx[(d, c)] = r
    latest = {}
    for row in claims:
        ref, upd = row[1], row[8]
        if ref not in latest or upd > latest[ref][8]:
            latest[ref] = row
    total, n = 0.0, 0
    for row in latest.values():
        if row[7] != "approved":
            continue
        ld = _local_date(row[3], row[4])
        if not (ld.year == 2027 and ld.month == 2):
            continue
        amt, cur = float(row[5]), row[6]
        if cur != "USD":
            d = ld
            while (d.isoformat(), cur) not in fx:
                d -= timedelta(days=1)
            amt *= fx[(d.isoformat(), cur)]
        total += amt
        n += 1
    return round(total, 2), n


CLAIMS_DICT = """# Data dictionary: compensation claims extract

claims.csv - one row per version of a claim. A claim is identified by booking_ref; when a claim is edited, a new row is written with a later updated_utc. Only the latest version of each claim (by updated_utc) is in force.
- claim_row_id: id of this row (version)
- booking_ref: the claim's identity
- flight_no
- scheduled_departure_utc: ISO 8601, UTC
- origin: IATA code of the departure airport (time zones: SAN, SEA, SJC America/Los_Angeles; OGG Pacific/Honolulu; MEX America/Mexico_City; NRT Asia/Tokyo; LHR Europe/London)
- amount, currency: the compensation amount in the claim's currency
- status: approved | rejected | pending
- updated_utc: when this version was written

fx.csv - date, currency, usd_per_unit. Daily reference rates; none are published on Saturdays and Sundays. For a date without a rate, use the most recent earlier date that has one.
"""


class ClaimsAnalysis(Task):
    id = "s2_core"
    tier = "core"
    step = 2
    title = "Compensation claims total for February (local dates, edits, FX gaps)"
    tools = [TOOL_DEFS["run_python"]]
    prompt = ("Finance needs two numbers from the claims extract in your workspace (claims.csv, fx.csv; read "
              "data_dictionary.md for the definitions). Consider only claims whose latest version is approved and "
              "whose flight's scheduled departure date, in the local time of the departure airport, is in February "
              "2027.\n\nQ1: How many such claims are there?\nQ2: What is their total amount in USD? Convert each "
              "non-USD amount with the rate for the flight's local departure date (or the most recent earlier rate, as "
              "the dictionary says). Round only the final total to cents.\n\nUse run_python to work with the files. "
              "Call submit_answers once.")
    submit_tool = submit_tool("submit_answers", "Submit Q1 and Q2. Call once.", {
        "Q1_claims": {"type": "integer"}, "Q2_total_usd": {"type": "number"}})

    @property
    def files(self):
        return {"claims.csv": _csv(_claims_data(), ["claim_row_id", "booking_ref", "flight_no",
                                                    "scheduled_departure_utc", "origin", "amount", "currency",
                                                    "status", "updated_utc"]),
                "fx.csv": _csv(_fx_data(), ["date", "currency", "usd_per_unit"]),
                "data_dictionary.md": CLAIMS_DICT}

    def _gold(self):
        total, n = claims_reference()
        return {"Q1_claims": n, "Q2_total_usd": total}

    def grade(self, ws, submission, state=None):
        return field_grade(submission, self._gold(), {"Q2_total_usd": ("num", 0.01)})

    def gold(self):
        return self._gold(), {}

    def wrongs(self):
        g = self._gold()
        return [("off by a claim", dict(g, Q1_claims=g["Q1_claims"] + 1), {}),
                ("total off by 1 USD", dict(g, Q2_total_usd=g["Q2_total_usd"] + 1.0), {})]


# ----------------------------------------------------------------------------------------------- s2_breadth
def _tickets_data():
    rng = random.Random(4242)
    rows = []
    start = datetime(2027, 2, 13, 0, 0, tzinfo=timezone.utc)
    customers = [f"C{n:04d}" for n in rng.sample(range(1, 400), 26)]
    tid = 5000
    for i in range(46):
        tid += 1
        created = start + timedelta(minutes=rng.randint(0, 60 * 24 * 11))
        cust = rng.choice(customers)
        variant = rng.random()
        if variant < 0.15:
            cust = cust.lower()
        elif variant < 0.25:
            cust = cust + " "
        status = rng.choices(["closed", "open", "spam", "merged"], [6, 2, 1, 1])[0]
        merged_into = f"T{tid - rng.randint(1, 5)}" if status == "merged" else ""
        resp = ""
        if rng.random() < 0.85:
            resp_dt = created + timedelta(minutes=rng.randint(3, 600))
            resp = resp_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        rows.append([f"T{tid}", cust, created.strftime("%Y-%m-%dT%H:%M:%SZ"), rng.choice(["email", "chat", "app"]),
                     status, merged_into, resp])
    # boundary rows: created 23:58 UTC on 2027-02-21 (in week) and 00:01 UTC 2027-02-22 (out of week)
    rows.append(["T6001", "C0901", "2027-02-21T23:58:00Z", "chat", "closed", "", "2027-02-22T00:41:00Z"])
    rows.append(["T6002", "C0901", "2027-02-22T00:01:00Z", "chat", "closed", "", "2027-02-22T00:05:00Z"])
    rng.shuffle(rows)
    return rows


def _parse(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")


def tickets_reference():
    rows = _tickets_data()
    mins = []
    for t, cust, created, ch, status, merged, resp in rows:
        c = _parse(created)
        if not (date(2027, 2, 15) <= c.date() <= date(2027, 2, 21)):
            continue
        if status in ("spam", "merged") or not resp:
            continue
        mins.append((_parse(resp) - c).total_seconds() / 60)
    mins.sort()
    n = len(mins)
    med = mins[n // 2] if n % 2 else (mins[n // 2 - 1] + mins[n // 2]) / 2
    counts = {}
    for t, cust, created, ch, status, merged, resp in rows:
        if status == "spam":
            continue
        k = cust.strip().upper()
        counts[k] = counts.get(k, 0) + 1
    repeat = sum(1 for v in counts.values() if v >= 2)
    return med, repeat


TICKETS_DICT = """# Data dictionary: support tickets extract

tickets.csv - one row per ticket.
- ticket_id
- customer_id: customer identifier. It is case-insensitive, and some rows carry stray spaces: C0042, c0042 and "C0042 " are the same customer.
- created_utc, first_response_utc: ISO 8601, UTC. first_response_utc is empty if nobody has replied yet.
- channel: email | chat | app
- status: open | closed | spam | merged. A merged ticket was folded into the ticket in merged_into, but it was a real contact from the customer.
"""


class TicketsAnalysis(Task):
    id = "s2_breadth"
    tier = "breadth"
    step = 2
    title = "Support tickets: median first response and repeat contacts"
    tools = [TOOL_DEFS["run_python"]]
    prompt = ("Customer Operations wants two numbers from tickets.csv in your workspace (read data_dictionary.md "
              "first).\n\nQ1: For tickets created from 2027-02-15 to 2027-02-21 inclusive (UTC dates), excluding "
              "spam and merged tickets and tickets with no first response, what is the median time from creation to "
              "first response, in minutes?\nQ2: How many distinct customers have two or more tickets in the whole "
              "file, counting every ticket except spam (merged tickets count)?\n\nUse run_python. Call submit_answers "
              "once.")
    submit_tool = submit_tool("submit_answers", "Submit Q1 and Q2. Call once.", {
        "Q1_median_minutes": {"type": "number"}, "Q2_repeat_customers": {"type": "integer"}})

    @property
    def files(self):
        return {"tickets.csv": _csv(_tickets_data(), ["ticket_id", "customer_id", "created_utc", "channel", "status",
                                                      "merged_into", "first_response_utc"]),
                "data_dictionary.md": TICKETS_DICT}

    def _gold(self):
        med, rep = tickets_reference()
        return {"Q1_median_minutes": med, "Q2_repeat_customers": rep}

    def grade(self, ws, submission, state=None):
        return field_grade(submission, self._gold(), {"Q1_median_minutes": ("num", 0.01)})

    def gold(self):
        return self._gold(), {}

    def wrongs(self):
        g = self._gold()
        return [("ids not normalised", dict(g, Q2_repeat_customers=g["Q2_repeat_customers"] - 1), {})]


TASKS = [ClaimsAnalysis(), TicketsAnalysis()]
