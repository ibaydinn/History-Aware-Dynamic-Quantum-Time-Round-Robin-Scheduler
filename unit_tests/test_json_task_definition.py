import unittest

from scheduler_simulator.task_definition import create_task_from_json

class TaskDefinitionJsonTest(unittest.TestCase):
    """Tests for the create_task_from_json function."""

    def test_create_task_from_json(self):
        json_data = {
            "name": "A",
            "arrival_time": 0,
            "burst_time": 5,
            "actual_burst_times": [5],
            "period": 0,
            "cycle_count": 1
        }
        task = create_task_from_json(json_data)
        self.assertEqual(task.name, "A")
        self.assertEqual(task.arrival_time, 0)
        self.assertEqual(task.burst_time, 5)
        self.assertEqual(task.actual_burst_times, [5])
        self.assertEqual(task.period, 0)
        self.assertEqual(task.cycle_count, 1)

    def test_create_task_from_json_with_defaults(self):
        json_data = {
            "name": "B",
            "arrival_time": 1,
            "burst_time": 3,
            "actual_burst_times": [3]
        }
        task = create_task_from_json(json_data)
        self.assertEqual(task.name, "B")
        self.assertEqual(task.arrival_time, 1)
        self.assertEqual(task.burst_time, 3)
        self.assertEqual(task.actual_burst_times, [3])
        self.assertEqual(task.period, 0)  # Default value
        self.assertEqual(task.cycle_count, 1)  # Default value