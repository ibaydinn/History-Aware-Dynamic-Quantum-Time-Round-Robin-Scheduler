import unittest
from unittest.mock import create_autospec

from scheduler_simulator import SchedulerBase, Simulator, TaskDefinition


class SimulatorPreconditionTest(unittest.TestCase):
    """Exercise public setup guards without executing a simulation."""

    def setUp(self):
        self.sim = Simulator()
        self.task = TaskDefinition("A", 0, 5, [3])
        self.scheduler = create_autospec(SchedulerBase, instance=True)

    def test_scheduler_requires_loaded_definitions(self):
        with self.assertRaisesRegex(ValueError, "Load task definitions"):
            self.sim.set_scheduler(self.scheduler)
        self.scheduler.reset.assert_not_called()

    def test_run_requires_setup(self):
        with self.assertRaisesRegex(ValueError, "not properly set up"):
            self.sim.run()

    def test_run_requires_scheduler_after_loading_tasks(self):
        self.sim.load_task_definitions(self.task)
        with self.assertRaisesRegex(ValueError, "not properly set up"):
            self.sim.run()

    def test_accepts_scheduler_after_loading_tasks(self):
        self.sim.load_task_definitions(self.task)
        self.sim.set_scheduler(self.scheduler)
        self.assertIs(self.sim.scheduler, self.scheduler)
        self.scheduler.reset.assert_called_once_with()
        self.scheduler.tick.assert_not_called()

    def test_rejects_second_task_load_even_after_empty_initial_load(self):
        for initial in (self.task, []):
            with self.subTest(initial=initial):
                sim = Simulator()
                sim.load_task_definitions(initial)
                with self.assertRaisesRegex(ValueError, "already loaded"):
                    sim.load_task_definitions(self.task)

    def test_invalid_load_can_be_corrected(self):
        with self.assertRaises(ValueError):
            self.sim.load_task_definitions([self.task, self.task])
        self.assertIsNone(self.sim.task_generator)
        self.sim.load_task_definitions(self.task)
        self.assertEqual(self.sim.task_generator.task_definitions, [self.task])

    def test_reset_does_not_allow_replacing_loaded_tasks(self):
        self.sim.load_task_definitions(self.task)
        self.sim.reset_simulator()
        with self.assertRaisesRegex(ValueError, "already loaded"):
            self.sim.load_task_definitions(TaskDefinition("B", 0, 1, [1]))

    def test_reset_requires_scheduler_to_be_set_again(self):
        self.sim.load_task_definitions(self.task)
        self.sim.set_scheduler(self.scheduler)
        self.sim.reset_simulator()
        with self.assertRaisesRegex(ValueError, "not properly set up"):
            self.sim.run()
        self.scheduler.tick.assert_not_called()


if __name__ == "__main__":
    unittest.main()
