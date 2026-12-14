import argparse
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import RobustScaler

DEFAULT_CSV = "results/measurements/passive_live_test.csv"
FEATURES = [
    "rtt_ms",
    "jitter_ms",
    "packet_loss_pct",
    "ue_tx_mbps",
    "ue_rx_mbps",
    "upf_rx_mbps",
    "ue_pkts",
    "upf_pkts",
    "avg_container_cpu_pct",
    "avg_container_mem_pct",
    "log_error_events",
]


def compute_zscore_magnitude(df_features: pd.DataFrame) -> pd.Series:
    mean = df_features.mean(axis=0)
    std = df_features.std(axis=0, ddof=0).replace(0.0, np.nan)
    z_df = ((df_features - mean) / std).abs().fillna(0.0)
    return z_df.max(axis=1).round(4)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Tier 2 detector scaffold with z-score magnitude and Isolation Forest (no hardcoded thresholds or labels)."
    )
    parser.add_argument("--input", type=str, default=DEFAULT_CSV, help="Path to telemetry CSV")
    args = parser.parse_args()

    csv_path = Path(args.input)
    df = pd.read_csv(csv_path)

    available_features = [col for col in FEATURES if col in df.columns]
    clean_df = df[available_features].fillna(0.0)

    df["max_abs_zscore"] = compute_zscore_magnitude(clean_df)

    scaler = RobustScaler()
    scaled_features = scaler.fit_transform(clean_df)

    model = IsolationForest(contamination="auto", random_state=42)
    preds = model.fit_predict(scaled_features)
    scores = model.decision_function(scaled_features)

    df["anomaly_score"] = scores.round(4)
    df["detected_state"] = ["outlier" if p == -1 else "baseline" for p in preds]

    out_path = csv_path.with_name(f"{csv_path.stem}_ml.csv")
    df.to_csv(out_path, index=False)
    print(f"Analyzed {len(df)} rows | Outliers: {(df['detected_state'] == 'outlier').sum()} | Saved: {out_path}")


if __name__ == "__main__":
    main()
