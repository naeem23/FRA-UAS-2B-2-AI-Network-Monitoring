import csv
import subprocess
import time
from datetime import datetime, timezone
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

CSV_PATH = "results/measurements/telemetry_dataset.csv"

def get_rx_tx(container, iface):
    cmd = [
        "docker", "exec", container, "cat",
        f"/sys/class/net/{iface}/statistics/rx_bytes",
        f"/sys/class/net/{iface}/statistics/tx_bytes",
        f"/sys/class/net/{iface}/statistics/rx_packets",
        f"/sys/class/net/{iface}/statistics/tx_packets",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return [int(x.strip()) for x in res.stdout.strip().splitlines()]

def get_ping_rtt():
    cmd = ["docker", "exec", "ue", "ping", "-I", "uesimtun0", "-c", "1", "-W", "1", "10.45.0.1"]
    res = subprocess.run(cmd, capture_output=True, text=True)
    for line in res.stdout.splitlines():
        if "time=" in line:
            part = line.split("time=")[1].split()[0]
            return float(part.replace("ms", ""))
    return -1.0

def collect_window(label, duration_sec, rows):
    prev_ue = get_rx_tx("ue", "uesimtun0")
    prev_upf = get_rx_tx("upf", "ogstun")
    for _ in range(duration_sec):
        time.sleep(1)
        rtt = get_ping_rtt()
        cur_ue = get_rx_tx("ue", "uesimtun0")
        cur_upf = get_rx_tx("upf", "ogstun")
        ue_tx_mbps = ((cur_ue[1] - prev_ue[1]) * 8) / 1e6
        ue_rx_mbps = ((cur_ue[0] - prev_ue[0]) * 8) / 1e6
        upf_rx_mbps = ((cur_upf[0] - prev_upf[0]) * 8) / 1e6
        ue_pkts = (cur_ue[2] - prev_ue[2]) + (cur_ue[3] - prev_ue[3])
        upf_pkts = (cur_upf[2] - prev_upf[2]) + (cur_upf[3] - prev_upf[3])
        rows.append({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "ground_truth": label,
            "rtt_ms": rtt,
            "ue_tx_mbps": round(ue_tx_mbps, 3),
            "ue_rx_mbps": round(ue_rx_mbps, 3),
            "upf_rx_mbps": round(upf_rx_mbps, 3),
            "ue_pkts": ue_pkts,
            "upf_pkts": upf_pkts,
        })
        prev_ue, prev_upf = cur_ue, cur_upf

def main():
    rows = []
    print("[1/2] Collecting NORMAL traffic (iperf3 active for 8s)...")
    iperf_proc = subprocess.Popen(
        ["docker", "exec", "ue", "iperf3", "-c", "10.45.0.1", "-p", "5201", "-t", "8", "-B", "10.45.0.2"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    collect_window("normal", 8, rows)
    iperf_proc.wait()

    print("[2/2] Collecting ANOMALY window (sudden traffic drop / idle for 6s)...")
    collect_window("anomaly", 6, rows)

    df = pd.DataFrame(rows)
    df.to_csv(CSV_PATH, index=False)
    print(f"Saved dataset ({len(df)} rows) to {CSV_PATH}")

    # Rule-based detection: flag if RTT < 0 or RTT > 15ms or active throughput drops below 10 Mbps
    rule_anom = (df["rtt_ms"] < 0) | (df["rtt_ms"] > 15.0) | (df["upf_rx_mbps"] < 10.0)
    df["rule_pred"] = np.where(rule_anom, "anomaly", "normal")

    # AI-based detection using IsolationForest trained on normal samples
    features = ["rtt_ms", "ue_tx_mbps", "ue_rx_mbps", "upf_rx_mbps", "ue_pkts", "upf_pkts"]
    normal_df = df[df["ground_truth"] == "normal"]
    model = IsolationForest(contamination=0.1, random_state=42)
    model.fit(normal_df[features])
    preds = model.predict(df[features])  # -1 = anomaly, 1 = normal
    df["ai_pred"] = np.where(preds == -1, "anomaly", "normal")

    print("\n--- Detection Comparison ---")
    print(df[["timestamp", "ground_truth", "rtt_ms", "upf_rx_mbps", "rule_pred", "ai_pred"]].to_string(index=False))

    for name, col in [("Rule-Based", "rule_pred"), ("IsolationForest (AI)", "ai_pred")]:
        tp = ((df["ground_truth"] == "anomaly") & (df[col] == "anomaly")).sum()
        tn = ((df["ground_truth"] == "normal") & (df[col] == "normal")).sum()
        fp = ((df["ground_truth"] == "normal") & (df[col] == "anomaly")).sum()
        fn = ((df["ground_truth"] == "anomaly") & (df[col] == "normal")).sum()
        acc = (tp + tn) / len(df) * 100
        print(f"{name:22s} -> Accuracy: {acc:5.1f}% | TP={tp}, TN={tn}, FP={fp}, FN={fn}")

if __name__ == "__main__":
    main()
