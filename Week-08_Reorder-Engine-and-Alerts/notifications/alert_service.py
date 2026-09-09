"""
notifications/alert_service.py
──────────────────────────────────────────────────────────
Week 8: Alert notification service.
Publishes reorder alerts to: console, webhook, and/or database.
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Optional
import os

import httpx

log = logging.getLogger(__name__)


@dataclass
class Alert:
    level:       str   # critical | warning | info
    product_id:  str
    product_name:str
    message:     str
    quantity:    float
    recommend:   float
    timestamp:   str = ""

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now(tz=timezone.utc).isoformat()


class AlertService:
    """Dispatch alerts through configured channels."""

    def __init__(self, webhook_url: Optional[str] = None):
        self.webhook_url = webhook_url or os.getenv("ALERT_WEBHOOK_URL")

    def send(self, alert: Alert) -> bool:
        icon = {"critical":"🔴","warning":"🟡","info":"🔵"}.get(alert.level, "⚪")
        msg  = f"{icon} [{alert.level.upper()}] {alert.product_name} — {alert.message}"
        log.warning(msg) if alert.level == "critical" else log.info(msg)

        if self.webhook_url:
            self._send_webhook(alert)
        return True

    def send_many(self, alerts: list[Alert]) -> int:
        return sum(1 for a in alerts if self.send(a))

    def _send_webhook(self, alert: Alert):
        try:
            payload = {"text": f"[ERP Alert] {alert.level.upper()}: {alert.product_name} — {alert.message}",
                       "alert": asdict(alert)}
            httpx.post(self.webhook_url, json=payload, timeout=5)
        except Exception as e:
            log.error(f"Webhook failed: {e}")
