"""
Hospital ED discrete-event simulation — entry point.

Run from this folder:
    python main.py              # multi-day batch stats (no pygame)
    python main.py --visual     # live pygame window (one day)

Uses SimPy for resources and event scheduling; see `ed_simulation.py` and `icd.py`.

Graphics: ``pip install -r requirements.txt`` (pygame-ce recommended on newer Python).
"""

import argparse
import sys

from config import DAYS_TO_SIMULATE, RANDOM_SEED
from ed_simulation import run_one_day


def main() -> None:
    all_days = []
    for day in range(DAYS_TO_SIMULATE):
        # Different seed per day so volumes/mix vary while runs stay reproducible.
        summary = run_one_day(seed=RANDOM_SEED + day)
        all_days.append(summary)
        print(f"Day {day + 1}: {summary}")

    total_arrivals = sum(d["arrivals"] for d in all_days)
    total_started = sum(d["started"] for d in all_days)
    total_completed = sum(d["completed"] for d in all_days)

    # Weight daily averages by throughput so busy days count more in the blend.
    weighted_avg_wait = (
        sum(d["avg_wait_minutes"] * d["started"] for d in all_days) / total_started
        if total_started
        else 0.0
    )
    weighted_avg_total = (
        sum(d["avg_total_time_minutes"] * d["completed"] for d in all_days) / total_completed
        if total_completed
        else 0.0
    )

    print("\nOverall summary")
    print({
        "days_simulated": DAYS_TO_SIMULATE,
        "total_arrivals": total_arrivals,
        "total_started": total_started,
        "total_completed": total_completed,
        "overall_avg_wait_minutes": weighted_avg_wait,
        "overall_avg_total_time_minutes": weighted_avg_total,
    })


def _parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Hospital ED discrete-event simulation")
    p.add_argument(
        "--visual",
        "-v",
        action="store_true",
        help="Open pygame window for one simulated day (requires pygame / pygame-ce)",
    )
    p.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Random seed for --visual (defaults to RANDOM_SEED from config)",
    )
    return p.parse_args(argv)


if __name__ == "__main__":
    args = _parse_args(sys.argv[1:])
    if args.visual:
        try:
            from visual import run_visual
        except ImportError as e:
            print(
                "Pygame is required for --visual. Install with: pip install -r requirements.txt",
                file=sys.stderr,
            )
            raise SystemExit(1) from e
        run_visual(seed=args.seed if args.seed is not None else RANDOM_SEED)
    else:
        main()
