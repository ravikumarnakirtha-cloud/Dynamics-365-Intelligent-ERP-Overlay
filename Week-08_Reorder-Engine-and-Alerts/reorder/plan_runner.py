"""
reorder/plan_runner.py
──────────────────────────────────────────────────────────
Week 8: Generate full reorder plan from DB + forecasts.
"""
from __future__ import annotations

import json
import os
import logging
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine

from .engine import ReorderEngine

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s — %(message)s")
log = logging.getLogger("reorder.plan_runner")

OUTPUT_DIR = Path("data/reorder_plans")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def load_products():
    try:
        h  = os.getenv("DB_HOST","localhost"); p=os.getenv("DB_PORT","5432")
        n  = os.getenv("DB_NAME","erp_overlay"); u=os.getenv("DB_USER","erp_user")
        pw = os.getenv("DB_PASSWORD","erp_password")
        eng = create_engine(f"postgresql+psycopg2://{u}:{pw}@{h}:{p}/{n}", pool_pre_ping=True)
        return pd.read_sql("SELECT * FROM warehouse.dim_product WHERE is_current = true", eng).to_dict("records")
    except Exception:
        log.warning("DB not available — using synthetic products")
        import numpy as np
        rng = np.random.default_rng(42)
        return [{"product_id":f"PROD-{i:04d}","name":f"Product {i}","standard_cost":float(rng.integers(5,200)),
                 "quantity_on_hand":float(rng.integers(0,500)),"reorder_point":float(rng.integers(30,100)),
                 "vendor_id":f"VEND-{rng.integers(1,10):02d}"} for i in range(1,51)]


def load_forecasts() -> dict[str, float]:
    fc_dir = Path("../Week-05_ML-Forecasting-LightGBM/data/forecasts")
    files  = sorted(fc_dir.glob("ml_forecasts_*.parquet"), reverse=True)
    if not files:
        return {}
    df = pd.read_parquet(files[0])
    return df.groupby("product_id")["forecast"].sum().to_dict()


def run():
    log.info("Generating reorder plan …")
    products  = load_products()
    forecasts = load_forecasts()

    engine = ReorderEngine(ordering_cost=50.0, holding_rate=0.25, service_level=0.95, lead_time_days=14)
    recs   = engine.evaluate_all(products, forecasts)

    ts = datetime.now(tz=timezone.utc).strftime("%Y%m%d_%H%M%S")

    # Save full plan
    plan = [asdict(r) for r in recs]
    json_path = OUTPUT_DIR / f"reorder_plan_{ts}.json"
    json_path.write_text(json.dumps(plan, indent=2, default=str), encoding="utf-8")

    # Save only triggered items as parquet
    triggered = [r for r in recs if r.trigger]
    if triggered:
        df = pd.DataFrame([asdict(r) for r in triggered])
        df.to_parquet(OUTPUT_DIR / f"reorder_triggered_{ts}.parquet", index=False)

    summary = {
        "run_timestamp": datetime.now(tz=timezone.utc).isoformat(),
        "total_products": len(recs),
        "triggered":  len(triggered),
        "critical":   sum(1 for r in recs if r.priority == "critical" and r.trigger),
        "high":       sum(1 for r in recs if r.priority == "high" and r.trigger),
        "total_order_value": round(sum(r.recommended_order for r in triggered), 2),
    }
    log.info(f"Plan: {summary['triggered']} triggered ({summary['critical']} critical, {summary['high']} high)")
    log.info(f"Plan saved → {json_path}")
    return summary


if __name__ == "__main__":
    run()
