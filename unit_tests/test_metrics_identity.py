import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from metrics import calculate_metrics
from metrics.cli import main


class MetricsIdentityTest(unittest.TestCase):
    def test_identity_preserved_and_detached(self):
        source = dict(task_cycles=[],metadata={'name':'Topic','tags':['burst']},test_number=7)
        report = calculate_metrics(source)
        self.assertEqual(report['metadata'], source['metadata'])
        self.assertEqual(report['test_number'], 7)
        report['metadata']['tags'].append('changed')
        self.assertEqual(source['metadata']['tags'], ['burst'])
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'results.json';path.write_text(json.dumps(source))
            output=io.StringIO()
            with redirect_stdout(output):main([str(path),'--json'])
            self.assertEqual(json.loads(output.getvalue()), calculate_metrics(source))
