from math import isfinite
from scheduler_simulator import SchedulerBase
from scheduler_simulator import TaskCycle

def create_enhanced_hadqrr_from_config(config: dict) -> 'EnhancedHADQRR':
    default_time_quantum = config.get("default_time_quantum", 20)
    alpha = config.get("alpha", 0.5)
    use_mean = config.get("use_mean", True)
    aging_factor = config.get("aging_factor", 0.01)
    return EnhancedHADQRR(default_time_quantum=default_time_quantum, alpha=alpha, use_mean=use_mean, aging_factor=aging_factor)

class EnhancedHADQRR(SchedulerBase):
    def __init__(self, default_time_quantum: int = 20, alpha: float = 0.5, use_mean: bool = True, aging_factor: float = 0.01) -> None:
        if isinstance(default_time_quantum, bool) or not isinstance(default_time_quantum, int) or default_time_quantum <= 0:
            raise ValueError("Time quantum must be a positive integer.")
        if (isinstance(alpha, bool) or not isinstance(alpha, (int, float))
                or not isfinite(alpha) or not 0 < alpha <= 1):
            raise ValueError("Alpha must be a finite number in (0, 1].")

        super().__init__()
        self.ready_que: list[TaskCycle] = []
        self.default_time_quantum = default_time_quantum
        self.alpha = alpha  # Smoothing factor for EMA
        self.use_mean = use_mean  # Whether to use mean or median for quantum calculation
        self.aging_factor = aging_factor  # Factor for aging tasks
        self.ema_burst_times: dict[str, float] = {}  # Store EMA burst times for each task
        self.run_times: dict[str, int] = {}  # Store run times for each task
        self.ready_since: dict[TaskCycle, int | None] = {}  # Track when tasks were added to the ready queue
        self.current_time: int = 0  # Track the current time for aging calculations

    def add_task_to_ready_queue(self, task_instance: TaskCycle | list[TaskCycle]) -> None:
        tasks = task_instance if isinstance(task_instance, list) else [task_instance]
        for task in tasks:
            self.ready_since[task] = None
            self.ready_que.append(task)

    def reset(self) -> None:
        super().reset()
        self.ready_que = []
        self.ema_burst_times = {}
        self.run_times = {}
        self.current_time = 0

    def get_name(self) -> str:
        return f"Enhanced HADQRR (α={self.alpha}, mean={'yes' if self.use_mean else 'no'}, aging_factor={self.aging_factor})"

    def get_configuration(self) -> dict:
        return {"default_time_quantum": self.default_time_quantum, "alpha": self.alpha, "use_mean": self.use_mean, "aging_factor": self.aging_factor}

    def remain_task_number(self) -> int:
        return len(self.ready_que)
    
    def tick(self, current_time: int) -> int:
        # Update the current time for aging calculations
        self.current_time = current_time

        # Update the ready_since dictionary for tasks that are in the ready queue
        for task in self.ready_que:
            if self.ready_since[task] is None:
                self.ready_since[task] = current_time

        # Sort the ready queue based on priority (remaining burst time)
        self.ready_que.sort(key=self.calculate_priority)
        quantum = self.calculate_quantum()

        selected_task = self.ready_que.pop(0) if self.ready_que else None
        if selected_task:
            passed_time = selected_task.execute(current_time, quantum)

            if not selected_task.is_completed():
                # Task not finished

                # Record the run time for the task
                self.run_times[selected_task.task_name] = self.run_times.get(selected_task.task_name, 0) + passed_time

                # Add the task back to the ready queue for further execution
                self.ready_que.append(selected_task)
            else:
                # Task finished, record the finished task
                self.record_finished_task_cycle(selected_task)
                self.ready_since.pop(selected_task, None)  # Remove the task from ready_since tracking

                # Calculate actual burst time
                actual_burst_time = self.run_times.get(selected_task.task_name, 0) + passed_time

                # Delete the run time entry for the completed task
                if selected_task.task_name in self.run_times:
                    del self.run_times[selected_task.task_name]

                # Update EMA burst time for the task
                self.ema_burst_times[selected_task.task_name] = self.calculate_new_ema(selected_task.task_name, actual_burst_time)

            return passed_time

        return self.pass_idle_time(current_time)

    def calculate_new_ema(self, task_name: str, actual_burst_time: int) -> float:
        previous_ema = self.ema_burst_times.get(task_name, actual_burst_time)
        # A zero prediction error must leave the estimate unchanged.
        return previous_ema + self.alpha * (actual_burst_time - previous_ema)

    def calculate_quantum(self):
        if not self.ready_que:
            return self.default_time_quantum

        # Calculate the average burst time of the tasks in the ready queue
        burst_times = [self.estimate_remaining_time(task.task_name) for task in self.ready_que]

        if self.use_mean:
            quantum = self.calculate_mean(burst_times)
        else:
            quantum = self.calculate_median(burst_times)

        if quantum <= 0:
            quantum = self.default_time_quantum

        if isinstance(quantum, float):
            quantum = round(quantum)
        
        return quantum


    def estimate_busrt_time(self, task_name: str):
        """Estimate the burst time for a task using EMA."""
        if task_name not in self.ema_burst_times:
            return None
        else:
            return self.ema_burst_times[task_name]

    def estimate_remaining_time(self, task_name: str):
        """Estimate the remaining time for a task based on its EMA burst time and run time."""
        estimated_burst_time = self.estimate_busrt_time(task_name)
        if estimated_burst_time is None:
            return self.default_time_quantum  # If no EMA, use default quantum
        
        current_run_time = self.run_times.get(task_name, 0)
        remaining_time = max(estimated_burst_time - current_run_time, 1)
        return remaining_time

    def calculate_priority(self, task: TaskCycle) -> float:
        """Calculate the priority of a task based on aging and its estimated remaining time."""
        task_name = task.task_name
        remaining_time = self.estimate_remaining_time(task_name)
        ready_since_time = self.ready_since.get(task, None)
        if ready_since_time is not None:
            # Time in this cycle's ready queue excludes time spent on the CPU.
            executed_time = self.run_times.get(task_name, 0)
            waiting_time = max(0, self.current_time - ready_since_time - executed_time)
            # Adjust priority based on waiting time (aging) used remainin time when aging factor is 0
            priority = remaining_time / (1 + waiting_time * self.aging_factor)
            return priority
        else:
            return remaining_time  # If no ready_since time, return the estimated remaining time

    def calculate_mean(self, data: list[int]) -> int:
        if not data:
            return 0
        return round(sum(data) / len(data))

    def calculate_median(self, data: list[int]) -> int:
        if not data:
            return 0
        sorted_data = sorted(data)
        n = len(sorted_data)
        mid = n // 2
        if n % 2 == 0:
            return round((sorted_data[mid - 1] + sorted_data[mid]) / 2)
        else:
            return sorted_data[mid]
    