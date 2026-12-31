# SOLARSCOPE  
### AI-Driven Solar Surplus Estimation & P2P Energy Planning

SOLARSCOPE is an open-innovation project that uses **computer vision and AI-based estimation** to identify rooftop solar installations, estimate energy generation and consumption at a community level, and enable **peer-to-peer (P2P) energy planning** for power distributors.

The system is designed as a **decision-support and planning tool**, not a real-time billing or grid-control system.

---

![SolarScope outlining the panels on two homes](docs/screenshot.png)

## 🌍 Problem Statement

Power distributors and urban planners lack scalable, low-cost ways to:
- Identify where rooftop solar panels exist
- Estimate how much energy is being generated
- Predict surplus and deficit zones before power distribution
- Plan local energy sharing without deploying smart meters everywhere

Current approaches rely on:
- Manual surveys
- Hardware-heavy IoT deployments
- Post-distribution measurements

These methods are slow, expensive, and difficult to scale.

---

## 💡 Solution Overview

SolarScope combines:
- **Two vision models that must agree:** one outlines panels, the other double-checks each outline
- **Panel area measured from the outline**, using the photo's real width. The user can correct it
- **Physics-based energy estimation** to calculate generation
- **Electricity bill units** for demand, or a rough guess if there is no bill
- **Surplus/deficit analysis** to support P2P energy planning

The system predicts surplus **before** power distribution, allowing distributors to plan energy flow proactively instead of reacting afterward.

---

## 🧠 System Architecture

![Architecture: the website sends a roof photo to the backend, two models check it, energy is estimated, and sellers are matched with buyers](docs/architecture.png)

Each step is explained in [`docs/architecture.md`](docs/architecture.md).

---

## ▶️ How to run it

You need **Python 3.11**, **Node.js 18 or newer**, Git, and about 4 GB of free space. These steps were tested on a Mac with Python 3.11 and Node 24. On Windows, use WSL or adapt the commands.

### First-time setup

**1. Get the code**

```bash
git clone https://github.com/Aleesha0508/energy_planner-SolarScope-.git
cd energy_planner-SolarScope-
```

**2. Install the backend**

```bash
python3.11 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

**3. Download the classifier** (9 MB, from [Releases](https://github.com/Aleesha0508/energy_planner-SolarScope-/releases/tag/v1.0.0))

```bash
curl -L -o ml/model/Solar_CNN.h5 https://github.com/Aleesha0508/energy_planner-SolarScope-/releases/download/v1.0.0/Solar_CNN.h5
```

**4. Create the outline model** (234 MB). This downloads the published weights and converts them. It needs PyTorch, so it gets its own environment, which you can delete afterwards.

```bash
python3.11 -m venv .venv-export
.venv-export/bin/pip install torch torchvision onnx requests
.venv-export/bin/python ml/export_outline_model.py
```

It may print a warning about "legacy" export. That is fine if the last line starts with `Saved`.

**5. Install the website**

```bash
cd frontend
npm install
cd ..
```

### Start it

Use two terminals, both opened in the project folder.

**Terminal 1, backend:**

```bash
.venv/bin/python -m backend.app
```

Wait for `Running on http://127.0.0.1:5001`. The first start can take a minute or two.

**Terminal 2, website:**

```bash
cd frontend
npm run dev
```

Open **http://localhost:3000**. Press `Ctrl+C` in each terminal to stop.

### If something goes wrong

| Problem | Fix |
|---|---|
| "Cannot reach the backend on port 5001" | Check that terminal 1 is still running and has finished starting, then reload the page |
| `Solar_CNN.h5` is missing or "does not match" | Repeat step 3 |
| `panel_outline.onnx is missing` | Repeat step 4 |
| "Address already in use" or "Port 5001 is in use" | The backend is already running in another terminal. Stop that one first |

---

## 🎬 Demo (about 3 minutes)

The photos are in `docs/demo_photos`. Leave every field not mentioned here as it is.

1. **Start clean.** Click **Reset data** and confirm. This permanently deletes all saved buildings.
2. **Add a home with panels.** Enter `House A` as the building ID, choose `home_solar_1.jpg`, enter **28** as the photo width and click **Analyze rooftop**.
   - You should see two outlined sets of panels, about **36 m²**, making about **28.6 kWh a day**. House A is a **Seller**, with about 15.6 kWh to spare.
   - *Say:* "Two models have to agree before any panel is counted, and the area comes from the outline."
3. **Add a home without panels.** Choose `home_no_solar_1.jpg`, enter `House B` and **28**, and analyze.
   - You should see **No panels seen**, and House B is a **Buyer**.
