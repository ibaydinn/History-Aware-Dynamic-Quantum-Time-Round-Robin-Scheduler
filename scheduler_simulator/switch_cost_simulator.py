from math import floor, isfinite

from .simulator import Simulator
from .task_cycle import TaskCycle
from .task_definition import TaskDefinition


class SwitchCostSimulator(Simulator):
    """Simulator in which giving the CPU to a different task cycle takes time.

    Before a cycle other than the last executed one starts, ``switch_cost`` time
    units pass. This time belongs neither to the cycle's execution time nor to
    the burst history kept by the schedulers. Going idle has no cost, and a cycle
    that resumes after an idle period without another cycle in between pays none.
    Schedulers work unchanged.
    """

    def __init__(self, switch_cost: int | float):
        if (isinstance(switch_cost, bool) or not isinstance(switch_cost, (int, float))
                or not isfinite(switch_cost) or switch_cost < 0):
            raise ValueError("switch_cost must be a non-negative, finite number.")
        super().__init__()
        self.switch_cost = switch_cost
        self._reset_switches()

    def _reset_switches(self) -> None:
        self.switch_intervals: list[tuple[float, float, TaskCycle]] = []
        self._last_cycle: TaskCycle | None = None
        self._step_cost = 0

    def reset_simulator(self) -> None:
        super().reset_simulator()
        self._reset_switches()

    def run(self) -> None:
        self._reset_switches()
        super().run()

    def _add_cost(self, cycle: TaskCycle) -> None:
        """Delay the cycle's execution by the cost whenever the CPU switches to it.

        The scheduler picks the cycle inside its own tick, so the switch is only
        known at the moment the cycle is executed.
        """
        execute = cycle.execute

        def execute_after_switch(current_time, duration):
            if cycle is not self._last_cycle:
                self._last_cycle = cycle
                self._step_cost = self.switch_cost
                if self.switch_cost > 0:
                    self.switch_intervals.append((current_time, current_time + self.switch_cost, cycle))
            return execute(current_time + self._step_cost, duration)

        cycle.execute = execute_after_switch

    def time_step(self, current_time: int | float) -> int | float:
        if self.scheduler is None or self.task_generator is None:
            raise ValueError("Simulator is not properly set up.")

        new_cycles = self.task_generator.tick(current_time)
        for cycle in new_cycles:
            self._add_cost(cycle)
        self.scheduler.add_task_to_ready_queue(new_cycles)

        self._step_cost = 0
        idle_times = self.scheduler.get_idle_times()
        idle_count = len(idle_times)
        passed_time = self.scheduler.tick(current_time)
        if (isinstance(passed_time, bool) or not isinstance(passed_time, (int, float))
                or not isfinite(passed_time) or passed_time <= 0):
            raise ValueError("Scheduler tick must return a positive, finite elapsed duration.")

        if len(idle_times) > idle_count:
            # Releases are at integer times. A fractional cost can leave the clock
            # between two of them, so an idle step ends at the next integer time.
            next_time = floor(current_time) + 1
            idle_times[-1] = (current_time, next_time)
            return next_time
        return current_time + self._step_cost + passed_time

    def get_results(self) -> dict:
        """Add the switch cost and the time spent on each switch to the results."""
        results = super().get_results()
        results["context_switch_cost"] = self.switch_cost
        results["context_switch_intervals"] = [
            {"start_time": start, "end_time": end,
             "task_name": cycle.task_name, "cycle_number": cycle.cycle_number}
            for start, end, cycle in self.switch_intervals
        ]
        return results
