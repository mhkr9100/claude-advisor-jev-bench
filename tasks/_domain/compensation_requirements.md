# Disruption compensation — approved requirements (v1.0)

Owner: Customer Operations, Pelican Coast Airlines (fictional). Status: APPROVED.
Scope: one disrupted flight segment for one passenger. The support assistant uses
these rules to tell a passenger what they are entitled to.

## Inputs

| Field | Type | Notes |
|---|---|---|
| `is_cancelled` | boolean | true if the flight was cancelled |
| `arrival_delay_minutes` | integer ≥ 0 | delay at the final destination; used only when the flight was **not** cancelled |
| `notice_days` | integer ≥ 0 | whole days of notice the passenger received before scheduled departure; used only for **cancelled** flights (0 = cancelled on the day of departure) |
| `rebooked_arrival_delay_minutes` | integer ≥ 0 | how late the replacement flight arrives versus the original scheduled arrival; used only for **cancelled** flights |
| `cause` | one of `technical`, `crew`, `weather`, `air_traffic_control`, `security`, `strike_staff`, `strike_external` | `strike_staff` = strike by Pelican Coast's own staff; `strike_external` = strike by third parties (airport, air-traffic control) |
| `distance_km` | integer ≥ 1 | great-circle distance of the segment |
| `fare_family` | one of `basic`, `standard`, `flex`, `business` | |
| `loyalty_tier` | one of `none`, `silver`, `gold` | |
| `booking_channel` | one of `direct`, `agency` | |

## Outputs

`cash_compensation_usd` (integer), `goodwill_voucher_usd` (integer), `meal_voucher` (boolean), `auto_rebook` (boolean).

## Rules

**CMP-1 Extraordinary circumstances.** `weather`, `air_traffic_control`, `security` and
`strike_external` are extraordinary circumstances: no cash compensation is paid for them.
All other causes (`technical`, `crew`, `strike_staff`) are within the airline's control.

**CMP-2 Delay eligibility.** A flight that was not cancelled is eligible for cash compensation
when the arrival delay is at least 180 minutes.

**CMP-3 Cancellation eligibility.** A cancelled flight is eligible for cash compensation as follows:
- notice of 14 days or more: not eligible;
- notice of 7 to 13 days: eligible only if the replacement flight arrives at least 120 minutes late;
- notice of fewer than 7 days: eligible only if the replacement flight arrives at least 60 minutes late.

**CMP-4 Amounts.** An eligible passenger whose disruption is not extraordinary receives, by distance:
- up to and including 1,500 km: USD 250;
- more than 1,500 km and up to and including 3,500 km: USD 400;
- more than 3,500 km: USD 600.

**CMP-5 Long-haul reduction.** For segments of more than 3,500 km, the amount is reduced to
USD 300 when the relevant delay is less than 240 minutes. The relevant delay is the arrival delay
for flights that were not cancelled, and the replacement flight's arrival delay for cancelled flights.

**CMP-6 Goodwill voucher.** A passenger who receives no cash compensation but was disrupted gets a
goodwill voucher: USD 100 for `gold` members, USD 50 for everyone else. "Disrupted" means an arrival
delay of at least 120 minutes (flight not cancelled), or a cancellation with fewer than 14 days' notice.
Passengers on the `basic` fare family never receive a goodwill voucher.

**CMP-7 Meal voucher.** A meal voucher is issued when the arrival delay is at least 120 minutes
(flight not cancelled), or when the flight was cancelled on the day of departure (`notice_days` = 0).

**CMP-8 Automatic rebooking.** The assistant rebooks the passenger automatically when the flight was
cancelled or the arrival delay is at least 180 minutes — but never for the `basic` fare family and
never for bookings made through an `agency`.

**CMP-9 Independence.** Loyalty tier affects only the goodwill voucher amount. Booking channel affects
only automatic rebooking.
