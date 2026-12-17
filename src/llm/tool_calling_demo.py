import json
from typing import Any

# Example tool (function) that an LLM can invoke via structured arguments
def get_container_status(container_name: str) -> dict[str, Any]:
    simulated_states = {
        "amf": {"status": "running", "cpu_pct": 12.4, "restarts": 0},
        "upf": {"status": "degraded", "cpu_pct": 89.2, "restarts": 3},
        "smf": {"status": "running", "cpu_pct": 18.1, "restarts": 0},
    }
    return {
        "container": container_name,
        **simulated_states.get(container_name.lower(), {"status": "unknown", "cpu_pct": 0.0, "restarts": 0}),
    }

# JSON schema sent to the LLM describing available tools
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_container_status",
            "description": "Retrieve current runtime status and CPU usage for a 5G core container.",
            "parameters": {
                "type": "object",
                "properties": {
                    "container_name": {
                        "type": "string",
                        "description": "Name of the container (e.g., amf, smf, upf).",
                    }
                },
                "required": ["container_name"],
            },
        },
    }
]

DISPATCH = {"get_container_status": get_container_status}

def simulate_tool_call_cycle(container_name: str) -> dict[str, Any]:
    # 1. Model selects tool and outputs structured arguments
    llm_tool_call = {
        "name": "get_container_status",
        "arguments": {"container_name": container_name},
    }
    # 2. Application executes the local Python function
    tool_fn = DISPATCH[llm_tool_call["name"]]
    tool_result = tool_fn(**llm_tool_call["arguments"])
    # 3. Result is returned to the model for the final natural-language answer
    return {
        "tool_call": llm_tool_call,
        "tool_result": tool_result,
    }

if __name__ == "__main__":
    print(json.dumps(simulate_tool_call_cycle("upf"), indent=2))
