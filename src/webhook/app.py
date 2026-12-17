from datetime import datetime, timezone
from typing import Any
from fastapi import FastAPI

app = FastAPI(title="AI Network Monitoring Webhook", version="0.1.0")

@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}

@app.post("/webhook")
def receive_webhook(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "received": True,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "keys": sorted(payload.keys()),
    }
