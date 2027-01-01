"""
Checks the energy, pricing and matching sums, the two-model rule and the API.
Run from the project folder:  python -m unittest discover tests

The two models are replaced by stand-ins, so no model files are needed.
Real detection accuracy is measured separately by ml/evaluate.py.
"""
import io
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

import cv2
import numpy as np

# The real module loads TensorFlow and the model file as soon as it is imported.
sys.modules["ml.predict_solar"] = types.SimpleNamespace(is_solar_present=lambda img: (False, 0.0))

from backend.app import create_app
from backend.database import storage
from backend.services.matching_engine import match_sellers_buyers
from backend.services.tariff import grid_rate
from ml import panel_outline
from ml.consumption_model import estimate_consumption
from ml.energy_estimation import SUNLIGHT, estimate_energy_generation


def models(panels=(), classifier=False):
    """Stand-ins: the outliner marks these (x, y, width, height) boxes, in pixels of 10 cm."""
    def outliner(img):
        prob = np.zeros(img.shape[:2], "float32")
        for x, y, w, h in panels:
            prob[y:y + h, x:x + w] = 1
        return prob
    return mock.patch.multiple(panel_outline, panel_probability=outliner,
                               is_solar_present=lambda img: (classifier, 0.0))


PANEL_20_M2 = (100, 100, 50, 40)  # 5 m x 4 m


class Energy(unittest.TestCase):
    def test_generation(self):
        # 35.8 m2 x 5.22 kWh of sunlight x 18% x 85%
        low, typical, high = estimate_energy_generation(35.8, "Chennai")
        self.assertAlmostEqual(typical, 28.59, places=2)
        self.assertTrue(low < typical < high)

    def test_month_picks_the_right_sunlight(self):
        self.assertAlmostEqual(estimate_energy_generation(10, "Chennai", 1)[1], 10 * 4.98 * 0.153, places=2)
        self.assertAlmostEqual(estimate_energy_generation(10, "Chennai", 12)[1], 10 * 4.18 * 0.153, places=2)

    def test_every_city_has_twelve_months_and_a_year(self):
        for city, values in SUNLIGHT.items():
            with self.subTest(city):
                self.assertEqual(len(values), 13)
                self.assertAlmostEqual(sum(values[:12]) / 12, values[12], delta=0.05)

    def test_guessed_use(self):
        self.assertEqual(estimate_consumption("residential", 4, "medium", 100), 13)


class Prices(unittest.TestCase):
    def test_slab_edges(self):
        for units, rate in [(0, 5.10), (400, 5.10), (401, 6.90), (500, 6.90), (501, 9.10), (600, 9.10),
                            (601, 10.30), (800, 10.30), (801, 11.45), (1000, 11.45), (1001, 12.60)]:
            with self.subTest(units=units):
                daily = round(units / (2 * 365 / 12), 2)  # stored the way the API stores it
                self.assertEqual(grid_rate(daily), rate)


class Matching(unittest.TestCase):
    def test_limits(self):
        sellers = [{"building_id": "S1", "surplus_kwh": 20}, {"building_id": "S2", "surplus_kwh": 8}]
        buyers = [{"building_id": "B1", "surplus_kwh": -12}, {"building_id": "B2", "surplus_kwh": -5}]
        trades = match_sellers_buyers(sellers, buyers)

        def total(side, name):
            return sum(t["energy_kwh"] for t in trades if t[side] == name)
        # Everyone's need is met, and nobody sells more than 75% of their surplus.
        self.assertAlmostEqual(total("to", "B1"), 12)
        self.assertAlmostEqual(total("to", "B2"), 5)
        self.assertLessEqual(total("from", "S1"), 15)
        self.assertLessEqual(total("from", "S2"), 6)

    def test_shortage_shares_exactly_75_percent(self):
        trades = match_sellers_buyers([{"building_id": "S", "surplus_kwh": 10}], [{"building_id": "B", "surplus_kwh": -50}])
        self.assertEqual(trades, [{"from": "S", "to": "B", "energy_kwh": 7.5}])


