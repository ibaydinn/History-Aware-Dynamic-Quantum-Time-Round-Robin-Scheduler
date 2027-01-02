"""SARR and Dynamic Time Slice RR against the Gantt charts printed in their papers."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from algorithms import DynamicTimeSliceRR, SARRScheduler, create_scheduler_from_config
from scheduler_simulator import Simulator, SwitchCostSimulator, TaskDefinition


def gantt(scheduler, bursts, arrivals=None, cost=0, known=False):
    """Run one-shot processes P1, P2, ...; return (process, end time) per slice.

    With a switch cost, back-to-back slices of one process are merged.
    """
    simulator = SwitchCostSimulator(cost) if cost else Simulator()
    simulator.load_task_definitions([
        TaskDefinition(f"P{i}", a, b, [b])
        for i, (b, a) in enumerate(zip(bursts, arrivals or [0] * len(bursts)), 1)])
    simulator.set_scheduler(scheduler)
    if known:  # The SARR examples assume that every program was measured before.
        scheduler.measured_bursts = {f"P{i}": b for i, b in enumerate(bursts, 1)}
    time = 0
    while simulator.task_generator.any_task_remain() or scheduler.remain_task_number():
        time = simulator.time_step(time)
    slices = sorted((s, e, int(c.task_name[1:])) for c in scheduler.completed_task_cycles
                    for s, e in c.exec_timeline)
    merged = []
    for s, e, p in slices:
        if merged and merged[-1][0] == p:
            merged[-1] = (p, e)
        else:
            merged.append((p, e))
    return merged


class SARRTest(unittest.TestCase):
    def test_paper_gantt_charts(self):
        # Table 4 lists the bursts that match Fig. 9; the text of Case 3 differs.
        cases = [
            ([20, 40, 60, 80], None,
             [(1, 20), (2, 60), (3, 110), (4, 160), (3, 170), (4, 200)]),
            ([10, 14, 70, 120], None,
             [(1, 10), (2, 24), (3, 66), (4, 108), (3, 136), (4, 214)]),
            ([18, 22, 70, 74], [0, 4, 8, 16],
             [(1, 18), (2, 40), (3, 110), (4, 184)]),
            ([10, 14, 70, 120], [0, 6, 13, 21],
             [(1, 10), (2, 24), (3, 94), (4, 214)]),
        ]
        for bursts, arrivals, expected in cases:
            with self.subTest(bursts=bursts, arrivals=arrivals):
                self.assertEqual(gantt(SARRScheduler(), bursts, arrivals, known=True), expected)

    def test_unknown_bursts_use_the_current_quantum(self):
        self.assertEqual(gantt(SARRScheduler(10), [12, 15]), [(1, 10), (2, 20), (1, 22), (2, 27)])

    def test_burst_is_measured_once(self):
        simulator = Simulator()
        simulator.load_task_definitions([TaskDefinition("A", 0, 30, [30, 60, 50], 100, 3)])
        scheduler = SARRScheduler(10)
        simulator.set_scheduler(scheduler)
        simulator.run()
        self.assertEqual(scheduler.measured_bursts, {"A": 30})
        second = next(c for c in scheduler.completed_task_cycles if c.cycle_number == 1)
        self.assertEqual(second.exec_timeline, [(100, 130), (130, 155), (155, 160)])


class DynamicTimeSliceRRTest(unittest.TestCase):
    def test_paper_gantt_case_1(self):
        self.assertEqual(
            gantt(DynamicTimeSliceRR(10), [14, 34, 45, 62, 77], cost=1),
            [(1, 11), (2, 22), (3, 33), (4, 44), (5, 55), (1, 60), (2, 81), (3, 102), (4, 123),
             (5, 144), (2, 149), (3, 165), (4, 186), (5, 207), (4, 220), (5, 248)])

    def test_paper_gantt_case_2(self):
        self.assertEqual(
            gantt(DynamicTimeSliceRR(10), [33, 22, 48, 70, 74], [0, 2, 5, 7, 9], cost=1),
            [(1, 11), (2, 22), (3, 33), (4, 44), (5, 55), (1, 76), (2, 89), (3, 110), (4, 131),
             (5, 152), (1, 156), (3, 175), (4, 196), (5, 217), (4, 238), (5, 263)])

    def test_paper_gantt_case_3_until_the_third_round(self):
        # No process finishes in round 3, so the paper's rule gives 40. Its Gantt chart keeps 20.
        self.assertEqual(
            gantt(DynamicTimeSliceRR(10), [15, 77, 30, 85], [0, 4, 15, 20], cost=1),
            [(1, 11), (2, 22), (3, 33), (4, 44), (1, 50), (2, 71), (3, 92), (4, 113),
             (2, 134), (4, 155), (2, 183), (4, 219)])

    def test_halving_when_more_than_two_finish(self):
        bursts = [4, 4, 4, 20, 20]
        self.assertEqual(gantt(DynamicTimeSliceRR(10), bursts)[5:], [(4, 37), (5, 42), (4, 47), (5, 52)])
        self.assertEqual(gantt(DynamicTimeSliceRR(10, halve_quantum=False), bursts)[5:], [(4, 42), (5, 52)])

    def test_arrival_policy(self):
        bursts, arrivals = [20, 20], [0, 5]
        self.assertEqual(gantt(DynamicTimeSliceRR(10), bursts, arrivals)[:3], [(1, 10), (2, 20), (1, 30)])
        snapshot = DynamicTimeSliceRR(10, arrivals_join_round=False)
        self.assertEqual(gantt(snapshot, bursts, arrivals), [(1, 10), (2, 30), (1, 40)])

    def test_quantum_after_an_empty_queue(self):
        for reset, expected in ((True, 10), (False, 20)):
            scheduler = DynamicTimeSliceRR(10, reset_when_empty=reset)
            gantt(scheduler, [15, 1], [0, 30])
            self.assertEqual(scheduler.quantum, expected)


class CommonTest(unittest.TestCase):
    def test_config_and_repeated_runs(self):
        tasks = [TaskDefinition("A", 0, 12, [12, 30, 9], 40, 3), TaskDefinition("B", 3, 25, [25, 8, 26], 50, 3)]
        for kind in ("sarr", "dynamic_time_slice_rr"):
            simulator = Simulator()
            simulator.load_task_definitions(tasks)
            simulator.set_scheduler(create_scheduler_from_config({"type": kind}))
            simulator.run()
            first = simulator.get_results()
            simulator.run()
            self.assertEqual(simulator.get_results(), first)
            self.assertEqual(len(first["task_cycles"]), 6)
            with self.assertRaises(ValueError):
                create_scheduler_from_config({"type": kind, "parameters": {"alpha": 1}})

    def test_invalid_quantum(self):
        for value in (0, -1, True, 2.5):
            for build in (SARRScheduler, DynamicTimeSliceRR):
                with self.assertRaises(ValueError):
                    build(value)


if __name__ == "__main__":
    unittest.main()
