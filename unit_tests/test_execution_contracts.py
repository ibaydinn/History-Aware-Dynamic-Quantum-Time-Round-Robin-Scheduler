import unittest
from unittest.mock import create_autospec

from scheduler_simulator import SchedulerBase, Simulator, TaskCycle, TaskDefinition


class TaskCycleExecutionContractTest(unittest.TestCase):
    def test_invalid_current_time_preserves_state(self):
        for current_time in (-1, True, False, None, "0", float("nan"), float("inf"), -float("inf")):
            with self.subTest(current_time=current_time):
                callback = create_autospec(lambda cycle: None)
                cycle = TaskCycle.createTaskCycle("A", 0, 0, 3, callback)
                with self.assertRaisesRegex(ValueError, "non-negative, finite"):
                    cycle.execute(current_time, 1)
                self.assertEqual((cycle.start_time, cycle.end_time, cycle.remaining_burst_time), (-1, -1, 3))
                self.assertEqual(cycle.exec_timeline, [])
                callback.assert_not_called()

    def test_execution_before_arrival_preserves_state(self):
        cycle = TaskCycle.createTaskCycle("A", 0, 10, 3)
        with self.assertRaisesRegex(ValueError, "arrival"):
            cycle.execute(9, 1)
        self.assertEqual((cycle.start_time, cycle.end_time, cycle.remaining_burst_time), (-1, -1, 3))
        self.assertEqual(cycle.exec_timeline, [])

    def test_overlapping_execution_preserves_existing_state(self):
        callback = create_autospec(lambda cycle: None)
        cycle = TaskCycle.createTaskCycle("A", 0, 0, 3, callback)
        cycle.execute(0, 2)
        with self.assertRaisesRegex(ValueError, "overlap"):
            cycle.execute(1, 1)
        self.assertEqual((cycle.start_time, cycle.end_time, cycle.remaining_burst_time), (0, -1, 1))
        self.assertEqual(cycle.exec_timeline, [(0, 2)])
        callback.assert_not_called()

    def test_accepts_zero_and_exact_arrival(self):
        for arrival in (0, 10):
            with self.subTest(arrival=arrival):
                cycle = TaskCycle.createTaskCycle("A", 0, arrival, 1)
                self.assertEqual(cycle.execute(arrival, 1), 1)
                self.assertEqual(cycle.exec_timeline, [(arrival, arrival + 1)])

    def test_accepts_contiguous_and_delayed_resumption(self):
        for resume_at in (2, 2.5, 10):
            with self.subTest(resume_at=resume_at):
                cycle = TaskCycle.createTaskCycle("A", 0, 0, 3)
                cycle.execute(0, 2)
                self.assertEqual(cycle.execute(resume_at, 1), 1)
                self.assertEqual(cycle.exec_timeline, [(0, 2), (resume_at, resume_at + 1)])

    def test_invalid_duration_does_not_modify_cycle(self):
        for duration in (0, -1, True, False, 1.5, None, "1", float("nan"), float("inf")):
            with self.subTest(duration=duration):
                cycle = TaskCycle.createTaskCycle("A", 0, 0, 3)
                with self.assertRaises(ValueError):
                    cycle.execute(0, duration)
                self.assertEqual((cycle.start_time, cycle.end_time, cycle.remaining_burst_time), (-1, -1, 3))
                self.assertEqual(cycle.exec_timeline, [])

    def test_uninitialized_cycle_cannot_execute(self):
        cycle = TaskCycle()
        with self.assertRaises(ValueError):
            cycle.execute(0, 1)
        self.assertEqual(cycle.start_time, -1)
        self.assertEqual(cycle.exec_timeline, [])

    def test_callback_observes_final_state_and_runs_only_once(self):
        snapshots = []
        def on_complete(cycle):
            snapshots.append((cycle.remaining_burst_time, cycle.end_time, list(cycle.exec_timeline)))

        cycle = TaskCycle.createTaskCycle("A", 0, 0, 3, on_complete_callback=on_complete)
        self.assertEqual(cycle.execute(0, 1), 1)
        self.assertEqual(snapshots, [])
        self.assertEqual(cycle.execute(1, 5), 2)
        self.assertEqual(snapshots, [(0, 3, [(0, 1), (1, 3)])])
        with self.assertRaisesRegex(ValueError, "completed"):
            cycle.execute(10, 1)
        self.assertEqual(cycle.end_time, 3)
        self.assertEqual(cycle.exec_timeline, [(0, 1), (1, 3)])
        self.assertEqual(len(snapshots), 1)


class SimulatorElapsedTimeContractTest(unittest.TestCase):
    def setUp(self):
        self.sim = Simulator()
        self.sim.load_task_definitions(TaskDefinition("A", 0, 5, [3]))
        self.scheduler = create_autospec(SchedulerBase, instance=True)
        self.sim.set_scheduler(self.scheduler)

    def test_invalid_elapsed_time_is_rejected(self):
        for elapsed in (0, -1, True, False, None, "1", float("nan"), float("inf"), -float("inf")):
            with self.subTest(elapsed=elapsed):
                self.scheduler.tick.return_value = elapsed
                with self.assertRaisesRegex(ValueError, "positive, finite"):
                    self.sim.time_step(0)

    def test_positive_finite_elapsed_time_is_accepted(self):
        for elapsed in (1, 3, 0.5):
            with self.subTest(elapsed=elapsed):
                self.scheduler.tick.return_value = elapsed
                self.assertEqual(self.sim.time_step(0), elapsed)


if __name__ == "__main__":
    unittest.main()
