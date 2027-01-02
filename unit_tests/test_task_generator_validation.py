import unittest

from scheduler_simulator import SimulatorTaskGenerator, TaskCycle, TaskDefinition


class TaskGeneratorValidationTest(unittest.TestCase):
    """Setup input checks and callback identity checks, without running cycles."""

    def setUp(self):
        self.generator = SimulatorTaskGenerator()
        self.task = TaskDefinition("A", 0, 5, [3])

    def test_accepts_single_definition(self):
        self.generator.setup_task_generator(self.task)
        self.assertEqual(self.generator.task_definitions, [self.task])

    def test_accepts_list_of_unique_definitions(self):
        tasks = [self.task, TaskDefinition("B", 0, 5, [7])]
        self.generator.setup_task_generator(tasks)
        self.assertEqual(self.generator.task_definitions, tasks)

    def test_accepts_empty_list(self):
        self.generator.setup_task_generator([])
        self.assertEqual(self.generator.task_definitions, [])

    def test_rejects_non_definition_inputs(self):
        for value in (None, 1, "A", {}, (self.task,), [self.task, None]):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "TaskDefinition"):
                self.generator.setup_task_generator(value)

    def test_rejects_duplicate_names(self):
        for duplicate in (self.task, TaskDefinition("A", 2, 8, [6])):
            with self.subTest(duplicate=duplicate), self.assertRaisesRegex(ValueError, "unique"):
                self.generator.setup_task_generator([self.task, duplicate])

    def test_failed_setup_preserves_existing_definitions(self):
        self.generator.setup_task_generator(self.task)
        with self.assertRaises(ValueError):
            self.generator.setup_task_generator([TaskDefinition("B", 0, 1, [1]), None])
        self.assertEqual(self.generator.task_definitions, [self.task])

    def test_setup_copies_input_container(self):
        tasks = [self.task]
        self.generator.setup_task_generator(tasks)
        tasks.clear()
        self.assertEqual(self.generator.task_definitions, [self.task])

    def test_callback_rejects_unregistered_cycle(self):
        self.generator.setup_task_generator(self.task)
        cycle = TaskCycle.createTaskCycle("A", 0, 0, 3)
        with self.assertRaisesRegex(ValueError, "not in flight"):
            self.generator.callback(cycle)

    def test_callback_rejects_different_object_with_same_identity_fields(self):
        self.generator.setup_task_generator(self.task)
        registered = TaskCycle.createTaskCycle("A", 0, 0, 3)
        self.generator.in_flight["A"] = registered
        other = TaskCycle.createTaskCycle("A", 0, 0, 3)
        with self.assertRaisesRegex(ValueError, "not in flight"):
            self.generator.callback(other)
        self.assertIs(self.generator.in_flight["A"], registered)


if __name__ == "__main__":
    unittest.main()
