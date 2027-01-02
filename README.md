# History-Aware Dynamic Quantum Time Round Robin Scheduler

This repository has the source code of the M.Sc. thesis *Improving Round Robin Scheduling
Algorithm With Dynamic Quantum Time Based On Execution History* (Hacettepe University,
Computer Engineering). It includes two scheduling algorithms, HADQRR and Enhanced HADQRR,
three algorithms to compare them with, and the simulator used to test them.

Round Robin gives every task the same fixed time quantum. HADQRR and Enhanced HADQRR
choose the quantum from the execution times of the earlier cycles of each task. They do not
need to know the execution time of a task in advance.

## Algorithms

| Algorithm | File | How it chooses the quantum |
| --- | --- | --- |
| Round Robin | `algorithms/round_robin.py` | Fixed quantum. |
| SARR (Matarneh, 2009) | `algorithms/sarr.py` | Median of the remaining execution times. The execution time of each task is measured once, in its first cycle. |
| DTSRR (Muraleedharan et al., 2016) | `algorithms/dynamic_time_slice_rr.py` | The quantum is doubled or halved according to the number of cycles that finish in a round. |
| HADQRR | `algorithms/hadqrr.py` | Mean of the last execution times of each task (sliding window). The task with the shortest estimated remaining time runs first. |
| Enhanced HADQRR | `algorithms/enhanced_hadqrr.py` | Mean of the estimated remaining times, which come from an exponential moving average (EMA). Aging reduces the risk of starvation. |

`algorithms/archive/enhanced_rr.py` is an earlier trial that is not used in the thesis.

## Requirements

Python 3.10 or later. No other package is needed, except Matplotlib to draw the thesis figures.

## Quick start

Generate the example task sets, then run the five algorithms on them:

```bash
python3 generate_cases.py --config configs/scenarios/example.json --output-dir test_cases/example
python3 test_runner.py --multiple --input test_cases/example --schedulers configs/schedulers/all.json --output output/example
```

The results are in `output/example/example/scene_summary`, with one file for each algorithm.
To compare them, open `tools/metric_viewer.html` in a browser and load these files.

## Folders and files

| Path | Content |
| --- | --- |
| `algorithms/` | Scheduling algorithms |
| `scheduler_simulator/` | Discrete-event simulator of a single processor, with an optional context-switch cost |
| `metrics/` | Calculation of waiting time, deadline miss rate, and the other metrics |
| `configs/` | One example scenario and the settings of the five algorithms |
| `experiments_on_thesis/` | Scenarios and algorithm settings of the thesis, and the steps to repeat the experiments |
| `tools/` | Timeline and metric viewers that run in the browser |
| `unit_tests/` | Tests of the simulator, the metrics, and the algorithms |
| `generate_cases.py` | Generates task sets from a scenario file |
| `generate_drift.py` | Generates the gradual drift scenario |
| `test_runner.py` | Runs the algorithms on the task sets and saves the results |
| `commands.md` | More commands and options |

## Repeating the thesis experiments

The steps are in [`experiments_on_thesis/README.md`](experiments_on_thesis/README.md). The
random seeds are fixed, so the same task sets and results are produced every time.

## Running the tests

```bash
python3 -m unittest discover -s unit_tests
```

## Publication

İ. B. Aydın and S. Tosun, "History-Aware Dynamic Quantum Time Allocation for Round Robin
Scheduling," *2026 8th International Congress on Human-Computer Interaction, Optimization
and Robotic Applications (ICHORA)*, 2026.
[doi:10.1109/ICHORA69329.2026.11537102](https://doi.org/10.1109/ICHORA69329.2026.11537102)
