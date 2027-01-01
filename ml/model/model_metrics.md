# Model results

## The app: two models that must agree

Tested on 182 drone photos from Uttarakhand and Bhubaneswar (`ml/test_photos`), places neither model was trained on. 19 show panels. Run `python -m ml.evaluate` to repeat it.

| Method | Solar photos found (of 19) | False alarms (of 163) |
|---|---|---|
| Classifier alone | 18 | 8 |
| Outline model alone | 16 | 20 |
| **Both must agree (used in the app)** | **16** | **3** |

When only one model sees panels, the app says "Not sure" and counts nothing: 2 photos with panels and 23 without. One photo with panels was missed completely.

Limits: 19 solar photos is a small test, and the rule was chosen after seeing these results, so expect somewhat worse results elsewhere. The labels were made by eye by Claude. The outline can miss part of an array (see `docs/demo_photos/solar_2.jpg`).

## Panel area

Neither model was trained on the photos in these two tests, and nothing was adjusted after seeing the results.

**Hand-traced panels.** [PV01](https://zenodo.org/records/5171712) has 645 drone photos from Hai'an, China, at 10 cm per pixel. These are the 604 with at least 3 m² of panels, the least the app counts. Areas are compared only where panels were found.

| Roof type | Found | Not sure | Missed | Typical area error | Total area |
|---|---|---|---|---|---|
| Brick | 99 | 8 | 5 | 6% | +1% |
| Steel | 85 | 3 | 2 | 14% | +13% |
| Flat concrete | 374 | 17 | 11 | 20% | +18% |
| **All** | **558** | **28** | **18** | **16%** | **+16%** |

"Typical" is the median. On brick roofs, 83% of the areas were within 20% of the traced one. Almost every photo has panels, so this does not measure false alarms. Repeat it with `ml/evaluate_area.py`.

**Official capacity.** 30 Swiss buildings were picked at random from the federal register of power plants (solar systems of 5 to 30 kW), with aerial photos at 10 cm per pixel from ©swisstopo. Claude judged by eye, before running the app, that panels were visible in 27. The app found 26 of them and was not sure about one. It also reported 10 m² on one of the other three. In the 18 found photos that show the whole system, it measured a median of 6.2 m² per kW. That is a plausible figure, but it ranged from 2.8 to 14.9, so single buildings can be far off.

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
