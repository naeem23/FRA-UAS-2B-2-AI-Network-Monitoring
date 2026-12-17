import json
import re
import subprocess
from typing import Any

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)

def list_containers() -> list[dict[str, str]]:
    cmd = ["docker", "ps", "-a", "--format", "{{.Names}}|{{.Status}}"]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        return [{"error": proc.stderr.strip() or "docker ps failed"}]
    items = []
    for line in proc.stdout.splitlines():
        if "|" in line:
            name, status = line.split("|", 1)
            items.append({"name": name, "status": status})
    return items

def get_container_logs(container_name: str, tail: int = 20) -> dict[str, Any]:
    cmd = ["docker", "logs", "--tail", str(tail), container_name]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    output = strip_ansi((proc.stdout + proc.stderr).strip())
    return {
        "container": container_name,
        "ok": proc.returncode == 0,
        "tail": tail,
        "logs": [line for line in output.splitlines() if line.strip()],
    }

if __name__ == "__main__":
    print(json.dumps({"containers": list_containers(), "pcf": get_container_logs("pcf", 6)}, indent=2))
