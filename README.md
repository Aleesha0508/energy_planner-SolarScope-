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

Rooftop Image
↓
Resize to 10 cm per pixel, using the photo's real width
↓
Outline model (DeepLabV3) + classifier check (MobileNetV2)
↓
Panel Area (from the outline, or corrected by the user)
↓
Energy Generation Estimation
↓
Consumption Estimation
↓
Surplus / Deficit Calculation
↓
P2P Energy Planning (Capped Trades)
↓
Grid Load Optimization (Planning)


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

**To add Tamil Nadu roofs,** put photos in `data/local_roofs/solar` and `data/local_roofs/no_solar`, named `<area>_<number>.jpg`, and run the last command again. It starts from the model that step 1 made. Use your own drone photos or open ones: Google's Maps Platform terms do not allow training on its imagery.

## ▶️ Running it

```bash
pip install -r requirements.txt
python -m backend.app                      # http://localhost:5001, needs Solar_CNN.h5 and panel_outline.onnx in ml/model
cd frontend && npm install && npm run dev  # http://localhost:3000
```

Neither model file is in git. `ml/export_outline_model.py` creates `panel_outline.onnx`. For `Solar_CNN.h5`, ask the author or run the training steps above. The last step needs your own local roof photos; without them, the model from `train_model.py` works but gives more false alarms on Indian roofs.

Use a sharp photo from straight above, 8 to 100 m across. `docs/demo_photos` has some to try: enter 28 as the width.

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
