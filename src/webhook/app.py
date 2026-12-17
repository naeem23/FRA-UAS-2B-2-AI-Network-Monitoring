from datetime import datetime, timezone
from typing import Any
from src.agent.monitor_agent import diagnose_cluster

try:
    from fastapi import FastAPI
except ImportError:  # Allows standalone Python checks without FastAPI installed
    FastAPI = None  # type: ignore[assignment,misc]

def handle_webhook_event(payload: dict[str, Any], include_diagnosis: bool = True) -> dict[str, Any]:
    result: dict[str, Any] = {
        "received": True,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "keys": sorted(payload.keys()),
    }
    if include_diagnosis:
        result["diagnosis"] = diagnose_cluster()
    return result

if FastAPI is not None:
    app = FastAPI(title="AI Network Monitoring Webhook", version="0.2.0")

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/webhook")
    def receive_webhook(payload: dict[str, Any]) -> dict[str, Any]:
        return handle_webhook_event(payload, include_diagnosis=True)
