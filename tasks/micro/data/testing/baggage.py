"""Checked-baggage fees for Pelican Coast Airlines (fictional). Implements BAG-1 .. BAG-5."""

FREE = {("economy", "basic"): 0, ("economy", "standard"): 1, ("economy", "flex"): 1}
PAID_BAG_PRICES = (35, 45)
FURTHER_BAG_PRICE = 100
OVERWEIGHT_KG = 23
MAX_KG = 32
OVERWEIGHT_FEE = 75


def allowance(cabin, fare, tier, international):
    """Free checked bags for one passenger (BAG-1, BAG-2)."""
    n = 2 if cabin == "business" else FREE[(cabin, fare)]
    if tier == "gold" or (tier == "silver" and international):
        n += 1
    return n


def bag_fee(cabin, fare, tier, international, bags_kg, military=False):
    """Fee for one passenger and direction. Returns {"refused_bags": int, "fee_usd": int}."""
    accepted = [w for w in bags_kg if w <= MAX_KG]
    refused = len(bags_kg) - len(accepted)
    paid = max(0, len(accepted) - allowance(cabin, fare, tier, international))
    fee = 0
    for i in range(paid):
        fee += PAID_BAG_PRICES[i] if i < len(PAID_BAG_PRICES) else FURTHER_BAG_PRICE
    if cabin != "business":
        fee += OVERWEIGHT_FEE * sum(1 for w in accepted if w > OVERWEIGHT_KG)
    if military:
        fee = 0
    return {"refused_bags": refused, "fee_usd": fee}
