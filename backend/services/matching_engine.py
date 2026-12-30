# backend/services/matching_engine.py

def match_sellers_buyers(sellers, buyers, safety_factor=0.75):
    """
    Matches surplus producers with deficit consumers.

    This is a planning-level matching engine, not real trading.
    Each buyer's remaining demand is tracked across sellers, so no buyer
    is allocated more energy than it actually needs.
    """

    # Remaining demand per buyer (kWh), largest deficit first
    remaining = {b["building_id"]: abs(b["surplus_kwh"]) for b in buyers}
    buyer_order = sorted(buyers, key=lambda b: b["surplus_kwh"])

    matches = []

    # Largest sellers first
    for seller in sorted(sellers, key=lambda s: -s["surplus_kwh"]):
        available = seller["surplus_kwh"] * safety_factor

        for buyer in buyer_order:
            if available <= 0:
                break

            demand = remaining[buyer["building_id"]]
            if demand <= 0:
                continue

            transfer = min(available, demand)

            matches.append({
                "from": seller["building_id"],
                "to": buyer["building_id"],
                "energy_kwh": round(transfer, 2)
            })

            available -= transfer
            remaining[buyer["building_id"]] -= transfer

    return matches
