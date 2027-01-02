import math
import unittest
from metrics import calculate_metrics


def results():
    # Sequential execution: turnaround [2, 4, 8]; response/waiting [0, 2, 4].
    return dict(task_definitions=[dict(name=n,period=0,burst_time=3) for n in 'ABC'],
                task_cycles=[dict(task_name=n,cycle_number=0,arrival_time=0,start_time=a,end_time=b,
                                  execution_intervals=[dict(start_time=a,end_time=b)])
                             for n,a,b in [('A',0,2),('B',2,4),('C',4,8)]])


class MetricsStatisticsTest(unittest.TestCase):
    def test_known_distribution(self):
        overall=calculate_metrics(results())['overall']
        stats=overall['statistics']['turnaround_time']
        self.assertEqual(stats['count'],3)
        self.assertEqual((stats['min'],stats['max'],stats['median']),(2,8,4))
        self.assertAlmostEqual(stats['mean'],14/3)
        self.assertAlmostEqual(stats['std_dev'],math.sqrt(56/9))
        self.assertAlmostEqual(stats['p95'],7.6)
        self.assertAlmostEqual(overall['deadline_miss_rate'],200/3)
        self.assertAlmostEqual(overall['context_switches_per_cycle'],2/3)
        misses=overall['statistics']['deadline_miss_time']
        self.assertEqual(misses['count'],2)
        self.assertEqual((misses['min'],misses['max'],misses['mean'],misses['median'],misses['std_dev']),(1,5,3,3,2))
        self.assertAlmostEqual(misses['p95'],4.8)
        for name in ['response_time','waiting_time']:
            self.assertEqual(overall['statistics'][name]['median'],2)

    def test_no_misses_and_single_cycle(self):
        data=results();data['task_cycles']=data['task_cycles'][:1]
        overall=calculate_metrics(data)['overall']
        self.assertEqual(overall['statistics']['turnaround_time'],
                         dict(count=1,mean=2,min=2,max=2,median=2,std_dev=0,p95=2))
        self.assertEqual(overall['deadline_miss_rate'],0)
        self.assertEqual(overall['maximum_tardiness'],0)
        self.assertEqual(overall['average_deadline_miss_time'],0)  # Existing field retained.
        misses=overall['statistics']['deadline_miss_time']
        self.assertEqual(misses['count'],0)
        self.assertTrue(all(v is None for k,v in misses.items() if k!='count'))

    def test_empty_simulation(self):
        overall=calculate_metrics(dict(task_cycles=[]))['overall']
        self.assertEqual(overall['deadline_miss_rate'],0)
        self.assertIsNone(overall['maximum_tardiness'])
        self.assertIsNone(overall['mean_tardiness_all_cycles'])
        self.assertIsNone(overall['mean_relative_tardiness'])
        self.assertIsNone(overall['context_switches_per_cycle'])
        for stats in overall['statistics'].values():
            self.assertEqual(stats['count'],0)
            self.assertIsNone(stats['p95'])

    def test_order_independent(self):
        data=results();expected=calculate_metrics(data)
        data['task_cycles'].reverse()
        self.assertEqual(calculate_metrics(data),expected)

    def test_selected_metric_schema(self):
        report = calculate_metrics(results())
        self.assertEqual(set(report['overall']) - {'cycle_count', 'statistics'}, {
            'average_waiting_time', 'average_response_time', 'average_turnaround_time',
            'context_switches_per_cycle', 'deadline_miss_rate',
            'average_deadline_miss_time', 'mean_tardiness_all_cycles',
            'mean_relative_tardiness', 'maximum_tardiness'})
        self.assertEqual(set(report['overall']['statistics']), {
            'waiting_time', 'response_time', 'turnaround_time', 'deadline_miss_time'})
        self.assertEqual(report['overall']['mean_tardiness_all_cycles'], 2)
        self.assertEqual(report['overall']['average_deadline_miss_time'], 3)
        self.assertEqual(report['overall']['mean_relative_tardiness'],
                         sum(c['deadline_miss_time'] / c['deadline'] for c in report['per_cycle']) / 3)
        self.assertEqual([t['deadline_miss_rate'] for t in report['per_task']], [0,100,100])
