"""Combine completed-test metrics without retaining simulation timelines."""
from copy import deepcopy
import hashlib
import json

from .calculator import _statistics, OVERALL_METRICS


def aggregate_scene_metrics(reports):
    """Aggregate an iterable of metric reports for one scheduler configuration.

    Every scalar metric is averaged with equal weight per test.
    Undefined values are excluded; zero-miss tests contribute zero lateness.
    """
    scheduler = metadata = switch_cost = None
    tests = {}
    per_test = {}
    missed_cycles = 0
    busy_time = switch_time = 0
    for report in reports:
        number = report.get('test_number')
        if type(number) is not int or number < 1 or number in tests:
            raise ValueError('Scene reports require unique positive test numbers.')
        input_hash = report.get('task_input_hash')
        if not isinstance(input_hash, str) or not input_hash:
            raise ValueError('Each test needs a task_input_hash.')
        if not tests:
            scheduler = deepcopy(report['scheduler'])
            metadata = deepcopy(report.get('metadata', {}))
            switch_cost = report.get('context_switch_cost')
        elif report.get('context_switch_cost') != switch_cost:
            raise ValueError('Scene reports must share the context switch cost.')
        elif report['scheduler'] != scheduler or report.get('metadata', {}) != metadata:
            raise ValueError('Scene reports must share metadata and scheduler configuration.')
        overall = report['overall']
        # The existing missed-only distribution records the exact denominator.
        missed_cycles += overall['statistics']['deadline_miss_time']['count']
        tests[number] = input_hash
        names = ('cycle_count', *OVERALL_METRICS)
        if switch_cost is not None:
            names += ('context_switch_time_percent',)
            if overall['cycle_count']:
                busy = overall['cycle_count'] * (overall['average_turnaround_time']
                                                 - overall['average_waiting_time'])
                share = overall['context_switch_time_percent'] / 100
                busy_time += busy
                switch_time += busy * share / (1 - share)
        for name in names:
            if name == 'maximum_tardiness' and name not in overall:
                # Older reports already store the largest missed deadline delay.
                value = (overall['statistics']['deadline_miss_time']['max'] or 0) if overall['cycle_count'] else None
            else:
                value = overall[name]
            values = per_test.setdefault(name, [])
            if value is not None:
                values.append(value)
    if not tests:
        raise ValueError('At least one test report is required.')
    statistics = {name: _statistics(values) for name, values in per_test.items()}
    average = {name: stats['mean'] for name, stats in statistics.items()}
    counts = per_test['cycle_count']
    cycles = sum(counts)
    weighted = {'cycle_count': cycles}
    # Zero-cycle tests have undefined time averages and contribute no weight.
    nonempty = [n for n in counts if n]
    for key in ('average_waiting_time', 'average_response_time', 'average_turnaround_time',
                'mean_tardiness_all_cycles', 'mean_relative_tardiness', 'context_switches_per_cycle'):
        total = sum(n * value for n, value in zip(nonempty, per_test[key], strict=True))
        weighted[key] = total / cycles if cycles else None
        if key == 'mean_tardiness_all_cycles':
            weighted['average_deadline_miss_time'] = total / missed_cycles if missed_cycles else None
    weighted['maximum_tardiness'] = statistics['maximum_tardiness']['max']
    weighted['deadline_miss_rate'] = 100 * missed_cycles / cycles if cycles else None
    if switch_cost is not None:
        weighted['context_switch_time_percent'] = (100 * switch_time / (busy_time + switch_time)
                                                   if busy_time else None)
    signature = json.dumps(sorted(tests.items()), separators=(',', ':')).encode('utf-8')
    return {
        'scope': 'scene', 'metadata': metadata, 'scheduler': scheduler,
        **({} if switch_cost is None else {'context_switch_cost': switch_cost}),
        'test_count': len(tests), 'test_numbers': sorted(tests),
        'scene_input_hash': 'sha256:' + hashlib.sha256(signature).hexdigest(),
        'aggregation': 'equal_weight_tests',
        'overall': average, 'weighted_overall': weighted,
        'per_test_statistics': statistics,
    }
