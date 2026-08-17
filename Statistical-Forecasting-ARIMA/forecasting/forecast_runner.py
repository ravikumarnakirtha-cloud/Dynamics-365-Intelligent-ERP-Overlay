"""
forecasting/forecast_runner.py
──────────────────────────────────────────────────────────
Week 4: Run all forecasts and save results to JSON + Parquet.
"""
from __future__ import annotations

import json
import logging
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from .data_loader   import generate_synthetic_series
from .statistical   import SimpleMovingAverage, ExponentialSmoothing, ARIMAForecaster

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s — %(message)s")
log = logging.getLogger("forecast_runner")

OUTPUT_DIR = Path("data/forecasts")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

HORIZON = 6  # months


def run_forecasts():
    log.info("Loading demand data …")
    df = generate_synthetic_series(n_products=5, n_months=24)

    all_results = []
    models = [
        SimpleMovingAverage(window=3),
        ExponentialSmoothing(alpha=0.3),
        ARIMAForecaster(order=(1, 1, 1)),
    ]

    for product_id, group in df.groupby("product_id"):
        product_name = group["product_name"].iloc[0]
        series = group.set_index("period_start")["units_sold"].sort_index()

        for model in models:
            try:
                result = model.fit_predict(series, HORIZON, product_id, product_name)
                all_results.append(asdict(result))
                log.info(f"  {product_id} [{result.model}] → {result.forecast[:3]} ...")
            except Exception as e:
                log.error(f"  {product_id} [{type(model).__name__}] FAILED: {e}")

    # Save to JSON
    ts = datetime.now(tz=timezone.utc).strftime("%Y%m%d_%H%M%S")
    json_path = OUTPUT_DIR / f"forecasts_{ts}.json"
    json_path.write_text(json.dumps(all_results, indent=2, default=str), encoding="utf-8")

    # Save to Parquet (flatten)
    rows = []
    for r in all_results:
        for i, period in enumerate(r["periods"]):
            rows.append({
                "product_id":   r["product_id"],
                "product_name": r["product_name"],
                "model":        r["model"],
                "period":       period,
                "forecast":     r["forecast"][i],
                "lower_bound":  r["lower_bound"][i],
                "upper_bound":  r["upper_bound"][i],
                "mae":          r["mae"],
                "rmse":         r["rmse"],
            })

    fc_df = pd.DataFrame(rows)
    parquet_path = OUTPUT_DIR / f"forecasts_{ts}.parquet"
    fc_df.to_parquet(parquet_path, index=False)

    log.info(f"Forecasts saved → {json_path}")
    log.info(f"Forecasts saved → {parquet_path}")
    log.info(f"Total forecast rows: {len(rows)}")
    return all_results


if __name__ == "__main__":
    run_forecasts()
