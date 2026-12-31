"""Reproducible Monte Carlo stress testing for per-bag manufacturing economics."""
from __future__ import annotations
import math
import numpy as np

def simulate_costs(base_factory_cost: float, material_share: float,
                   price_change_min: float, price_change_mode: float, price_change_max: float,
                   wastage_change_min: float, wastage_change_mode: float, wastage_change_max: float,
                   simulations: int = 10000, seed: int = 42) -> dict:
    """Triangular independent shocks; changes are percentage points relative to base cost.

    This is a transparent scenario model, not a forecast calibrated to historical volatility.
    """
    numeric = [base_factory_cost, material_share, price_change_min, price_change_mode,
               price_change_max, wastage_change_min, wastage_change_mode, wastage_change_max]
    if any(not math.isfinite(float(v)) for v in numeric):
        raise ValueError("Simulation inputs must be finite numbers.")
    if base_factory_cost <= 0 or not 0 <= material_share <= 1:
        raise ValueError("Base cost must be positive and material_share must be between 0 and 1.")
    if simulations < 100:
        raise ValueError("Use at least 100 simulations.")
    for lo, mode, hi in [(price_change_min,price_change_mode,price_change_max),
                         (wastage_change_min,wastage_change_mode,wastage_change_max)]:
        if not lo <= mode <= hi:
            raise ValueError("Each triangular shock must satisfy minimum <= mode <= maximum.")
    rng=np.random.default_rng(seed)
    price=rng.triangular(price_change_min,price_change_mode,price_change_max,simulations)/100
    waste=rng.triangular(wastage_change_min,wastage_change_mode,wastage_change_max,simulations)/100
    costs=base_factory_cost*(1+material_share*price+(1-material_share)*waste)
    return {
        "simulations":int(simulations),
        "mean_cost":float(np.mean(costs)),
        "median_cost":float(np.median(costs)),
        "p05_cost":float(np.percentile(costs,5)),
        "p50_cost":float(np.percentile(costs,50)),
        "p95_cost":float(np.percentile(costs,95)),
        "probability_cost_above_base_pct":float(np.mean(costs>base_factory_cost)*100),
        "values":costs.tolist(),
        "assumption_note":"Independent triangular price and non-material cost shocks. User-defined ranges, not historical probability estimates."
    }
