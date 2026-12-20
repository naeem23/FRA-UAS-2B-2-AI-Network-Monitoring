import argparse
from pathlib import Path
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


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Unsupervised anomaly detection without hardcoded thresholds or labels."
    )
    parser.add_argument("--input", type=str, default=DEFAULT_CSV, help="Path to passive telemetry CSV")
    args = parser.parse_args()

    csv_path = Path(args.input)
    df = pd.read_csv(csv_path)

    available_features = [col for col in FEATURES if col in df.columns]
    clean_df = df[available_features].fillna(0.0)

    scaler = RobustScaler()
    scaled_features = scaler.fit_transform(clean_df)

    model = IsolationForest(contamination="auto", random_state=42)
    preds = model.fit_predict(scaled_features)
    scores = model.decision_function(scaled_features)

    df["anomaly_score"] = scores.round(4)
    df["detected_state"] = ["outlier" if p == -1 else "baseline" for p in preds]

    outliers = df[df["detected_state"] == "outlier"]
    print(f"Total samples analyzed: {len(df)} | Outliers detected: {len(outliers)}")
    print("\n--- Detected Outliers (No Hardcoded Rules) ---")
    if outliers.empty:
        print("No outliers detected.")
    else:
        show_cols = [
            c for c in ["timestamp", "rtt_ms", "jitter_ms", "upf_rx_mbps", "avg_container_cpu_pct", "anomaly_score"]
            if c in df.columns
        ]
        print(outliers[show_cols].to_string(index=False))

    out_path = csv_path.with_name(f"{csv_path.stem}_detected.csv")
    df.to_csv(out_path, index=False)
    print(f"\nSaved results to {out_path}")


if __name__ == "__main__":
    main()
