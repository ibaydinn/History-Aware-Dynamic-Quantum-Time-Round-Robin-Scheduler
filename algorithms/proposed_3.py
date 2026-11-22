"""P1 scheduling with an EMA gain selected from the completed burst's error."""
from math import isfinite

from .proposed_1 import ProposedScheduler_1


def create_proposed_scheduler_3_from_config(config):
    return ProposedScheduler_3(**config)


class ProposedScheduler_3(ProposedScheduler_1):
    """Use high_alpha above the relative-error threshold, otherwise base alpha.

    Selection and quantum calculation are inherited unchanged from P1. Adaptation
    happens per task, only after completion, and does not mutate the base alpha.
    """

    def __init__(self, default_time_quantum=20, alpha=0.5,
                 high_alpha=0.9, change_threshold=0.25, use_mean=True):
        super().__init__(default_time_quantum, alpha, use_mean=use_mean)
        if (isinstance(high_alpha, bool) or not isinstance(high_alpha, (int, float))
                or not isfinite(high_alpha) or not alpha <= high_alpha <= 1):
            raise ValueError("high_alpha must be finite and between alpha and 1.")
        if (isinstance(change_threshold, bool)
                or not isinstance(change_threshold, (int, float))
                or not isfinite(change_threshold) or change_threshold < 0):
            raise ValueError("change_threshold must be a finite non-negative ratio.")
        self.high_alpha = high_alpha
        self.change_threshold = change_threshold

    def get_name(self):
        return (f"Proposed 3 Adaptive EMA, alpha={self.alpha}, high_alpha={self.high_alpha}, "
                f"change_threshold={self.change_threshold}, quantum={self.default_time_quantum}, use_mean={self.use_mean}")

    def get_configuration(self):
        return {**super().get_configuration(), "high_alpha": self.high_alpha,
                "change_threshold": self.change_threshold}

    def calculate_new_ema(self, task_name, actual_burst_time):
        previous = self.ema_burst_times.get(task_name)
        if previous is None:
            return actual_burst_time
        relative_error = abs(actual_burst_time - previous) / previous
        effective_alpha = self.high_alpha if relative_error > self.change_threshold else self.alpha
        return effective_alpha * actual_burst_time + (1 - effective_alpha) * previous
