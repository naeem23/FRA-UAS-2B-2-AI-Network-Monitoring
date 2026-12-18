"""Webhook receiver for 5G telemetry alerts and guarded cluster diagnosis."""

from datetime import datetime, timezone
from typing import Any

from src.agent.monitor_agent import diagnose_cluster

try:
    from fastapi import FastAPI
except ImportError:  # Allows standalone Python checks without FastAPI installed
    FastAPI = None  # type: ignore[assignment,misc]


def _extract_event_summary(payload: dict[str, Any]) -> dict[str, Any]:
    """Normalize flat or Alertmanager-style alert payloads into a compact summary."""
    alerts = payload.get("alerts")
    first_alert = alerts[0] if isinstance(alerts, list) and alerts and isinstance(alerts[0], dict) else {}

    top_labels = payload.get("labels") if isinstance(payload.get("labels"), dict) else {}
    alert_labels = first_alert.get("labels") if isinstance(first_alert.get("labels"), dict) else {}
    labels = alert_labels or top_labels

    alertname = payload.get("alertname") or first_alert.get("alertname") or labels.get("alertname")
    severity = payload.get("severity") or first_alert.get("severity") or labels.get("severity")
    status = payload.get("status") or first_alert.get("status") or "received"

    summary: dict[str, Any] = {
        "alertname": alertname,
        "severity": severity,
        "status": status,
    }
    if isinstance(alerts, list):
        summary["alerts_count"] = len(alerts)
    return summary


def handle_webhook_event(payload: dict[str, Any], include_diagnosis: bool = True) -> dict[str, Any]:
    """Process an incoming alert payload and optionally attach cluster diagnosis."""
    safe_payload = payload if isinstance(payload, dict) else {}
    result: dict[str, Any] = {
        "received": True,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "keys": sorted(safe_payload.keys()),
        "event": _extract_event_summary(safe_payload),
    }
    if include_diagnosis:
        try:
            result["diagnosis"] = diagnose_cluster()
        except Exception as exc:
            result["diagnosis"] = None
            result["diagnosis_error"] = str(exc)
    return result


if FastAPI is not None:
    app = FastAPI(title="AI Network Monitoring Webhook", version="0.3.0")

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/webhook")
    def receive_webhook(payload: dict[str, Any], include_diagnosis: bool = True) -> dict[str, Any]:
        return handle_webhook_event(payload, include_diagnosis=include_diagnosis)
