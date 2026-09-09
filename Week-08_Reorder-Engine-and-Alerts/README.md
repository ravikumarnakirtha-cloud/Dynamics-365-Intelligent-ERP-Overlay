# 🛒 Week 8 — Intelligent Reorder Engine + Alert System

## 🎯 Week Goal
Implement the EOQ (Economic Order Quantity) + Safety Stock calculation engine that translates forecasts and current inventory into concrete purchase order recommendations. Alert service dispatches notifications for critical items.

---

## 📦 What's Inside

```
Week-08_Reorder-Engine-and-Alerts/
├── docker-compose.yml
├── Dockerfile.reorder
├── requirements.txt
├── run_reorder.py                ← Entry point
└── reorder/
    ├── engine.py                 ← EOQCalculator, SafetyStockCalculator, ReorderEngine
    └── plan_runner.py            ← Load products + forecasts → generate plan
└── notifications/
    └── alert_service.py          ← AlertService: console + webhook
```

---

## 🚀 Quick Start

```bash
cd Week-08_Reorder-Engine-and-Alerts
pip install -r requirements.txt
python run_reorder.py
```

---

## ✅ Test Commands

### 1. Generate reorder plan
```bash
python run_reorder.py
ls -lh data/reorder_plans/
```

### 2. View triggered items
```bash
python3 -c "
import json, glob
files = sorted(glob.glob('data/reorder_plans/reorder_plan_*.json'), reverse=True)
if files:
    plan = json.loads(open(files[0]).read())
    triggered = [p for p in plan if p['trigger']]
    print(f'Total: {len(plan)} | Triggered: {len(triggered)}')
    for t in triggered[:5]:
        print(f'  {t["product_name"]}: order {t["recommended_order"]} units [{t["priority"]}]')
"
```

### 3. Run tests
```bash
pytest tests/ -v
```

### 4. Test EOQ formula
```bash
python3 -c "
from reorder.engine import EOQCalculator
eoq = EOQCalculator(ordering_cost=50, holding_rate=0.25)
print(f'EOQ (D=1000, cost=10): {eoq.calculate(1000, 10)}')  # expect ~200
"
```

### 5. Run with Docker
```bash
docker compose up -d --build && docker compose logs -f reorder-engine
```

---

## 🧹 Teardown
```bash
docker compose down -v
```

---

## 📚 Learning Objectives
- EOQ formula: sqrt(2DS/H)
- Safety stock: Z × σ_d × sqrt(lead_time)
- Reorder point: lead-time demand + safety stock
- Priority classification (critical/high/normal)
- Webhook notification pattern for alerts
