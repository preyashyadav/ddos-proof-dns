import sys
import pandas as pd
import matplotlib.pyplot as plt


def load_data(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    df["approx_qps"] = df["approx_qps"].astype(float)
    df["duration_s"] = df["duration_s"].astype(float)
    df["packets_sent"] = df["packets_sent"].astype(int)
    return df


def plot_qps(df: pd.DataFrame, out_file: str = "attacker_qps.png") -> None:
    grouped = df.groupby("label")["approx_qps"].mean().reset_index()

    plt.figure(figsize=(8, 5))
    plt.bar(grouped["label"], grouped["approx_qps"])
    plt.xticks(rotation=30, ha="right")
    plt.ylabel("Average QPS")
    plt.title("Attacker Throughput per Scenario (baseline vs heavy DDoS)")
    plt.tight_layout()
    plt.savefig(out_file, dpi=200)
    print(f"Saved: {out_file}")


def plot_packets(df: pd.DataFrame, out_file: str = "attacker_packets.png") -> None:
    grouped = df.groupby("label")[["packets_sent", "duration_s"]].mean().reset_index()
    grouped["packets_per_second"] = grouped["packets_sent"] / grouped["duration_s"]

    plt.figure(figsize=(8, 5))
    plt.bar(grouped["label"], grouped["packets_sent"])
    plt.xticks(rotation=30, ha="right")
    plt.ylabel("Average Packets Sent per Run")
    plt.title("Packets Sent per Scenario (baseline vs heavy DDoS)")
    plt.tight_layout()
    plt.savefig(out_file, dpi=200)
    print(f"Saved: {out_file}")


if __name__ == "__main__":
    path = "attacker_results.csv"
    if len(sys.argv) > 1:
        path = sys.argv[1]

    print(f"Reading attacker data from: {path}")
    df = load_data(path)
    print(df)

    plot_qps(df)
    plot_packets(df)

    print("Done.")
