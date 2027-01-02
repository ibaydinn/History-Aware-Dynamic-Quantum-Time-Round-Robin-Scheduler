import unittest

from algorithms.archive.enhanced_rr import EnhancedRR
from scheduler_simulator import Simulator, TaskDefinition


class EnhancedRRTest(unittest.TestCase):
    def setup_run(self, bursts, arrival=0, actual=None):
        simulator = Simulator()
        simulator.load_task_definitions([
            TaskDefinition(f'P{i+1}', arrival, b, [b if actual is None else actual[i]])
            for i, b in enumerate(bursts)
        ])
        scheduler = EnhancedRR()
        simulator.set_scheduler(scheduler)
        return simulator, scheduler

    def test_paper_example_keeps_quantum_40(self):
        sim, scheduler = self.setup_run([26,82,70,31,40])
        sim.run()
        self.assertEqual(scheduler.time_quantum, 40)
        cycles = {c.task_name:c for c in scheduler.completed_task_cycles}
        self.assertEqual(cycles['P3'].exec_timeline, [(97,137),(137,167)])
        self.assertEqual(cycles['P2'].exec_timeline, [(167,207),(207,247),(247,249)])

    def test_long_tasks_rotate_and_short_remainder_continues(self):
        sim, scheduler = self.setup_run([2,3,4,20,30])
        sim.run()
        self.assertEqual(scheduler.time_quantum, 4)
        cycles = {c.task_name:c for c in scheduler.completed_task_cycles}
        self.assertEqual(cycles['P4'].exec_timeline,
                         [(9,13),(17,21),(25,29),(33,37),(37,41)])
        self.assertEqual(cycles['P5'].start_time, 13)

    def test_initial_idle_and_repeated_run(self):
        sim, scheduler = self.setup_run([8,2], arrival=3)
        sim.run()
        self.assertEqual(scheduler.completed_task_cycles[0].task_name, 'P2')
        first = sim.get_results()
        sim.run()
        self.assertEqual(sim.get_results(), first)
        scheduler.reset()
        self.assertEqual(scheduler.ready_que, [])
        self.assertIsNone(scheduler.time_quantum)
        self.assertEqual(scheduler.completed_task_cycles, [])
        self.assertEqual(scheduler.idle_times, [])

    def test_reset_discards_unfinished_queue(self):
        sim, scheduler = self.setup_run([2,3,20])
        sim.time_step(0)
        self.assertGreater(scheduler.remain_task_number(), 0)
        scheduler.reset()
        self.assertEqual(scheduler.remain_task_number(), 0)
        self.assertIsNone(scheduler.time_quantum)

    def test_declared_bursts_drive_order_and_quantum(self):
        sim, scheduler = self.setup_run([9,3,6], actual=[1,2,3])
        sim.run()
        self.assertEqual(scheduler.time_quantum, 6)
        self.assertEqual([c.task_name for c in scheduler.completed_task_cycles], ['P2','P3','P1'])

    def test_integer_median_policy(self):
        scheduler = EnhancedRR()
        self.assertEqual(scheduler.calculate_median([2,3]), 2)
        self.assertEqual(scheduler.calculate_median([3,4]), 4)
