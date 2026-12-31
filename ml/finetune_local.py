"""
Teach the trained model local roofs, for example from Tamil Nadu.

Put roof photos taken from above (15 to 40 m across) in:
    data/local_roofs/solar/      panels visible
    data/local_roofs/no_solar/   no panels
and name them <area>_<number>.jpg, for example chennai-adyar_01.jpg. The area
keeps neighbouring roofs together, so the model is tested on areas it never saw.

Use photos you may train on, such as your own drone photos or open ones from
OpenAerialMap. Google's Maps Platform terms do not allow training on its imagery.

Run after train_model.py:   python ml/finetune_local.py
Half of the areas are held out for testing, then the other half. The final
model learns from all of them and replaces ml/model/Solar_CNN.h5.
"""
import argparse
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
import tensorflow as tf

from sklearn.metrics import precision_recall_curve, roc_auc_score

from train_model import ROOT, STORE, Batches, augment, evaluation_sets, fit_size, load, score, split_of

def load_local(folder):
    rows = []
    for label, name in ((1, "solar"), (0, "no_solar")):
        if not (folder / name).is_dir():
            raise SystemExit(f"Put roof photos in {folder / name} first. They are not part of this repository.")
        for p in sorted((folder / name).iterdir()):
            img = cv2.imread(str(p))
            if img is None:
                continue
            img = cv2.resize(img, (STORE, STORE), interpolation=cv2.INTER_AREA)[:, :, ::-1]
            rows.append(dict(img=img, y=label, area=p.stem.rsplit("_", 1)[0]))
    areas = sorted({r["area"] for r in rows})
    for r in rows:
        r["fold"] = areas.index(r["area"]) % 2
    if len({(r["fold"], r["y"]) for r in rows}) < 4:
        raise SystemExit("Need photos with and without panels from at least two areas in each half. "
                         f"Areas found: {', '.join(areas) or 'none'}")
    return rows


def local_crop(row, rng):
    # Panels are not outlined here, so photos with solar are only trimmed slightly.
    s = int(STORE * rng.uniform(0.88 if row["y"] else 0.5, 1.0))
    x, y = rng.integers(0, STORE - s + 1, 2)
    return row["img"][y:y + s, x:x + s]


class Mixed(tf.keras.utils.PyDataset):
    """Each batch: 16 BDAPPV crops, 4 local roofs with solar, 12 without."""

    def __init__(self, bdappv, local, steps, seed=1):
        super().__init__(workers=2, max_queue_size=8)
        self.base, self.steps, self.seed = Batches(bdappv, batch=16, seed=seed), steps, seed
        self.pos = [r for r in local if r["y"]]
        self.neg = [r for r in local if not r["y"]]

    def __len__(self):
        return self.steps

    def __getitem__(self, i):
        rng = np.random.default_rng([self.seed, 99, i])
        x, y = self.base[i % len(self.base)]
        rows = [self.pos[j] for j in rng.integers(len(self.pos), size=4)]
        rows += [self.neg[j] for j in rng.integers(len(self.neg), size=12)]
        local = np.stack([augment(local_crop(r, rng), rng) for r in rows])
        return np.concatenate([x, local]), np.concatenate([y, np.array([r["y"] for r in rows], "float32")])


def tune(model_path, bdappv, local, steps):
    model = tf.keras.models.load_model(str(model_path), compile=False)
    model.trainable = True
    model.compile(tf.keras.optimizers.Adam(tf.keras.optimizers.schedules.CosineDecay(1e-4, steps)),
                  "binary_crossentropy")
    model.fit(Mixed(bdappv, local, steps), epochs=1, verbose=2)
    return model


def best_threshold(y, prob):
    """Highest F1; halfway to the next lower score, so it isn't pinned to one photo."""
    pr, rc, t = precision_recall_curve(y, prob)
    i = int(np.argmax(2 * pr[:-1] * rc[:-1] / np.maximum(pr[:-1] + rc[:-1], 1e-9)))
    return float((t[i] + t[max(i - 1, 0)]) / 2)


def counts(y, hit):
    y = y == 1
    return dict(solar=int(y.sum()), solar_found=int((y & hit).sum()),
                no_solar=int((~y).sum()), false_alarms=int((~y & hit).sum()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=ROOT / "data" / "bdappv")
    ap.add_argument("--local", type=Path, default=ROOT / "data" / "local_roofs")
    ap.add_argument("--base", type=Path, default=ROOT / "ml" / "model" / "Solar_CNN_base.h5")
    ap.add_argument("--out", type=Path, default=ROOT / "ml" / "model")
    ap.add_argument("--steps", type=int, default=450)
    a = ap.parse_args()
    tf.keras.utils.set_random_seed(42)

    local = load_local(a.local)
    X = np.stack([fit_size(r["img"]) for r in local])
    fold = np.array([r["fold"] for r in local])
    bdappv = load(a.data)
    train = [r for r in bdappv if split_of(r["id"]) == "train"]

    before = tf.keras.models.load_model(str(a.base), compile=False).predict(X, verbose=0)[:, 0]
    after = np.zeros(len(local))
    for held_out in (0, 1):
        m = tune(a.base, train, [r for r in local if r["fold"] != held_out], a.steps)
        after[fold == held_out] = m.predict(X[fold == held_out], verbose=0)[:, 0]
    y = np.array([r["y"] for r in local])
    area = np.array([r["area"] for r in local])
    # The threshold for each half comes from the other half, so no roof helps to judge itself.
    limit = np.where(fold == 0, best_threshold(y[fold == 1], after[fold == 1]),
                     best_threshold(y[fold == 0], after[fold == 0]))
    base_metrics = a.base.with_name("base_metrics.json")
    old_limit = json.loads(base_metrics.read_text())["threshold"] if base_metrics.exists() else 0.5
    result = {"threshold": round(best_threshold(y, after), 3),
              "local_before": counts(y, before >= old_limit),
              "local_after_unseen_areas": counts(y, after >= limit),
              "local_auc": {"before": round(float(roc_auc_score(y, before)), 4),
                            "after": round(float(roc_auc_score(y, after)), 4)},
              "local_after_by_area": {k: counts(y[area == k], (after >= limit)[area == k])
                                      for k in sorted(set(area))}}
    print(json.dumps(result, indent=2), flush=True)

    final = tune(a.base, train, local, a.steps)
    test = evaluation_sets([r for r in bdappv if split_of(r["id"]) == "test"])
    result["bdappv_test"] = {k: score(final, v, result["threshold"])[0] for k, v in test.items()}
    print(json.dumps(result["bdappv_test"], indent=2))
    a.out.mkdir(parents=True, exist_ok=True)
    final.save(a.out / "Solar_CNN.h5", include_optimizer=False)
    result["model_sha256"] = hashlib.sha256((a.out / "Solar_CNN.h5").read_bytes()).hexdigest()
    (a.out / "model_metrics.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
