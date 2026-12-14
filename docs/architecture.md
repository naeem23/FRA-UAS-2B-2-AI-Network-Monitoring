# 2B-2: AI Network Monitoring Architecture

## Overview
This module monitors user-plane health of a containerized 5G testbed (Open5GS + UERANSIM over Docker) and compares rule-based thresholding with unsupervised anomaly detection (`IsolationForest`).

## Data Sources
- **UE Data Plane (`uesimtun0`):** RX/TX bytes and packets per second, plus ICMP RTT to UPF (`10.45.0.1`).
- **UPF Data Plane (`ogstun`):** RX/TX bytes and packets per second.
- **Dataset Output:** `results/measurements/telemetry_dataset.csv`.

## Detection Methods
1. **Rule-Based Detector:** Flags anomalies on negative/high RTT or severe throughput drop (`upf_rx_mbps < 10.0`).
2. **AI Anomaly Detector (`IsolationForest`):** Trained on normal traffic telemetry features (`rtt_ms`, `ue_tx_mbps`, `ue_rx_mbps`, `upf_rx_mbps`, `ue_pkts`, `upf_pkts`) to detect deviations from baseline behavior.
