import argparse
import json
from pathlib import Path
import pandas as pd


def compare_signals(csv_path: Path, z_quantile: float = 0.95) -> dict:
    df = pd.read_csv(csv_path)
    total = len(df)
    if total == 0:
        return {"source_file": str(csv_path), "total_samples": 0}

    iso_outlier = df["detected_state"] == "outlier" if "detected_state" in df.columns else pd.Series([False] * total)
    z_cutoff = float(df["max_abs_zscore"].quantile(z_quantile)) if "max_abs_zscore" in df.columns else 0.0
    high_z = df["max_abs_zscore"] >= z_cutoff if "max_abs_zscore" in df.columns else pd.Series([False] * total)

    both = int((iso_outlier & high_z).sum())
    iso_only = int((iso_outlier & ~high_z).sum())
    z_only = int((~iso_outlier & high_z).sum())

    return {
        "source_file": str(csv_path),
        "total_samples": total,
        "z_quantile": z_quantile,
        "data_driven_z_cutoff": round(z_cutoff, 4),
        "isolation_forest_outliers": int(iso_outlier.sum()),
        "high_z_samples": int(high_z.sum()),
        "agreement_both": both,
        "isolation_forest_only": iso_only,
        "high_z_only": z_only,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare IsolationForest outliers against data-driven high z-score samples.")
    parser.add_argument("--input", type=str, required=True, help="Path to *_ml.csv")
    parser.add_argument("--quantile", type=float, default=0.95, help="Upper quantile in (0, 1] for empirical z-score cutoff")
    parser.add_argument("--out", type=str, default=None, help="Optional JSON output path")
    args = parser.parse_args()

    result = compare_signals(Path(args.input), z_quantile=args.quantile)
    print(json.dumps(result, indent=2))

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
