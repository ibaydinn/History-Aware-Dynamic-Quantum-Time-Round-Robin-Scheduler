from scheduler_simulator.scheduler_base import SchedulerBase

from .round_robin import RoundRobinScheduler, create_round_robin_from_config
from .hadqrr import HADQRRScheduler, create_hadqrr_from_config
from .archive.enhanced_rr import EnhancedRR, create_err_scheduler_from_config
from .enhanced_hadqrr import EnhancedHADQRR, create_enhanced_hadqrr_from_config
from .sarr import SARRScheduler, create_sarr_from_config
from .dynamic_time_slice_rr import DynamicTimeSliceRR, create_dynamic_time_slice_rr_from_config


def create_scheduler_from_config(config: dict) -> 'SchedulerBase':
    if not isinstance(config, dict):
        raise ValueError("Each scheduler must be a JSON object.")
    unknown = set(config) - {"name", "type", "parameters"}
    if unknown:
        raise ValueError(f"Unknown scheduler fields: {sorted(unknown)}")
    scheduler_type = config.get("type")
    if not isinstance(scheduler_type, str) or not scheduler_type.strip():
        raise ValueError("Scheduler type must be a non-empty string.")
    factories = {
        "round_robin": (create_round_robin_from_config, {"time_quantum"}),
        "hadqrr": (create_hadqrr_from_config, {"default_time_quantum", "history_length"}),
        "enhanced_rr": (create_err_scheduler_from_config, set()),
        "enhanced_hadqrr": (create_enhanced_hadqrr_from_config, {"default_time_quantum", "alpha", "use_mean", "aging_factor"}),
        "sarr": (create_sarr_from_config, {"default_time_quantum", "min_time_quantum"}),
        "dynamic_time_slice_rr": (create_dynamic_time_slice_rr_from_config, {"initial_time_quantum", "halve_quantum", "arrivals_join_round", "reset_when_empty"}),

    }
    scheduler_type = scheduler_type.lower()
    if scheduler_type not in factories:
        raise ValueError(f"Unknown scheduler type: {scheduler_type}")
    factory, allowed = factories[scheduler_type]
    parameters = config.get("parameters", {})
    if not isinstance(parameters, dict):
        raise ValueError("Scheduler parameters must be a JSON object.")
    if set(parameters) - allowed:
        raise ValueError(f"Unknown parameters for {scheduler_type}: {sorted(set(parameters) - allowed)}")
    if "name" in config and (not isinstance(config["name"], str) or not config["name"].strip()):
        raise ValueError("Scheduler name must be a non-empty string.")
    return factory(parameters)
