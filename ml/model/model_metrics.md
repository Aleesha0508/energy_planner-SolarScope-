# Model results

## The app: two models that must agree

Tested on 182 drone photos from Uttarakhand and Bhubaneswar (`ml/test_photos`), places neither model was trained on. 19 show panels. Run `python -m ml.evaluate` to repeat it.

| Method | Solar photos found (of 19) | False alarms (of 163) |
|---|---|---|
| Classifier alone | 18 | 8 |
| Outline model alone | 16 | 20 |
| **Both must agree (used in the app)** | **16** | **3** |

When only one model sees panels, the app says "Not sure" and counts nothing: 2 photos with panels and 23 without. One photo with panels was missed completely.

Limits: 19 solar photos is a small test, and the rule was chosen after seeing these results, so expect somewhat worse results elsewhere. The labels were made by eye by Claude. The outlined **area** has not been checked against real measurements, and it can miss part of an array (see `docs/demo_photos/solar_2.jpg`).

# The classifier on its own

A result means "likely solar", not certainty. Raw numbers are in `model_metrics.json`.

## Indian roofs in areas the model had not seen

702 drone photos from Vijayawada and the IIT BHU campus (Varanasi), 82 with solar. The labels were made by eye by Claude, and unclear photos were left out. One half of the areas was held out while the model trained on the other half, then the halves were swapped.

| Model | Solar roofs found (of 82) | False alarms (of 620) |
|---|---|---|
| Old model | 0 | 32 |
| BDAPPV only | 64 | 73 |
| BDAPPV and Indian roofs | 50 | 16 |

So about 3 in 4 flagged roofs really had solar, and about 6 in 10 solar roofs were found. The misses were nearly all on one side of the IIT BHU campus (19 of 50 found).

The model in the app was then trained on all of these areas. It has not been tested on Tamil Nadu roofs, and only 3 of the 82 solar roofs are from south India.

## French roofs (BDAPPV test photos, app model)

| Photos | Flagged roofs that really had solar | Solar roofs found |
|---|---|---|
| Google, whole photo (1,178) | 90% | 97% |
| Google, close crops (1,059) | 94% | 92% |
| IGN aerial (229) | 78% | 89% |
