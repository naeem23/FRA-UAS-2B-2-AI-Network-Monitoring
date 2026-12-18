# LLM Tool Calling Basics (Issue #15)

Short team notes explaining how LLM tool calling works and how to run the local demo from a clean clone without requiring an active API key or extra packages.

## 1. How Tool Calling Works

Tool calling (function calling) allows an LLM to interact with external systems using structured JSON rather than guessing live data:

1. **Declare Tools:** Send a JSON Schema (`name`, `description`, `parameters`) alongside the prompt.
2. **Model Requests a Call:** Instead of answering directly, the LLM returns the tool name and structured arguments.
3. **Execute Locally:** Your application validates the arguments, runs the actual Python function (e.g., querying Docker or Prometheus), and captures the result.
4. **Final Response:** Pass the tool output back to the LLM so it can summarize findings and suggest next actions.

## 2. Clean-Clone Demo

Source: `src/llm/tool_calling_demo.py` (Python standard library only, no API key required).

Run:

`python3 src/llm/tool_calling_demo.py`

Expected output: JSON showing the structured `tool_call` request for `get_container_status("upf")` and the corresponding `tool_result`.
