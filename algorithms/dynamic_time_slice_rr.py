"""Dynamic Time Slice Round Robin with unknown burst time.

Muraleedharan, Antony and Nandakumar (2016), doi:10.17485/ijst/2016/v9i8/76368.
Follows the pseudocode in Fig. 1. Where it is ambiguous, the defaults follow the
paper's Gantt charts, and the alternatives are constructor parameters.
"""
from scheduler_simulator import SchedulerBase
from scheduler_simulator import TaskCycle


def create_dynamic_time_slice_rr_from_config(config: dict) -> 'DynamicTimeSliceRR':
    return DynamicTimeSliceRR(**config)


class DynamicTimeSliceRR(SchedulerBase):
    """Round Robin whose quantum depends on how many cycles finish in each round.

    None finishes: the quantum doubles. More than two finish: it is halved
    (integer division, at least 1). Otherwise it stays the same.

    halve_quantum: False applies the paper's text, which never mentions halving.
    arrivals_join_round: True serves cycles that arrive during a round in that
        round, as in the Gantt charts of Cases 2 and 3. False fixes the round's
        members when it starts, as in the flowchart.
    reset_when_empty: True returns to the initial quantum when the ready queue
        empties, because the pseudocode's loop then ends. False keeps the quantum.
    """

    def __init__(self, initial_time_quantum: int = 10, halve_quantum: bool = True,
                 arrivals_join_round: bool = True, reset_when_empty: bool = True) -> None:
        if (isinstance(initial_time_quantum, bool) or not isinstance(initial_time_quantum, int)
                or initial_time_quantum <= 0):
            raise ValueError("initial_time_quantum must be a positive integer.")
        for name, value in (("halve_quantum", halve_quantum),
                            ("arrivals_join_round", arrivals_join_round),
                            ("reset_when_empty", reset_when_empty)):
            if not isinstance(value, bool):
                raise ValueError(f"{name} must be true or false.")
        super().__init__()
        self.initial_time_quantum = initial_time_quantum
        self.halve_quantum = halve_quantum
        self.arrivals_join_round = arrivals_join_round
        self.reset_when_empty = reset_when_empty
        self._clear()

    def _clear(self) -> None:
        self.ready_que: list[TaskCycle] = []
        self.pending_requeue: TaskCycle | None = None
        self.quantum = self.initial_time_quantum
        self.round_open = False
        self.round_left = 0  # The first round_left cycles of ready_que are unserved in this round.
        self.finished_in_round = 0

    def add_task_to_ready_queue(self, task_instance: TaskCycle | list[TaskCycle]) -> None:
        for cycle in task_instance if isinstance(task_instance, list) else [task_instance]:
            if self.round_open and self.arrivals_join_round:
                self.ready_que.insert(self.round_left, cycle)
                self.round_left += 1
            else:
                self.ready_que.append(cycle)

    def _close_round(self) -> None:
        if self.finished_in_round < 1:
            self.quantum *= 2
        elif self.finished_in_round > 2 and self.halve_quantum:
            self.quantum = max(self.quantum // 2, 1)
        self.round_open = False
        self.finished_in_round = 0

    def tick(self, current_time: int) -> int:
        if self.pending_requeue is not None:
            self.ready_que.append(self.pending_requeue)
            self.pending_requeue = None
        if self.round_open and self.round_left == 0:
            self._close_round()
        if not self.ready_que:
            if self.reset_when_empty:
                self.quantum = self.initial_time_quantum
            return self.pass_idle_time(current_time)
        if not self.round_open:
            self.round_open = True
            self.round_left = len(self.ready_que)

        cycle = self.ready_que.pop(0)
        self.round_left -= 1
        passed_time = cycle.execute(current_time, self.quantum)
        if cycle.is_completed():
            self.finished_in_round += 1
            self.record_finished_task_cycle(cycle)
        else:
            self.pending_requeue = cycle
        return passed_time

    def reset(self) -> None:
        super().reset()
        self._clear()

    def get_name(self) -> str:
        return "Dynamic Time Slice Round Robin"

    def get_configuration(self) -> dict:
        return {"initial_time_quantum": self.initial_time_quantum,
                "halve_quantum": self.halve_quantum,
                "arrivals_join_round": self.arrivals_join_round,
                "reset_when_empty": self.reset_when_empty}

    def remain_task_number(self) -> int:
        return len(self.ready_que) + int(self.pending_requeue is not None)
