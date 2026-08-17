"""
dags/erp_weekly_full_refresh_dag.py
──────────────────────────────────────────────────────────
Week 6: Weekly Full Refresh DAG

Runs every Sunday at 01:00 UTC.
Clears watermarks and re-extracts all entities.
"""
from datetime import timedelta
from airflow import DAG
from airflow.operators.bash   import BashOperator
from airflow.operators.empty  import EmptyOperator
from airflow.utils.dates      import days_ago

DEFAULT_ARGS = {
    "owner":           "erp-team",
    "retries":         1,
    "retry_delay":     timedelta(minutes=10),
    "start_date":      days_ago(1),
    "email_on_failure": False,
}

WEEK1_DIR = "/opt/airflow/weeks/Week-01_D365-Data-Extraction"

with DAG(
    dag_id="erp_weekly_full_refresh",
    description="Weekly full re-extraction with watermark clear",
    schedule="0 1 * * 0",   # Sunday 01:00 UTC
    default_args=DEFAULT_ARGS,
    catchup=False,
    max_active_runs=1,
    tags=["erp", "full-refresh"],
) as dag:

    start = EmptyOperator(task_id="start")

    full_refresh = BashOperator(
        task_id="full_refresh_extraction",
        bash_command=f"cd {WEEK1_DIR} && python run_extraction.py --full-refresh",
    )

    end = EmptyOperator(task_id="end")

    start >> full_refresh >> end
