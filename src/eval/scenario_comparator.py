import argparse
import json
from pathlib import Path
from run_summarizer import summarize_ml_run


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare two unsupervised Tier 2 detection runs side by side.")
    parser.add_argument("--first", type=str, required=True, help="Path to first *_ml.csv")
    parser.add_argument("--second", type=str, required=True, help="Path to second *_ml.csv")
    parser.add_argument("--out", type=str, default=None, help="Optional JSON comparison output path")
    args = parser.parse_args()

    s1 = summarize_ml_run(Path(args.first))
    s2 = summarize_ml_run(Path(args.second))

    comparison = {
        "run_1": s1,
        "run_2": s2,
        "outlier_ratio_delta_pct": round(s2["outlier_ratio_pct"] - s1["outlier_ratio_pct"], 2),
        "peak_zscore_delta": round((s2["peak_max_abs_zscore"] or 0.0) - (s1["peak_max_abs_zscore"] or 0.0), 4),
    }
    print(json.dumps(comparison, indent=2))

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(comparison, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
