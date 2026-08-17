# 🌐 Week 7 — FastAPI Forecast REST API + Live Dashboard

## 🎯 Week Goal
Expose all forecasting and inventory data through a production-quality FastAPI REST API. Serve a live Chart.js dashboard at the root URL that visualises forecasts, alerts, and KPIs.

---

## 📦 What's Inside

```
Week-07_FastAPI-Forecast-API-and-Dashboard/
├── docker-compose.yml
├── Dockerfile.api
├── requirements.txt              ← FastAPI, uvicorn, SQLAlchemy, httpx
├── run_api.py                    ← uvicorn startup
├── api/
│   └── main.py                   ← All endpoints + CORS + HTML serving
└── dashboard/
    └── index.html                ← Chart.js dark-mode dashboard
```

---

## 🚀 Quick Start

```bash
cd Week-07_FastAPI-Forecast-API-and-Dashboard
pip install -r requirements.txt
python run_api.py
open http://localhost:8000
```

### Or with Docker
```bash
docker compose up -d --build
open http://localhost:8000
```

---

## ✅ Test Commands

### 1. Health check
```bash
curl http://localhost:8000/health | python3 -m json.tool
```

### 2. KPIs
```bash
curl http://localhost:8000/api/v1/kpis | python3 -m json.tool
```

### 3. Inventory alerts
```bash
curl http://localhost:8000/api/v1/inventory/alerts | python3 -m json.tool
```

### 4. Get forecast for a product
```bash
curl "http://localhost:8000/api/v1/forecast/PROD-0001?horizon=6" | python3 -m json.tool
```

### 5. List all forecastable products
```bash
curl http://localhost:8000/api/v1/forecast | python3 -m json.tool
```

### 6. Swagger UI
```
http://localhost:8000/docs
```

### 7. Run tests
```bash
pytest tests/ -v
```

---

## 🌐 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET | `/api/v1/kpis` | Dashboard KPIs |
| GET | `/api/v1/products` | Product list with stock health |
| GET | `/api/v1/forecast/{product_id}` | 6-month demand forecast |
| GET | `/api/v1/forecast` | List forecastable products |
| GET | `/api/v1/inventory/alerts` | Critical/low stock alerts |

---

## 🧹 Teardown
```bash
docker compose down -v
```

---

## 📚 Learning Objectives
- FastAPI routing with type-safe query params
- CORS middleware for dashboard integration
- Fallback to mock data when DB is unavailable
- Chart.js real-time dashboard with forecast confidence bands
