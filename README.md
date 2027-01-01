# SolarScope

SolarScope finds solar panels in a photo of a roof, measures them, and estimates how much electricity they make. Add a few buildings and it works out which ones have power to spare and which could buy it.

Built for the Threx hackathon. I extended it from [DeshnaDey/energy_planner](https://github.com/DeshnaDey/energy_planner).

<img src="docs/screenshot.png" width="380" alt="Result for one home: two sets of panels outlined on the roof photo, with area, generation, use and surplus">

## How it works

![Architecture diagram](docs/architecture.png)

You upload a roof photo taken from straight above and say how many metres wide it is. DeepLabV3 outlines anything that looks like a panel, then a MobileNetV2 classifier checks each outline. An area is only counted when both agree. If they don't, the app says "Not sure" and you can type the area in yourself.

Generation is panel area × sunlight × panel efficiency × losses, using NASA POWER monthly averages for 18 Indian cities. Consumption comes from the electricity bill, or a rough guess if you leave it blank. Homes with a surplus are then matched to homes that are short, sharing at most 75% of any surplus.

The sharing is a simulation. Nothing is actually traded or billed.

More detail: [architecture](docs/architecture.md), [assumptions and limits](docs/assumptions.md).

## Accuracy

Tested on 182 drone photos from two places neither model was trained on:

| | Roofs with panels found (of 19) | False alarms (of 163) |
|---|---|---|
| Classifier alone | 18 | 8 |
| Outline model alone | 16 | 20 |
| Both must agree | 16 | 3 |

With only 19 solar roofs, this is a small test, so I also ran it on 604 drone photos from China where the panels were traced by hand:

| Roof type | Panels found | Typical area error | Total area |
|---|---|---|---|
| Brick (mostly homes) | 99 of 112 | 6% | 1% too high |
| Steel | 85 of 90 | 14% | 13% too high |
| Flat concrete (mostly industrial) | 374 of 402 | 20% | 18% too high |

Every photo in that second test has panels, so it says nothing about false alarms. The area hasn't been checked on Indian roofs. See [model_metrics.md](ml/model/model_metrics.md) for the full results.

## Setup

You need Python 3.11, Node 18 or newer, and about 4 GB of disk space. Tested on macOS only.

```bash
git clone https://github.com/Aleesha0508/energy_planner-SolarScope-.git
cd energy_planner-SolarScope-

# backend
python3.11 -m venv .venv
.venv/bin/pip install -r requirements.txt

# classifier (9 MB)
curl -L -o ml/model/Solar_CNN.h5 https://github.com/Aleesha0508/energy_planner-SolarScope-/releases/download/v1.0.0/Solar_CNN.h5

# outline model (234 MB): downloads the weights and converts them to ONNX
python3.11 -m venv .venv-export
.venv-export/bin/pip install torch torchvision onnx requests
.venv-export/bin/python ml/export_outline_model.py

# website
(cd frontend && npm install)
```

The export script prints a "legacy" warning, which you can ignore. Once it finishes you can delete `.venv-export`.

## Running it

Start the backend from the project folder. The first start can take a minute or two.

```bash
.venv/bin/python -m backend.app
```

In a second terminal, start the website:

```bash
cd frontend
npm run dev
```

Then open http://localhost:3000. If the page says it can't reach the backend, wait for the first terminal to show `Running on http://127.0.0.1:5001` and reload.

## Demo

The photos are in `docs/demo_photos`, and each is 28 m wide.

1. Click **Reset data**. This deletes any saved buildings.
2. Name the building `House A`, choose `home_solar_1.jpg`, set the width to 28 and click **Analyze rooftop**. It finds about 36 m² of panels making 28.6 kWh a day, so House A is a seller.
3. Do the same with `home_no_solar_1.jpg` as `House B`. No panels, so it's a buyer.
4. The sharing table now shows House A sending House B 11.7 kWh a day at ₹5.10, against a grid rate of ₹10.30.
5. Enter 400 under **Units on electricity bill** and analyze House B again. Its use drops from the guessed 13 kWh a day to 6.6, and the trade shrinks with it.

Your own photos work too if they're sharp, taken from straight above and 8 to 100 m across. If you don't know the width, click both ends of something you do know, like a car (about 4 m).

## Training the classifier

You only need this if you want to change the model.

```bash
python3.11 -m venv .venv-train
source .venv-train/bin/activate
pip install -r ml/requirements-train.txt
python ml/download_dataset.py   # about 1.5 GB
python ml/train_model.py
python ml/finetune_local.py
```

`train_model.py` uses part of [BDAPPV](https://zenodo.org/records/7347432), a public set of labelled roof photos. `finetune_local.py` then adds Indian roofs, which you supply in `data/local_roofs/solar` and `data/local_roofs/no_solar`, named `<area>_<number>.jpg`. The released model used open drone maps of Vijayawada and the IIT BHU campus. Google Maps imagery can't be used, because its terms don't allow training on it.

To repeat the accuracy test, run `.venv/bin/python -m ml.evaluate`. It takes a few minutes. `ml/evaluate_area.py` repeats the area test, and explains which photos to download.

## Tests

```bash
.venv/bin/python -m unittest discover tests
```

These check the energy, pricing and matching calculations, the two-model rule and the API. They take a few seconds and don't need the model files.

## Credits

The outline model is by [Gabriel Kasmi](https://huggingface.co/gabrielkasmi/bdappv-models) (CC BY 4.0). Some of its training imagery is non-commercial, so please don't use this project commercially. The area test uses PV01 by [Jiang et al.](https://zenodo.org/records/5171712) (CC BY 4.0). Demo photo credits are in [docs/demo_photos](docs/demo_photos/README.md).
