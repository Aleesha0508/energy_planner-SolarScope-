# backend/routes/p2p.py

from flask import Blueprint, jsonify
from backend.database.storage import load_data
from backend.services.matching_engine import match_sellers_buyers
from backend.services.pricing_engine import estimate_price_per_kwh, value_energy_trade
from backend.services.tariff import grid_rate

p2p_bp = Blueprint("p2p", __name__)


def latest_per_building(records):
    """Keep only the most recent record for each building."""
    latest = {}
    for r in records:  # records are appended in time order
        latest[r["building_id"]] = r
    return list(latest.values())


@p2p_bp.route("/p2p-plan", methods=["GET"])
def p2p_plan():
    """
    Generates a simple P2P energy allocation plan with an estimated value.
    """

    data = latest_per_building(load_data())

    sellers = [r for r in data if r["surplus_kwh"] > 0]
    buyers = [r for r in data if r["surplus_kwh"] < 0]

    total_surplus = sum(s["surplus_kwh"] for s in sellers)
    total_deficit = sum(abs(b["surplus_kwh"]) for b in buyers)

    # Plenty of surplus relative to demand -> cheaper energy
    if total_deficit == 0 or total_surplus > 1.5 * total_deficit:
        level = "high"
    elif total_surplus < 0.5 * total_deficit:
        level = "low"
    else:
        level = "medium"
    price = estimate_price_per_kwh(surplus_level=level)

    plans = match_sellers_buyers(sellers, buyers)
    # Own panels cover part of a home's use, so only the shortfall comes from the grid.
    from_grid = {b["building_id"]: -b["surplus_kwh"] for b in buyers}
    for p in plans:
        # A buyer never pays more than the grid would charge.
        grid = grid_rate(from_grid[p["to"]])
        p["price_per_kwh"] = min(price, grid)
        p["grid_rate"] = grid
        p["value_inr"] = value_energy_trade(p["energy_kwh"], p["price_per_kwh"])
        p["saving_inr"] = value_energy_trade(p["energy_kwh"], grid - p["price_per_kwh"])

    return jsonify(plans)
