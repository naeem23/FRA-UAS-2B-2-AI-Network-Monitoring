import json
from typing import Any
from src.agent.monitor_agent import diagnose_cluster
from src.tools.docker_inspector import get_container_logs, list_containers

def _normalize_tail(tail: Any, default: int = 10, max_tail: int = 100) -> int:
    if tail is None:
        return default
    if isinstance(tail, bool) or not isinstance(tail, int):
        raise ValueError("tail must be an integer")
    if tail < 1:
        return 1
    return min(tail, max_tail)

def get_container_status(container_name: str, tail: int = 6) -> dict[str, Any]:
    if not isinstance(container_name, str) or not container_name.strip():
        return {"container": container_name, "found": False, "status": "invalid_name"}
    safe_tail = _normalize_tail(tail, default=6, max_tail=100)
    containers = list_containers()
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
        if any(k in line for k in ("ERROR", "WARNING", "Failed"))
    ][-3:]
    return {
        "container": matched["name"],
        "found": True,
        "status": matched["status"],
        "recent_errors": recent_errors,
    }

def diagnose_5g_cluster(tail: int = 10) -> dict[str, Any]:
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

def execute_tool_call(tool_call: dict[str, Any]) -> dict[str, Any]:
    name = tool_call.get("name", "")
    args = tool_call.get("arguments") or {}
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

def simulate_tool_call_cycle(container_name: str) -> dict[str, Any]:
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
