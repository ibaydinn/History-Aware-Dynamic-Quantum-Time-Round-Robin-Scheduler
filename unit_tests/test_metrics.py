import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from contextlib import redirect_stdout

from metrics import calculate_metrics as calculate_raw_metrics
from metrics.cli import main


def calculate_metrics(results):
    # Legacy timeline fixtures use a distant deadline unless explicitly supplied.
    results = copy.deepcopy(results)
    results.setdefault('task_definitions', [dict(name=name, period=100, burst_time=1)
                       for name in sorted({c['task_name'] for c in results['task_cycles']})])
    return calculate_raw_metrics(results)


def cycle(name, number, arrival, intervals):
    return dict(task_name=name, cycle_number=number, arrival_time=arrival,
                start_time=intervals[0][0], end_time=intervals[-1][1], remaining_burst_time=0,
                execution_intervals=[dict(start_time=a, end_time=b) for a, b in intervals])


class MetricsTest(unittest.TestCase):
    def test_two_task_known_timeline(self):
        results = dict(task_cycles=[cycle('B', 0, 0, [(2, 4), (6, 7)]),
                                    cycle('A', 0, 0, [(0, 2), (4, 6), (7, 8)])], idle_intervals=[])
        original = copy.deepcopy(results)
        report = calculate_metrics(results)
        self.assertEqual({k:report['overall'][k] for k in ('cycle_count', 'context_switches_per_cycle', 'average_turnaround_time', 'average_response_time', 'average_waiting_time', 'deadline_miss_rate', 'average_deadline_miss_time')}, dict(cycle_count=2, context_switches_per_cycle=2,
                         average_turnaround_time=7.5, average_response_time=1, average_waiting_time=3.5, deadline_miss_rate=0, average_deadline_miss_time=0))
        self.assertEqual(set(report), {'scheduler', 'task_input_hash', 'overall', 'per_task', 'per_cycle'})
        self.assertEqual(report['per_cycle'], [
            dict(task_name='A', cycle_number=0, turnaround_time=8, response_time=0, waiting_time=3, deadline=100, deadline_missed=False, deadline_miss_time=0),
            dict(task_name='B', cycle_number=0, turnaround_time=7, response_time=2, waiting_time=4, deadline=100, deadline_missed=False, deadline_miss_time=0),
        ])
        self.assertEqual(report['per_task'][0], dict(task_name='A', cycle_count=1,
                         average_turnaround_time=8, average_response_time=0, average_waiting_time=3, deadline_miss_rate=0, average_deadline_miss_time=0))
        self.assertEqual(results, original)

    def test_delayed_cycle_uses_expected_arrival(self):
        report = calculate_metrics(dict(task_cycles=[cycle('A', 0, 0, [(0, 15)]),
                                                     cycle('A', 1, 5, [(15, 16)])]))
        self.assertEqual(report['per_task'][0]['average_response_time'], 5)
        self.assertEqual(report['per_task'][0]['average_waiting_time'], 5)
        self.assertEqual(report['per_task'][0]['average_turnaround_time'], 13)
        self.assertEqual(report['overall']['context_switches_per_cycle'], 0.5)

    def test_idle_transitions_and_same_task_resumption(self):
        results = dict(task_cycles=[cycle('A', 0, 1, [(1, 2), (4, 5)]), cycle('A', 1, 5, [(5, 6)])],
                       idle_intervals=[dict(start_time=0, end_time=1),dict(start_time=2,end_time=3),
                                       dict(start_time=3,end_time=4),dict(start_time=6,end_time=7)])
        self.assertEqual(calculate_metrics(results)['overall']['context_switches_per_cycle'], 2.5)

    def test_contiguous_segments_of_same_cycle_do_not_count(self):
        report = calculate_metrics(dict(task_cycles=[cycle('A', 0, 0, [(0, 1), (1, 2)])]))
        self.assertEqual(report['overall']['context_switches_per_cycle'], 0)

    def test_contiguous_cycles_of_same_task_count(self):
        report = calculate_metrics(dict(task_cycles=[cycle('A', 0, 0, [(0, 2)]),
                                                     cycle('A', 1, 2, [(2, 4)])]))
        self.assertEqual(report['overall']['context_switches_per_cycle'], 0.5)

    def test_unrecorded_gaps_also_count_as_idle(self):
        report = calculate_metrics(dict(task_cycles=[cycle('A', 0, 1, [(1, 2), (4, 5)])]))
        self.assertEqual(report['overall']['context_switches_per_cycle'], 3)

    def test_order_does_not_change_results(self):
        results = dict(task_cycles=[cycle('A', 0, 0, [(0,1),(2,3)]),cycle('B',0,0,[(1,2)])])
        expected = calculate_metrics(results)
        results['task_cycles'].reverse()
        results['task_cycles'][1]['execution_intervals'].reverse()
        self.assertEqual(calculate_metrics(results), expected)

    def test_empty_results(self):
        report = calculate_metrics(dict(task_cycles=[]))
        self.assertIsNone(report['overall']['context_switches_per_cycle'])
        self.assertIsNone(report['overall']['average_waiting_time'])
        self.assertEqual(report['per_task'], [])
        self.assertEqual(report['per_cycle'], [])

    def test_overlapping_execution_or_idle_is_rejected(self):
        for extra in (dict(task_cycles=[cycle('A',0,0,[(0,2)]),cycle('B',0,0,[(1,3)])]),
                      dict(task_cycles=[cycle('A',0,0,[(0,2)])],idle_intervals=[dict(start_time=1,end_time=3)])):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                calculate_metrics(extra)

    def test_invalid_and_incomplete_cycles_are_rejected(self):
        for field,value in [('end_time',None),('arrival_time',float('nan')),('remaining_burst_time',1)]:
            c=cycle('A',0,0,[(0,1)]);c[field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):
                calculate_metrics(dict(task_cycles=[c]))

    def test_deadlines_expected_arrival_final_cycle_and_missed_only_average(self):
        results = dict(task_definitions=[dict(name='A', period=5, burst_time=2)],
                       task_cycles=[cycle('A',0,0,[(0,5)]),
                                    cycle('A',1,5,[(5,12)]),
                                    cycle('A',2,10,[(12,18)])])
        report = calculate_raw_metrics(results)
        self.assertAlmostEqual(report['overall']['deadline_miss_rate'], 200/3)
        self.assertEqual(report['overall']['average_deadline_miss_time'], 2.5)
        self.assertEqual([c['deadline'] for c in report['per_cycle']], [5,10,15])
        self.assertFalse(report['per_cycle'][0]['deadline_missed'])
        self.assertEqual(report['per_task'][0]['average_deadline_miss_time'], 2.5)

    def test_zero_period_uses_requested_burst_relative_to_arrival(self):
        report = calculate_raw_metrics(dict(
            task_definitions=[dict(name='A',period=0,burst_time=3,actual_burst_times=[5])],
            task_cycles=[cycle('A',0,7,[(7,12)])]))
        self.assertEqual(report['per_cycle'][0]['deadline'], 10)
        self.assertEqual(report['overall']['average_deadline_miss_time'], 2)

    def test_missing_definition_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Missing task definition'):
            calculate_raw_metrics(dict(task_cycles=[cycle('A',0,0,[(0,1)])]))

    def test_report_preserves_comparison_metadata_without_aliasing(self):
        results = dict(task_cycles=[], scheduler=dict(name='RR', configuration=dict(time_quantum=2)),
                       task_input_hash='sha256:example')
        report = calculate_raw_metrics(results)
        self.assertEqual(report['scheduler'], results['scheduler'])
        self.assertEqual(report['task_input_hash'], results['task_input_hash'])
        report['scheduler']['configuration']['time_quantum'] = 9
        self.assertEqual(results['scheduler']['configuration']['time_quantum'], 2)

    def test_cli_uses_same_calculation(self):
        results=dict(task_cycles=[cycle('A',0,0,[(0,2)])], task_definitions=[dict(name='A',period=100,burst_time=1)])
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'result.json';path.write_text(json.dumps(results))
            output=io.StringIO()
            with redirect_stdout(output): main([str(path),'--json'])
            self.assertEqual(json.loads(output.getvalue()),calculate_metrics(results))
            output=io.StringIO()
            with redirect_stdout(output): main([str(path)])
            self.assertIn('Context switches per cycle: 0',output.getvalue())
            self.assertIn('A: cycles=1',output.getvalue())
            output=io.StringIO()
            with redirect_stdout(output): main([str(path),'--per-cycle'])
            self.assertIn('A cycle 0: turnaround=2, response=0, waiting=0',output.getvalue())


if __name__ == '__main__':
    unittest.main()
