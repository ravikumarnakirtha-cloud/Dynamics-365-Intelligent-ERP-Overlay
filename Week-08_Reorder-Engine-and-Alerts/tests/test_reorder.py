"""Tests for Week 8 Reorder Engine."""
import pytest
from reorder.engine import ReorderEngine, EOQCalculator, SafetyStockCalculator


def test_eoq_basic():
    calc = EOQCalculator(ordering_cost=50, holding_rate=0.25)
    eoq  = calc.calculate(annual_demand=1000, unit_cost=10)
    assert eoq > 0
    # Classic EOQ = sqrt(2*1000*50 / 2.5) ≈ 200
    assert 180 <= eoq <= 220


def test_safety_stock():
    calc = SafetyStockCalculator(service_level=0.95, lead_time_days=14)
    ss   = calc.calculate(demand_std_dev=50)
    assert ss > 0


def test_reorder_triggers():
    engine = ReorderEngine()
    rec = engine.evaluate_product(
        product_id="P001", product_name="Test",
        current_qty=10.0, reorder_point=50.0,
        unit_cost=20.0, monthly_demand=100.0, demand_std=15.0,
    )
    assert rec.trigger is True
    assert rec.priority in ("critical", "high")
    assert rec.recommended_order > 0


def test_no_reorder_when_stocked():
    engine = ReorderEngine()
    rec = engine.evaluate_product(
        product_id="P001", product_name="Test",
        current_qty=500.0, reorder_point=50.0,
        unit_cost=20.0, monthly_demand=100.0, demand_std=15.0,
    )
    assert rec.trigger is False
    assert rec.recommended_order == 0
