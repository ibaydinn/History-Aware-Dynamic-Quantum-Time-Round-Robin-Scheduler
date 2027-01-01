
## Generate Test Cases

```bash
python3 generate_cases.py --config configs/scenarios/example.json --output-dir test_cases
```

`configs/scenarios/example.json` has one example scenario. The scenarios of the thesis are in
[`experiments_on_thesis`](experiments_on_thesis/README.md).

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

`all.json` holds the five algorithms of the thesis and the settings used in Groups 3-7:
Round Robin (quantum 25), SARR, DTSRR, HADQRR, and Enhanced HADQRR (alpha 0.3, aging factor 0.01).

## Thesis Experiments

The scenario files of the thesis and the steps to repeat the experiments are in
[`experiments_on_thesis`](experiments_on_thesis/README.md).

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

With different task lifetimes, nominal utilization describes their combined demand
while active, not a constant utilization throughout the whole simulation.
