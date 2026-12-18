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


def compute_zscore_details(df_features: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    mean = df_features.mean(axis=0)
    std = df_features.std(axis=0, ddof=0).replace(0.0, np.nan)
    z_df = ((df_features - mean) / std).abs().fillna(0.0)
    max_z = z_df.max(axis=1).round(4)
    top_feat = z_df.idxmax(axis=1).where(max_z > 0, "none")
    return max_z, top_feat


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Tier 2 detector with z-score attribution and Isolation Forest (no hardcoded thresholds or labels)."
    )
    parser.add_argument("--input", type=str, default=DEFAULT_CSV, help="Path to telemetry CSV")
    parser.add_argument("--out", type=str, default=None, help="Optional output CSV path")
    args = parser.parse_args()

    csv_path = Path(args.input)
    df = pd.read_csv(csv_path)

    available_features = [col for col in FEATURES if col in df.columns]
    clean_df = df[available_features].fillna(0.0)

    max_z, top_feat = compute_zscore_details(clean_df)
    df["max_abs_zscore"] = max_z
    df["top_deviating_feature"] = top_feat

    scaler = RobustScaler()
    scaled_features = scaler.fit_transform(clean_df)

    model = IsolationForest(contamination="auto", random_state=42)
    preds = model.fit_predict(scaled_features)
    scores = model.decision_function(scaled_features)

    df["anomaly_score"] = scores.round(4)
    df["detected_state"] = ["outlier" if p == -1 else "baseline" for p in preds]

    out_path = Path(args.out) if args.out else csv_path.with_name(f"{csv_path.stem}_ml.csv")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False)

    outliers = df[df["detected_state"] == "outlier"]
    print(f"Analyzed {len(df)} rows | Outliers: {len(outliers)} | Saved: {out_path}")
    if not outliers.empty:
        cols = [c for c in ["timestamp", "top_deviating_feature", "max_abs_zscore", "anomaly_score"] if c in df.columns]
        print(outliers[cols].to_string(index=False))


if __name__ == "__main__":
    main()
