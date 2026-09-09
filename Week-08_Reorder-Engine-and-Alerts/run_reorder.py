"""Run Week 8 reorder plan generation."""
from reorder.plan_runner import run
result = run()
print(f"\nReorder Plan Summary:")
for k, v in result.items():
    print(f"  {k}: {v}")
