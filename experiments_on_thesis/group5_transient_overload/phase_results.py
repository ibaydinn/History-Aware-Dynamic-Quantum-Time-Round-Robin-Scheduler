#!/usr/bin/env python3
"""Print the results of Group 5 for each load phase, or for each time interval.

The cycles are grouped by their expected arrival time. The phases are read from
scenarios.json. A switch to a cycle is counted for that cycle, and a switch to idle
is counted for the cycle that ran before it.
"""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

SCENARIOS = Path(__file__).resolve().parent / "scenarios.json"
LAST_INTERVAL = 7000  # Cycles that arrive later are in the last interval.
COLUMNS = ("Start", "Cycles", "WT", "RT", "TAT", "CS/Cycle", "DMR", "MissTime", "RelTard", "MaxTard")


def count_switches(results: dict) -> Counter:
    runs = sorted((interval["start_time"], interval["end_time"], (cycle["task_name"], cycle["cycle_number"]))
                  for cycle in results["task_cycles"] for interval in cycle["execution_intervals"])
    switches = Counter()
    previous_end, previous = 0, None
    for start, end, cycle in runs:
        if start > previous_end:  # The processor was idle before this cycle.
            switches[cycle] += 1
            if previous is not None:
                switches[previous] += 1
        elif previous is not None and previous != cycle:
            switches[cycle] += 1
        previous_end, previous = end, cycle
    return switches


def read_cycles(index_folder: Path, scheduler: str):
    """Yield the arrival time, period, switches, and metrics of every completed cycle."""
    for metrics_path in index_folder.glob(f"*/{scheduler}_metrics.json"):
        report = json.loads(metrics_path.read_text(encoding="utf-8"))
        results_path = metrics_path.with_name(f"{scheduler}_results.json")
        results = json.loads(results_path.read_text(encoding="utf-8"))
        periods = {task["name"]: task["period"] for task in results["task_definitions"]}
        switches = count_switches(results)
        overall = report["overall"]
        if sum(switches.values()) != round(overall["context_switches_per_cycle"] * overall["cycle_count"]):
            raise ValueError(f"Switch counts do not match in {metrics_path}")
        for cycle in report["per_cycle"]:
            period = periods[cycle["task_name"]]
            yield (cycle["deadline"] - period, period,
                   switches[cycle["task_name"], cycle["cycle_number"]], cycle)


def summarize(cycles: list[tuple]) -> list:
    count = len(cycles)
    late = [cycle["deadline_miss_time"] for _, _, _, cycle in cycles if cycle["deadline_miss_time"] > 0]
    means = [sum(cycle[name] for _, _, _, cycle in cycles) / count
             for name in ("waiting_time", "response_time", "turnaround_time")]
    return [count, *means,
            sum(switches for _, _, switches, _ in cycles) / count,
            100 * len(late) / count,
            sum(late) / len(late) if late else 0,
            sum(cycle["deadline_miss_time"] / period for _, period, _, cycle in cycles) / count,
            max(late, default=0)]


def main() -> None:
    parser = argparse.ArgumentParser(description="Print the results of Group 5 for each load phase.")
    parser.add_argument("--input", type=Path, required=True,
                        help="Output folder of the load_transition scenario, e.g. output/group5/load_transition.")
    parser.add_argument("--interval", type=int,
                        help="Group the cycles by time intervals of this length instead of the phases (thesis figure: 350).")
    args = parser.parse_args()

    phases = json.loads(SCENARIOS.read_text(encoding="utf-8"))["scenarios"][0]["load_phases"]
    starts = [0] + [phase["until"] for phase in phases if "until" in phase]
    summaries = sorted((args.input / "scene_summary").glob("*_scene.json"))
    if not summaries:
        parser.error(f"no results in {args.input}")
    for path in summaries:
        scheduler = path.name.removesuffix("_scene.json")
        groups = defaultdict(list)
        for item in read_cycles(args.input / "index", scheduler):
            arrival = item[0]
            if args.interval:
                start = min(arrival // args.interval * args.interval, LAST_INTERVAL)
            else:
                start = max(s for s in starts if s <= arrival)
            groups[start].append(item)
        print(scheduler)
        print("".join(f"{name:>10}" for name in COLUMNS))
        for start, cycles in sorted(groups.items()):
            count, wt, rt, tat, cs, dmr, miss, relative, maximum = summarize(cycles)
            print(f"{start:>10}{count:>10}{wt:>10.3f}{rt:>10.3f}{tat:>10.3f}{cs:>10.3f}"
                  f"{dmr:>10.3f}{miss:>10.3f}{relative:>10.4f}{maximum:>10}")
        print()


if __name__ == "__main__":
    main()
