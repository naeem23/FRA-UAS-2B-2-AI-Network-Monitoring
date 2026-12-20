"""Guarded read-only tool-calling demo for 5G core and cluster diagnostics."""

import json
from typing import Any

from src.agent.monitor_agent import diagnose_cluster
from src.tools.docker_inspector import get_container_logs, list_containers

ERROR_KEYWORDS = ("ERROR", "WARNING", "Failed")


def _normalize_tail(tail: Any, default: int = 10, max_tail: int = 100) -> int:
    """Normalize tail count into [1, max_tail] and reject booleans or non-ints."""
    if tail is None:
        return default
    if isinstance(tail, bool) or not isinstance(tail, int):
        raise ValueError("tail must be an integer")
    if tail < 1:
        return 1
    return min(tail, max_tail)


def get_container_status(container_name: str, tail: int = 6) -> dict[str, Any]:
    """Return runtime status and recent error/warning lines for a container."""
    if not isinstance(container_name, str) or not container_name.strip():
        return {"container": container_name, "found": False, "status": "invalid_name"}

    safe_tail = _normalize_tail(tail, default=6, max_tail=100)
    containers = list_containers()
    if containers and len(containers) == 1 and "error" in containers[0] and "name" not in containers[0]:
        return {
            "container": container_name,
            "found": False,
            "status": "inspector_error",
            "error": containers[0]["error"],
        }

    matched = next(
        (c for c in containers if c.get("name", "").lower() == container_name.lower()),
        None,
    )
    if matched is None:
        return {
            "container": container_name,
            "found": False,
            "status": "not_found",
        }

    logs_info = get_container_logs(matched["name"], tail=safe_tail)
    recent_errors = [
        line for line in logs_info.get("logs", [])
        if any(k in line for k in ERROR_KEYWORDS)
    ][-3:]
    return {
        "container": matched["name"],
        "found": True,
        "status": matched["status"],
        "recent_errors": recent_errors,
    }


def diagnose_5g_cluster(tail: int = 10) -> dict[str, Any]:
    """Run read-only cluster-wide diagnosis with normalized tail lines."""
    return diagnose_cluster(tail=_normalize_tail(tail, default=10, max_tail=100))


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_container_status",
            "description": "Read-only runtime status and recent error/warning logs for a 5G core or RAN container.",
            "parameters": {
                "type": "object",
                "properties": {
                    "container_name": {
                        "type": "string",
                        "description": "Name of the container (e.g., pcf, udr, upf, amf, smf, db).",
                    },
                    "tail": {
                        "type": "integer",
                        "description": "Number of recent log lines to inspect (default 6).",
                    },
                },
                "required": ["container_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "diagnose_5g_cluster",
            "description": "Read-only cluster-wide diagnosis identifying unhealthy/restarting containers and shared root causes.",
            "parameters": {
                "type": "object",
                "properties": {
                    "tail": {
                        "type": "integer",
                        "description": "Number of log lines per restarting container to inspect (default 10).",
                    }
                },
                "required": [],
            },
        },
    },
]

DISPATCH: dict[str, Any] = {
    "get_container_status": get_container_status,
    "diagnose_5g_cluster": diagnose_5g_cluster,
}


def execute_tool_call(tool_call: Any) -> dict[str, Any]:
    """Validate and dispatch a single tool call through the allow-list."""
    if not isinstance(tool_call, dict):
        return {"error": "invalid_tool_call", "detail": "tool_call must be a dict"}

    name = tool_call.get("name", "")
    if not isinstance(name, str) or not name.strip():
        return {"error": "invalid_tool_call", "detail": "tool name must be a non-empty string"}

    args = tool_call.get("arguments")
    if args is None:
        args = {}
    if not isinstance(args, dict):
        return {"error": "invalid_arguments", "detail": "arguments must be a dict"}

    tool_fn = DISPATCH.get(name)
    if tool_fn is None:
        return {
            "error": "unsupported_tool",
            "tool": name,
            "available_tools": sorted(DISPATCH.keys()),
        }

    try:
        return tool_fn(**args)
    except (TypeError, ValueError) as exc:
        return {"error": "invalid_tool_arguments", "tool": name, "detail": str(exc)}


def execute_tool_calls(tool_calls: list[Any]) -> list[dict[str, Any]]:
    """Execute a sequence of tool calls safely and return each result."""
    if not isinstance(tool_calls, list):
        return [{"error": "invalid_tool_calls", "detail": "tool_calls must be a list"}]
    return [execute_tool_call(call) for call in tool_calls]


def simulate_tool_call_cycle(container_name: str) -> dict[str, Any]:
    """Simulate a single tool-call request and result cycle."""
    llm_tool_call = {
        "name": "get_container_status",
        "arguments": {"container_name": container_name},
    }
    tool_result = execute_tool_call(llm_tool_call)
    return {
        "tool_call": llm_tool_call,
        "tool_result": tool_result,
    }


if __name__ == "__main__":
    print(json.dumps(simulate_tool_call_cycle("pcf"), indent=2))