4. **Show the trade.** The table now has House A sending House B about **11.7 kWh a day** at ₹5.10 per kWh, against a grid rate of ₹10.30.
   - *Say:* "Only 75% of a surplus is shared, as a safety margin. This is a planning simulation, not real trading."
5. **Use a real bill instead of a guess.** With House B still selected, enter **400** in **Units on electricity bill** and analyze again.
   - House B's use drops from 13 to about **6.6 kWh a day**, and the trade shrinks to match.

**If someone asks how accurate it is:** on 182 drone photos from places neither model was trained on, it found 16 of 19 roofs with panels and gave 3 false alarms in 163. That is a small test, and the outlined area has not been checked against real measurements. Details are in [`ml/model/model_metrics.md`](ml/model/model_metrics.md). To repeat the test (about 3 minutes), run `.venv/bin/python -m ml.evaluate`.

**To use your own photo,** pick a sharp one taken from straight above, 8 to 100 m across. If you don't know its width, click both ends of something you know the length of, such as a car (about 4 m).

---

## 🛠️ Tech Stack

### Machine Learning & Vision
- TensorFlow / Keras
- MobileNetV2 (transfer learning) and DeepLabV3 (BDAPPV weights, run with ONNX Runtime)
- OpenCV

### Backend
- Python and Flask

### Frontend
- Next.js and React

---

## 📁 Repository Structure

See `docs/architecture.md` for how the parts work together, and `docs/assumptions.md` for the limits.

---

## 📐 Core Calculations (Summary)

### Solar Energy Generation
Energy (kWh/day) =
Panel Area (m²) × Sunlight for the city and month (NASA POWER) × Panel Efficiency × System Loss Factor


### Electricity Consumption
Consumption =
Units on the electricity bill ÷ days, or if no bill is given:
(Base Load + Occupancy Load) × Appliance Factor × Area Factor


### Surplus / Deficit
Surplus = Generated Energy − Estimated Consumption


### Tradable Energy (Safety Buffer)
Tradable Surplus = Surplus × 0.75


---

## 🎯 Key Design Decisions

- **Panels count only when both models agree.** Otherwise the app says "Not sure"
- **The user can see the outline and correct the area**
- No smart meters or IoT devices are required
- Predictions are **planning-grade**, not real-time
- The grid acts as a fallback for uncertainty

---

## 🚫 What This Project Is NOT

- ❌ Not a real-time energy trading platform
- ❌ Not a billing or metering system
- ❌ Not a grid control or switching system
- ❌ Not claiming exact energy values

---

## ✅ What This Project IS

- ✔ A scalable planning and optimization tool
- ✔ An AI-assisted energy intelligence layer
- ✔ Suitable for utilities, campuses, housing societies, and city planners
- ✔ An open-innovation, hackathon-ready solution

---

## 🧪 Model Training

The model is MobileNetV2, trained in two steps. Results are in `ml/model/model_metrics.md`.

1. `ml/train_model.py` uses part of [BDAPPV](https://zenodo.org/records/7347432), a public set of close-up roof photos with every annotated panel outlined.
2. `ml/finetune_local.py` adds local roofs from `data/local_roofs`. So far these come from two open drone maps, of Vijayawada and the IIT BHU campus in Varanasi.

```bash
python3.11 -m venv .venv-train && source .venv-train/bin/activate
pip install -r ml/requirements-train.txt
python ml/download_dataset.py   # about 1.5 GB
python ml/train_model.py
python ml/finetune_local.py
```

You don't need to train anything to run the app. The last step needs your own local roof photos; without them, the model from `train_model.py` works but gives more false alarms on Indian roofs.

**To add Tamil Nadu roofs,** put photos in `data/local_roofs/solar` and `data/local_roofs/no_solar`, named `<area>_<number>.jpg`, and run the last command again. It starts from the model that step 1 made. Use your own drone photos or open ones: Google's Maps Platform terms do not allow training on its imagery.

## 📄 Model credit and use

The outline model is by [Gabriel Kasmi](https://huggingface.co/gabrielkasmi/bdappv-models) (CC BY 4.0). It was trained on images marked non-commercial, so this project is for non-commercial use.

---

## 📌 Future Scope

- Weather-aware generation modeling
- Integration with GIS systems
- Real-time data fusion (where available)
- Policy and incentive planning tools

---

## 👥 Target Users

- Power distribution companies
- Urban planners and municipalities
- Renewable energy startups
- Campus and housing society administrators

---

## 🏁 Conclusion

SOLARSCOPE demonstrates how **AI + computer vision + physics-based modeling** can be combined to create a scalable, explainable, and practical approach to solar energy planning—without relying on extensive hardware deployment.

---

*This project was developed as part of an open innovation / hackathon-style exploration of sustainable energy systems.*
