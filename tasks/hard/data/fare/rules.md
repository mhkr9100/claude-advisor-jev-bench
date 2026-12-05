# Fare quotes - approved rules (docs/fare_rules.md)

- FQ-1 Base fare per passenger comes from BASE_FARES_USD by fare family. A passenger's age is counted in whole years on the departure date. Adults (12 and over) pay the full base fare; children (2 to 11) pay 75% of it; infants (under 2) pay 10% of it and do not occupy a seat.
- FQ-2 Promo code SPRING10 takes 10% off adult base fares only (never children's or infants'), and only when the booking is made at least 21 days before departure (booking date counts as day 0; 21 days or more qualifies).
- FQ-3 Group discount: when the booking has 10 or more passengers who are not infants, every passenger's base fare gets 5% off, applied after any promo.
- FQ-4 Taxes: every passenger except infants pays a segment tax of USD 5.60 per flight segment. Every passenger, infants included, pays a ticket tax of 7.5% of their base fare after discounts.
- FQ-5 Money: add all amounts unrounded in USD, convert the total once with the given rate (units of the quote currency per USD), and round only that final total, half up: to 2 decimals, except JPY, which has 0 decimals.
- FQ-6 quote() returns {"currency": str, "total": number, "seats": int}, where seats is the number of passengers who are not infants.
