# Seminar Handout: AI Agents for Autonomous Network Monitoring (Issue #16)

## 1. What Is an AI Agent?
An AI agent is an LLM-driven system that perceives state, plans steps, calls tools, and iterates toward a goal.

## 2. Core Components
- Perception: Reads telemetry, container logs, metrics, and alert payloads.
- Reasoning & Planning: Decomposes tasks into ordered steps (e.g., ReAct).
- Tool Calling: Invokes structured functions/APIs instead of guessing live data.
- Memory: Keeps incident context and runbook references.

## 3. 5G Core Monitoring Workflow
- Webhook receives an anomaly event (such as UPF high CPU or container restarts).
- Agent runs read-only inspection tools for logs, stats, and events.
- Findings are correlated to identify likely root causes and next checks.

## 4. Safety & Guardrails
- Human approval before any state-changing or restart action.
- Step/token limits to prevent infinite loops or unexpected costs.
- Credentials stay strictly in local .env files and out of Git.
