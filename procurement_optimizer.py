"""MILP procurement optimiser for the Tile Adhesive Intelligence System.

The solver requires explicit supplier capacities and at least one fully costed
supplier-route option per allocation. Missing commercial data is never imputed.
Uses scipy.optimize.milp (SciPy >= 1.9) and SQLite read-only access.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional, Sequence
import sqlite3
import re

import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import lil_matrix


@dataclass(frozen=True)
class SupplierRouteOption:
    supplier_id: int
    supplier_name: str
    material_id: int
    material_name: str
    grade: str
    purchase_price_per_kg: float
    freight_per_kg: float
    capacity_kg: float
    moq_kg: float = 0.0
    fixed_cost: float = 0.0
    route_id: str = "DIRECT"
    route_name: str = "Direct route"
    tax_per_kg: float = 0.0
    source_type: str = "PUBLIC_LISTING"
    verification_status: str = "UNVERIFIED"

    @property
    def variable_cost_per_kg(self) -> float:
        return self.purchase_price_per_kg + self.freight_per_kg + self.tax_per_kg


@dataclass
class OptimisationResult:
    status: str
    message: str
    material_name: str
    demand_kg: float
    total_cost_inr: Optional[float]
    landed_cost_per_kg: Optional[float]
    cost_per_tonne_inr: Optional[float]
    cost_per_20kg_bag_inr: Optional[float]
    allocations: list[dict]
    supplier_count: int
    supplier_concentration: dict
    baseline_cost_inr: Optional[float]
    savings_inr: Optional[float]
    savings_pct: Optional[float]
    solver: str = "SciPy HiGHS MILP"


def solve_procurement(
    options: Sequence[SupplierRouteOption],
    demand_kg: float,
    material_name: str,
    budget_inr: Optional[float] = None,
    max_suppliers: Optional[int] = None,
    baseline_cost_inr: Optional[float] = None,
) -> OptimisationResult:
    """Minimise purchase + freight + tax + fixed costs with supplier/route binaries.

    Each option represents one supplier-route pair. At most one route is selected
    per supplier in this first version. MOQ and capacity must be explicit.
    """
    if demand_kg <= 0:
        raise ValueError("demand_kg must be greater than zero")
    if not options:
        return _empty_result("INFEASIBLE", "No eligible supplier-route options.", material_name, demand_kg)

    suppliers = sorted({o.supplier_id for o in options})
    # x_j = quantity on supplier-route option j; y_i = supplier selected;
    # z_j = route option selected. Binary y/z variables are MILP decisions.
    n, ns = len(options), len(suppliers)
    x0, y0, z0 = 0, n, n + ns
    m = n + ns + n
    c = np.zeros(m)
    integrality = np.zeros(m, dtype=int)
    lower = np.zeros(m)
    upper = np.full(m, np.inf)
    for j, o in enumerate(options):
        if min(o.purchase_price_per_kg, o.freight_per_kg, o.tax_per_kg, o.fixed_cost, o.moq_kg) < 0:
            raise ValueError("Costs and MOQ must be non-negative")
        if o.capacity_kg <= 0:
            raise ValueError(f"Capacity must be known and positive for {o.supplier_name}")
        c[x0+j] = o.variable_cost_per_kg
        upper[x0+j] = min(o.capacity_kg, demand_kg)
        c[z0+j] = o.fixed_cost
        integrality[z0+j] = 1
        upper[z0+j] = 1
    for i in range(ns):
        integrality[y0+i] = 1
        upper[y0+i] = 1

    rows, lbs, ubs = [], [], []
    # Demand equality.
    row = np.zeros(m); row[x0:x0+n] = 1
    rows.append(row); lbs.append(demand_kg); ubs.append(demand_kg)
    # Supplier selection links all route options for that supplier to y_i.
    for i, sid in enumerate(suppliers):
        js = [j for j,o in enumerate(options) if o.supplier_id == sid]
        # One route maximum per supplier.
        row = np.zeros(m)
        for j in js: row[z0+j] = 1
        row[y0+i] = -1
        rows.append(row); lbs.append(0); ubs.append(0)
        # Total quantity for supplier <= capacity * selected.
        cap = max(options[j].capacity_kg for j in js)
        row = np.zeros(m)
        for j in js: row[x0+j] = 1
        row[y0+i] = -cap
        rows.append(row); lbs.append(-np.inf); ubs.append(0)
        # MOQ, using the maximum documented MOQ for the supplier.
        moq = max(options[j].moq_kg for j in js)
        if moq > 0:
            row = np.zeros(m)
            for j in js: row[x0+j] = 1
            row[y0+i] = -moq
            rows.append(row); lbs.append(0); ubs.append(np.inf)
        # x_j <= capacity_j * z_j; z_j <= y_i.
        for j in js:
            row = np.zeros(m); row[x0+j] = 1; row[z0+j] = -min(options[j].capacity_kg,demand_kg)
            rows.append(row); lbs.append(-np.inf); ubs.append(0)
            row = np.zeros(m); row[z0+j] = 1; row[y0+i] = -1
            rows.append(row); lbs.append(-np.inf); ubs.append(0)
    if max_suppliers is not None:
        if max_suppliers < 1: raise ValueError("max_suppliers must be at least 1")
        row = np.zeros(m)
        for i in range(ns): row[y0+i] = 1
        rows.append(row); lbs.append(-np.inf); ubs.append(max_suppliers)
    if budget_inr is not None:
        row = c.copy()
        rows.append(row); lbs.append(-np.inf); ubs.append(budget_inr)

    A = np.vstack(rows)
    result = milp(c=c, integrality=integrality, bounds=Bounds(lower, upper),
                  constraints=LinearConstraint(A, np.array(lbs), np.array(ubs)),
                  options={"time_limit": 30})
    if result.x is None:
        return _empty_result("INFEASIBLE", result.message, material_name, demand_kg)

    allocs = []
    total = float(result.fun)
    supplier_qty = {}
    for j,o in enumerate(options):
        q = float(result.x[x0+j])
        if q > 1e-6:
            allocs.append({
                "supplier_id": o.supplier_id, "supplier": o.supplier_name,
                "route_id": o.route_id, "route": o.route_name,
                "quantity_kg": round(q, 4),
                "purchase_price_per_kg": o.purchase_price_per_kg,
                "freight_per_kg": o.freight_per_kg, "tax_per_kg": o.tax_per_kg,
                "variable_cost_per_kg": o.variable_cost_per_kg,
                "fixed_cost_inr": o.fixed_cost,
                "line_total_inr": round(q*o.variable_cost_per_kg + o.fixed_cost, 2),
                "source_type": o.source_type, "verification_status": o.verification_status,
            })
            supplier_qty[o.supplier_name] = supplier_qty.get(o.supplier_name, 0.0) + q
    total_qty = sum(supplier_qty.values())
    concentration = {k: round(v/total_qty*100, 2) for k,v in supplier_qty.items()}
    landed = total / demand_kg
    savings = baseline_cost_inr-total if baseline_cost_inr is not None else None
    savings_pct = savings/baseline_cost_inr*100 if savings is not None and baseline_cost_inr else None
    return OptimisationResult(
        status="OPTIMAL" if result.success else "FEASIBLE", message=result.message,
        material_name=material_name, demand_kg=demand_kg, total_cost_inr=round(total,2),
        landed_cost_per_kg=round(landed,4), cost_per_tonne_inr=round(landed*1000,2),
        cost_per_20kg_bag_inr=round(landed*20,2), allocations=allocs,
        supplier_count=len(supplier_qty), supplier_concentration=concentration,
        baseline_cost_inr=baseline_cost_inr,
        savings_inr=round(savings,2) if savings is not None else None,
        savings_pct=round(savings_pct,2) if savings_pct is not None else None,
    )


def load_material_listing_summary(db_path: str | Path, material_name: str) -> dict:
    """Read-only audit of existing material listings; never claims full landed cost."""
    uri = Path(db_path).resolve().as_uri() + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute("""SELECT q.quotation_id, s.supplier_name, s.city,
            m.material_name, q.product_grade_spec, q.quoted_price_inr, q.quoted_unit,
            q.pack_size_kg, q.price_inr_per_kg, q.moq, q.gst_tax_basis,
            q.freight_basis, q.lead_time_days, q.source_url, q.data_type,
            q.verification_status, q.include_in_model
            FROM quotations q JOIN suppliers s ON s.supplier_id=q.supplier_id
            JOIN materials m ON m.material_id=q.material_id
            WHERE m.material_name=? ORDER BY q.price_inr_per_kg ASC""", (material_name,)).fetchall()
        records = [dict(r) for r in rows]
        included = [r for r in records if str(r["include_in_model"]).upper()=="Y" and r["price_inr_per_kg"] is not None]
        for r in records:
            r["missing_fields"] = [k for k in ("pack_size_kg","moq","gst_tax_basis","freight_basis","lead_time_days") if r.get(k) in (None, "")]
            r["fully_landed_cost_ready"] = not any(r.get(k) in (None, "") for k in ("freight_basis","gst_tax_basis"))
        return {"material_name":material_name,"listing_count":len(records),
                "included_price_listings":len(included),"records":records,
                "optimisation_readiness":"PRICE_ONLY_DATA" if included else "NO_PRICE_DATA",
                "warning":"Public listing prices only. Freight/tax/capacity are not complete; this is not a verified landed-cost optimisation."}
    finally:
        conn.close()


def _empty_result(status, message, material_name, demand_kg):
    return OptimisationResult(status, str(message), material_name, demand_kg, None, None, None, None,
                              [], 0, {}, None, None, None)


def result_to_dict(result: OptimisationResult) -> dict:
    return asdict(result)
