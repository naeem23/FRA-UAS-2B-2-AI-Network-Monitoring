# Docker Monitoring Basics & Minimal FastAPI Webhook (Issue #14)

Short team notes covering essential Docker observability commands and how to run the minimal FastAPI webhook prototype from a clean clone.

## 1. Docker Monitoring Commands

- **Logs (`docker logs`)**
  - View logs: `docker logs <container>`
  - Follow live logs: `docker logs -f --tail 100 <container>`
  - Filter by time: `docker logs --since 10m <container>`
- **Resource Usage (`docker stats`)**
  - Live CPU, memory, network, and disk I/O: `docker stats`
  - Single snapshot (no stream): `docker stats --no-stream`
- **Daemon Events (`docker events`)**
  - Stream container lifecycle events: `docker events`
  - Filter by container start/stop/die: `docker events --filter event=start --filter event=die`

## 2. Minimal FastAPI Webhook

Source: `src/webhook/app.py`

### Setup & Run (from clean clone)

- Create venv & install dependencies:
  `python3 -m venv .venv && source .venv/bin/activate && pip install -r src/webhook/requirements.txt`
- Start server:
  `uvicorn src.webhook.app:app --host 0.0.0.0 --port 8000`

### Verify Endpoints

- Health check:
  `curl http://127.0.0.1:8000/health`
- Test webhook payload:
  `curl -X POST http://127.0.0.1:8000/webhook -H "Content-Type: application/json" -d "{\"event\": \"high_latency\", \"severity\": \"warning\"}"`
