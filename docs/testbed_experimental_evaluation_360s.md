# Evaluation Summary (Tier 2 Unsupervised Detection)

Evaluated `src/detect/ml.py` across two 360-sample testbed runs (`baseline_350s` and `loaded_350s`) using z-score attribution (`max_abs_zscore`, `top_deviating_feature`) and `IsolationForest` (`contamination="auto"`, `random_state=42`) without hardcoded thresholds or synthetic labels.

## Run Comparison
- `baseline_350s_ml.csv`: 360 samples, 82 outliers (22.78%), peak `max_abs_zscore` = 8.3994, lowest `anomaly_score` = -0.2652.
- `loaded_350s_ml.csv`: 360 samples, 57 outliers (15.83%), peak `max_abs_zscore` = 16.1707, lowest `anomaly_score` = -0.3342.

## Signal Agreement (Isolation Forest vs. 95th-Percentile Z-Score)
- `baseline_350s_ml.csv`: data-driven z-score cutoff = 3.1292, `high_z_samples` = 18, `agreement_both` = 18, `isolation_forest_only` = 64, `high_z_only` = 0.
- `loaded_350s_ml.csv`: data-driven z-score cutoff = 2.6623, `high_z_samples` = 18, `agreement_both` = 18, `isolation_forest_only` = 39, `high_z_only` = 0.
