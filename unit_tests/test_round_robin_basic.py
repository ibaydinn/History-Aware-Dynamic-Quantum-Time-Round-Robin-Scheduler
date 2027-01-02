import unittest

from algorithms import RoundRobinScheduler
from scheduler_simulator import Simulator, TaskDefinition


class RoundRobinBasicTest(unittest.TestCase):
    def test_two_tasks_alternate_until_completion(self):
        # Both tasks arrive at zero. Definition order puts A before B.
        tasks = [
            TaskDefinition(name="A", arrival_time=0, burst_time=5, actual_burst_times=[5]),
            TaskDefinition(name="B", arrival_time=0, burst_time=3, actual_burst_times=[3]),
        ]
        scheduler = RoundRobinScheduler(time_quantum=2)
        simulator = Simulator()
        simulator.load_task_definitions(tasks)
        simulator.set_scheduler(scheduler)

        simulator.run()
        results = simulator.get_results()
        completed = results["task_cycles"]
        idle_times = results["idle_intervals"]

        # CPU: A 0–2, B 2–4, A 4–6, B 6–7, A 7–8.
        self.assertEqual([cycle["task_name"] for cycle in completed], ["B", "A"])
        by_name = {cycle["task_name"]: cycle for cycle in completed}
        self.assertEqual(by_name["A"]["execution_intervals"], [{"start_time": 0, "end_time": 2}, {"start_time": 4, "end_time": 6}, {"start_time": 7, "end_time": 8}])
        self.assertEqual(by_name["B"]["execution_intervals"], [{"start_time": 2, "end_time": 4}, {"start_time": 6, "end_time": 7}])
        self.assertEqual((by_name["A"]["start_time"], by_name["A"]["end_time"]), (0, 8))
        self.assertEqual((by_name["B"]["start_time"], by_name["B"]["end_time"]), (2, 7))
        for cycle in completed:
            self.assertEqual(cycle["cycle_number"], 0)
            self.assertEqual(cycle["remaining_burst_time"], 0)
        self.assertEqual(idle_times, [])
        self.assertEqual(scheduler.remain_task_number(), 0)


if __name__ == "__main__":
    unittest.main()
