"""
Compare measured panel areas with hand-traced ones, on photos neither model was trained on.

1. Download PV01.zip (108 MB) from https://zenodo.org/records/5171712 and unzip it.
2. Run:  python -m ml.evaluate_area path/to/PV01/PV01_Rooftop_Brick
"""
import sys
from collections import Counter
from pathlib import Path

import cv2
import numpy as np

from ml.panel_outline import M_PER_PX, MIN_AREA_M2, outline_panels


def main(folder):
    status, errors, measured, traced = Counter(), [], 0, 0
    for label in sorted(Path(folder).rglob("*_label.bmp")):
        true = np.count_nonzero(cv2.imread(str(label), cv2.IMREAD_UNCHANGED)) * M_PER_PX ** 2
        if true < MIN_AREA_M2:  # too small for the app to count
            continue
        photo = cv2.imread(str(label).replace("_label", ""))
        result = outline_panels(photo, photo.shape[1] * M_PER_PX)
        status[result["status"]] += 1
        if result["status"] == "found":
            errors.append(result["area_m2"] / true - 1)
            measured, traced = measured + result["area_m2"], traced + true
    if not errors:
        sys.exit("No panels found. Is this the unzipped PV01 folder?")
    print(f"Photos with panels: {sum(status.values())}, {dict(status)}")
    print(f"Typical area error: {np.median(np.abs(errors)):.0%}, all photos together: {measured / traced - 1:+.0%}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
