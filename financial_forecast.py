"""Transparent deterministic operating forecast helpers."""
import math
def project_monthly_economics(monthly_volume_bags, selling_price_per_bag,
                              variable_cost_per_bag, monthly_fixed_costs,
                              ramp_pct=100.0):
    vals=[monthly_volume_bags,selling_price_per_bag,variable_cost_per_bag,monthly_fixed_costs,ramp_pct]
    numeric=[float(v) for v in vals]
    if any(not math.isfinite(v) or v < 0 for v in numeric):
        raise ValueError("Forecast inputs must be finite and non-negative")
    volume=float(monthly_volume_bags)*float(ramp_pct)/100
    revenue=volume*float(selling_price_per_bag)
    variable=volume*float(variable_cost_per_bag)
    contribution=revenue-variable
    operating_result=contribution-float(monthly_fixed_costs)
    unit_contribution=float(selling_price_per_bag)-float(variable_cost_per_bag)
    breakeven=(float(monthly_fixed_costs)/unit_contribution) if unit_contribution>0 else None
    return {
        "volume_bags":round(volume,2),"revenue":round(revenue,2),
        "variable_cost":round(variable,2),"contribution":round(contribution,2),
        "fixed_costs":round(float(monthly_fixed_costs),2),
        "operating_result_before_excluded_items":round(operating_result,2),
        "unit_contribution":round(unit_contribution,2),
        "break_even_bags":round(breakeven,2) if breakeven is not None else None,
        "contribution_margin_pct":round(contribution/revenue*100,2) if revenue else None,
        "note":"Illustrative operating model. Excludes taxes, interest, depreciation, working capital, returns and other unentered costs."
    }
