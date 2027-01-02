import copy
import unittest
from metrics import calculate_metrics, aggregate_scene_metrics


def report(number, bursts):
    time = 0
    cycles = []
    definitions = []
    for i, burst in enumerate(bursts):
        name=str(i)
        definitions.append(dict(name=name,period=0,burst_time=2))
        cycles.append(dict(task_name=name,cycle_number=0,arrival_time=0,start_time=time,end_time=time+burst,
                           execution_intervals=[dict(start_time=time,end_time=time+burst)]))
        time += burst
    return calculate_metrics(dict(metadata={'name':'scene'},test_number=number,
        scheduler=dict(name='RR',configuration={'time_quantum':2}),task_input_hash=f'hash{number}',
        task_definitions=definitions,task_cycles=cycles))


class SceneMetricsTest(unittest.TestCase):
    def test_scene_uses_equal_test_averages(self):
        first,second=report(1,[2]),report(7,[2,2,2])
        summary=aggregate_scene_metrics(iter([first,second]))
        overall=summary['overall']
        self.assertEqual(overall['cycle_count'],2)
        self.assertEqual(overall['mean_tardiness_all_cycles'], 1)  # Test means 0 and 2.
        self.assertEqual(overall['average_turnaround_time'],3) # Means [2,4]
        self.assertEqual(summary['per_test_statistics']['average_turnaround_time']['mean'],3) # [2,4]
        self.assertAlmostEqual(overall['context_switches_per_cycle'], 1/3)
        self.assertAlmostEqual(overall['deadline_miss_rate'],100/3)
        self.assertEqual(overall['average_deadline_miss_time'],1.5) # Test means [0,3]
        self.assertAlmostEqual(summary['per_test_statistics']['average_turnaround_time']['p95'],3.9)
        self.assertEqual(summary['test_numbers'],[1,7])
        self.assertEqual(summary['per_test_statistics']['average_deadline_miss_time']['count'],2)

    def test_hash_matches_across_schedulers_and_changes_with_test_set(self):
        reports=[report(1,[2]),report(7,[2,2])]
        first=aggregate_scene_metrics(reports)
        other=copy.deepcopy(reports)
        for r in other:r['scheduler']['configuration']['time_quantum']=5
        self.assertEqual(first['scene_input_hash'],aggregate_scene_metrics(reversed(other))['scene_input_hash'])
        self.assertNotEqual(first['scene_input_hash'],aggregate_scene_metrics(reports[:1])['scene_input_hash'])

    def test_incompatible_or_duplicate_reports_rejected(self):
        r=report(1,[2]);other=report(7,[2]);other['scheduler']['name']='Other'
        for batch in ([],[r,r],[r,other]):
            with self.assertRaises(ValueError):aggregate_scene_metrics(batch)

    def test_empty_workloads_and_no_misses(self):
        s=aggregate_scene_metrics([report(1,[])])
        self.assertEqual(s['test_count'],1)
        self.assertEqual(s['overall']['cycle_count'],0)
        self.assertEqual(s['overall']['average_deadline_miss_time'],0)
        self.assertEqual(s['per_test_statistics']['average_turnaround_time']['count'],0)

    def test_legacy_extra_metrics_are_not_aggregated(self):
        r = report(1, [2])
        r['overall']['average_slowdown'] = 9
        summary = aggregate_scene_metrics([r])
        self.assertNotIn('average_slowdown', summary['overall'])
        self.assertNotIn('average_slowdown', summary['per_test_statistics'])

    def test_maximum_tardiness_including_legacy_report(self):
        late = report(1,[2,2,2])
        self.assertEqual(late['overall'].pop('maximum_tardiness'),4)
        scene = aggregate_scene_metrics([late,report(2,[1]),report(3,[])])
        self.assertEqual(scene['overall']['maximum_tardiness'],2)
        self.assertEqual(scene['weighted_overall']['maximum_tardiness'],4)

    def test_weighted_denominators(self):
        summary = aggregate_scene_metrics([report(1,[2]), report(2,[]), report(3,[2,2,2])])
        w = summary['weighted_overall']
        self.assertEqual(w['cycle_count'],4)
        self.assertEqual(w['average_turnaround_time'],3.5)
        self.assertEqual(w['average_waiting_time'],1.5)
        self.assertEqual(w['average_response_time'],1.5)
        self.assertEqual(w['deadline_miss_rate'],50)
        self.assertEqual(w['average_deadline_miss_time'],3)
        self.assertEqual(w['mean_tardiness_all_cycles'],1.5)
        self.assertEqual(w['mean_relative_tardiness'],.75)  # Delays 0, 0, 2, 4 over deadline 2.
        self.assertNotIn('context_switch_count', w)
        self.assertEqual(w['context_switches_per_cycle'],.5)
        self.assertIsNone(aggregate_scene_metrics([report(1,[2])])['weighted_overall']['average_deadline_miss_time'])
        self.assertIsNone(aggregate_scene_metrics([report(1,[])])['weighted_overall']['deadline_miss_rate'])
