"""
Measure the detector on ml/test_photos.   Run:  python -m ml.evaluate
"""
import csv
from collections import Counter
from pathlib import Path

import cv2

from ml.panel_outline import outline_panels
from ml.predict_solar import is_solar_present

PHOTOS = Path(__file__).resolve().parent / "test_photos"


def main():
    both, classifier, total = Counter(), Counter(), Counter()
    with open(PHOTOS / "labels.txt") as f:
        for row in csv.DictReader(f):
            img, solar = cv2.imread(str(PHOTOS / row["photo"])), row["has_panels"] == "1"
            total[solar] += 1
            both[solar, outline_panels(img, 28)["status"]] += 1
            classifier[solar] += is_solar_present(img)[0]
    print(f"{total[True]} photos with panels, {total[False]} without")
    print(f"Classifier alone:  found {classifier[True]}, false alarms {classifier[False]}")
    print(f"Both must agree:   found {both[True, 'found']}, false alarms {both[False, 'found']}")
    print(f"Shown as not sure: {both[True, 'unsure']} with panels, {both[False, 'unsure']} without")


if __name__ == "__main__":
    main()
