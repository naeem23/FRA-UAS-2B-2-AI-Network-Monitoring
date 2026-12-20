# Tier 2 Detector (src/detect/ml.py)

Performs unsupervised anomaly detection on 5G testbed telemetry without hardcoded thresholds or synthetic labels:
1. Computes per-feature z-score deviations from the observed distribution (max_abs_zscore and top_deviating_feature).
2. Scales features with RobustScaler and fits IsolationForest(contamination="auto", random_state=42) to output anomaly_score and detected_state (baseline or outlier).

Usage:
  python3 src/detect/ml.py --input results/measurements/sample_run.csv
