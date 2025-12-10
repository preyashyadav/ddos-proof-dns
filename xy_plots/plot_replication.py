import pandas as pd
import matplotlib.pyplot as plt
import sys

def plot_latency(df):
    plt.figure(figsize=(10, 6))
    scenarios = df['scenario']
    times = df['seconds']

    colors = df['transfer_type'].map({"AXFR": "#ff6b6b", "IXFR": "#4dabf7"})

    plt.bar(scenarios, times, color=colors)
    plt.xticks(rotation=30, ha='right')
    plt.ylabel("Latency (seconds)")
    plt.title("Replication Latency Comparison (AXFR vs IXFR)")
    plt.legend(handles=[
        plt.Line2D([0], [0], color="#ff6b6b", lw=10, label="AXFR"),
        plt.Line2D([0], [0], color="#4dabf7", lw=10, label="IXFR")
    ])
    plt.tight_layout()
    plt.savefig("replication_latency.png", dpi=200)
    print("Saved: replication_latency.png")


def plot_throughput(df):
    plt.figure(figsize=(10, 6))
    scenarios = df['scenario']
    tput = df['throughput_kBps']
    colors = df['transfer_type'].map({"AXFR": "#ffa94d", "IXFR": "#69db7c"})

    plt.bar(scenarios, tput, color=colors)
    plt.xticks(rotation=30, ha='right')
    plt.ylabel("Throughput (kB/s)")
    plt.title("Replication Throughput Comparison (AXFR vs IXFR)")
    plt.legend(handles=[
        plt.Line2D([0], [0], color="#ffa94d", lw=10, label="AXFR"),
        plt.Line2D([0], [0], color="#69db7c", lw=10, label="IXFR")
    ])
    plt.tight_layout()
    plt.savefig("replication_throughput.png", dpi=200)
    print("Saved: replication_throughput.png")


def plot_changed_records(df):
    plt.figure(figsize=(10, 6))
    scenarios = df['scenario']
    changed = df['changed_records']
    colors = df['transfer_type'].map({"AXFR": "#d94848", "IXFR": "#74c0fc"})

    plt.bar(scenarios, changed, color=colors)
    plt.xticks(rotation=30, ha='right')
    plt.ylabel("# Changed Records")
    plt.title("Changed Records Transferred (AXFR moves all, IXFR moves only deltas)")
    plt.tight_layout()
    plt.savefig("replication_changed_records.png", dpi=200)
    print("Saved: replication_changed_records.png")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 plot_replication.py replication_results.csv")
        sys.exit(1)

    csv_file = sys.argv[1]
    df = pd.read_csv(csv_file)

    print("\nLoaded rows:")
    print(df)

    plot_latency(df)
    plot_throughput(df)
    plot_changed_records(df)

    print("\nAll plots saved!")
