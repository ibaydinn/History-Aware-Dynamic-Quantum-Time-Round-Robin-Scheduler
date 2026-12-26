#!/usr/bin/env python3
"""Build the gradual drift scenario from a generated scenario file.

Periods, nominal burst times and arrival times are kept. Every task gets 72 cycles.
Its target burst time follows a +/-30% sine wave over these cycles, with evenly
spaced phases across the tasks of a set. Each actual burst time is a random integer
within +/-25% of the target.
"""
import argparse
import json
import math
import random
from pathlib import Path

CYCLES = 72
AMPLITUDE = 0.30
JITTER = 0.25
MIN_BURST = 2
SEED = 1912


def add_drift(tests: list[dict], seed: int = SEED) -> list[dict]:
    """Return new tests with drifting burst times; the input is not modified."""
    rng = random.Random(seed)
    result = []
    for test in tests:
        tasks = []
        for index, task in enumerate(test["tasks"]):
            phase = 2.0 * math.pi * index / len(test["tasks"])
            bursts = []
            for cycle in range(CYCLES):
                wave = 1.0 + AMPLITUDE * math.sin(2.0 * math.pi * cycle / CYCLES + phase)
                target = task["burst_time"] * wave
                low = max(MIN_BURST, round(target * (1.0 - JITTER)))
                high = max(low, round(target * (1.0 + JITTER)))
                bursts.append(rng.randint(low, high))
            tasks.append({**task, "actual_burst_times": bursts, "cycle_count": CYCLES})
        result.append({**test, "tasks": tasks})
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the gradual drift scenario from a generated scenario file.")
    parser.add_argument("--input", type=Path, required=True, help="Scenario JSON written by generate_cases.py (jitter20 of Group 2).")
    parser.add_argument("--output", type=Path, required=True, help="Path of the drift scenario JSON to write.")
    parser.add_argument("--seed", type=int, default=SEED, help=f"Random seed (default: {SEED}).")
    args = parser.parse_args()

    scenario = json.loads(args.input.read_text(encoding="utf-8"))
    drift = {
        "metadata": {
            "name": "Gradual drift",
            "description": "+/-30% sine drift over 72 cycles with +/-25% variation per cycle",
        },
        "tests": add_drift(scenario["tests"], args.seed),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(drift, indent=4, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(drift['tests'])} tests to {args.output}")


if __name__ == "__main__":
    main()
