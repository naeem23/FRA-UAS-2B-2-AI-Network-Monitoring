import argparse
import json
from pathlib import Path
import pandas as pd


def summarize_ml_run(csv_path: Path) -> dict:
    df = pd.read_csv(csv_path)
    total_rows = len(df)
    outliers_df = df[df["detected_state"] == "outlier"] if "detected_state" in df.columns else df.iloc[0:0]
    outlier_count = len(outliers_df)
    outlier_ratio_pct = round((outlier_count / total_rows) * 100, 2) if total_rows > 0 else 0.0

    top_features = (
        outliers_df["top_deviating_feature"].value_counts().to_dict()
        if "top_deviating_feature" in outliers_df.columns and not outliers_df.empty
        else {}
    )

    max_zscore = round(float(df["max_abs_zscore"].max()), 4) if "max_abs_zscore" in df.columns and total_rows > 0 else None
    min_anomaly_score = round(float(df["anomaly_score"].min()), 4) if "anomaly_score" in df.columns and total_rows > 0 else None

    return {
        "source_file": str(csv_path),
        "total_samples": total_rows,
        "outlier_samples": outlier_count,
        "baseline_samples": total_rows - outlier_count,
        "outlier_ratio_pct": outlier_ratio_pct,
        "peak_max_abs_zscore": max_zscore,
        "lowest_anomaly_score": min_anomaly_score,
        "outlier_top_deviating_features": top_features,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Summarize unsupervised Tier 2 detection results without labels or thresholds.")
    parser.add_argument("--input", type=str, required=True, help="Path to *_ml.csv file")
    parser.add_argument("--out", type=str, default=None, help="Optional JSON summary path")
    args = parser.parse_args()

    in_path = Path(args.input)
    summary = summarize_ml_run(in_path)
    print(json.dumps(summary, indent=2))

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
