import csv
import os
from collections import defaultdict

import matplotlib.pyplot as plt


ATTACKER_FILE = "attacker_results.csv"
REPLICATION_FILE = "replication_results.csv"


def load_attacker_results(path=ATTACKER_FILE):
    results = []
    if not os.path.exists(path):
        print(f"[plot] attacker file '{path}' not found, skipping QPS plot.")
        return results

    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                qps = float(row["approx_qps"])
                results.append(
                    {
                        "label": row["label"],
                        "qps": qps,
                    }
                )
            except Exception:
                continue
    return results


def load_replication_results(path=REPLICATION_FILE):
    results = []
    if not os.path.exists(path):
        print(f"[plot] replication file '{path}' not found, skipping replication plot.")
        return results

    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                seconds = float(row["seconds"])
                bytes_ = float(row["bytes"])
                results.append(
                    {
                        "scenario": row["scenario"],
                        "gatekeeper": row["gatekeeper"],
                        "transfer_type": row["transfer_type"],
                        "bytes": bytes_,
                        "seconds": seconds,
                    }
                )
            except Exception:
                continue
    return results


def plot_replication_latency(rep_results):
    if not rep_results:
        return

    # Group by (transfer_type, gatekeeper)
    grouped = defaultdict(list)
    for r in rep_results:
        key = (r["transfer_type"], r["gatekeeper"])
        grouped[key].append(r["seconds"] * 1000.0)  # ms

    labels = []
    values = []
    for (t_type, gk), secs_list in grouped.items():
        avg_ms = sum(secs_list) / len(secs_list)
        labels.append(f"{t_type}\n({gk})")
        values.append(avg_ms)

    plt.figure(figsize=(6, 4))
    plt.bar(labels, values)
    plt.ylabel("Replication Latency (ms)")
    plt.title("AXFR vs IXFR Replication Latency\nwith and without Gatekeeper")
    plt.tight_layout()
    plt.savefig("replication_latency.png", dpi=200)
    print("[plot] Saved replication_latency.png")


def plot_attacker_qps(att_results):
    if not att_results:
        return

    # Average QPS
    grouped = defaultdict(list)
    for r in att_results:
        grouped[r["label"]].append(r["qps"])

    labels = []
    values = []
    for label, qps_list in grouped.items():
        avg_qps = sum(qps_list) / len(qps_list)
        labels.append(label)
        values.append(avg_qps)

    plt.figure(figsize=(6, 4))
    plt.bar(labels, values)
    plt.ylabel("Approx QPS")
    plt.title("Attacker Traffic Rate per Scenario")
    plt.xticks(rotation=20, ha="right")
    plt.tight_layout()
    plt.savefig("attacker_qps.png", dpi=200)
    print("[plot] Saved attacker_qps.png")


def main():
    rep_results = load_replication_results()
    att_results = load_attacker_results()

    plot_replication_latency(rep_results)
    plot_attacker_qps(att_results)


if __name__ == "__main__":
    main()
