# Assumptions and limits

| Topic | Assumption |
|---|---|
| Panel detection | See `ml/model/model_metrics.md` for measured accuracy. Results can be wrong, so the outline is always shown |
| Panel area | Measured as seen from above. Typically within 6% on brick roofs, and about 18% too high in total on large flat roofs. Not checked on Indian roofs |
| Panel tilt | Ignored, because it cannot be seen from above |
| Sunlight | 25-year NASA POWER averages for the nearest listed city, not today's weather |
| Panel efficiency and losses | Assumed: typically 18% x 85%. The range uses 15% x 75% to 21% x 85% |
| Electricity use | From the bill if given. For a home that already has solar, the bill may show only what it took from the grid, so its real use is higher |
| Use without a bill | A rough rule based on people and floor area, not based on survey data |
| Prices | Tamil Nadu home rates from July 2026, before subsidy, wherever the building is |
| Buyer's saving | An upper limit. It uses the buyer's highest rate and ignores subsidy and network charges |
| Energy sharing | A simulation. It does not mean that such trading is allowed where the building is |

SolarScope is for learning and planning. It is not a billing, metering or grid-control system.
