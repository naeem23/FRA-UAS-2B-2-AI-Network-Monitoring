# FRA-UAS Mobile Computing (WiSe 2026/27) — 2B-2: AI Network Monitoring

5G user-plane telemetry collection and anomaly detection prototype built with **Open5GS**, **UERANSIM**, and **Python** (`pandas`, `scikit-learn`) inside an Ubuntu 26.04 LTS Multipass VM (`fiveg-lab`) on Apple Silicon.

## Sprint 1 Progress
- Verified end-to-end 5G PDU session and user-plane connectivity (`uesimtun0` `10.45.0.2` <-> UPF `10.45.0.1`).
- Extended `src/anomaly_monitor.py` to collect **RTT**, **Jitter (`mdev`)**, **Packet Loss (%)**, throughput (`Mbps`), and packet counters into `results/measurements/telemetry_dataset.csv`.
- Compared a static **Rule-Based** detector against an unsupervised **IsolationForest** baseline and documented initial threshold/feature limitations for upcoming sprints.

## Run Telemetry & Baseline Check
python3 src/anomaly_monitor.py
