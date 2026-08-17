# 📈 Week 4 — Statistical Forecasting (SMA, ETS, ARIMA)

## 🎯 Week Goal
Implement three statistical forecasting models for monthly inventory demand. Compare their accuracy using MAE/RMSE/MAPE. Output 6-month forecasts as JSON + Parquet for the dashboard and reorder engine.

---

## 📦 What's Inside

```
Week-04_Statistical-Forecasting-ARIMA/
├── docker-compose.yml
├── Dockerfile.forecaster
├── requirements.txt              ← statsmodels, scikit-learn, numpy, matplotlib
├── run_forecasts.py              ← Entry point
└── forecasting/
    ├── data_loader.py            ← Load from warehouse or use synthetic data
    ├── statistical.py            ← SimpleMovingAverage, ExponentialSmoothing, ARIMAForecaster
    └── forecast_runner.py        ← Run all models → save JSON + Parquet
```

---

## 🚀 Quick Start

```bash
cd Week-04_Statistical-Forecasting-ARIMA
pip install -r requirements.txt
python run_forecasts.py
```

---

## ✅ Test Commands

### 1. Run forecasts
```bash
python run_forecasts.py
ls -lh data/forecasts/
```

### 2. Check output
```bash
python3 -c "
import pandas as pd
import glob, os
files = sorted(glob.glob('data/forecasts/*.parquet'), reverse=True)
if files:
    df = pd.read_parquet(files[0])
    print(df.groupby(['product_id','model'])[['forecast']].mean().head(15))
"
```

### 3. Run tests
```bash
pytest tests/ -v
```

### 4. Run with Docker
```bash
docker compose up -d --build && docker compose logs -f forecaster
```

---

## 🧹 Teardown
```bash
docker compose down -v
```

---

## 📚 Learning Objectives
- Simple Moving Average (SMA) with configurable window
- Exponential smoothing (ETS) with α parameter
- ARIMA(p,d,q) via statsmodels with graceful fallback
- MAE, RMSE, MAPE evaluation metrics
- Confidence intervals (95%) for all models
