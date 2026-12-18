"""Read-only Docker inspection helpers for 5G core and RAN containers."""

import json
import re
import subprocess
from typing import Any

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
DEFAULT_TAIL = 20
MAX_TAIL = 500
DEFAULT_TIMEOUT_SEC = 10.0


def strip_ansi(text: str) -> str:
    """Remove ANSI terminal escape sequences from text."""
    return ANSI_RE.sub("", text)


def _normalize_tail(tail: Any, default: int = DEFAULT_TAIL, max_tail: int = MAX_TAIL) -> int:
    """Normalize log tail line count into a safe positive integer range."""
    if isinstance(tail, bool) or not isinstance(tail, int):
        return default
    return max(1, min(tail, max_tail))


def list_containers(timeout_sec: float = DEFAULT_TIMEOUT_SEC) -> list[dict[str, str]]:
    """Return container name and status pairs via read-only `docker ps -a`."""
    cmd = ["docker", "ps", "-a", "--format", "{{.Names}}|{{.Status}}"]
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=False,
            timeout=timeout_sec,
        )
    except subprocess.TimeoutExpired:
        return [{"error": f"docker ps timed out after {timeout_sec}s"}]
    except FileNotFoundError:
        return [{"error": "docker binary not found"}]

    if proc.returncode != 0:
        return [{"error": proc.stderr.strip() or "docker ps failed"}]

    items: list[dict[str, str]] = []
    for line in proc.stdout.splitlines():
        if "|" in line:
            name, status = line.split("|", 1)
            items.append({"name": name, "status": status})
    return items


def get_container_logs(
    container_name: str,
    tail: int = DEFAULT_TAIL,
    timeout_sec: float = DEFAULT_TIMEOUT_SEC,
) -> dict[str, Any]:
    """Fetch sanitized tail log lines for a single container."""
    clean_name = container_name.strip() if isinstance(container_name, str) else ""
    safe_tail = _normalize_tail(tail)
    if not clean_name:
        return {
            "container": container_name,
            "ok": False,
            "tail": safe_tail,
            "logs": [],
            "error": "container_name must be a non-empty string",
        }

    cmd = ["docker", "logs", "--tail", str(safe_tail), clean_name]
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=False,
            timeout=timeout_sec,
        )
    except subprocess.TimeoutExpired:
        return {
            "container": clean_name,
            "ok": False,
            "tail": safe_tail,
            "logs": [],
            "error": f"docker logs timed out after {timeout_sec}s",
        }
    except FileNotFoundError:
        return {
            "container": clean_name,
            "ok": False,
            "tail": safe_tail,
            "logs": [],
            "error": "docker binary not found",
        }

    output = strip_ansi((proc.stdout + proc.stderr).strip())
    lines = [line for line in output.splitlines() if line.strip()]
    result: dict[str, Any] = {
        "container": clean_name,
        "ok": proc.returncode == 0,
        "tail": safe_tail,
        "logs": lines,
    }
    if proc.returncode != 0:
        result["error"] = output or f"docker logs exited with code {proc.returncode}"
    return result


if __name__ == "__main__":
    print(json.dumps({"containers": list_containers(), "pcf": get_container_logs("pcf", 6)}, indent=2))
