import json
import re
from collections import Counter
from typing import Any
from src.tools.docker_inspector import get_container_logs, list_containers

MONGO_FAIL_RE = re.compile(r"Failed to connect to server \[([^\]]+)\]")


def _extract_root_cause(error_lines: list[str]) -> str:
    for line in reversed(error_lines):
        m = MONGO_FAIL_RE.search(line)
        if m:
            return f"Database connection failed ({m.group(1)})"
    if error_lines:
        # strip leading timestamp and trailing c source location like (ogs-mongoc.c:120)
        cleaned = re.sub(r"^\d{2}/\d{2}\s+\d{2}:\d{2}:\d{2}\.\d+:\s*", "", error_lines[-1])
        return re.sub(r"\s*\([^)]+\.c:\d+\)\s*$", "", cleaned).strip()
    return "Restarting without captured error/warning lines"


def diagnose_cluster(tail: int = 10) -> dict[str, Any]:
    containers = list_containers()
    unhealthy = [
        c for c in containers
        if "name" in c and not c["status"].startswith("Up")
    ]
    restarting = [c for c in unhealthy if "Restarting" in c["status"]]
    findings = []
    for c in restarting:
        log_info = get_container_logs(c["name"], tail=tail)
        error_lines = [
            line for line in log_info["logs"]
            if any(k in line for k in ("ERROR", "WARNING", "Failed"))
        ]
        root_cause = _extract_root_cause(error_lines)
        findings.append({
            "container": c["name"],
            "status": c["status"],
            "root_cause": root_cause,
            "key_errors": error_lines[-3:],
        })
    cause_counts = Counter(item["root_cause"] for item in findings)
    shared_root_causes = [
        {"root_cause": cause, "affected_count": count}
        for cause, count in cause_counts.items()
        if count > 1
    ]
    return {
        "total_containers": len(containers),
        "unhealthy_count": len(unhealthy),
        "restarting_count": len(restarting),
        "shared_root_causes": shared_root_causes,
        "restarting_findings": findings,
    }


if __name__ == "__main__":
    print(json.dumps(diagnose_cluster(), indent=2))
