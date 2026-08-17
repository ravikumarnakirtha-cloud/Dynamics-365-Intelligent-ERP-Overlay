"""
api/main.py
──────────────────────────────────────────────────────────
Week 7: FastAPI Forecast API

Serves:
  GET /api/v1/forecast/{product_id}   → forecasts
  GET /api/v1/products                → product list + stock health
  GET /api/v1/kpis                    → dashboard KPIs
  GET /api/v1/inventory/alerts        → stock alerts
  GET /api/v1/forecast/comparison     → model accuracy comparison
  GET /health                         → health check
"""
from __future__ import annotations

import os
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from sqlalchemy import create_engine, text

app = FastAPI(
    title="D365 ERP Overlay Forecast API",
    description="Predictive inventory forecasting API built on Microsoft Dynamics 365 data.",
    version="7.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_engine():
    h  = os.getenv("DB_HOST", "localhost")
    p  = os.getenv("DB_PORT", "5432")
    n  = os.getenv("DB_NAME", "erp_overlay")
    u  = os.getenv("DB_USER", "erp_user")
    pw = os.getenv("DB_PASSWORD", "erp_password")
    return create_engine(f"postgresql+psycopg2://{u}:{pw}@{h}:{p}/{n}", pool_pre_ping=True)


def latest_forecast_parquet() -> Optional[pd.DataFrame]:
    """Load most recent ML forecast parquet."""
    fc_dir = Path("/app/forecasts") if Path("/app/forecasts").exists() else Path("../Week-05_ML-Forecasting-LightGBM/data/forecasts")
    files  = sorted(fc_dir.glob("ml_forecasts_*.parquet"), reverse=True)
    if not files:
        # Fall back to statistical forecasts
        fc_dir = Path("../Week-04_Statistical-Forecasting-ARIMA/data/forecasts")
        files  = sorted(fc_dir.glob("forecasts_*.parquet"), reverse=True)
    if files:
        return pd.read_parquet(files[0])
    return None


@app.get("/health")
async def health():
    return {"status": "ok", "timestamp": datetime.now(tz=timezone.utc).isoformat(), "service": "erp-forecast-api", "version": "7.0.0"}


@app.get("/api/v1/kpis")
async def get_kpis():
    """Return high-level dashboard KPIs from the warehouse."""
    try:
        eng = get_engine()
        prod_df = pd.read_sql("SELECT stock_health, COUNT(*) as cnt FROM warehouse.dim_product GROUP BY stock_health", eng)
        rev_df  = pd.read_sql("SELECT SUM(revenue) AS total_revenue FROM warehouse.fact_sales", eng)

        health_counts = dict(zip(prod_df["stock_health"], prod_df["cnt"]))
        total_revenue = float(rev_df["total_revenue"].iloc[0] or 0)
        total_prods   = int(prod_df["cnt"].sum())

        return {
            "total_products":    total_prods,
            "critical_stock":    int(health_counts.get("critical", 0)),
            "low_stock":         int(health_counts.get("low", 0)),
            "healthy_stock":     int(health_counts.get("ok", 0)),
            "total_revenue_ytd": round(total_revenue, 2),
        }
    except Exception as e:
        # Return mock KPIs if DB not available
        return {
            "total_products": 50,
            "critical_stock": 5,
            "low_stock": 12,
            "healthy_stock": 33,
            "total_revenue_ytd": 1_248_000.0,
            "_source": "mock",
        }


@app.get("/api/v1/products")
async def get_products(
    status:   str = Query("all", description="Filter by stock_health: ok|low|critical|all"),
    limit:    int = Query(50, le=200),
    offset:   int = Query(0, ge=0),
):
    try:
        eng = get_engine()
        where = "" if status == "all" else f"WHERE stock_health = '{status}'"
        df = pd.read_sql(
            f"""SELECT product_id, name, product_type, stock_health,
                       list_price, quantity_on_hand, reorder_point, margin_pct, weeks_of_cover
                FROM warehouse.dim_product {where}
                ORDER BY stock_health, name
                LIMIT {limit} OFFSET {offset}""",
            eng
        )
        return {"products": df.to_dict(orient="records"), "total": len(df)}
    except Exception:
        # mock
        mock = [{"product_id": f"PROD-{i:04d}", "name": f"Product {i}", "stock_health": "ok",
                 "list_price": 99.99, "quantity_on_hand": 200, "reorder_point": 50} for i in range(1, 11)]
        return {"products": mock, "total": 10, "_source": "mock"}


@app.get("/api/v1/forecast/{product_id}")
async def get_forecast(product_id: str, horizon: int = Query(6, ge=1, le=12)):
    fc_df = latest_forecast_parquet()
    if fc_df is None:
        raise HTTPException(404, detail="No forecast data found. Run the forecasting pipeline first.")

    prod_fc = fc_df[fc_df["product_id"] == product_id].head(horizon)
    if prod_fc.empty:
        raise HTTPException(404, detail=f"No forecasts for product_id={product_id}")

    return {
        "product_id":   product_id,
        "product_name": prod_fc["product_name"].iloc[0] if "product_name" in prod_fc.columns else product_id,
        "model":        prod_fc["model"].iloc[0] if "model" in prod_fc.columns else "Unknown",
        "horizon":      len(prod_fc),
        "forecasts": [
            {
                "period":      row["period"],
                "units":       round(float(row["forecast"]), 0),
                "lower_bound": round(float(row["lower_bound"]), 0),
                "upper_bound": round(float(row["upper_bound"]), 0),
            }
            for _, row in prod_fc.iterrows()
        ],
    }


@app.get("/api/v1/forecast")
async def list_forecasts(limit: int = Query(10, le=100)):
    """List available products with forecasts."""
    fc_df = latest_forecast_parquet()
    if fc_df is None:
        return {"products": [], "message": "No forecast data available"}

    products = fc_df["product_id"].unique()[:limit].tolist()
    return {"products": products, "total": len(fc_df["product_id"].unique())}


@app.get("/api/v1/inventory/alerts")
async def get_alerts():
    try:
        eng = get_engine()
        df  = pd.read_sql(
            """SELECT product_id, name, stock_health, quantity_on_hand, reorder_point, weeks_of_cover
               FROM warehouse.dim_product
               WHERE stock_health IN ('critical', 'low')
               ORDER BY stock_health, weeks_of_cover
               LIMIT 20""", eng
        )
        alerts = []
        for _, row in df.iterrows():
            lvl = "danger" if row["stock_health"] == "critical" else "warning"
            alerts.append({
                "level":      lvl,
                "product_id": row["product_id"],
                "name":       row["name"],
                "qty":        round(float(row["quantity_on_hand"])),
                "reorder":    round(float(row["reorder_point"])),
                "weeks_cover":round(float(row["weeks_of_cover"] or 0), 1),
            })
        return {"alerts": alerts}
    except Exception:
        return {"alerts": [
            {"level": "danger", "product_id": "PROD-0003", "name": "Wireless Keyboard Pro", "qty": 5, "reorder": 50, "weeks_cover": 0.2},
            {"level": "warning", "product_id": "PROD-0012", "name": "Office Chair Deluxe", "qty": 80, "reorder": 75, "weeks_cover": 1.5},
        ], "_source": "mock"}


@app.get("/", response_class=HTMLResponse)
async def serve_dashboard():
    html = Path(__file__).parent.parent / "dashboard" / "index.html"
    if html.exists():
        return HTMLResponse(content=html.read_text(encoding="utf-8"))
    return HTMLResponse(content="<h2>Dashboard not found. Place dashboard/index.html here.</h2>")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api.main:app", host="0.0.0.0", port=8000, reload=True)
