"""
Train SolarScope's solar-panel classifier (offline, not used at runtime).

Data: BDAPPV (https://zenodo.org/records/7347432, CC BY 4.0), close-up roof
photos from France with an outline (mask) of every annotated panel.
Get it first with:   python ml/download_dataset.py
Then run:            python ml/train_model.py

The masks matter. Each training sample is a random crop, and it is labelled
"solar" only if the panel is really inside the crop. Crops of the same roofs
that miss the panel become "no solar" examples, so the model cannot get away
with learning "there is a house, so there is solar".

Writes ml/model/Solar_CNN.h5 and model_metrics.json, which the app uses, and a copy
(Solar_CNN_base.h5, base_metrics.json) that finetune_local.py starts from.
The model takes 224x224 RGB images scaled to [0, 1], as predict_solar.py does.
"""
import argparse
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
import tensorflow as tf
from sklearn.metrics import precision_recall_fscore_support, roc_auc_score

ROOT = Path(__file__).resolve().parent.parent
SIZE, STORE = 224, 320


def load(folder):
    """Returns one dict per unique photo: image, mask, source, building id."""
    if not (folder / "complete").exists():
        raise SystemExit(f"{folder} is missing or incomplete. Run python ml/download_dataset.py first.")
    masked = {s: {p.name for p in (folder / f"{s}_mask").glob("*.png")} for s in ("google", "ign")}

    def read(job):
        src, path = job
        raw = path.read_bytes()
        img = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
        img = cv2.resize(img, (STORE, STORE), interpolation=cv2.INTER_AREA)[:, :, ::-1]
        mask = np.zeros((STORE, STORE), np.uint8)
        if path.name in masked[src]:
            m = cv2.imread(str(folder / f"{src}_mask" / path.name), 0)
            mask = (cv2.resize(m, (STORE, STORE), interpolation=cv2.INTER_NEAREST) > 0).astype(np.uint8)
        # No outline here but one in the other source: a panel may be visible, so unusable.
        other = "ign" if src == "google" else "google"
        unsure = path.name not in masked[src] and path.name in masked[other]
        return dict(img=img, mask=mask, src=src, id=path.stem, y=int(mask.any()),
                    unsure=unsure, md5=hashlib.md5(raw).hexdigest())

    jobs = [(s, p) for s in ("google", "ign") for p in sorted((folder / f"{s}_img").glob("*.png"))]
    with ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(read, jobs))
    seen, out = set(), []
    for r in rows:
        if not r["unsure"] and r["md5"] not in seen:
            seen.add(r["md5"])
            out.append(r)
    return out


def split_of(building_id):
    """Same building -> same split, in both image sources."""
    v = int(hashlib.md5(building_id.encode()).hexdigest(), 16) % 100
    return "test" if v < 15 else "val" if v < 25 else "train"


def crop(row, rng, want=None, lo=0.35, hi=1.0):
    """Random square crop and its true label. want=1/0 asks for with/without panel."""
    total = int(row["mask"].sum())
    for _ in range(25):
        s = int(STORE * rng.uniform(lo, hi))
        x, y = rng.integers(0, STORE - s + 1, 2)
        inside = int(row["mask"][y:y + s, x:x + s].sum())
        label = 0 if inside == 0 else 1 if inside >= 0.6 * total else None  # None: panel cut in half
        if label is not None and want in (None, label):
            return row["img"][y:y + s, x:x + s], label
    return row["img"], row["y"]


def augment(img, rng):
    img = np.rot90(img, rng.integers(4))
    if rng.random() < 0.5:
        img = img[:, ::-1]
    img = np.ascontiguousarray(img)
    if rng.random() < 0.3:  # imitate softer imagery
        k = int(img.shape[0] * rng.uniform(0.45, 0.9))
        img = cv2.resize(img, (k, k), interpolation=cv2.INTER_AREA)
    img = cv2.resize(img, (SIZE, SIZE)).astype("float32") / 255
    img = (img - 0.5) * rng.uniform(0.7, 1.35) + 0.5 + rng.uniform(-0.15, 0.15)
    img = img * rng.uniform(0.9, 1.1, 3).astype("float32")
    if rng.random() < 0.3:
        img = img + rng.normal(0, 0.03, img.shape)
    return np.clip(img, 0, 1).astype("float32")


class Batches(tf.keras.utils.PyDataset):
    def __init__(self, rows, batch=32, seed=0):
        super().__init__(workers=2, max_queue_size=8)
        self.rows, self.batch, self.seed, self.epoch = rows, batch, seed, 0
        self.on_epoch_end()

    def __len__(self):
        return len(self.rows) // self.batch

    def on_epoch_end(self):
        self.epoch += 1
        self.order = np.random.default_rng(self.seed + self.epoch).permutation(len(self.rows))

    def __getitem__(self, i):
        rng = np.random.default_rng([self.seed, self.epoch, i])
        xs, ys = [], []
        for j in self.order[i * self.batch:(i + 1) * self.batch]:
            row = self.rows[j]
            img, label = crop(row, rng, want=int(rng.random() < 0.8) if row["y"] else None)
            xs.append(augment(img, rng))
            ys.append(label)
        return np.stack(xs), np.array(ys, "float32")


