import argparse

from .flood import flood


def main() -> None:
    parser = argparse.ArgumentParser(
        description="DDoS"
    )
    parser.add_argument("--target", default=None, help="DNS target hostname")
    parser.add_argument("--port", type=int, default=53, help="DNS target port")
    parser.add_argument("--qname", default="testdomain.com", help="Query name")
    parser.add_argument(
        "--duration", type=float, default=None, help="Flood duration in sec"
    )
    parser.add_argument(
        "--label",
        default=None,
        help="Scenario label (e.g., baseline_no_gk, with_gatekeeper)",
    )
    parser.add_argument(
        "--output",
        default="attacker_results.csv",
        help="Path to CSV to append results",
    )
    parser.add_argument(
        "--mode",
        choices=[
            "baseline_no_gk",
            "with_gatekeeper",
            "heavy_ddos_no_gk",
            "heavy_ddos_with_gk",
        ],
        help=(
            "Convenience scenario:\n"
            "  baseline_no_gk       -> target=primary,    duration=10s\n"
            "  with_gatekeeper      -> target=gatekeeper, duration=10s\n"
            "  heavy_ddos_no_gk     -> target=primary,    duration=30s\n"
            "  heavy_ddos_with_gk   -> target=gatekeeper, duration=30s"
        ),
    )

    args = parser.parse_args()

    target = args.target or "gatekeeper"
    duration = args.duration if args.duration is not None else 10.0
    label = args.label or "baseline_with_gk"

    if args.mode:
        if args.mode == "baseline_no_gk":
            target = "primary"
            duration = 10.0
            label = "baseline_no_gk"
        elif args.mode == "with_gatekeeper":
            target = "gatekeeper"
            duration = 10.0
            label = "with_gatekeeper"
        elif args.mode == "heavy_ddos_no_gk":
            target = "primary"
            duration = 30.0
            label = "heavy_ddos_no_gk"
        elif args.mode == "heavy_ddos_with_gk":
            target = "gatekeeper"
            duration = 30.0
            label = "heavy_ddos_with_gk"

    flood(
        target=target,
        port=args.port,
        qname=args.qname,
        duration=duration,
        label=label,
        output_file=args.output,
    )
