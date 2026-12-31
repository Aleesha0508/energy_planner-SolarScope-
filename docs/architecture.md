# How SolarScope works

![SolarScope architecture](architecture.png)

1. **Photo and scale.** The user uploads a roof photo taken from straight above and gives its real width, or draws a line over something of known length. Photos without a scale, or too wide or blurry to show panels, are refused.
2. **Outline.** The photo is resized to 10 cm per pixel. DeepLabV3 (`ml/panel_outline.py`) marks every pixel that looks like a panel.
3. **Double-check.** MobileNetV2 (`ml/predict_solar.py`) looks at a 28 m square around each outlined patch. Patches count only if it agrees. If just one model sees panels, the answer is "Not sure" and nothing is counted.
4. **Area.** The outlined pixels give the area in m². The user can replace it.
5. **Generation.** Area x monthly sunlight for the nearest city x panel efficiency x losses, shown with a likely range (`ml/energy_estimation.py`).
6. **Use.** From the electricity bill, or a rough guess if none is given (`ml/consumption_model.py`).
7. **Simulated sharing.** Homes with a surplus are matched to homes with a deficit. At most 75% of a surplus is shared, and a buyer never pays more than the grid rate (`backend/services`).

## Parts

| Folder | What it does |
|---|---|
| `frontend/` | Next.js page: photo, scale tool, outline, results |
| `backend/` | Flask API: `/predict`, `/surplus`, `/p2p-plan`, `/cities`, `/reset` |
| `ml/` | Models, energy formulas, training scripts and accuracy test |

Buildings are stored in one JSON file, `backend/database/sample_output.json`.
