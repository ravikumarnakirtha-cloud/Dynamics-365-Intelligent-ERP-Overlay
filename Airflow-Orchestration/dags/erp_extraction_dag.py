"""
dags/erp_extraction_dag.py
──────────────────────────────────────────────────────────
Week 6: Daily D365 Extraction + ETL + Forecasting DAG

Schedule: Daily at 02:00 UTC
Tasks:
  1. health_check_d365      - Verify mock D365 is up
  2. run_extraction          - Extract from D365 (or mock)
  3. validate_manifest       - Check extraction manifest
  4. run_etl                 - Clean → Transform → Load
  5. refresh_warehouse       - Populate warehouse dimensions + facts
  6. run_forecasts           - Statistical forecasting
  7. run_ml_forecast         - ML (LightGBM) forecasting
  8. notify_success          - Log summary
"""
from __future__ import annotations

from datetime import datetime, timedelta
import subprocess
import json
from pathlib import Path

from airflow import DAG
from airflow.operators.python import PythonOperator, BranchPythonOperator
from airflow.operators.empty  import EmptyOperator
from airflow.operators.bash   import BashOperator
from airflow.utils.dates      import days_ago

# ── Default args ──────────────────────────────────────────────
DEFAULT_ARGS = {
    "owner":            "erp-team",
    "depends_on_past":  False,
    "email_on_failure": False,
    "email_on_retry":   False,
    "retries":          2,
    "retry_delay":      timedelta(minutes=5),
    "start_date":       days_ago(1),
}

WEEK1_DIR = "/opt/airflow/weeks/Week-01_D365-Data-Extraction"
WEEK2_DIR = "/opt/airflow/weeks/Week-02_ETL-Pipeline-Clean-Transform"
WEEK3_DIR = "/opt/airflow/weeks/Week-03_PostgreSQL-Warehouse-and-Analytics-Views"
WEEK4_DIR = "/opt/airflow/weeks/Week-04_Statistical-Forecasting-ARIMA"
WEEK5_DIR = "/opt/airflow/weeks/Week-05_ML-Forecasting-LightGBM"


def check_d365_health(**ctx):
    import httpx
    try:
        resp = httpx.get("http://mock-d365:8001/health", timeout=10)
        resp.raise_for_status()
        ctx["ti"].xcom_push(key="d365_status", value="healthy")
        print("D365 Mock API: HEALTHY")
    except Exception as e:
        raise RuntimeError(f"D365 health check failed: {e}")


def validate_manifest(**ctx):
    manifest_path = Path(WEEK1_DIR) / "data/staging/extraction_manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Manifest not found: {manifest_path}")
    manifest = json.loads(manifest_path.read_text())
    status   = manifest.get("overall_status", "unknown")
    records  = manifest.get("total_records", 0)
    print(f"Manifest status: {status} | records: {records}")
    if status == "failed":
        raise RuntimeError("Extraction manifest reports FAILED status")
    ctx["ti"].xcom_push(key="total_records", value=records)


def log_summary(**ctx):
    records = ctx["ti"].xcom_pull(key="total_records", task_ids="validate_manifest") or 0
    run_id  = ctx["run_id"]
    print(f"""
╔══════════════════════════════════════════╗
║    ERP Overlay Pipeline — Complete       ║
║    Run ID : {run_id[:8]}...              ║
║    Records: {records:,}                  ║
╚══════════════════════════════════════════╝
    """)


# ── DAG Definition ────────────────────────────────────────────
with DAG(
    dag_id="erp_overlay_daily_pipeline",
    description="D365 ERP Overlay: Extraction → ETL → Warehouse → Forecast",
    schedule="0 2 * * *",       # Daily at 02:00 UTC
    default_args=DEFAULT_ARGS,
    catchup=False,
    max_active_runs=1,
    tags=["erp", "d365", "forecasting"],
) as dag:

    start = EmptyOperator(task_id="start")

    health_check = PythonOperator(
        task_id="health_check_d365",
        python_callable=check_d365_health,
    )

    extraction = BashOperator(
        task_id="run_extraction",
        bash_command=f"cd {WEEK1_DIR} && python run_extraction.py",
        cwd=WEEK1_DIR,
    )

    validate = PythonOperator(
        task_id="validate_manifest",
        python_callable=validate_manifest,
    )

    etl = BashOperator(
        task_id="run_etl",
        bash_command=f"cd {WEEK2_DIR} && python run_etl.py",
        cwd=WEEK2_DIR,
    )

    warehouse = BashOperator(
        task_id="refresh_warehouse",
        bash_command=f"cd {WEEK3_DIR} && python run_warehouse.py",
        cwd=WEEK3_DIR,
    )

    statistical_fc = BashOperator(
        task_id="run_statistical_forecasts",
        bash_command=f"cd {WEEK4_DIR} && python run_forecasts.py",
        cwd=WEEK4_DIR,
    )

    ml_fc = BashOperator(
        task_id="run_ml_forecast",
        bash_command=f"cd {WEEK5_DIR} && python run_ml.py",
        cwd=WEEK5_DIR,
    )

    summary = PythonOperator(
        task_id="log_summary",
        python_callable=log_summary,
    )

    end = EmptyOperator(task_id="end")

    # ── Task dependencies ─────────────────────────────────────
    start >> health_check >> extraction >> validate >> etl >> warehouse
    warehouse >> [statistical_fc, ml_fc] >> summary >> end
