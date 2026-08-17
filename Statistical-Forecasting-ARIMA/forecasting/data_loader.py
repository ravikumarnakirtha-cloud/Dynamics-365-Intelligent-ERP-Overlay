"""
forecasting/data_loader.py
──────────────────────────────────────────────────────────
Week 4: Load time-series data from the warehouse for forecasting.
"""
from __future__ import annotations
import os
import pandas as pd
import numpy as np
from sqlalchemy import create_engine
import logging

log = logging.getLogger(__name__)


def _engine():
    h  = os.getenv("DB_HOST", "localhost")
    p  = os.getenv("DB_PORT", "5432")
    n  = os.getenv("DB_NAME", "erp_overlay")
    u  = os.getenv("DB_USER", "erp_user")
    pw = os.getenv("DB_PASSWORD", "erp_password")
    return create_engine(f"postgresql+psycopg2://{u}:{pw}@{h}:{p}/{n}", pool_pre_ping=True)


def load_monthly_sales_series(product_id: str | None = None) -> pd.DataFrame:
    """Load monthly sales aggregation as time series."""
    eng = _engine()
    sql = """
        SELECT
            fs.product_key,
            dp.product_id,
            dp.name AS product_name,
            dd.year,
            dd.month,
            dd.full_date::date AS period_start,
            SUM(fs.quantity) AS units_sold,
            SUM(fs.revenue)  AS revenue
        FROM warehouse.fact_sales fs
        JOIN warehouse.dim_product dp ON fs.product_key = dp.product_key
        JOIN warehouse.dim_date    dd ON fs.date_key    = dd.date_key
        {where}
        GROUP BY fs.product_key, dp.product_id, dp.name, dd.year, dd.month, dd.full_date
        ORDER BY dp.product_id, dd.year, dd.month
    """
    where = f"WHERE dp.product_id = '{product_id}'" if product_id else ""
    df = pd.read_sql(sql.format(where=where), eng)
    df["period_start"] = pd.to_datetime(df["period_start"])
    return df


def generate_synthetic_series(n_products: int = 5, n_months: int = 24) -> pd.DataFrame:
    """Generate synthetic monthly demand for testing without a DB."""
    rng = np.random.default_rng(42)
    rows = []
    for i in range(n_products):
        product_id = f"PROD-{i+1:04d}"
        base_demand = rng.integers(50, 500)
        for m in range(n_months):
            trend    = m * rng.uniform(0.5, 2.0)
            seasonal = np.sin(2 * np.pi * m / 12) * base_demand * 0.2
            noise    = rng.normal(0, base_demand * 0.1)
            units    = max(0, base_demand + trend + seasonal + noise)
            period   = pd.Timestamp("2023-01-01") + pd.DateOffset(months=m)
            rows.append({
                "product_id":   product_id,
                "product_name": f"Product {i+1}",
                "period_start": period,
                "units_sold":   round(units, 0),
                "revenue":      round(units * rng.uniform(20, 200), 2),
            })
    return pd.DataFrame(rows)
