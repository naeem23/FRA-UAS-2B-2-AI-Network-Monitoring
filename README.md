# FRA-UAS 2B-2: AI Network Monitoring for 5G Core (Open5GS + UERANSIM)

This repository contains the prototype, telemetry datasets, evaluation scripts, and automated diagnosis tools for **Group 2 (AI Network Monitoring)** in the Mobile Computing project at Frankfurt University of Applied Sciences (FRA-UAS).

The system monitors a containerized 5G Core testbed (**Open5GS** + **UERANSIM**), collects active and passive QoS/network metrics, detects anomalies using unsupervised machine learning (`IsolationForest`), and routes alerts through a guarded webhook and LLM tool-calling pipeline to inspect container logs for root-cause diagnosis.

## System Architecture

5G Testbed (Multipass VM):
- UERANSIM (gNB + UEs) <==> Open5GS Core (AMF, SMF, UPF, ...) over NGAP / GTP-U

Collection & Anomaly Detection:
- src/collectors/metrics_collector.py
- src/passive_collector.py
- src/detect/ml.py and src/unsupervised_detector.py
- src/anomaly_monitor.py

Alertmanager Webhook & Diagnosis Pipeline:
- src/webhook/app.py (HTTP alert receiver for single & batch payloads)
- src/llm/tool_calling_demo.py (validated tool calls)
- src/tools/docker_inspector.py (timeout & tail limits)
- src/agent/monitor_agent.py (cluster diagnosis agent)

## End-to-End Flow
1. **5G Traffic & Control Plane:** Open5GS and UERANSIM handle UE registration, PDU session establishment, and user-plane data traffic.
2. **Telemetry Collection:** Active and passive collectors record latency, packet behavior, throughput, and container/system signals into CSV datasets under `results/measurements/`.
3. **Anomaly Detection:** `IsolationForest`-based detectors evaluate baseline vs. loaded and `tc` delay-injected runs to flag abnormal network states.
4. **Evaluation & Signal Agreement:** Scripts in `src/eval/` summarize runs, compare baseline vs. loaded scenarios, and check agreement between signals.
5. **Webhook & Guarded Diagnosis:** Incoming Alertmanager payloads hit `src/webhook/app.py`. When diagnosis is triggered, `src/tools/docker_inspector.py` fetches container logs with strict input validation, tail limits, and subprocess timeouts before passing context to the diagnosis agent.

## Repository Structure
- `.env.example` — Template for LLM and runtime environment variables
- `build-files/` — Open5GS environment and container build configs
- `docs/` — Architecture notes, Wireshark capture notes, seminar slides/handouts
- `results/evaluations/` — JSON summaries, comparisons, and signal agreement outputs
- `results/measurements/` — CSV datasets (baseline, loaded, tc_delay, passive live runs)
- `results/screenshots/` — Wireshark registration & PDU session screenshots
- `results/wireshark/` — Full 5G flow pcap captures
- `scripts/generate_ai_agents_slides.py` — Slide generator script
- `src/agent/monitor_agent.py` — Diagnosis agent wiring
- `src/collectors/metrics_collector.py` — 5G telemetry collector
- `src/config/llm_env.py` — Environment config loader
- `src/detect/ml.py` — ML anomaly detection module
- `src/eval/` — `run_summarizer.py`, `scenario_comparator.py`, `signal_agreement_analyzer.py`
- `src/llm/tool_calling_demo.py` — Guarded tool-calling demo and validation
- `src/tools/docker_inspector.py` — Safe Docker log inspection (timeout + tail limit)
- `src/webhook/app.py` — Alertmanager webhook handler (single & batch payloads)
- `src/anomaly_monitor.py` — Connects anomaly monitoring with cluster diagnosis
- `src/passive_collector.py` — Passive live telemetry collector
- `src/unsupervised_detector.py` — Unsupervised anomaly detector
- `tests/test_webhook_and_guardrails.py` — 10 mock-isolated unit tests

## Setup & Configuration
1. Copy `.env.example` to `.env` if you are running the LLM diagnosis demo:
   `cp .env.example .env`
2. Install webhook dependencies:
   `pip install -r src/webhook/requirements.txt`

## Running Components & Evaluation
- **Unit Tests:** `PYTHONPATH=. python3 -m unittest discover -s tests -v`
- **Evaluation Scripts:**
  - `python3 src/eval/run_summarizer.py`
  - `python3 src/eval/scenario_comparator.py`
  - `python3 src/eval/signal_agreement_analyzer.py`
- **Alertmanager Webhook:** `python3 src/webhook/app.py`

## Security & Guardrails
- `src/tools/docker_inspector.py` restricts container log reads using allowlist/input validation, explicit tail limits, and subprocess timeouts.
- `src/llm/tool_calling_demo.py` validates tool arguments before invoking inspection helpers.
- Never commit real API keys or secrets—keep them only in your local `.env` file (ignored via `.gitignore`).
