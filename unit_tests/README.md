# Unit tests

These tests check the simulator, the metrics, and the scheduling algorithms. Run them from
the main folder of the repository:

```bash
python3 -m unittest discover -s unit_tests
```

The expected values of HADQRR and Enhanced HADQRR come from the equations and examples in
the thesis. `test_thesis_example.py` compares the four-task example with Table 4.1 and
Figure 4.1. SARR and DTSRR are compared with the Gantt charts in their papers.

`test_metric_viewer.cjs` tests the metric viewer in `tools/`. It needs Node.js 18 or later:

```bash
node --test unit_tests/test_metric_viewer.cjs
```
