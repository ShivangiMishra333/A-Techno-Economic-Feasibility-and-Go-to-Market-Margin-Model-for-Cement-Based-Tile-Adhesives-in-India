"""Transportation costing and supplier-to-factory route validation.

No route distance, freight rate, transit time or capacity is inferred. A route
is costable only when its inputs are explicitly supplied with provenance.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Optional, Iterable
import math


@dataclass(frozen=True)
class RouteInput:
    route_id: str
    supplier_id: int
    supplier_name: str
    origin: str
    destination: str
    mode: str = "ROAD"
    road_distance_km: Optional[float] = None
    freight_rate_inr_per_tonne_km: Optional[float] = None
    freight_per_trip_inr: Optional[float] = None
    vehicle_capacity_kg: Optional[float] = None
    transit_days: Optional[float] = None
    source: Optional[str] = None
    verified: bool = False


@dataclass(frozen=True)
class TransportCost:
    route_id: str
    supplier_id: int
    supplier_name: str
    origin: str
    destination: str
    mode: str
    distance_km: Optional[float]
    quantity_kg: float
    freight_total_inr: Optional[float]
    freight_per_kg_inr: Optional[float]
    freight_per_tonne_inr: Optional[float]
    transit_days: Optional[float]
    status: str
    missing_fields: tuple[str, ...]
    source: Optional[str]
    verified: bool


def calculate_route_cost(route: RouteInput, quantity_kg: float) -> TransportCost:
    """Calculate freight using either INR/tonne-km or explicit trip charge.

    For tonne-km pricing: freight = rate * distance_km * quantity_tonnes.
    For per-trip pricing: number of trips is ceil(quantity / vehicle capacity).
    A trip charge without vehicle capacity is incomplete, not guessed.
    """
    if quantity_kg <= 0:
        raise ValueError("quantity_kg must be greater than zero")
    missing = []
    if not route.origin: missing.append("origin")
    if not route.destination: missing.append("destination")
    if route.road_distance_km is None: missing.append("road_distance_km")
    elif route.road_distance_km <= 0: raise ValueError("road_distance_km must be positive")

    total = None
    if route.freight_rate_inr_per_tonne_km is not None:
        if route.freight_rate_inr_per_tonne_km < 0: raise ValueError("freight rate cannot be negative")
        if route.road_distance_km is not None:
            total = route.freight_rate_inr_per_tonne_km * route.road_distance_km * (quantity_kg / 1000.0)
        else:
            missing.append("freight_cost_requires_distance")
    elif route.freight_per_trip_inr is not None:
        if route.freight_per_trip_inr < 0: raise ValueError("trip freight cannot be negative")
        if route.vehicle_capacity_kg is None or route.vehicle_capacity_kg <= 0:
            missing.append("vehicle_capacity_kg")
        else:
            trips = math.ceil(quantity_kg / route.vehicle_capacity_kg)
            total = trips * route.freight_per_trip_inr
    else:
        missing.append("freight_rate_or_trip_charge")

    if route.transit_days is None: missing.append("transit_days")
    elif route.transit_days < 0: raise ValueError("transit_days cannot be negative")
    if not route.source: missing.append("source")

    # Route costing can be complete even if transit time is unknown. Keep the
    # route cost but mark it incomplete for delivery-constrained decisions.
    cost_missing = [x for x in missing if x not in ("transit_days", "source")]
    status = "COSTED" if total is not None and not cost_missing else "INCOMPLETE"
    perkg = total / quantity_kg if total is not None else None
    return TransportCost(
        route_id=route.route_id, supplier_id=route.supplier_id,
        supplier_name=route.supplier_name, origin=route.origin,
        destination=route.destination, mode=route.mode,
        distance_km=route.road_distance_km, quantity_kg=quantity_kg,
        freight_total_inr=round(total, 2) if total is not None else None,
        freight_per_kg_inr=round(perkg, 6) if perkg is not None else None,
        freight_per_tonne_inr=round(perkg * 1000, 2) if perkg is not None else None,
        transit_days=route.transit_days, status=status,
        missing_fields=tuple(sorted(set(missing))), source=route.source,
        verified=route.verified,
    )


def compare_routes(routes: Iterable[RouteInput], quantity_kg: float) -> list[dict]:
    """Return costed routes first, then incomplete routes; no missing values filled."""
    results = [asdict(calculate_route_cost(r, quantity_kg)) for r in routes]
    return sorted(results, key=lambda r: (
        r["status"] != "COSTED",
        float("inf") if r["freight_total_inr"] is None else r["freight_total_inr"],
        r["route_id"],
    ))


def route_is_delivery_feasible(cost: TransportCost, deadline_days: Optional[float]) -> tuple[bool, str]:
    if deadline_days is None:
        return True, "No delivery deadline specified."
    if cost.transit_days is None:
        return False, "Transit time missing; delivery deadline cannot be verified."
    if cost.transit_days > deadline_days:
        return False, f"Transit time {cost.transit_days} days exceeds deadline {deadline_days} days."
    return True, "Documented transit time meets the deadline."
