# ⚙️ Week 6 — Apache Airflow Orchestration

## 🎯 Week Goal
Automate the entire pipeline with Apache Airflow DAGs. A daily DAG runs extraction → ETL → warehouse → forecasting. A weekly DAG does a full refresh with watermark clearing.

---

## 📦 What's Inside

```
Week-06_Airflow-Orchestration/
├── docker-compose.yml            ← ERP DB + Airflow + Mock D365
├── requirements.txt
├── dags/
│   ├── erp_extraction_dag.py     ← Daily at 02:00 UTC (8 tasks)
│   └── erp_weekly_full_refresh_dag.py ← Sunday at 01:00 UTC
├── plugins/
└── logs/
```

---

## 🚀 Quick Start

```bash
cd Week-06_Airflow-Orchestration
docker compose up -d --build

# Wait for airflow-init to finish (~60s)
docker compose logs -f airflow-init

# Open Airflow UI
open http://localhost:8080
# Login: admin / admin
```

---

## ✅ Test Commands

### 1. Trigger pipeline manually
```bash
# In Airflow UI: DAGs → erp_overlay_daily_pipeline → Trigger DAG
# Or via CLI:
docker exec airflow_scheduler airflow dags trigger erp_overlay_daily_pipeline
```

### 2. Check DAG status
```bash
docker exec airflow_scheduler airflow dags list
docker exec airflow_scheduler airflow tasks list erp_overlay_daily_pipeline
```

### 3. View logs
```bash
docker compose logs -f airflow-scheduler
```

### 4. Test individual tasks
```bash
docker exec airflow_scheduler airflow tasks test erp_overlay_daily_pipeline health_check_d365 2024-01-01
```

---

## 🌐 Service URLs

| Service | URL | Credentials |
|---------|-----|-------------|
| Airflow UI | http://localhost:8080 | admin / admin |
| Mock D365 | http://localhost:8001 | — |
| PostgreSQL | localhost:5432 | erp_user / erp_password |

---

## 🧹 Teardown
```bash
docker compose down -v
```

---

## 📚 Learning Objectives
- Airflow DAG structure: operators, dependencies, XCom
- LocalExecutor vs CeleryExecutor
- PythonOperator vs BashOperator
- Walk-forward schedule with `catchup=False`
- Task-level retries and failure handling
