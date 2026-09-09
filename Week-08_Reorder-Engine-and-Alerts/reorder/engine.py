"""
reorder/engine.py
──────────────────────────────────────────────────────────
Week 8: Intelligent Reorder Engine

Calculates optimal reorder quantities using:
  - Economic Order Quantity (EOQ)
  - Safety Stock (service level based)
  - Reorder Point (ROP)
  - ML forecast integration
"""
from __future__ import annotations

import math
import logging
from dataclasses import dataclass
from typing import Optional

log = logging.getLogger(__name__)


@dataclass
class ReorderRecommendation:
    product_id:          str
    product_name:        str
    current_qty:         float
    reorder_point:       float
    trigger:             bool
    eoq:                 float
    safety_stock:        float
    rop_with_safety:     float
    recommended_order:   float
    forecast_demand_6m:  Optional[float]
    vendor_id:           Optional[str]
    priority:            str   # critical | high | normal
    reason:              str


class EOQCalculator:
    """Economic Order Quantity: sqrt(2*D*S / H)"""

    def __init__(
        self,
        ordering_cost:   float = 50.0,   # S: cost per order
        holding_rate:    float = 0.25,   # H: annual holding cost as fraction of item cost
    ):
        self.ordering_cost = ordering_cost
        self.holding_rate  = holding_rate

    def calculate(self, annual_demand: float, unit_cost: float) -> float:
        if annual_demand <= 0 or unit_cost <= 0:
            return 0.0
        H = unit_cost * self.holding_rate
        eoq = math.sqrt(2 * annual_demand * self.ordering_cost / H)
        return round(eoq, 0)


class SafetyStockCalculator:
    """Safety stock = Z * σ_d * sqrt(lead_time)"""

    Z_LEVELS = {0.90: 1.282, 0.95: 1.645, 0.99: 2.326}

    def __init__(self, service_level: float = 0.95, lead_time_days: int = 14):
        self.z            = self.Z_LEVELS.get(service_level, 1.645)
        self.lead_time    = lead_time_days / 30.0  # convert to months

    def calculate(self, demand_std_dev: float) -> float:
        ss = self.z * demand_std_dev * math.sqrt(self.lead_time)
        return round(max(ss, 0), 0)


class ReorderEngine:
    """
    Main reorder engine.

    Takes product data + forecasts → emits ReorderRecommendation list.
    """

    def __init__(
        self,
        ordering_cost:   float = 50.0,
        holding_rate:    float = 0.25,
        service_level:   float = 0.95,
        lead_time_days:  int   = 14,
    ):
        self._eoq = EOQCalculator(ordering_cost, holding_rate)
        self._ss  = SafetyStockCalculator(service_level, lead_time_days)

    def evaluate_product(
        self,
        product_id:      str,
        product_name:    str,
        current_qty:     float,
        reorder_point:   float,
        unit_cost:       float,
        monthly_demand:  float,
        demand_std:      float,
        vendor_id:       Optional[str] = None,
        forecast_6m:     Optional[float] = None,
    ) -> ReorderRecommendation:

        # Use 6m forecast if available, else monthly × 12
        annual_demand = (forecast_6m * 2) if forecast_6m else (monthly_demand * 12)
        if annual_demand <= 0:
            annual_demand = 1.0

        eoq       = self._eoq.calculate(annual_demand, unit_cost)
        ss        = self._ss.calculate(demand_std)
        rop       = (monthly_demand * (14 / 30.0)) + ss  # lead-time demand + safety

        trigger   = current_qty <= reorder_point

        if current_qty <= 0:
            priority = "critical"
        elif current_qty <= reorder_point * 0.5:
            priority = "critical"
        elif current_qty <= reorder_point:
            priority = "high"
        else:
            priority = "normal"

        recommended = max(eoq, reorder_point * 2 - current_qty, 0) if trigger else 0.0

        reason = (
            f"Stock ({current_qty:.0f}) ≤ ROP ({reorder_point:.0f}). "
            f"EOQ={eoq:.0f}, Safety={ss:.0f}."
        ) if trigger else (
            f"Stock ({current_qty:.0f}) above ROP ({reorder_point:.0f}). No action required."
        )

        return ReorderRecommendation(
            product_id=product_id, product_name=product_name,
            current_qty=current_qty, reorder_point=reorder_point,
            trigger=trigger, eoq=eoq, safety_stock=ss, rop_with_safety=round(rop, 0),
            recommended_order=round(recommended, 0),
            forecast_demand_6m=forecast_6m, vendor_id=vendor_id,
            priority=priority, reason=reason,
        )

    def evaluate_all(self, products: list[dict], forecasts: dict[str, float] = {}) -> list[ReorderRecommendation]:
        results = []
        for p in products:
            rec = self.evaluate_product(
                product_id=p.get("product_id", "unknown"),
                product_name=p.get("name", "Unknown"),
                current_qty=float(p.get("quantity_on_hand", 0)),
                reorder_point=float(p.get("reorder_point", 50)),
                unit_cost=float(p.get("standard_cost", 10)),
                monthly_demand=float(p.get("quantity_on_hand", 0)) / 4,  # proxy
                demand_std=float(p.get("quantity_on_hand", 0)) / 8,
                vendor_id=p.get("vendor_id"),
                forecast_6m=forecasts.get(p.get("product_id", "")),
            )
            results.append(rec)
            if rec.trigger:
                log.info(f"REORDER TRIGGERED: {p.get('name','')} [{rec.priority}] → order {rec.recommended_order}")

        return sorted(results, key=lambda r: ({"critical":0,"high":1,"normal":2}[r.priority], -r.recommended_order))
