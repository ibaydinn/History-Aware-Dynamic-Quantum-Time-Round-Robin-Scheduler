import json
import unittest

from algorithms import RoundRobinScheduler
from scheduler_simulator import Simulator, TaskDefinition


class SimulationResultsTest(unittest.TestCase):
    def make_simulator(self):
        sim = Simulator()
        sim.load_task_definitions([
            TaskDefinition("A", 0, 10, [15, 1], period=5, cycle_count=2),
            TaskDefinition("B", 10, 2, [1]),
        ])
        sim.set_scheduler(RoundRobinScheduler(20))
        return sim

    def test_completed_results_round_trip_through_json(self):
        sim = self.make_simulator()
        sim.run()
        result = sim.get_results()
        self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), result)
        self.assertEqual(set(result), {"task_input_hash", "scheduler", "task_definitions", "task_cycles", "idle_intervals"})
        self.assertEqual(result["scheduler"]["name"], "Round Robin")
        self.assertEqual(result["scheduler"]["configuration"], {"time_quantum": 20})
        self.assertEqual([(c["task_name"], c["cycle_number"]) for c in result["task_cycles"]],
                         [("A", 0), ("B", 0), ("A", 1)])
        self.assertEqual(result["task_cycles"][2]["arrival_time"], 5)
        self.assertEqual(result["task_cycles"][2]["end_time"], 17)

    def test_completed_snapshot_and_nested_data_are_detached(self):
        sim = self.make_simulator()
        sim.set_scheduler(RoundRobinScheduler(2))
        sim.run()
        result = sim.get_results()
        saved = json.dumps(result, sort_keys=True)
        sim.run()
        self.assertEqual(json.dumps(result, sort_keys=True), saved)
        result["task_definitions"][0]["actual_burst_times"][0] = 999
        result["task_cycles"][0]["execution_intervals"].clear()
        self.assertEqual(sim.get_results()["task_definitions"][0]["actual_burst_times"], [15, 1])
        self.assertTrue(sim.get_results()["task_cycles"][0]["execution_intervals"])

    def test_reset_and_repeat_do_not_accumulate_cycles(self):
        sim = self.make_simulator()
        sim.run()
        first = sim.get_results()
        sim.run()
        self.assertEqual(first, sim.get_results())
        sim.reset_simulator()
        reset = sim.get_results()
        self.assertIsNone(reset["scheduler"])
        self.assertEqual(reset["task_cycles"], [])
        self.assertEqual(len(reset["task_definitions"]), 2)
        self.assertEqual(len(first["task_cycles"]), 3)

    def test_idle_and_empty_results(self):
        sim = Simulator()
        self.assertEqual(json.loads(json.dumps(sim.get_results())), sim.get_results())
        sim.load_task_definitions(TaskDefinition("A", 1, 1, [1]))
        sim.set_scheduler(RoundRobinScheduler())
        sim.run()
        self.assertEqual(sim.get_results()["idle_intervals"], [{"start_time": 0, "end_time": 1}])
        empty = Simulator()
        empty.load_task_definitions([])
        empty.set_scheduler(RoundRobinScheduler())
        empty.run()
        self.assertEqual(empty.get_results()["task_cycles"], [])


if __name__ == "__main__":
    unittest.main()
