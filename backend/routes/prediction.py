# backend/routes/prediction.py

from flask import Blueprint, request, jsonify
import math
import uuid
import cv2
import numpy as np

from ml.panel_outline import PhotoError, outline_panels
from ml.energy_estimation import SUNLIGHT, WHOLE_YEAR, estimate_energy_generation
from ml.consumption_model import estimate_consumption
from backend.database.storage import save_record
from backend.services.tariff import DAYS_PER_MONTH

prediction_bp = Blueprint("prediction", __name__)


@prediction_bp.route("/cities", methods=["GET"])
def cities():
    """Cities with sunlight data, for the form."""
    return jsonify(sorted(SUNLIGHT))


@prediction_bp.route("/predict", methods=["POST"])
def predict():
    """
    Input:
    - image file
    - metadata (JSON)
    """

    # --- Load image ---
    if "image" not in request.files:
        return jsonify({"error": "No image uploaded (form field 'image')"}), 400

    img_bytes = request.files["image"].read()
    if not img_bytes:
        return jsonify({"error": "The image file is empty"}), 400
    img_array = np.frombuffer(img_bytes, np.uint8)
    image = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
    if image is None:
        return jsonify({"error": "Could not decode image"}), 400

    # --- Metadata ---
    meta = request.form
    building_id = meta.get("building_id") or f"B-{uuid.uuid4().hex[:6]}"

    try:
        occupants = int(meta.get("occupants") or 4)
        area = float(meta.get("area_sq_m") or 100)
        month = int(meta.get("month") or WHOLE_YEAR)
        bill_units = float(meta["bill_units"]) if meta.get("bill_units") else None
        bill_months = int(meta.get("bill_months") or 2)
        photo_width = float(meta.get("photo_width_m") or 0)
        # Optional correction by the user. It wins over the measured area.
        typed_area = float(meta["panel_area_sq_m"]) if meta.get("panel_area_sq_m") else None
    except ValueError:
        return jsonify({"error": "Photo width, occupants, areas, month and bill units must be numbers"}), 400

    numbers = (occupants, area, bill_units or 0, photo_width, typed_area or 0)
    if not all(math.isfinite(n) and n >= 0 for n in numbers):
        return jsonify({"error": "Photo width, occupants, areas and bill units cannot be negative"}), 400
    if occupants > 10_000 or max(area, typed_area or 0) > 1_000_000 or (bill_units or 0) > 10_000_000:
        return jsonify({"error": "Occupants, area or bill units are too large. Check for extra digits"}), 400
    city = meta.get("city") or "Chennai"
    if city not in SUNLIGHT:
        return jsonify({"error": f"No sunlight data for {city}"}), 400
    if not 1 <= month <= WHOLE_YEAR or bill_months not in (1, 2):
        return jsonify({"error": "Choose a month from the list, and a bill of 1 or 2 months"}), 400
    if photo_width == 0:
        return jsonify({"error": "Enter how many metres wide the photo is on the ground"}), 400

    # --- Outline the panels and measure them ---
    try:
        found = outline_panels(image, photo_width)
    except PhotoError as e:
        return jsonify({"error": str(e)}), 400

    if typed_area is not None:
        panel_area, area_source = typed_area, "typed"
    else:
        panel_area = found["area_m2"] if found["status"] == "found" else 0
        area_source = "measured"

    low, generation, high = estimate_energy_generation(panel_area, city, month)

    # --- Consumption ---
    if bill_units is not None:
        consumption, use_source = round(bill_units / (bill_months * DAYS_PER_MONTH), 2), "bill"
    else:
        use_source = "guess"
        consumption = estimate_consumption(
            building_type=meta.get("building_type", "residential"),
            occupants=occupants,
            appliance_level=meta.get("appliance_level", "medium"),
            area_sq_m=area
        )

    surplus = round(generation - consumption, 2)

    result = {
        "building_id": building_id,
        "solar_present": panel_area > 0,
        "status": found["status"],
        "area_source": area_source,
        "panel_area_sq_m": panel_area,
        "generation_kwh": generation,
        "generation_range_kwh": [low, high],
        "city": city,
        "month": month,
        "consumption_kwh": consumption,
        "consumption_source": use_source,
        "surplus_kwh": surplus
    }

    save_record(result)

    # The outlines are only for display, so they are not stored.
    return jsonify({**result, "outlines": found["outlines"], "outlined_area_sq_m": found["area_m2"]})
