"""
CNN inference: is there a solar panel in this roof photo?

The model expects a close-up from above (about 15 to 40 m across) in which a
person could see the panels. Results mean "likely solar", not certainty.
"""
import hashlib
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import tensorflow as tf

IMG_SIZE = 224
MODEL_DIR = Path(__file__).resolve().parent / "model"
MODEL_PATH = MODEL_DIR / "Solar_CNN.h5"
METRICS_PATH = MODEL_DIR / "model_metrics.json"

# The training scripts save the threshold and the model's fingerprint together.
# The model is not in git, so check that this copy is the one the threshold is for.
_metrics = json.loads(METRICS_PATH.read_text())
if hashlib.sha256(MODEL_PATH.read_bytes()).hexdigest() != _metrics["model_sha256"]:
    raise RuntimeError(f"{MODEL_PATH} does not match model_metrics.json. Get the matching model or retrain it.")
DEFAULT_THRESHOLD = _metrics["threshold"]

model = tf.keras.models.load_model(str(MODEL_PATH), compile=False)
print("Solar CNN model loaded")


def preprocess_array(bgr_image):
    """OpenCV (BGR) image -> model input. The model rescales [0, 1] to [-1, 1] itself."""
    if bgr_image is None:
        raise ValueError("Image could not be decoded")

    img = cv2.cvtColor(bgr_image, cv2.COLOR_BGR2RGB)

    # Cut wide or tall screenshots to the centre square instead of squashing them.
    h, w = img.shape[:2]
    s = min(h, w)
    y, x = (h - s) // 2, (w - s) // 2
    img = img[y:y + s, x:x + s]

    # INTER_AREA keeps thin panel edges when shrinking a large photo.
    interpolation = cv2.INTER_AREA if s > IMG_SIZE else cv2.INTER_LINEAR
    img = cv2.resize(img, (IMG_SIZE, IMG_SIZE), interpolation=interpolation)
    return np.expand_dims(img.astype("float32") / 255.0, axis=0)


def is_solar_present(bgr_image, threshold=DEFAULT_THRESHOLD):
    """
    Used by the backend. Takes a decoded OpenCV image (BGR array).
    Returns (solar_present: bool, probability of solar: float).
    """
    prob = float(model.predict(preprocess_array(bgr_image), verbose=0)[0][0])
    return prob >= threshold, prob


def predict_solar(image_path, threshold=DEFAULT_THRESHOLD):
    """Same check for an image file."""
    img = cv2.imread(str(image_path))
    if img is None:
        raise ValueError(f"Could not read image: {image_path}")
    present, prob = is_solar_present(img, threshold)
    return {"label": "solar_present" if present else "no_solar", "confidence": prob}


if __name__ == "__main__":
    # python -m ml.predict_solar photo1.png photo2.png
    for path in sys.argv[1:]:
        r = predict_solar(path)
        print(f"{path}: {r['label']} ({r['confidence']:.3f})")
