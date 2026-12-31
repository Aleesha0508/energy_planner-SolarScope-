import json
from pathlib import Path

# kWh of sunlight per m2 per day, by city and month (NASA POWER, 2001-2025 averages)
SUNLIGHT = json.loads((Path(__file__).resolve().parent / "sunlight.json").read_text())["cities"]
WHOLE_YEAR = 13

# Share of sunlight that becomes usable electricity: panel efficiency x system losses.
# These are typical assumed values, not measured ones. Dust, heat and shade cause the spread.
LOW, TYPICAL, HIGH = 0.15 * 0.75, 0.18 * 0.85, 0.21 * 0.85


def estimate_energy_generation(panel_area_sq_m, city, month=WHOLE_YEAR):
    """
    Daily solar generation in kWh as (low, typical, high).

    month: 1 to 12, or WHOLE_YEAR for the yearly average.
    Panels are treated as lying flat, because their tilt cannot be seen from above.
    """
    sunlight = max(panel_area_sq_m, 0) * SUNLIGHT[city][month - 1]
    return tuple(round(sunlight * share, 2) for share in (LOW, TYPICAL, HIGH))
