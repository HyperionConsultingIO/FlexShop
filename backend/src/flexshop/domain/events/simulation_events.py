"""
Simulation Domain Events.

Events related to simulation lifecycle and entity state changes.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from uuid import UUID

from .base import DomainEvent


# Simulation Lifecycle Events

@dataclass
class SimulationStarted(DomainEvent):
    """Emitted when a simulation starts running."""
    simulation_id: UUID = None
    simulation_name: str = ""
    mode: str = "fast"
    num_machines: int = 0
    num_job_types: int = 0


@dataclass
class SimulationPaused(DomainEvent):
    """Emitted when a simulation is paused."""
    simulation_id: UUID = None
    reason: str = "user_request"


@dataclass
class SimulationResumed(DomainEvent):
    """Emitted when a simulation is resumed."""
    simulation_id: UUID = None


@dataclass
class SimulationCompleted(DomainEvent):
    """Emitted when a simulation completes."""
    simulation_id: UUID = None
    completion_reason: str = "all_products_complete"
    total_products: int = 0
    total_time: float = 0.0
    makespan: float = 0.0


@dataclass
class SimulationError(DomainEvent):
    """Emitted when a simulation encounters an error."""
    simulation_id: UUID = None
    error_message: str = ""
    error_type: str = ""


# Product Events

@dataclass
class ProductArrived(DomainEvent):
    """Emitted when a product enters the system."""
    product_id: UUID = None
    job_type_id: UUID = None
    job_type_name: str = ""
    arrival_time: float = 0.0
    due_date: Optional[float] = None
    priority: int = 1
    total_tasks: int = 0


@dataclass
class ProductCompleted(DomainEvent):
    """Emitted when a product finishes all tasks."""
    product_id: UUID = None
    job_type_name: str = ""
    arrival_time: float = 0.0
    completion_time: float = 0.0
    due_date: Optional[float] = None
    flow_time: float = 0.0
    tardiness: float = 0.0
    tasks_completed: int = 0


@dataclass
class ProductBlocked(DomainEvent):
    """Emitted when a product cannot proceed (no available machines)."""
    product_id: UUID = None
    task_index: int = 0
    reason: str = ""


# Task Events

@dataclass
class TaskStarted(DomainEvent):
    """Emitted when a machine starts processing a task."""
    machine_id: UUID = None
    machine_name: str = ""
    product_id: UUID = None
    task_id: UUID = None
    task_index: int = 0
    operation_type: int = 0
    expected_duration: float = 0.0
    waiting_time: float = 0.0  # Time spent in queue


@dataclass
class TaskCompleted(DomainEvent):
    """Emitted when a machine completes processing a task."""
    machine_id: UUID = None
    machine_name: str = ""
    product_id: UUID = None
    task_id: UUID = None
    task_index: int = 0
    actual_duration: float = 0.0
    expected_duration: float = 0.0
    is_final_task: bool = False  # Whether this was product's last task


@dataclass
class TaskQueued(DomainEvent):
    """Emitted when a task is added to a machine's queue."""
    machine_id: UUID = None
    machine_name: str = ""
    product_id: UUID = None
    task_id: UUID = None
    queue_position: int = 0
    expected_waiting_time: float = 0.0


# Machine Events

@dataclass
class MachineIdle(DomainEvent):
    """Emitted when a machine becomes idle (finishes task, queue empty)."""
    machine_id: UUID = None
    machine_name: str = ""
    idle_since: float = 0.0
    tasks_completed_total: int = 0


@dataclass
class MachineBreakdown(DomainEvent):
    """Emitted when a machine breaks down."""
    machine_id: UUID = None
    machine_name: str = ""
    breakdown_duration: float = 0.0
    was_processing: bool = False
    interrupted_product_id: Optional[UUID] = None


@dataclass
class MachineRestored(DomainEvent):
    """Emitted when a machine is restored from breakdown."""
    machine_id: UUID = None
    machine_name: str = ""
    downtime: float = 0.0


@dataclass
class MachineQueueChanged(DomainEvent):
    """Emitted when a machine's queue changes."""
    machine_id: UUID = None
    machine_name: str = ""
    old_queue_length: int = 0
    new_queue_length: int = 0
    change_type: str = ""  # "task_added", "task_removed", "task_started"


# Decision Events

@dataclass
class MachineSelected(DomainEvent):
    """Emitted when a product selects a machine for its current task."""
    product_id: UUID = None
    task_id: UUID = None
    selected_machine_id: UUID = None
    selected_machine_name: str = ""
    available_machines: List[UUID] = field(default_factory=list)
    selection_criteria: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TaskSelected(DomainEvent):
    """Emitted when a machine selects a task from its queue."""
    machine_id: UUID = None
    machine_name: str = ""
    selected_task_id: UUID = None
    selected_product_id: UUID = None
    queue_length: int = 0
    selection_criteria: Dict[str, Any] = field(default_factory=dict)
