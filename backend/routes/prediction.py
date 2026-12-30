# backend/routes/prediction.py

from flask import Blueprint, request, jsonify
import uuid
import cv2
import numpy as np

from ml.predict_solar import is_solar_present
from ml.energy_estimation import estimate_energy_generation
from ml.consumption_model import estimate_consumption
from backend.database.storage import save_record

prediction_bp = Blueprint("prediction", __name__)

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
        sun_hours = float(meta.get("avg_sun_hours") or 5)
        # Panel area is not measured from the photo. 20 m² is an assumed default.
        typed_panel_area = float(meta.get("panel_area_sq_m") or 20)
    except ValueError:
        return jsonify({"error": "Occupants, areas and sun hours must be numbers"}), 400

    # --- CNN: solar presence ---
    solar_present, confidence = is_solar_present(image)

    panel_area = 0
    generation = 0

    if solar_present:
        panel_area = typed_panel_area

        generation = estimate_energy_generation(
            panel_area_sq_m=panel_area,
            avg_sun_hours=sun_hours
        )

    # --- Consumption ---
    consumption = estimate_consumption(
        building_type=meta.get("building_type", "residential"),
        occupants=occupants,
        appliance_level=meta.get("appliance_level", "medium"),
        area_sq_m=area
    )

    surplus = round(generation - consumption, 2)

    result = {
        "building_id": building_id,
        "solar_present": bool(solar_present),
        "confidence": round(confidence, 3),
        "panel_area_sq_m": panel_area,
        "generation_kwh": generation,
        "consumption_kwh": consumption,
        "surplus_kwh": surplus
    }

    save_record(result)

    return jsonify(result)
