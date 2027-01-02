import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from algorithms import create_scheduler_from_config
from scheduler_simulator.task_definition import create_task_from_json
from test_runner import test_runner


class JsonRunnerTest(unittest.TestCase):
    def task(self):
        return dict(name='A',arrival_time=0,burst_time=5,actual_burst_times=[5])

    def config(self):
        return dict(metadata={'name':'Burst-time variation','description':'Repeated workloads'},schedulers=[dict(type='round_robin',name='RR',parameters=dict(time_quantum=q))
                                for q in (2,5)],
                    tests=[dict(number=1,tasks=[self.task()])])

    def run_config(self, root, data):
        data = dict(data)
        schedulers = data.pop('schedulers', [dict(type='round_robin',name='RR',parameters=dict(time_quantum=q)) for q in (2,5)])
        source=root/'input.json';source.write_text(json.dumps(data))
        scheduler_file=root/'schedulers.json';scheduler_file.write_text(json.dumps({'schedulers':schedulers}))
        with contextlib.redirect_stdout(io.StringIO()):
            test_runner(str(source),str(root/'out'),str(scheduler_file))

    def test_nested_parameters(self):
        rr=create_scheduler_from_config(dict(type='round_robin',parameters=dict(time_quantum=2)))
        self.assertEqual(rr.time_quantum,2)
        had=create_scheduler_from_config(dict(type='hadqrr',parameters=dict(default_time_quantum=10,history_length=2)))
        self.assertEqual(had.get_configuration(),dict(default_time_quantum=10,history_length=2))

    def test_same_scheduler_names_keep_both_outputs(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);self.run_config(root,self.config())
            results=[json.loads(p.read_text()) for p in sorted((root/'out').rglob('*_results.json'))]
            self.assertEqual(len(results),2)
            for result in results:
                self.assertEqual(result['metadata'], self.config()['metadata'])
                self.assertEqual(result['test_number'], 1)
            for path in (root/'out').rglob('*_metrics.json'):
                report=json.loads(path.read_text())
                self.assertEqual(report['metadata'], self.config()['metadata'])
                self.assertEqual(report['test_number'], 1)
            self.assertEqual([r['scheduler']['configuration']['time_quantum'] for r in results],[2,5])
            self.assertEqual(results[0]['task_input_hash'],results[1]['task_input_hash'])
            self.assertNotEqual(results[0]['task_cycles'][0]['execution_intervals'],results[1]['task_cycles'][0]['execution_intervals'])

    def test_invalid_test_structure(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);data=self.config();data['tests'].append({'tasks': None})
            with self.assertRaises(ValueError):self.run_config(root,data)
            self.assertFalse((root/'out').exists())

    def test_task_validation_and_unknown_fields(self):
        self.assertEqual(create_task_from_json(self.task()).cycle_count,1)
        for data in (None,dict(self.task(),cycle_cout=3),dict(self.task(),actual_burst_times=None)):
            with self.subTest(data=data),self.assertRaises(ValueError):create_task_from_json(data)

    def test_bad_parameters_rejected(self):
        for params in ({'time_quantum':True},{'time_quantum':1.5},{'time_quantum':0},{'quantum':2},None):
            with self.subTest(params=params),self.assertRaises(ValueError):
                create_scheduler_from_config(dict(type='round_robin',parameters=params))

    def test_duplicate_tasks_rejected_before_output(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);data=self.config();data['tests'][0]['tasks']*=2
            with self.assertRaises(ValueError):self.run_config(root,data)
            self.assertFalse((root/'out').exists())

    def test_multiple_tests_share_topic_but_keep_identity(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);data=self.config()
            data['tests'].append(dict(number=7,tasks=[self.task()]))
            self.run_config(root,data)
            reports=[json.loads(p.read_text()) for p in (root/'out').rglob('*_metrics.json')]
            self.assertEqual(len(reports),4)
            self.assertEqual({p.name for p in (root/'out').iterdir()}, {'index','scene_summary'})
            self.assertEqual({p.name for p in (root/'out'/'index').iterdir()}, {'1','7'})
            self.assertEqual({r['test_number'] for r in reports},{1,7})
            self.assertTrue(all(r['metadata']==data['metadata'] for r in reports))

    def test_invalid_or_duplicate_numbers(self):
        for number in (None, True, 0, -1, 1.5, '2', 1):
            with self.subTest(number=number), tempfile.TemporaryDirectory() as d:
                root=Path(d);data=self.config()
                data['tests'].append(dict(number=number,tasks=[self.task()]))
                with self.assertRaises(ValueError):self.run_config(root,data)
                self.assertFalse((root/'out').exists())
