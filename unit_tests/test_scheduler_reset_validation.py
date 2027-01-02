import unittest
from algorithms import HADQRRScheduler, RoundRobinScheduler
from scheduler_simulator import Simulator, TaskDefinition


class SchedulerResetValidationTest(unittest.TestCase):
    def test_direct_constructors_reject_invalid_parameters(self):
        for value in (True, False, 0, -1, 1.5, None, '2', float('inf'), float('nan')):
            for factory in (lambda: RoundRobinScheduler(value),
                            lambda: HADQRRScheduler(default_time_quantum=value),
                            lambda: HADQRRScheduler(history_length=value)):
                with self.subTest(value=value), self.assertRaises(ValueError):
                    factory()

    def test_partial_hadqrr_restart_does_not_inflate_history(self):
        scheduler = HADQRRScheduler(default_time_quantum=2, history_length=2)
        simulator = Simulator()
        simulator.load_task_definitions([TaskDefinition('A',0,5,[5])])
        simulator.set_scheduler(scheduler)
        simulator.time_step(0)
        self.assertEqual(scheduler.run_times, {'A':2})
        scheduler.reset()
        self.assertEqual(scheduler.run_times, {})
        self.assertEqual(scheduler.mean_burst_times, {})
        simulator.run()
        self.assertEqual(scheduler.history, {'A':[5]})
        self.assertEqual(scheduler.mean_burst_times, {'A':5})
        scheduler.reset()
        self.assertEqual(scheduler.mean_burst_times, {})
        self.assertEqual(scheduler.history, {})
