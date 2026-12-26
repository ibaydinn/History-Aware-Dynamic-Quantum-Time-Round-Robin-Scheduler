
## Generate Test Cases

```bash
python3 generate_cases.py --config configs/scenarios/base_all.json --output-dir test_cases --repeats 100
```

## Run All Scenarios

```bash
python3 test_runner.py --input test_cases --schedulers configs/schedulers/all.json --output output --multiple
```
## Run One Scenario

```bash
python3 test_runner.py --input test_cases/SCENARIO.json --schedulers configs/schedulers/all.json --output output/SCENARIO
```

## Run With a Context Switch Cost

```bash
python3 test_runner.py --input test_cases --schedulers configs/schedulers/all.json --output output_switch_cost --multiple --switch-cost 1
```

`--switch-cost` works with every command above and takes the same inputs. It sets
the time units that pass before the CPU starts a different task cycle. The default
is 0, which uses the ordinary `Simulator`. Any larger value uses
`SwitchCostSimulator` (`scheduler_simulator/switch_cost_simulator.py`). Use a
separate output folder, since runs with and without a cost have the same file names.

Scenario JSON files contain `metadata` and numbered `tests`. Scheduler settings
live in `configs/schedulers/all.json` under a `schedulers` list. The selected
scheduler file is used for every scenario in a batch. Existing scenario files
with embedded scheduler settings still load, but those embedded settings are
ignored; `--schedulers` is the source used by the runner.

`all.json` holds the scheduler settings used in the thesis comparisons.

## Thesis Scenarios

Each file `configs/scenarios/group*.json` generates the task sets of one experimental
group in the thesis. The seeds are in the files, so the task sets are always the same.
Use a separate output folder for each group, since some scenario names repeat.

| Group | Scenario file | Scheduler file |
| --- | --- | --- |
| 1 | `group1_aging.json` | `group1_aging.json` |
| 2 | `group2_alpha.json` | `group2_alpha.json` |
| 3 | `group3_load.json` | `all.json` |
| 4 | `group4_variability.json` | `all.json` |
| 5 | `group5_transient_overload.json` | `all.json` |
| 6 | `group6_release_and_mix.json` | `all.json` |
| 7 | `group3_load.json`, run with `--switch-cost 1` | `all.json` |

```bash
python3 generate_cases.py --config configs/scenarios/group3_load.json --output-dir test_cases/group3
python3 test_runner.py --input test_cases/group3 --schedulers configs/schedulers/all.json --output output/group3 --multiple
```

The gradual drift scenario of Group 2 needs one more command after the Group 2 files
are generated:

```bash
python3 generate_drift.py --input test_cases/group2/jitter20.json --output test_cases/group2/slow_drift.json
```

In `group2_alpha.json`, the thesis uses alpha = 0.05 only for the drift scenario.
`rr_quantum.json` has Round Robin with quanta 20 and 50.

Python usage: `test_runner(input_file, output_folder, schedulers_file, switch_cost=0)`.
## Random cycle counts per task

Generator settings accept an inclusive integer range:

```json
{"cycle_count_min": 20, "cycle_count_max": 40}
```

Each task draws its own count reproducibly from the seeded nominal-workload stream.
Paired workload groups with matching nominal settings/ranges share counts even
when arrival mode or jitter differs. Each actual_burst_times list matches its count.
Both bounds are required. Equal bounds give a fixed count. Without bounds,
cycle_count retains its fixed-count behavior. A scenario's explicit cycle_count
(without local bounds) overrides an inherited range. simulation_duration, when
set, still takes precedence and derives counts from the release cutoff.
Variable counts cannot use a shared cycle_multipliers list; use load_phases instead.

The base configuration now uses 20–40 cycles per task, and load_transition uses
30–50. Regenerate test cases to apply these settings; existing JSONs are unchanged.
With different task lifetimes, nominal utilization describes their combined demand
while active, not a constant utilization throughout the whole simulation.
