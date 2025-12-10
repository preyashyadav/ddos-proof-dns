import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt


def load_last_summary(log_path: Path):
    last = None
    with log_path.open() as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            if obj.get("event") == "summary":
                last = obj
    if not last:
        raise RuntimeError("No summary event found in log")
    return last


def plot_counts(summary, output_prefix: Path):
    total = summary["total"]
    dropped = summary["dropped"]
    refused = summary["refused"]
    allowed = max(0, total - dropped - refused)

    # --- Bar chart ---
    labels = ["Total", "Allowed", "Dropped", "Refused"]
    values = [total, allowed, dropped, refused]

    plt.figure()
    plt.bar(labels, values)
    plt.title("Gatekeeper Request Breakdown")
    plt.ylabel("Count")
    plt.tight_layout()
    plt.savefig(output_prefix.with_suffix(".bar.png"))
    plt.close()

    # --- Pie chart ---
    parts_labels = ["Allowed", "Dropped", "Refused"]
    parts_values = [allowed, dropped, refused]

    # Avoid all-zeros
    if sum(parts_values) == 0:
        return

    plt.figure()
    plt.pie(parts_values, labels=parts_labels, autopct="%1.1f%%")
    plt.title("Gatekeeper Filtering Distribution")
    plt.tight_layout()
    plt.savefig(output_prefix.with_suffix(".pie.png"))
    plt.close()


def main():
    if len(sys.argv) < 3:
        print("Usage: python plot_gatekeeper.py <gatekeeper_log.txt> <output_prefix>")
        sys.exit(1)

    log_path = Path(sys.argv[1])
    out_prefix = Path(sys.argv[2])

    summary = load_last_summary(log_path)
    print("Using summary:", summary)

    plot_counts(summary, out_prefix)
    print(f"Saved plots as {out_prefix}.bar.png and {out_prefix}.pie.png")


if __name__ == "__main__":
    main()
