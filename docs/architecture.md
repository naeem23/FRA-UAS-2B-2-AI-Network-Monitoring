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

## Signals and Metrics to Monitor

### 1. User-Plane Latency & Reachability Signals
| Signal / Metric | Interface / Source | Role in Monitoring |
|---|---|---|
| `rtt_ms` | ICMP probe from `uesimtun0` to UPF (`10.45.0.1`) | Captures round-trip latency spikes, reachability faults, or invalid/negative probe values |
| `jitter_ms` | Derived from consecutive RTT samples | Highlights latency variance and short-term link instability |
| `packet_loss_pct` | ICMP probe packet loss rate | Indicates packet drops across the RAN/UPF data path |

### 2. Throughput & Packet Counter Signals
| Signal / Metric | Interface / Source | Role in Monitoring |
|---|---|---|
| `ue_tx_mbps`, `ue_rx_mbps` | `uesimtun0` byte deltas over sample window | Tracks uplink/downlink user-plane data rates at the UE interface |
| `upf_rx_mbps` (and UPF RX/TX) | `ogstun` byte deltas over sample window | Tracks core user-plane throughput; sudden drops signal path stall or bottleneck |
| `ue_pkts`, `upf_pkts` | `uesimtun0` & `ogstun` packet counters | Detects packet-rate shifts even when payload sizes are small or bursty |

### 3. Container Runtime, Log & Diagnosis Signals
| Signal / Metric | Source | Role in Monitoring |
|---|---|---|
| Container state & restart status | Read-only Docker inspection (`docker ps` / inspector) | Identifies `Restarting` or unhealthy Open5GS/UERANSIM containers |
| `avg_container_cpu_pct`, `avg_container_mem_pct` | Docker container resource telemetry | Detects CPU saturation or memory pressure on network functions |
| `log_error_events` & `root_cause` | Container logs & diagnosis correlation | Surfaces errors (e.g., `mongodb://db.open5gs.org/open5gs` connection failures) and shared root causes |

### 4. Unsupervised ML Feature & Attribution Signals
- **Input feature set (`IsolationForest`):** `rtt_ms`, `ue_tx_mbps`, `ue_rx_mbps`, `upf_rx_mbps`, `ue_pkts`, `upf_pkts` (plus telemetry/container features in `*_ml.csv` pipelines).
- **Attribution & scoring signals:** `RobustScaler` normalization, sample anomaly score, `max_abs_zscore`, and `top_deviating_feature` to explain which metric drove an outlier.
