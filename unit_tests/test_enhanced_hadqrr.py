"""Enhanced HADQRR against the equations and examples in Section 4.2 of the thesis."""
import unittest

from algorithms.enhanced_hadqrr import EnhancedHADQRR
from scheduler_simulator import Simulator, TaskCycle, TaskDefinition


def first_slice(scheduler, estimates, run_times=None, entered=None, now=0):
    """Queue one long job per task and run one tick; return (task, slice length).

    `entered` gives the time at which a job entered the queue; the default is `now`.
    """
    entered = entered or {}
    jobs = [TaskCycle.createTaskCycle(name, 0, entered.get(name, now), 100) for name in estimates]
    scheduler.add_task_to_ready_queue(jobs)
    for job in jobs:
        scheduler.ready_since[job] = entered.get(job.task_name, now)
    scheduler.ema_burst_times = {name: value for name, value in estimates.items() if value is not None}
    scheduler.run_times = dict(run_times or {})
    length = scheduler.tick(now)
    return next(job.task_name for job in jobs if job.exec_timeline), length


class EnhancedHADQRRTest(unittest.TestCase):
    def test_constant_burst_keeps_exact_estimate(self):
        scheduler = EnhancedHADQRR(alpha=0.3)
        for _ in range(50):
            estimate = scheduler.calculate_new_ema("A", 6)
            self.assertEqual(estimate, 6)
            scheduler.ema_burst_times["A"] = estimate

    def test_changed_burst_applies_smoothing_factor(self):
        scheduler = EnhancedHADQRR(alpha=0.3)
        scheduler.ema_burst_times["A"] = 10
        self.assertAlmostEqual(scheduler.calculate_new_ema("A", 15), 11.5)
        self.assertAlmostEqual(scheduler.calculate_new_ema("A", 5), 8.5)

    def test_first_burst_is_the_first_estimate(self):
        for bursts, estimate in (([10], 10), ([10, 20], 13)):  # 0.3 * 20 + 0.7 * 10 = 13
            with self.subTest(bursts=bursts):
                simulator, scheduler = Simulator(), EnhancedHADQRR(10, alpha=0.3)
                simulator.load_task_definitions(TaskDefinition("A", 0, 10, bursts, 50, len(bursts)))
                simulator.set_scheduler(scheduler)
                simulator.run()
                self.assertAlmostEqual(scheduler.ema_burst_times["A"], estimate)

    def test_default_quantum_is_the_estimate_before_the_first_cycle(self):
        # A keeps the value Q0 = 10 although it has already run for 30 units.
        self.assertEqual(first_slice(EnhancedHADQRR(10), {"A": None}, {"A": 30}), ("A", 10))
        # The value also enters the mean: (10 + 20) / 2 = 15.
        self.assertEqual(first_slice(EnhancedHADQRR(10), {"B": 20, "A": None}), ("A", 15))

    def test_quantum_is_the_mean_of_the_remaining_estimates(self):
        # A has 20 - 12 = 8 units left and B has 16, so Q = 12. The totals would give 18.
        scheduler = EnhancedHADQRR(10, aging_factor=0)
        self.assertEqual(first_slice(scheduler, {"B": 16, "A": 20}, {"A": 12}), ("A", 12))

    def test_remaining_estimate_is_at_least_one(self):
        # A has run longer than its estimate. It counts as 1, and Q = (1 + 5) / 2 = 3.
        scheduler = EnhancedHADQRR(10, aging_factor=0)
        self.assertEqual(first_slice(scheduler, {"B": 5, "A": 5}, {"A": 9}), ("A", 3))

    def test_aging_moves_a_waiting_job_forward(self):
        # Thesis example: 12 / (1 + 0.1 * 30) = 3 is smaller than 4, so the longer job runs first.
        # The quantum is (4 + 12) / 2 = 8 in both cases, because aging changes only the order.
        for aging_factor, expected in ((0.1, ("long", 8)), (0, ("short", 8))):
            with self.subTest(aging_factor=aging_factor):
                scheduler = EnhancedHADQRR(10, aging_factor=aging_factor)
                self.assertEqual(first_slice(scheduler, {"short": 4, "long": 12}, entered={"long": 0}, now=30), expected)

    def test_time_on_the_cpu_is_not_waiting_time(self):
        # The long job has 42 - 30 = 12 units left and has run since it entered, so it has not waited.
        scheduler = EnhancedHADQRR(10, aging_factor=0.1)
        slice_ = first_slice(scheduler, {"long": 42, "short": 11}, {"long": 30}, {"long": 0}, now=30)
        self.assertEqual(slice_[0], "short")


if __name__ == "__main__":
    unittest.main()
