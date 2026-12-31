# backend/routes/surplus.py

from flask import Blueprint, jsonify
from backend.database.storage import load_data, clear_data
from backend.routes.p2p import latest_per_building

surplus_bp = Blueprint("surplus", __name__)

@surplus_bp.route("/surplus", methods=["GET"])
def get_surplus_list():
    """
    Returns all buildings classified as sellers, buyers or balanced.
    """

    data = latest_per_building(load_data())

    sellers = []
    buyers = []
    balanced = []

    for record in data:
        if record["surplus_kwh"] > 0:
            sellers.append(record)
        elif record["surplus_kwh"] < 0:
            buyers.append(record)
        else:
            balanced.append(record)

    return jsonify({
        "sellers": sellers,
        "buyers": buyers,
        "balanced": balanced
    })


@surplus_bp.route("/reset", methods=["POST"])
def reset_data():
    """
    Clears all stored buildings so a new demo can start from scratch.
    """
    clear_data()
    return jsonify({"status": "cleared"})