def fit_size(img):
    return cv2.resize(img, (SIZE, SIZE)).astype("float32") / 255


def evaluation_sets(rows, seed=7):
    """full: whole photos. roofs: 14-26 m crops of solar homes, with and without the panel."""
    rng = np.random.default_rng(seed)
    full = {s: [(fit_size(r["img"]), r["y"]) for r in rows if r["src"] == s] for s in ("google", "ign")}
    roofs = []
    for r in rows:
        if r["src"] == "google" and r["y"]:
            for want in (1, 0):
                img, label = crop(r, rng, want=want, lo=0.35, hi=0.65)
                if label == want:
                    roofs.append((fit_size(img), label))
    return {"whole_photo": full["google"], "whole_photo_ign": full["ign"], "roof_crops": roofs}


def score(model, pairs, threshold):
    y = np.array([p[1] for p in pairs])
    prob = model.predict(np.stack([p[0] for p in pairs]), batch_size=64, verbose=0)[:, 0]
    pr, rc, f1, _ = precision_recall_fscore_support(y, prob >= threshold, average="binary", zero_division=0)
    return dict(n=len(y), solar=int(y.sum()), auc=round(float(roc_auc_score(y, prob)), 4),
                precision=round(float(pr), 4), recall=round(float(rc), 4), f1=round(float(f1), 4),
                false_alarm_rate=round(float((prob[y == 0] >= threshold).mean()), 4)), y, prob


def build():
    base = tf.keras.applications.MobileNetV2(input_shape=(SIZE, SIZE, 3), include_top=False, weights="imagenet")
    inputs = tf.keras.Input((SIZE, SIZE, 3))
    x = tf.keras.layers.Rescaling(2.0, offset=-1.0)(inputs)
    x = base(x, training=False)  # keeps batch-norm statistics fixed
    # Max pooling next to average pooling: a panel fills only a small part of the photo.
    x = tf.keras.layers.Concatenate()([tf.keras.layers.GlobalAveragePooling2D()(x),
                                       tf.keras.layers.GlobalMaxPooling2D()(x)])
    x = tf.keras.layers.Dropout(0.3)(x)
    return tf.keras.Model(inputs, tf.keras.layers.Dense(1, activation="sigmoid", name="solar_probability")(x)), base


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=ROOT / "data" / "bdappv")
    ap.add_argument("--out", type=Path, default=ROOT / "ml" / "model")
    ap.add_argument("--epochs", type=int, default=5)
    a = ap.parse_args()
    tf.keras.utils.set_random_seed(42)

    rows = load(a.data)
    parts = {k: [r for r in rows if split_of(r["id"]) == k] for k in ("train", "val", "test")}
    for k, v in parts.items():
        print(k, len(v), "photos,", sum(r["y"] for r in v), "with solar", flush=True)

    a.out.mkdir(parents=True, exist_ok=True)
    model, base = build()
    train = Batches(parts["train"])
    base.trainable = False
    model.compile(tf.keras.optimizers.Adam(1e-3), "binary_crossentropy")
    model.fit(train, epochs=1, verbose=2)

    base.trainable = True
    steps = len(train) * a.epochs
    model.compile(tf.keras.optimizers.Adam(tf.keras.optimizers.schedules.CosineDecay(2e-4, steps)),
                  "binary_crossentropy")
    val = evaluation_sets(parts["val"])
    best, weights = 0, None
    for e in range(a.epochs):
        model.fit(train, epochs=1, verbose=2)
        aucs = {k: score(model, v, 0.5)[0]["auc"] for k, v in val.items()}
        print("epoch", e + 1, "validation AUC", aucs, flush=True)
        mean = np.mean(list(aucs.values()))
        if mean > best:
            best, weights = mean, model.get_weights()
            model.save(a.out / "Solar_CNN_base.h5", include_optimizer=False)
    model.set_weights(weights)

    # Threshold with the best F1 on validation photos and crops, never on the test set.
    pooled = [score(model, val[k], 0.5)[1:] for k in ("whole_photo", "roof_crops")]
    y, p = (np.concatenate(z) for z in zip(*pooled))
    grid = np.arange(0.2, 0.9, 0.02)
    f1 = [precision_recall_fscore_support(y, p >= t, average="binary", zero_division=0)[2] for t in grid]
    threshold = round(float(grid[int(np.argmax(f1))]), 2)

    result = {"dataset": "BDAPPV (France), zenodo.org/records/7347432", "threshold": threshold,
              "photos": {k: len(v) for k, v in parts.items()},
              "test": {k: score(model, v, threshold)[0] for k, v in evaluation_sets(parts["test"]).items()}}
    print(json.dumps(result, indent=2))
    model.save(a.out / "Solar_CNN.h5", include_optimizer=False)
    result["model_sha256"] = hashlib.sha256((a.out / "Solar_CNN.h5").read_bytes()).hexdigest()
    (a.out / "base_metrics.json").write_text(json.dumps(result, indent=2) + "\n")
    (a.out / "model_metrics.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
