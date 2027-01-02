import copy
import json
import unittest
from dataclasses import asdict

from algorithms import RoundRobinScheduler
from scheduler_simulator import Simulator, TaskDefinition
from scheduler_simulator.simulation_results import calculate_task_input_hash


class TaskInputHashTest(unittest.TestCase):
    def setUp(self):
        self.tasks = [TaskDefinition("A", 0, 5, [3, 4], period=10, cycle_count=2),
                      TaskDefinition("B", 1, 2, [2])]

    def test_stable_across_scheduler_settings_runs_and_reset(self):
        sim = Simulator()
        sim.load_task_definitions(self.tasks)
        expected = sim.get_results()["task_input_hash"]
        self.assertRegex(expected, r"^sha256:[0-9a-f]{64}$")
        for quantum in (1, 20):
            sim.set_scheduler(RoundRobinScheduler(quantum))
            sim.run()
            result = sim.get_results()
            self.assertEqual(result["task_input_hash"], expected)
            restored = json.loads(json.dumps(result))
            self.assertEqual(calculate_task_input_hash(restored["task_definitions"]), expected)
            sim.reset_simulator()
            self.assertEqual(sim.get_results()["task_input_hash"], expected)

    def test_all_input_fields_affect_hash(self):
        definitions = [asdict(task) for task in self.tasks]
        original = calculate_task_input_hash(definitions)
        for field, value in (("name", "X"), ("arrival_time", 2), ("burst_time", 6),
                             ("actual_burst_times", [4, 3]), ("period", 12), ("cycle_count", 3)):
            changed = copy.deepcopy(definitions)
            changed[0][field] = value
            with self.subTest(field=field):
                self.assertNotEqual(calculate_task_input_hash(changed), original)
        self.assertNotEqual(calculate_task_input_hash(definitions[::-1]), original)

    def test_object_key_order_does_not_affect_hash(self):
        definitions = [asdict(task) for task in self.tasks]
        reordered = [dict(reversed(list(task.items()))) for task in definitions]
        self.assertEqual(calculate_task_input_hash(definitions), calculate_task_input_hash(reordered))

    def test_unloaded_and_explicit_empty_inputs_are_distinct(self):
        sim = Simulator()
        self.assertIsNone(sim.get_results()["task_input_hash"])
        sim.load_task_definitions([])
        self.assertEqual(sim.get_results()["task_input_hash"], calculate_task_input_hash([]))


if __name__ == "__main__":
    unittest.main()
