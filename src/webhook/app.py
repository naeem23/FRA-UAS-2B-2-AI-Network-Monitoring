from datetime import datetime, timezone
from typing import Any
from src.agent.monitor_agent import diagnose_cluster

try:
    from fastapi import FastAPI
except ImportError:  # Allows standalone Python checks without FastAPI installed
    FastAPI = None  # type: ignore[assignment,misc]

def _extract_event_summary(payload: dict[str, Any]) -> dict[str, Any]:
    labels = payload.get("labels") if isinstance(payload.get("labels"), dict) else {}
    return {
        "alertname": payload.get("alertname") or labels.get("alertname"),
        "severity": payload.get("severity") or labels.get("severity"),
        "status": payload.get("status") or "received",
    }

def handle_webhook_event(payload: dict[str, Any], include_diagnosis: bool = True) -> dict[str, Any]:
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
    def receive_webhook(payload: dict[str, Any]) -> dict[str, Any]:
        return handle_webhook_event(payload, include_diagnosis=True)
