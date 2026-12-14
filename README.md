# FRA-UAS Mobile Computing (WiSe 2026/27) — 2B-2: AI Network Monitoring

5G user-plane telemetry collection and unsupervised anomaly detection prototype built with **Open5GS**, **UERANSIM**, **Docker**, and **Python** (`numpy`, `pandas`, `scikit-learn`) inside an Ubuntu 26.04 LTS Multipass VM (`fiveg-lab`) on Apple Silicon.

## Key Capabilities
- **Live 5G & Container Telemetry (`src/collectors/metrics_collector.py`):** Captures 1-second snapshots combining user-plane QoS metrics (`rtt_ms`, `jitter_ms`, `packet_loss_pct`, throughput, and packet counters) with Docker container resource and log metrics (`avg_container_cpu_pct`, `avg_container_mem_pct`, `log_error_events`).
- **Unsupervised Anomaly Detection (`src/detect/ml.py`):** Applies `RobustScaler`, sample-level z-score feature attribution (`max_abs_zscore`, `top_deviating_feature`), and `IsolationForest` without hardcoded thresholds or synthetic labels.
- **Evaluation & Signal Agreement (`src/eval/`):**
  - `src/eval/telemetry_run_summary.py`: Summarizes outlier counts, z-score peaks, anomaly scores, and top deviating features for a run.
  - `src/eval/scenario_benchmark_comparator.py`: Compares two `*_ml.csv` runs side by side.
  - `src/eval/anomaly_signal_agreement.py`: Evaluates agreement between `IsolationForest` outliers and empirical upper-quantile z-score samples.

## Documentation
- [Unsupervised Anomaly Detection Methodology](docs/unsupervised_anomaly_detection_methodology.md)
- [Experimental Evaluation Report (360-Sample Runs)](docs/testbed_experimental_evaluation_360s.md)
- [System Architecture](docs/architecture.md)

## Quick Commands
```bash
python3 src/collectors/metrics_collector.py --duration 360 --out results/measurements/baseline_350s.csv
python3 src/detect/ml.py --input results/measurements/baseline_350s.csv
python3 src/eval/telemetry_run_summary.py --input results/measurements/baseline_350s_ml.csv

git status -s
git log -n 2 --oneline
