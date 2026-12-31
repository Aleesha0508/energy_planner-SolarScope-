# backend/services/tariff.py
"""
Tamil Nadu home electricity rates (LT Tariff I-A), used to price planned trades.

Source: TNPDCL Tariff Order 2026, section 3.2.2, from 1 July 2026, before the
government subsidy. Subsidised homes pay less, so real savings can be smaller.
https://www.tnpdcl.org/static/tnpdcl/assets/files/tariff/2026/TO122026.pdf
"""

DAYS_PER_MONTH = 365 / 12

# (units in two months up to, rupees per unit)
SLABS = [(400, 5.10), (500, 6.90), (600, 9.10), (800, 10.30), (1000, 11.45), (float("inf"), 12.60)]
LOWEST_RATE = SLABS[0][1]


def grid_rate(daily_kwh):
    """Rate for the most expensive units of a home that takes this much from the grid a day."""
    # Bills count whole units. Daily use is stored rounded, so 400 units can come back as 400.3.
    two_months = round(daily_kwh * DAYS_PER_MONTH * 2)
    return next(rate for limit, rate in SLABS if two_months <= limit)
