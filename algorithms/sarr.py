"""Self-Adjustment Round Robin (SARR), Matarneh (2009), doi:10.3844/ajassp.2009.1831.1837.

Follows the pseudocode in Fig. 2 and formula (2) of the paper. A program is a
periodic task here, and each of its cycles is one run of the program.
"""
from scheduler_simulator import SchedulerBase
from scheduler_simulator import TaskCycle


def create_sarr_from_config(config: dict) -> 'SARRScheduler':
    return SARRScheduler(default_time_quantum=config.get("default_time_quantum", 10),
                         min_time_quantum=config.get("min_time_quantum", 25))


class SARRScheduler(SchedulerBase):
    """Round Robin whose quantum is the median known remaining burst, set once per round.

    A task has status 0 until its first cycle completes. The burst measured in
    that cycle is saved, the status becomes 1, and the value is never updated.
    """

    def __init__(self, default_time_quantum: int = 10, min_time_quantum: int = 25) -> None:
        for name, value in (("default_time_quantum", default_time_quantum),
                            ("min_time_quantum", min_time_quantum)):
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise ValueError(f"{name} must be a positive integer.")
        super().__init__()
        self.default_time_quantum = default_time_quantum
        self.min_time_quantum = min_time_quantum
        self._clear()

    def _clear(self) -> None:
        self.ready_que: list[TaskCycle] = []
        self.pending_requeue: TaskCycle | None = None
        self.round_left = 0  # The first round_left cycles of ready_que belong to this round.
        self.quantum = self.default_time_quantum
        self.measured_bursts: dict[str, int] = {}  # Tasks with status 1
        self.run_times: dict[str, int] = {}  # CPU time received by each unfinished cycle

    def add_task_to_ready_queue(self, task_instance: TaskCycle | list[TaskCycle]) -> None:
        # Arrivals during the previous slice precede its unfinished cycle, as in Round Robin.
        if isinstance(task_instance, list):
            self.ready_que.extend(task_instance)
        else:
            self.ready_que.append(task_instance)

    def tick(self, current_time: int) -> int:
        if self.pending_requeue is not None:
            self.ready_que.append(self.pending_requeue)
            self.pending_requeue = None
        if not self.ready_que:
            return self.pass_idle_time(current_time)

        if self.round_left == 0:
            self.round_left = len(self.ready_que)
            self.quantum = self.calculate_quantum()

        cycle = self.ready_que.pop(0)
        self.round_left -= 1
        passed_time = cycle.execute(current_time, self.quantum)
        name = cycle.task_name
        self.run_times[name] = self.run_times.get(name, 0) + passed_time
        if cycle.is_completed():
            self.record_finished_task_cycle(cycle)
            burst = self.run_times.pop(name)
            self.measured_bursts.setdefault(name, burst)  # Measured only once
        else:
            self.pending_requeue = cycle
        return passed_time

    def calculate_quantum(self) -> int:
        """Median of the known remaining bursts; keep the current quantum if none is known."""
        remaining = sorted(
            max(self.measured_bursts[c.task_name] - self.run_times.get(c.task_name, 0), 0)
            for c in self.ready_que if c.task_name in self.measured_bursts)
        if not remaining:
            return self.quantum
        mid = len(remaining) // 2
        median = remaining[mid] if len(remaining) % 2 else round((remaining[mid - 1] + remaining[mid]) / 2)
        return max(median, self.min_time_quantum)

    def reset(self) -> None:
        super().reset()
        self._clear()

    def get_name(self) -> str:
        return "SARR"

    def get_configuration(self) -> dict:
        return {"default_time_quantum": self.default_time_quantum,
                "min_time_quantum": self.min_time_quantum}

    def remain_task_number(self) -> int:
        return len(self.ready_que) + int(self.pending_requeue is not None)
