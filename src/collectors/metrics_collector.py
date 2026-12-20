import argparse
import json
import re
import shutil
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd

DEFAULT_OUT = "results/measurements/passive_telemetry.csv"
CONTAINERS = ["upf", "amf", "smf", "gnb", "ue"]


def get_rx_tx(container: str, iface: str) -> list[int]:
    cmd = [
        "docker", "exec", container, "cat",
        f"/sys/class/net/{iface}/statistics/rx_bytes",
        f"/sys/class/net/{iface}/statistics/tx_bytes",
        f"/sys/class/net/{iface}/statistics/rx_packets",
        f"/sys/class/net/{iface}/statistics/tx_packets",
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=3)
        return [int(x.strip()) for x in res.stdout.strip().splitlines()]
    except Exception:
        return [0, 0, 0, 0]


def get_ping_stats() -> tuple[float, float, float]:
    cmd = [
        "docker", "exec", "ue",
        "ping", "-I", "uesimtun0", "-c", "3", "-i", "0.2", "-W", "1", "10.45.0.1",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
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


def get_iperf_mbps(host: str | None, port: int, duration: int) -> float:
    if not host:
        return -1.0
    if shutil.which("iperf3") is None:
        return -1.0
    cmd = ["iperf3", "-c", host, "-p", str(port), "-t", str(duration), "-J"]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=duration + 4)
        if res.returncode != 0:
            return -1.0
        data = json.loads(res.stdout)
        bps = data.get("end", {}).get("sum_received", {}).get("bits_per_second")
        if bps is None:
            bps = data.get("end", {}).get("sum_sent", {}).get("bits_per_second")
        return round(float(bps) / 1e6, 3) if bps is not None else -1.0
    except Exception:
        return -1.0


def parse_pct(val: str) -> float:
    m = re.search(r"([\d.]+)", val)
    return float(m.group(1)) if m else 0.0


def get_container_resources() -> tuple[float, float, int]:
    cmd = [
        "docker", "stats", "--no-stream",
        "--format", "{{.Name}}\t{{.CPUPerc}}\t{{.MemPerc}}",
        *CONTAINERS,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=6)
    cpus, mems = [], []
    for line in res.stdout.strip().splitlines():
        parts = line.split("\t")
        if len(parts) == 3:
            cpus.append(parse_pct(parts[1]))
            mems.append(parse_pct(parts[2]))

    running_count = 0
    for name in CONTAINERS:
        st = subprocess.run(
            ["docker", "inspect", "-f", "{{.State.Running}}", name],
            capture_output=True, text=True, timeout=3
        )
        if st.stdout.strip() == "true":
            running_count += 1

    avg_cpu = round(sum(cpus) / len(cpus), 3) if cpus else 0.0
    avg_mem = round(sum(mems) / len(mems), 3) if mems else 0.0
    return avg_cpu, avg_mem, running_count


def count_new_log_events(since_ts: str) -> int:
    events = 0
    pattern = re.compile(r"(error|err|warn|fail|drop|timeout|reject)", re.IGNORECASE)
    for name in CONTAINERS:
        cmd = ["docker", "logs", "--since", since_ts, name]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=3)
        combined = f"{res.stdout}\n{res.stderr}"
        for line in combined.splitlines():
            if pattern.search(line):
                events += 1
    return events


def main() -> None:
    parser = argparse.ArgumentParser(description="5G telemetry collector for CPU, RAM, ping, and optional iperf3.")
    parser.add_argument("--duration", type=int, default=60, help="Collection duration in seconds")
    parser.add_argument("--out", type=str, default=DEFAULT_OUT, help="Output CSV path")
    parser.add_argument("--iperf-host", type=str, default=None, help="Optional iperf3 server host")
    parser.add_argument("--iperf-port", type=int, default=5201, help="Optional iperf3 server port")
    parser.add_argument("--iperf-time", type=int, default=1, help="Per-step iperf3 test duration in seconds")
    args = parser.parse_args()

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    prev_ue = get_rx_tx("ue", "uesimtun0")
    prev_upf = get_rx_tx("upf", "ogstun")
    rows = []

    print(f"Starting 5G metrics collection for {args.duration}s...")
    for step in range(1, args.duration + 1):
        t0 = time.monotonic()
        now_dt = datetime.now(timezone.utc)
        since_str = f"{max(1, int(time.time()) - 2)}"

        rtt, jitter, loss_pct = get_ping_stats()
        iperf_mbps = get_iperf_mbps(args.iperf_host, args.iperf_port, args.iperf_time)
        cur_ue = get_rx_tx("ue", "uesimtun0")
        cur_upf = get_rx_tx("upf", "ogstun")
        avg_cpu, avg_mem, running_cnt = get_container_resources()
        log_events = count_new_log_events(since_str)

        elapsed = max(time.monotonic() - t0, 0.5)
        ue_tx_mbps = ((cur_ue[1] - prev_ue[1]) * 8) / (elapsed * 1e6)
        ue_rx_mbps = ((cur_ue[0] - prev_ue[0]) * 8) / (elapsed * 1e6)
        upf_rx_mbps = ((cur_upf[0] - prev_upf[0]) * 8) / (elapsed * 1e6)
        ue_pkts = (cur_ue[2] - prev_ue[2]) + (cur_ue[3] - prev_ue[3])
        upf_pkts = (cur_upf[2] - prev_upf[2]) + (cur_upf[3] - prev_upf[3])

        row = {
            "timestamp": now_dt.isoformat(),
            "rtt_ms": round(rtt, 3),
            "jitter_ms": round(jitter, 3),
            "packet_loss_pct": round(loss_pct, 1),
            "iperf_mbps": iperf_mbps,
            "ue_tx_mbps": round(ue_tx_mbps, 3),
            "ue_rx_mbps": round(ue_rx_mbps, 3),
            "upf_rx_mbps": round(upf_rx_mbps, 3),
            "ue_pkts": ue_pkts,
            "upf_pkts": upf_pkts,
            "avg_container_cpu_pct": avg_cpu,
            "avg_container_mem_pct": avg_mem,
            "running_containers": running_cnt,
            "log_error_events": log_events,
        }
        rows.append(row)
        prev_ue, prev_upf = cur_ue, cur_upf

        print(
            f"[{step:02d}/{args.duration:02d}] RTT={row['rtt_ms']}ms | "
            f"Jitter={row['jitter_ms']}ms | UPF_RX={row['upf_rx_mbps']}Mbps | "
            f"CPU={row['avg_container_cpu_pct']}% | MEM={row['avg_container_mem_pct']}% | "
            f"iPerf={row['iperf_mbps']}Mbps"
        )

        sleep_left = 1.0 - (time.monotonic() - t0)
        if sleep_left > 0:
            time.sleep(sleep_left)

    df = pd.DataFrame(rows)
    df.to_csv(out_path, index=False)
    print(f"Saved {len(df)} metrics rows to {out_path}")


if __name__ == "__main__":
    main()
