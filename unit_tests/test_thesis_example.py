"""The four-task example of the thesis against Table 4.1 and Figure 4.1."""
import unittest

from algorithms import HADQRRScheduler, RoundRobinScheduler
from algorithms.enhanced_hadqrr import EnhancedHADQRR
from metrics import calculate_metrics
from scheduler_simulator import Simulator, TaskDefinition

TASKS = ((1, 31, 80), (2, 11, 80), (3, 32, 120), (4, 50, 240))  # task, burst time, period
END = 1680  # seven hyperperiods of 240 units

SCHEDULERS = {
    "RR": lambda: RoundRobinScheduler(25),
    "HADQRR": lambda: HADQRRScheduler(10, 10),
    "Enhanced HADQRR": lambda: EnhancedHADQRR(10, alpha=0.3, aging_factor=0.01),
}

# Table 4.1: RR, HADQRR, Enhanced HADQRR
TABLE = {
    "average_waiting_time": (53.222, 52.476, 39.619),
    "average_response_time": (34.444, 29.127, 36.492),
    "average_turnaround_time": (79.889, 79.143, 66.286),
    "context_switches_per_cycle": (1.540, 2.206, 1.143),
    "deadline_miss_rate": (22.222, 19.048, 12.698),
    "average_deadline_miss_time": (27.000, 19.333, 8.000),
    "mean_relative_tardiness": (0.075, 0.046, 0.013),
    "maximum_tardiness": (42, 46, 22),
}

# Figure 4.1: (task, end time) of each slice, measured from t = 1440
FIGURE = {
    "RR": [(1, 25), (2, 36), (3, 61), (4, 86), (1, 92), (3, 99), (2, 110), (4, 135), (1, 160),
           (3, 185), (2, 196), (1, 202), (3, 209), (1, 234), (1, 240)],
    "HADQRR": [(2, 11), (1, 42), (3, 74), (4, 124), (2, 135), (1, 166), (2, 177), (1, 208), (3, 240)],
    "Enhanced HADQRR": [(2, 11), (1, 42), (3, 74), (4, 124), (2, 135), (1, 166), (2, 177), (3, 209), (1, 240)],
}


class ThesisExampleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = {}
        for name, build in SCHEDULERS.items():
            simulator = Simulator()
            simulator.load_task_definitions([
                TaskDefinition(str(task), 0, burst, [burst] * (END // period), period, END // period)
                for task, burst, period in TASKS])
            simulator.set_scheduler(build())
            simulator.run()
            cls.results[name] = simulator.get_results()

    def test_metrics_match_the_table(self):
        for column, name in enumerate(SCHEDULERS):
            overall = calculate_metrics(self.results[name])["overall"]
            self.assertEqual(overall["cycle_count"], 63)
            for metric, values in TABLE.items():
                with self.subTest(scheduler=name, metric=metric):
                    self.assertAlmostEqual(overall[metric], values[column], delta=0.00051)

    def test_last_hyperperiod_matches_the_figure(self):
        for name, expected in FIGURE.items():
            with self.subTest(scheduler=name):
                slices = sorted((i["start_time"], i["end_time"], int(c["task_name"]))
                                for c in self.results[name]["task_cycles"] for i in c["execution_intervals"]
                                if i["start_time"] >= 1440)
                self.assertEqual([(task, end - 1440) for _, end, task in slices], expected)


if __name__ == "__main__":
    unittest.main()
