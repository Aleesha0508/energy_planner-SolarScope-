"""
Outline solar panels in a roof photo and measure their area.

Two models have to agree. The outline model proposes patches, and the classifier
in predict_solar.py checks a 28 m square around each one. On Indian roofs neither
is reliable alone: see ml/model/model_metrics.md.

The outline model is DeepLabV3-ResNet101 trained on BDAPPV by Gabriel Kasmi
(https://huggingface.co/gabrielkasmi/bdappv-models, CC BY 4.0, trained on
imagery marked non-commercial). It learned from photos at 10 cm per pixel, so
every photo is resized to that scale first. That is why the real width of the
photo is required: without it, both the outline and the area would be guesses.
"""
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort

from ml.predict_solar import is_solar_present

MODEL_PATH = Path(__file__).resolve().parent / "model" / "panel_outline.onnx"

M_PER_PX = 0.10
MIN_SIDE_M, MAX_SIDE_M = 8, 100
MAX_SOURCE_M_PER_PX = 0.20  # coarser photos do not show single panels

PIXEL_THRESHOLD = 0.5
MIN_PATCH_M2 = 1.0    # smaller specks are ignored; one panel is about 1.7 m2
MIN_AREA_M2 = 3.0     # less than this in the whole photo is not counted
CHECK_M = 28          # size of the square the classifier looks at

MEAN = np.array([0.485, 0.456, 0.406], "float32")
STD = np.array([0.229, 0.224, 0.225], "float32")


class PhotoError(ValueError):
    """The photo cannot give a trustworthy result. The message is for the user."""


@lru_cache(maxsize=1)
def _session():
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"{MODEL_PATH} is missing. Run: python ml/export_outline_model.py")
    return ort.InferenceSession(str(MODEL_PATH), providers=["CPUExecutionProvider"])


def panel_probability(bgr):
    """Probability of 'panel' for each pixel of a photo already at 10 cm per pixel."""
    x = (bgr[:, :, ::-1].astype("float32") / 255 - MEAN) / STD
    return _session().run(None, {"image": x.transpose(2, 0, 1)[None]})[0][0, 0]


def check_scale(bgr, width_m):
    h, w = bgr.shape[:2]
    height_m = width_m * h / w
    if min(width_m, height_m) < MIN_SIDE_M:
        raise PhotoError(f"Both sides of the photo should cover at least {MIN_SIDE_M} m. Check the width you entered.")
    if max(width_m, height_m) > MAX_SIDE_M:
        raise PhotoError(f"The photo covers more than {MAX_SIDE_M} m. Crop it to one or two roofs.")
    if width_m / w > MAX_SOURCE_M_PER_PX:
        raise PhotoError("The photo is too blurry to see panels at this width. Use a closer or sharper photo.")
    return height_m


def _classifier_agrees(img, cx, cy):
    """Ask the classifier about the square around (cx, cy), kept inside the photo."""
    h, w = img.shape[:2]
    side = min(round(CHECK_M / M_PER_PX), h, w)
    x = min(max(int(cx - side / 2), 0), w - side)
    y = min(max(int(cy - side / 2), 0), h - side)
    return is_solar_present(img[y:y + side, x:x + side])[0]


def _classifier_sees_panels(img):
    """Check the whole photo, one square at a time."""
    h, w = img.shape[:2]
    side = min(round(CHECK_M / M_PER_PX), h, w)
    centres = [np.linspace(side / 2, n - side / 2, int(np.ceil(n / side))) for n in (w, h)]
    return any(_classifier_agrees(img, cx, cy) for cy in centres[1] for cx in centres[0])


def _outlines(mask):
    size = np.array(mask.shape[::-1])
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    return [(cv2.approxPolyDP(c, 1.0, True)[:, 0] / size).round(4).tolist() for c in contours if len(c) >= 3]


def outline_panels(bgr, width_m):
    """
    status:   "found"  both models agree
              "unsure" only one of them sees panels, so nothing is counted
              "none"   neither does
    area_m2:  outlined area as seen from above. For "unsure" it is only a suggestion.
    outlines: lists of [x, y] points from 0 to 1.
    """
    height_m = check_scale(bgr, width_m)
    size = (round(width_m / M_PER_PX), round(height_m / M_PER_PX))
    shrinking = size[0] < bgr.shape[1]
    img = cv2.resize(bgr, size, interpolation=cv2.INTER_AREA if shrinking else cv2.INTER_CUBIC)

    mask = (panel_probability(img) > PIXEL_THRESHOLD).astype("uint8")
    count, labels, stats, centres = cv2.connectedComponentsWithStats(mask, connectivity=8)
    patches = [i for i in range(1, count) if stats[i, cv2.CC_STAT_AREA] * M_PER_PX ** 2 >= MIN_PATCH_M2]
    agreed = [i for i in patches if _classifier_agrees(img, *centres[i])]

    def result(status, chosen):
        chosen_mask = np.isin(labels, chosen).astype("uint8")
        area = float(chosen_mask.sum()) * M_PER_PX ** 2
        return {"status": status, "area_m2": round(area, 1), "outlines": _outlines(chosen_mask)}

    found = result("found", agreed)
    if found["area_m2"] >= MIN_AREA_M2:
        return found
    proposed = result("unsure", patches)
    if proposed["area_m2"] >= MIN_AREA_M2 or _classifier_sees_panels(img):
        return proposed
    return result("none", [])
