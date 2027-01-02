import copy
import random
import unittest
from generate_cases import DEFAULTS, build, generate_test
from scheduler_simulator.task_definition import create_task_from_json


def generate(**options):
    settings = {**DEFAULTS, 'profile':'random', 'task_count':30, **options}
    return generate_test(settings, random.Random(10), random.Random(20), random.Random(30))


class RandomCycleCountsTest(unittest.TestCase):
    def test_seeded_per_task_range_and_actual_lengths(self):
        result = generate(cycle_count_min=2,cycle_count_max=5)
        self.assertEqual(result,generate(cycle_count_min=2,cycle_count_max=5))
        counts = {t['cycle_count'] for t in result['tasks']}
        self.assertEqual(counts,{2,3,4,5})
        for task in result['tasks']:
            self.assertEqual(len(task['actual_burst_times']),task['cycle_count'])
            create_task_from_json(task)

    def test_fixed_equal_bounds_and_cutoff(self):
        self.assertEqual(generate(cycle_count=3),generate(cycle_count_min=3,cycle_count_max=3))
        result=generate(cycle_count_min=2,cycle_count_max=5,simulation_duration=201,
                        period_mode='fixed',period_fixed=50)
        self.assertTrue(all(t['cycle_count']==5 for t in result['tasks']))

    def test_invalid_ranges(self):
        for options in [dict(cycle_count_min=2),dict(cycle_count_max=5),
                        dict(cycle_count_min=5,cycle_count_max=2),
                        dict(cycle_count_min=0,cycle_count_max=5),
                        dict(cycle_count_min=True,cycle_count_max=5),
                        dict(cycle_count_min=2,cycle_count_max=3.5),
                        dict(cycle_count_min=2,cycle_count_max=5,cycle_multipliers=[1,1])]:
            with self.subTest(options=options),self.assertRaises(ValueError):generate(**options)

    def test_paired_workloads_and_scenario_fixed_override(self):
        config={'seed':42,'metadata':{'name':'test','description':'test'},
                'defaults':{'profile':'random','cycle_count_min':2,'cycle_count_max':5},
                'scenarios':[{'id':'a','workload_group':'paired'},
                             {'id':'b','workload_group':'paired','jitter_percent':20,'arrival_mode':'random'},
                             {'id':'fixed','cycle_count':7}]}
        result,_=build(config)
        a,b,c=[t['tasks'] for t in result['tests']]
        self.assertEqual([(t['period'],t['burst_time'],t['cycle_count']) for t in a],
                         [(t['period'],t['burst_time'],t['cycle_count']) for t in b])
        self.assertTrue(all(t['cycle_count']==7 for t in c))
