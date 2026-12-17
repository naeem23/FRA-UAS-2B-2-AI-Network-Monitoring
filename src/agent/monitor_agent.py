import json
from typing import Any
from src.tools.docker_inspector import get_container_logs, list_containers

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
        findings.append({
            "container": c["name"],
            "status": c["status"],
            "key_errors": error_lines[-3:],
        })
    return {
        "total_containers": len(containers),
        "unhealthy_count": len(unhealthy),
        "restarting_count": len(restarting),
        "restarting_findings": findings,
    }

if __name__ == "__main__":
    print(json.dumps(diagnose_cluster(), indent=2))
