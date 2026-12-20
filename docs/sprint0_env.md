# Sprint 0: Environment & Reproducibility Baseline

- **Target System:** Multipass Ubuntu VM (`fiveg-lab`) on Apple Silicon (`arm64`)
- **5G & Testbed Stack:** Open5GS (`v2.8.0`), UERANSIM (`v3.3.0`), MongoDB (`6.0`), WebUI (`9999/tcp`)
- **Tunnel Interface:** `uesimtun0` (`10.45.0.2/16`) inside `ue` container
- **Runtime:** Python `3.14.4` (`numpy 2.3.5`, `pandas 2.3.3`, `scikit-learn 1.7.2`)
- **Repository Workflow:** Incremental commits on branch `rosi` with real measurements and no synthetic anomaly labels or hardcoded thresholds.
