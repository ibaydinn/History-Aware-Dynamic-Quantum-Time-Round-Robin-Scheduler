# Simulation metrics

Metrics use expected cycle arrival, without eligibility/generator-delay adjustment.
Waiting therefore includes delays caused by the preceding cycle.

## Selected overall metrics

| JSON field | Calculation |
| --- | --- |
| average_waiting_time | Mean of completion - expected arrival - actual CPU execution. |
| average_response_time | Mean of first execution - expected arrival. |
| average_turnaround_time | Mean of completion - expected arrival. |
| context_switches_per_cycle | Context switches / completed cycle count. |
| deadline_miss_rate | 100 * late cycles / completed cycles (percentage). |
| maximum_tardiness | Largest positive deadline delay, zero if all cycles finish on time, null for empty tests. Scene overall averages test maxima. Weighted view takes the largest delay across all tests. |
| mean_tardiness_all_cycles | Sum of lateness divided by all completed cycles, including on-time zeros. Null for an empty test. |
| mean_relative_tardiness | Mean of lateness / task period over all completed cycles, including on-time zeros: how many periods late a cycle is on average. Period zero uses requested burst_time, as for the deadline. Null for an empty test. |
| average_deadline_miss_time | Sum of lateness / late cycle count; missed cycles only. Zero if no misses. |

Deadline is expected arrival + period; period zero uses requested burst_time instead.
Completion exactly at the deadline is on time. Lateness is max(0, completion - deadline).
Actual CPU execution is the sum of execution interval durations, not requested burst.
Different cycles of the same task count as a context switch. Contiguous execution
of the same cycle does not. Initial dispatch at zero does not count; initial idle
followed by execution does. Implicit gaps count as idle. No trailing idle is invented.
This measures transition counts, not switching cost.

Results from `SwitchCostSimulator` also give `context_switch_time_percent`: switch
time as a percentage of execution plus switch time. Switch intervals are not counted
as idle gaps, so the number of switches is defined in the same way. Waiting time then
includes the switch time. Moving to idle is counted as a switch but costs no time.

`cycle_count` remains workload information. `overall.statistics` retains distributions
for waiting_time, response_time, turnaround_time and deadline_miss_time (missed cycles
only). Each has count, mean, min, max, median, population std_dev and interpolated P95
at index (N-1)*0.95. These are supporting statistics, not additional overall metrics.

`per_task` contains cycle_count, the three average time metrics, deadline_miss_rate,
and average_deadline_miss_time. `per_cycle` retains individual turnaround, response,
waiting, deadline, deadline_missed and deadline_miss_time values. Context switches
are reported globally, not attributed to individual tasks.

Overall means weight cycles equally. Empty simulations have zero switches and miss
rate, null averages for waiting/response/turnaround and null switches per cycle.
Average deadline miss time remains zero when no cycles miss. Empty distributions
have count zero and other statistics null.

## Usage

```python
from metrics import calculate_metrics, aggregate_scene_metrics
report = calculate_metrics(simulator.get_results())
print(report['overall'])
```

```sh
python3 -m metrics outputs/simulation_results.json
python3 tools/calculate_metrics.py outputs/simulation_results.json --per-cycle
python3 -m metrics outputs/simulation_results.json --json
```

Both entry points use the same calculator. Inputs must contain completed cycles,
matching task definitions and non-overlapping single-CPU intervals. The input is
not modified. Reports preserve scheduler, task_input_hash, and supplied metadata
and test_number.

## Scene aggregation

The runner uses aggregate_scene_metrics for each scheduler and scene. Each test
contributes equally to every selected metric; null values are excluded, while
no-miss tests contribute zero average deadline miss time. Counts can be fractional.
`per_test_statistics` describes variation of these values between tests. This is
not pooled cycle statistics. The scene input hash identifies the numbered input
set independently of scheduler; reports require matching scheduler and metadata.
Legacy extra metrics are ignored when aggregating; all nine selected fields and
cycle_count must be present.

The viewer still discovers fields from loaded reports. Existing saved reports are
not rewritten: recalculate metrics from saved simulation results (and rebuild scene
summaries) or rerun the runner to remove the old fields. Slowdown, continuous waiting,
other tardiness variants and standalone deadline_miss_count are no longer emitted.

### Two scene views

The same scene JSON includes both overall (equal weight per test, including zero
miss time for no-miss tests) and weighted_overall. The latter uses total cycles
for cycle_count, cycle-weighted time and tardiness means, total switches / total cycles,
total misses / total cycles as a percentage and total lateness / total misses.
An empty denominator yields null.
The missed-cycle count comes from overall.statistics.deadline_miss_time.count.
per_test_statistics continues to describe variation between tests. In the metric
viewer select Scene average → Weighted when all loaded files contain both views.
