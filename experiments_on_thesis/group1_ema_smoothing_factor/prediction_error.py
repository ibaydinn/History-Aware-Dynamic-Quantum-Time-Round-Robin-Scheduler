#!/usr/bin/env python3
"""Print the prediction error (MAE) of HADQRR and Enhanced HADQRR for Group 1.

The error is the mean absolute difference between the estimated and the actual execution
time of a cycle. The first cycle of each task is not included, because it has no estimate.
The estimates depend only on the execution times, so no simulation is needed.
"""
import argparse
import json
from pathlib import Path

SCHEDULERS = Path(__file__).resolve().parent / "schedulers.json"


def ema_estimates(bursts: list[int], alpha: float):
    """Estimates of Enhanced HADQRR for the second and later cycles."""
    estimate = bursts[0]
    for burst in bursts[1:]:
        yield estimate
        estimate += alpha * (burst - estimate)


def window_estimates(bursts: list[int], history_length: int):
    """Estimates of HADQRR (rounded mean of the last cycles) for the second and later cycles."""
    for cycle in range(1, len(bursts)):
        window = bursts[max(0, cycle - history_length):cycle]
        yield round(sum(window) / len(window))


def prediction_error(tests: list[dict], scheduler: dict) -> float:
    parameters = scheduler["parameters"]
    errors = []
    for test in tests:
        for task in test["tasks"]:
            bursts = task["actual_burst_times"]
            estimates = (window_estimates(bursts, parameters["history_length"]) if scheduler["type"] == "hadqrr"
                         else ema_estimates(bursts, parameters["alpha"]))
            errors.extend(abs(burst - estimate) for burst, estimate in zip(bursts[1:], estimates))
    return sum(errors) / len(errors)


def main() -> None:
    parser = argparse.ArgumentParser(description="Print the prediction error (MAE) for Group 1.")
    parser.add_argument("--input", type=Path, required=True, help="Folder with the generated Group 1 task sets.")
    args = parser.parse_args()

    schedulers = json.loads(SCHEDULERS.read_text(encoding="utf-8"))["schedulers"]
    for path in sorted(args.input.glob("*.json")):
        if path.name == "manifest.json":
            continue
        tests = json.loads(path.read_text(encoding="utf-8"))["tests"]
        print(path.stem)
        for scheduler in schedulers:
            print(f"  {scheduler['name']:<28}{prediction_error(tests, scheduler):.3f}")


if __name__ == "__main__":
    main()
