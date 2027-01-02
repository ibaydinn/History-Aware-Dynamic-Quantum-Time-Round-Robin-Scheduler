import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from algorithms.round_robin import RoundRobinScheduler
from metrics import calculate_metrics
from scheduler_simulator import Simulator, SwitchCostSimulator, TaskDefinition
from test_runner import test_runner as run_tests


def task(name, burst, arrival=0, period=0, cycles=1):
    return TaskDefinition(name=name, arrival_time=arrival, burst_time=burst,
                          actual_burst_times=[burst] * cycles, period=period, cycle_count=cycles)


def simulate(simulator, tasks, quantum=2):
    simulator.load_task_definitions(tasks)
    simulator.set_scheduler(RoundRobinScheduler(quantum))
    simulator.run()
    return simulator.get_results()


def intervals(results, key):
    return [(i["start_time"], i["end_time"]) for i in results[key]]


def executions(results):
    return {c["task_name"]: [(i["start_time"], i["end_time"]) for i in c["execution_intervals"]]
            for c in results["task_cycles"]}


class SwitchCostSimulatorTests(unittest.TestCase):
    def test_cost_is_paid_before_each_different_cycle(self):
        results = simulate(SwitchCostSimulator(1), [task("A", 4), task("B", 2)])
        self.assertEqual(executions(results), {"A": [(1, 3), (7, 9)], "B": [(4, 6)]})
        self.assertEqual(intervals(results, "context_switch_intervals"), [(0, 1), (3, 4), (6, 7)])
        overall = calculate_metrics(results)["overall"]
        self.assertEqual(overall["context_switches_per_cycle"], 1)
        self.assertAlmostEqual(overall["context_switch_time_percent"], 100 * 3 / 9)

    def test_same_cycle_continues_without_cost(self):
        results = simulate(SwitchCostSimulator(1), [task("A", 6)])
        self.assertEqual(executions(results), {"A": [(1, 3), (3, 5), (5, 7)]})
        self.assertEqual(len(results["context_switch_intervals"]), 1)

    def test_idle_time_has_no_cost(self):
        results = simulate(SwitchCostSimulator(1), [task("A", 2, period=5, cycles=2)])
        self.assertEqual(intervals(results, "idle_intervals"), [(3, 4), (4, 5)])
        self.assertEqual(intervals(results, "context_switch_intervals"), [(0, 1), (5, 6)])

    def test_fractional_cost_keeps_a_valid_timeline(self):
        tasks = [task("A", 3, period=9, cycles=4), task("B", 2, arrival=1, period=11, cycles=3)]
        for cost in (0.1, 0.25, 0.5, 1.7):
            with self.subTest(cost=cost):
                results = simulate(SwitchCostSimulator(cost), tasks)
                self.assertEqual(calculate_metrics(results)["overall"]["cycle_count"], 7)

    def test_zero_cost_matches_the_ordinary_simulator(self):
        tasks = [task("A", 5, period=12, cycles=4), task("B", 4, arrival=1, period=10, cycles=5)]
        plain, free = simulate(Simulator(), tasks), simulate(SwitchCostSimulator(0), tasks)
        for key, value in plain.items():
            self.assertEqual(free[key], value)
        self.assertEqual(free["context_switch_intervals"], [])

    def test_repeated_runs_are_identical(self):
        simulator = SwitchCostSimulator(1)
        first = simulate(simulator, [task("A", 4), task("B", 3)])
        simulator.run()
        self.assertEqual(simulator.get_results(), first)
        simulator.set_scheduler(RoundRobinScheduler(2))
        simulator.run()
        self.assertEqual(simulator.get_results(), first)

    def test_invalid_costs_are_rejected(self):
        for cost in (-1, True, "1", None, float("nan"), float("inf")):
            with self.subTest(cost=cost), self.assertRaises(ValueError):
                SwitchCostSimulator(cost)


class RunnerSwitchCostTests(unittest.TestCase):
    def run_with(self, *cost):
        tasks = [{"name": n, "arrival_time": 0, "burst_time": b, "actual_burst_times": [b],
                  "period": 0, "cycle_count": 1} for n, b in (("A", 4), ("B", 2))]
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "input.json").write_text(json.dumps(
                {"metadata": {}, "tests": [{"number": 1, "tasks": tasks}, {"number": 2, "tasks": tasks}]}))
            (folder / "schedulers.json").write_text(json.dumps({"schedulers": [
                {"name": "RR", "type": "round_robin", "parameters": {"time_quantum": 2}}]}))
            run_tests(str(folder / "input.json"), str(folder / "out"), str(folder / "schedulers.json"), *cost)
            return json.loads((folder / "out/scene_summary/001_RR_scene.json").read_text())

    def test_default_run_has_no_switch_cost_fields(self):
        scene = self.run_with()
        self.assertNotIn("context_switch_cost", scene)
        self.assertNotIn("context_switch_time_percent", scene["weighted_overall"])

    def test_cost_reaches_the_scene_summary(self):
        scene = self.run_with(1.0)
        self.assertEqual(scene["context_switch_cost"], 1)
        self.assertAlmostEqual(scene["weighted_overall"]["context_switch_time_percent"], 100 / 3)
        self.assertEqual(scene["weighted_overall"]["average_turnaround_time"], 7.5)


if __name__ == "__main__":
    unittest.main()
