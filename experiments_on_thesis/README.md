# Thesis experiments

This folder has the files needed to repeat the experiments in Section 5 of the thesis.
The random seeds are in the scenario files, so the generated task sets are always the
same as the ones used in the thesis. Each scenario has 100 task sets.

## Requirements

Python 3.10 or later. Only Step 5 needs another package (Matplotlib). Run all commands from the main
folder of the repository.

## Groups

| Group | Thesis section | Scenarios | Schedulers |
| --- | --- | --- | --- |
| 1. EMA smoothing factor | 5.2.1 | `group1_ema_smoothing_factor/scenarios.json` and gradual drift | `group1_ema_smoothing_factor/schedulers.json` |
| 2. Aging factor | 5.2.2 | Same as Group 1 | `group2_aging_factor/schedulers.json` |
| 3. Processor load | 5.2.3 | `group3_processor_load/scenarios.json` | `group3_processor_load/schedulers.json` |
| 4. Execution time variability | 5.2.4 | `group4_execution_time_variability/scenarios.json` | `group4_execution_time_variability/schedulers.json` |
| 5. Transient overload | 5.2.5 | `group5_transient_overload/scenarios.json` | `group5_transient_overload/schedulers.json` |
| 6. Release patterns and task lengths | 5.2.6 | `group6_release_times_and_task_lengths/scenarios.json` | `group6_release_times_and_task_lengths/schedulers.json` |
| 7. Context-switch cost | 5.2.7 | Same as Group 3 | `group7_context_switch_cost/schedulers.json` |

Each group folder has the `schedulers.json` file with the algorithms and settings of that
group:

- **Group 1:** HADQRR, and Enhanced HADQRR without aging (`aging_factor` 0) for seven values
  of `alpha`: 0.05, 0.1, 0.3, 0.5, 0.7, 0.9, and 1.
- **Group 2:** Enhanced HADQRR with `alpha` 0.3 for seven values of `aging_factor`: 0, 0.001,
  0.005, 0.01, 0.025, 0.05, and 0.1.
- **Groups 3 to 7:** the five algorithms compared in the thesis with the same settings: Round
  Robin (quantum 25), SARR (first quantum 10, minimum quantum 25), DTSRR (initial quantum 10),
  HADQRR (default quantum 10, history length 10), and Enhanced HADQRR (default quantum 10,
  `alpha` 0.3, `aging_factor` 0.01).

## Step 1: Generate the task sets

```bash
python3 generate_cases.py --config experiments_on_thesis/group1_ema_smoothing_factor/scenarios.json --output-dir test_cases/group1
python3 generate_drift.py --input test_cases/group1/jitter20.json --output test_cases/group1/slow_drift.json
python3 generate_cases.py --config experiments_on_thesis/group3_processor_load/scenarios.json --output-dir test_cases/group3
python3 generate_cases.py --config experiments_on_thesis/group4_execution_time_variability/scenarios.json --output-dir test_cases/group4
python3 generate_cases.py --config experiments_on_thesis/group5_transient_overload/scenarios.json --output-dir test_cases/group5
python3 generate_cases.py --config experiments_on_thesis/group6_release_times_and_task_lengths/scenarios.json --output-dir test_cases/group6
```

The second command builds the gradual drift scenario from the `jitter20` task sets.

## Step 2: Run the simulations

```bash
python3 test_runner.py --multiple --input test_cases/group1 --schedulers experiments_on_thesis/group1_ema_smoothing_factor/schedulers.json --output output/group1
python3 test_runner.py --multiple --input test_cases/group1 --schedulers experiments_on_thesis/group2_aging_factor/schedulers.json --output output/group2
python3 test_runner.py --multiple --input test_cases/group3 --schedulers experiments_on_thesis/group3_processor_load/schedulers.json --output output/group3
python3 test_runner.py --multiple --input test_cases/group4 --schedulers experiments_on_thesis/group4_execution_time_variability/schedulers.json --output output/group4
python3 test_runner.py --multiple --input test_cases/group5 --schedulers experiments_on_thesis/group5_transient_overload/schedulers.json --output output/group5
python3 test_runner.py --multiple --input test_cases/group6 --schedulers experiments_on_thesis/group6_release_times_and_task_lengths/schedulers.json --output output/group6
python3 test_runner.py --multiple --input test_cases/group3 --schedulers experiments_on_thesis/group7_context_switch_cost/schedulers.json --output output/group7 --switch-cost 1
```

Each group can be run on its own. The runner also saves the full execution timeline of every
simulation, so all groups together need about 9 GB of disk space.

## Step 3: Read the results

The results of each scenario are in `output/<group>/<scenario>/scene_summary`, with one
file for each scheduler. **The thesis uses the values under `weighted_overall`**, where
every completed cycle has the same weight. The values under `overall` give every task set
the same weight, so they are different from the tables in the thesis.

| Metric in the thesis | Field |
| --- | --- |
| Average waiting time | `average_waiting_time` |
| Average response time | `average_response_time` |
| Average turnaround time | `average_turnaround_time` |
| Context switches per cycle | `context_switches_per_cycle` |
| Deadline miss rate (%) | `deadline_miss_rate` |
| Average deadline miss time, missed cycles | `average_deadline_miss_time` |
| Mean relative tardiness | `mean_relative_tardiness` |
| Maximum tardiness | `maximum_tardiness` |

To see the results as tables, open `tools/metric_viewer.html` in a browser, load the
files in `scene_summary`, and select **Scene average** and **Weighted**.

As a check, `output/group3/util100_fixed` should give these values:

| Algorithm | Average waiting time | Deadline miss rate (%) |
| --- | --- | --- |
| Round Robin | 46.801 | 8.534 |
| SARR | 46.456 | 8.590 |
| DTSRR | 62.903 | 12.919 |
| HADQRR | 43.423 | 6.952 |
| Enhanced HADQRR | 36.887 | 1.479 |

`output/<group>/<scenario>/index` has the execution timeline and the metrics of every
task set. A timeline can be opened with `tools/timeline_viewer.html`.

## Step 4: Prediction error and load phases

Two results in the thesis are not in the scene summaries. Each has its own script.

The prediction error (MAE) in Group 1 is calculated from the generated task sets:

```bash
python3 experiments_on_thesis/group1_ema_smoothing_factor/prediction_error.py --input test_cases/group1
```

The results of each load phase in Group 5 are calculated from the simulation outputs. The
second command gives the values in the figure, for time intervals of 350 units:

```bash
python3 experiments_on_thesis/group5_transient_overload/phase_results.py --input output/group5/load_transition
python3 experiments_on_thesis/group5_transient_overload/phase_results.py --input output/group5/load_transition --interval 350
```

## Step 5: Draw the figures

[`plot/`](plot/README.md) has the scripts and the data of the result figures in the thesis.
This step needs Matplotlib.
