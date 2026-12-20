import re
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


def get_ping_stats():
    cmd = [
        "docker", "exec", "ue",
        "ping", "-I", "uesimtun0", "-c", "3", "-i", "0.2", "-W", "1", "10.45.0.1"
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    out = res.stdout

    loss_pct = 100.0
    m_loss = re.search(r"(\d+(?:\.\d+)?)%\s+packet loss", out)
    if m_loss:
        loss_pct = float(m_loss.group(1))

    rtt_avg = -1.0
    jitter_ms = -1.0
    m_rtt = re.search(r"rtt min/avg/max/mdev\s*=\s*[\d.]+/([\d.]+)/[\d.]+/([\d.]+)\s*ms", out)
    if m_rtt:
        rtt_avg = float(m_rtt.group(1))
        jitter_ms = float(m_rtt.group(2))

    return rtt_avg, jitter_ms, loss_pct


def collect_window(label, duration_sec, rows):
    prev_ue = get_rx_tx("ue", "uesimtun0")
    prev_upf = get_rx_tx("upf", "ogstun")
    for _ in range(duration_sec):
        t0 = time.monotonic()
        rtt, jitter, loss_pct = get_ping_stats()
        cur_ue = get_rx_tx("ue", "uesimtun0")
        cur_upf = get_rx_tx("upf", "ogstun")

        elapsed = max(time.monotonic() - t0, 0.5)
        ue_tx_mbps = ((cur_ue[1] - prev_ue[1]) * 8) / (elapsed * 1e6)
        ue_rx_mbps = ((cur_ue[0] - prev_ue[0]) * 8) / (elapsed * 1e6)
        upf_rx_mbps = ((cur_upf[0] - prev_upf[0]) * 8) / (elapsed * 1e6)
        ue_pkts = (cur_ue[2] - prev_ue[2]) + (cur_ue[3] - prev_ue[3])
        upf_pkts = (cur_upf[2] - prev_upf[2]) + (cur_upf[3] - prev_upf[3])

        rows.append({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "ground_truth": label,
            "rtt_ms": round(rtt, 3),
            "jitter_ms": round(jitter, 3),
            "packet_loss_pct": round(loss_pct, 1),
            "ue_tx_mbps": round(ue_tx_mbps, 3),
            "ue_rx_mbps": round(ue_rx_mbps, 3),
            "upf_rx_mbps": round(upf_rx_mbps, 3),
            "ue_pkts": ue_pkts,
            "upf_pkts": upf_pkts,
        })
        prev_ue, prev_upf = cur_ue, cur_upf

        sleep_left = 1.0 - (time.monotonic() - t0)
        if sleep_left > 0:
            time.sleep(sleep_left)


def print_metrics(name, y_true, y_pred):
    tp = int(((y_true == "anomaly") & (y_pred == "anomaly")).sum())
    tn = int(((y_true == "normal") & (y_pred == "normal")).sum())
    fp = int(((y_true == "normal") & (y_pred == "anomaly")).sum())
    fn = int(((y_true == "anomaly") & (y_pred == "normal")).sum())

    acc = (tp + tn) / max(len(y_true), 1) * 100
    prec = tp / max(tp + fp, 1) * 100
    rec = tp / max(tp + fn, 1) * 100
    f1 = (2 * prec * rec) / max(prec + rec, 1e-9)
    print(
        f"{name:22s} -> Acc: {acc:5.1f}% | Prec: {prec:5.1f}% | "
        f"Rec: {rec:5.1f}% | F1: {f1:5.1f}% | TP={tp}, TN={tn}, FP={fp}, FN={fn}"
    )


def main():
    rows = []
    print("[1/2] Collecting NORMAL traffic (iperf3 active for 20s)...")
    iperf_proc = subprocess.Popen(
        ["docker", "exec", "ue", "iperf3", "-c", "10.45.0.1", "-p", "5201", "-t", "20", "-B", "10.45.0.2"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    collect_window("normal", 20, rows)
    iperf_proc.wait()

    print("[2/2] Collecting ANOMALY window (traffic drop / idle for 15s)...")
    collect_window("anomaly", 15, rows)

    df = pd.DataFrame(rows)
    df.to_csv(CSV_PATH, index=False)
    print(f"Saved dataset ({len(df)} rows) to {CSV_PATH}")

    rule_anom = (
        (df["rtt_ms"] < 0)
        | (df["rtt_ms"] > 15.0)
        | (df["packet_loss_pct"] > 0)
        | (df["upf_rx_mbps"] < 10.0)
    )
    df["rule_pred"] = np.where(rule_anom, "anomaly", "normal")

    features = [
        "rtt_ms", "jitter_ms", "packet_loss_pct",
        "ue_tx_mbps", "ue_rx_mbps", "upf_rx_mbps", "ue_pkts", "upf_pkts"
    ]
    normal_df = df[df["ground_truth"] == "normal"]
    model = IsolationForest(contamination=0.05, random_state=42)
    model.fit(normal_df[features])
    preds = model.predict(df[features])
    df["ai_pred"] = np.where(preds == -1, "anomaly", "normal")

    print("\n--- Recent Sample Rows ---")
    cols = ["ground_truth", "rtt_ms", "jitter_ms", "packet_loss_pct", "upf_rx_mbps", "rule_pred", "ai_pred"]
    print(df[cols].tail(12).to_string(index=False))

    print("\n--- Detection Comparison ---")
    print_metrics("Rule-Based", df["ground_truth"], df["rule_pred"])
    print_metrics("IsolationForest (AI)", df["ground_truth"], df["ai_pred"])
    anomaly_found = bool((df["rule_pred"] == "anomaly").any() or (df["ai_pred"] == "anomaly").any())
    diag = attach_cluster_diagnosis(anomaly_found)
    if diag is not None:
        if "error" in diag:
            print(f"\n[Cluster Diagnosis] Error: {diag['error']}")
        else:
            print(f"\n[Cluster Diagnosis] Restarting containers: {diag.get('restarting_count', 0)}")
            for item in diag.get("shared_root_causes", []):
                print(f"  - Shared root cause ({item.get('affected_count', 0)} containers): {item.get('root_cause')}")





def attach_cluster_diagnosis(anomaly_detected: bool, tail: int = 8) -> dict | None:
    if not anomaly_detected:
        return None
    if isinstance(tail, bool) or not isinstance(tail, int):
        safe_tail = 8
    else:
        safe_tail = max(1, min(tail, 100))
    try:
        from src.agent.monitor_agent import diagnose_cluster
        return diagnose_cluster(tail=safe_tail)
    except Exception as exc:
        return {"error": str(exc)}

if __name__ == "__main__":
    main()
