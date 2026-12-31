"""Connect supplier price records and explicit transport routes to the MILP solver.

Only records with explicit price, grade approval, capacity, freight and tax treatment
are admitted to a fully costed optimisation. Missing facts are reported, never filled.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import Optional, Sequence

from .procurement_optimizer import SupplierRouteOption, solve_procurement
from .transportation_engine import RouteInput, calculate_route_cost, route_is_delivery_feasible


@dataclass(frozen=True)
class SupplierMaterialInput:
    supplier_id: int
    supplier_name: str
    material_id: int
    material_name: str
    grade: str
    purchase_price_per_kg: Optional[float]
    capacity_kg: Optional[float]
    moq_kg: Optional[float]
    tax_per_kg: Optional[float]
    tax_treatment_known: bool
    grade_compatible: bool
    source_type: str = "PUBLIC_LISTING"
    verification_status: str = "UNVERIFIED"


@dataclass
class NetworkBuildResult:
    options: list[SupplierRouteOption]
    eligible_pairs: int
    excluded: list[dict]
    route_audit: list[dict]


def build_supplier_route_options(
    suppliers: Sequence[SupplierMaterialInput],
    routes: Sequence[RouteInput],
    demand_kg: float,
    delivery_deadline_days: Optional[float] = None,
) -> NetworkBuildResult:
    """Build fully costed supplier-route options and retain exclusion reasons."""
    if demand_kg <= 0:
        raise ValueError("demand_kg must be greater than zero")
    options: list[SupplierRouteOption] = []
    excluded: list[dict] = []
    route_audit: list[dict] = []
    for s in suppliers:
        reasons = []
        if not s.grade_compatible: reasons.append("GRADE_NOT_APPROVED")
        if s.purchase_price_per_kg is None: reasons.append("PURCHASE_PRICE_MISSING")
        elif s.purchase_price_per_kg < 0: reasons.append("INVALID_PURCHASE_PRICE")
        if s.capacity_kg is None: reasons.append("SUPPLIER_CAPACITY_MISSING")
        elif s.capacity_kg <= 0: reasons.append("INVALID_SUPPLIER_CAPACITY")
        if s.tax_per_kg is None or not s.tax_treatment_known: reasons.append("TAX_TREATMENT_INCOMPLETE")
        if reasons:
            excluded.append({"supplier_id": s.supplier_id, "supplier": s.supplier_name, "reasons": reasons})
            continue
        supplier_routes = [r for r in routes if r.supplier_id == s.supplier_id]
        if not supplier_routes:
            excluded.append({"supplier_id": s.supplier_id, "supplier": s.supplier_name,
                             "reasons": ["NO_ROUTE_INPUT"]})
            continue
        for route in supplier_routes:
            cost = calculate_route_cost(route, demand_kg)
            feasible, delivery_reason = route_is_delivery_feasible(cost, delivery_deadline_days)
            route_audit.append({**asdict(cost), "delivery_feasible": feasible,
                                "delivery_reason": delivery_reason})
            if cost.status != "COSTED":
                excluded.append({"supplier_id": s.supplier_id, "supplier": s.supplier_name,
                                 "route_id": route.route_id,
                                 "reasons": ["ROUTE_FREIGHT_INCOMPLETE", *cost.missing_fields]})
                continue
            if not feasible:
                excluded.append({"supplier_id": s.supplier_id, "supplier": s.supplier_name,
                                 "route_id": route.route_id, "reasons": ["DELIVERY_DEADLINE_NOT_VERIFIED_OR_MET"]})
                continue
            options.append(SupplierRouteOption(
                supplier_id=s.supplier_id, supplier_name=s.supplier_name,
                material_id=s.material_id, material_name=s.material_name, grade=s.grade,
                purchase_price_per_kg=float(s.purchase_price_per_kg),
                freight_per_kg=float(cost.freight_per_kg_inr),
                capacity_kg=float(s.capacity_kg), moq_kg=float(s.moq_kg or 0.0),
                route_id=route.route_id, route_name=f"{route.origin} to {route.destination}",
                tax_per_kg=float(s.tax_per_kg), source_type=s.source_type,
                verification_status=s.verification_status,
            ))
    return NetworkBuildResult(options, len(options), excluded, route_audit)


def optimise_supplier_network(
    suppliers: Sequence[SupplierMaterialInput], routes: Sequence[RouteInput],
    demand_kg: float, material_name: str,
    budget_inr: Optional[float] = None, max_suppliers: Optional[int] = None,
    delivery_deadline_days: Optional[float] = None,
    baseline_cost_inr: Optional[float] = None,
) -> dict:
    built = build_supplier_route_options(suppliers, routes, demand_kg, delivery_deadline_days)
    result = solve_procurement(built.options, demand_kg, material_name, budget_inr,
                               max_suppliers, baseline_cost_inr)
    return {"optimisation": asdict(result), "eligible_supplier_route_pairs": built.eligible_pairs,
            "excluded_options": built.excluded, "route_audit": built.route_audit,
            "data_quality_note": "Only explicitly costed, grade-approved options were optimised. "
                                 "Missing tax treatment, capacity, freight or delivery evidence was not inferred."}