class TwoModelRule(unittest.TestCase):
    photo = np.zeros((280, 280, 3), "uint8")  # 28 m at 10 cm per pixel

    def outline(self, **kw):
        with models(**kw):
            return panel_outline.outline_panels(self.photo, 28)

    def test_both_agree(self):
        found = self.outline(panels=[PANEL_20_M2], classifier=True)
        self.assertEqual((found["status"], found["area_m2"], len(found["outlines"])), ("found", 20.0, 1))

    def test_only_one_sees_panels(self):
        self.assertEqual(self.outline(panels=[PANEL_20_M2], classifier=False)["status"], "unsure")
        self.assertEqual(self.outline(panels=[], classifier=True)["status"], "unsure")

    def test_neither(self):
        self.assertEqual(self.outline()["status"], "none")

    def test_specks_are_ignored(self):
        self.assertEqual(self.outline(panels=[(10, 10, 5, 5)])["status"], "none")

    def test_area_follows_the_photo_scale(self):
        # The same share of a photo twice as wide is four times the area.
        with models(panels=[(200, 200, 100, 80)], classifier=True):
            self.assertEqual(panel_outline.outline_panels(self.photo, 56)["area_m2"], 80.0)

    def test_impossible_scales_are_refused(self):
        for width in (5, 150):
            with self.subTest(width), models(), self.assertRaises(panel_outline.PhotoError):
                panel_outline.outline_panels(self.photo, width)


class Api(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name) / "buildings.json"
        # Never touch the real saved buildings.
        patch = mock.patch.object(storage, "DATA_PATH", self.file)
        patch.start()
        self.addCleanup(patch.stop)
        self.client = create_app().test_client()

    def predict(self, name="A", panels=(), classifier=False, **fields):
        photo = cv2.imencode(".png", np.zeros((280, 280, 3), "uint8"))[1].tobytes()
        form = {"image": (io.BytesIO(photo), "roof.png"), "building_id": name, "photo_width_m": "28", **fields}
        with models(panels, classifier):
            return self.client.post("/api/predict", data=form)

    def test_seller_and_buyer_trade(self):
        seller = self.predict("A", [PANEL_20_M2], True, bill_units="100").json
        self.predict("B", bill_units="700")
        self.assertEqual(seller["generation_kwh"], 15.97)  # 20 x 5.22 x 0.153
        self.assertEqual(seller["surplus_kwh"], 14.33)     # minus 100 units over two months
        trade, = self.client.get("/api/p2p-plan").json
        self.assertEqual((trade["from"], trade["to"], trade["energy_kwh"]), ("A", "B", 10.75))
        self.assertEqual(trade["grid_rate"], 10.30)
        self.assertLessEqual(trade["price_per_kwh"], trade["grid_rate"])

    def test_nothing_is_counted_when_the_models_disagree(self):
        result = self.predict(panels=[PANEL_20_M2], classifier=False).json
        self.assertEqual((result["status"], result["panel_area_sq_m"], result["generation_kwh"]), ("unsure", 0, 0))

    def test_typed_area_wins(self):
        result = self.predict(panels=[PANEL_20_M2], classifier=True, panel_area_sq_m="30").json
        self.assertEqual((result["panel_area_sq_m"], result["area_source"]), (30, "typed"))

    def test_analyzing_again_replaces_the_building(self):
        self.predict("A")
        self.predict("A")
        self.assertEqual(len(self.client.get("/api/surplus").json["buyers"]), 1)

    def test_bad_input_is_refused_and_not_saved(self):
        for fields in ({"photo_width_m": ""}, {"photo_width_m": "abc"}, {"photo_width_m": "nan"}, {"photo_width_m": "3"},
                       {"occupants": "-1"}, {"month": "14"}, {"city": "Atlantis"}, {"bill_months": "3"}):
            with self.subTest(fields):
                answer = self.predict(**fields)
                self.assertEqual(answer.status_code, 400)
                self.assertTrue(answer.json["error"])
        for image in (b"", b"not a picture"):
            with self.subTest(image):
                form = {"image": (io.BytesIO(image), "roof.png"), "photo_width_m": "28"}
                self.assertEqual(self.client.post("/api/predict", data=form).status_code, 400)
        self.assertFalse(self.file.exists())

    def test_other_websites_cannot_reset_the_data(self):
        self.predict("A")
        before = self.file.read_text()
        answer = self.client.post("/api/reset", headers={"Origin": "https://example.com"})
        self.assertEqual(answer.status_code, 403)
        self.assertEqual(self.file.read_text(), before)
        self.assertEqual(self.client.post("/api/reset", headers={"Origin": "http://localhost:3000"}).status_code, 200)
        self.assertEqual(json.loads(self.file.read_text()), [])

    def test_damaged_file_is_not_overwritten(self):
        self.file.write_text('[{"building_id": "A"')
        with self.assertLogs("backend.app", "ERROR"):
            self.assertEqual(self.predict("B").status_code, 500)
        self.assertEqual(self.file.read_text(), '[{"building_id": "A"')


if __name__ == "__main__":
    unittest.main()
