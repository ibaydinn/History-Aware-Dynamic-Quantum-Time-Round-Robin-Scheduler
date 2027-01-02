"""HADQRR against the equations and examples in Section 4.1 of the thesis."""
import unittest

from algorithms import HADQRRScheduler
from scheduler_simulator import Simulator, TaskCycle, TaskDefinition


def first_slice(scheduler, estimates, history_size, run_times=None):
    """Queue one long job per task and run one tick; return (task, slice length)."""
    jobs = [TaskCycle.createTaskCycle(name, 0, 0, 100) for name in estimates]
    scheduler.add_task_to_ready_queue(jobs)
    scheduler.history = {name: [value] * history_size for name, value in estimates.items()}
    scheduler.mean_burst_times = dict(estimates)
    scheduler.run_times = dict(run_times or {})
    length = scheduler.tick(0)
    return next(job.task_name for job in jobs if job.exec_timeline), length


class HADQRRTest(unittest.TestCase):
    def test_stage_2_needs_half_of_the_history_rounded_up(self):
        # H_min = ceil(H / 2). Stage 1 is FIFO with Q0 = 10; Stage 2 runs B first with Q = 16.
        for history_length, recorded, expected in (
            (4, 1, ("A", 10)), (4, 2, ("B", 16)),
            (5, 2, ("A", 10)), (5, 3, ("B", 16)),
            (10, 4, ("A", 10)), (10, 5, ("B", 16)),
        ):
            with self.subTest(history_length=history_length, recorded=recorded):
                scheduler = HADQRRScheduler(10, history_length)
                self.assertEqual(first_slice(scheduler, {"A": 20, "B": 12}, recorded), expected)

    def test_one_task_without_history_returns_the_queue_to_stage_1(self):
        scheduler = HADQRRScheduler(10, 4)
        scheduler.add_task_to_ready_queue([TaskCycle.createTaskCycle(n, 0, 0, 100) for n in "AB"])
        scheduler.history, scheduler.mean_burst_times = {"A": [20, 20]}, {"A": 20}
        self.assertEqual(scheduler.tick(0), 10)

    def test_quantum_is_the_mean_of_the_total_estimates(self):
        # Thesis example: estimates 6, 10, 16, and 20 give a quantum of 13.
        estimates = {"D": 20, "C": 16, "B": 10, "A": 6}
        self.assertEqual(first_slice(HADQRRScheduler(10, 10), estimates, 5), ("A", 13))

    def test_queue_is_ordered_by_the_remaining_estimate(self):
        # A has 20 - 15 = 5 units left and B has 10. The quantum still uses the totals: 15.
        scheduler = HADQRRScheduler(10, 10)
        self.assertEqual(first_slice(scheduler, {"B": 10, "A": 20}, 5, {"A": 15}), ("A", 15))

    def test_job_longer_than_its_estimate_has_zero_units_left(self):
        # Both A and B count as zero, so they keep their order in the queue.
        scheduler = HADQRRScheduler(10, 10)
        self.assertEqual(first_slice(scheduler, {"A": 5, "B": 5}, 5, {"A": 6, "B": 9})[0], "A")

    def test_estimate_is_the_rounded_mean_of_the_last_bursts(self):
        # Thesis example: [8, 10, 12, 14, 16] gives 12. Then 20 replaces 8, and 14.4 becomes 14.
        for bursts, history, estimate in (
            ([8, 10, 12, 14, 16], [8, 10, 12, 14, 16], 12),
            ([8, 10, 12, 14, 16, 20], [10, 12, 14, 16, 20], 14),
        ):
            with self.subTest(bursts=bursts):
                simulator, scheduler = Simulator(), HADQRRScheduler(10, 5)
                simulator.load_task_definitions(TaskDefinition("A", 0, 8, bursts, 50, len(bursts)))
                simulator.set_scheduler(scheduler)
                simulator.run()
                self.assertEqual(scheduler.history, {"A": history})
                self.assertEqual(scheduler.mean_burst_times, {"A": estimate})


if __name__ == "__main__":
    unittest.main()
