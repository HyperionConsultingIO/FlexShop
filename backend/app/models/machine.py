"""
Machine model for the Job Shop Scheduling System.

A Machine represents a resource that can process tasks.
In the thesis terminology, this is an EFT (Entité Fixe de Traitement).
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, TYPE_CHECKING
from collections import deque

if TYPE_CHECKING:
    from .job import Task


class MachineStatus(str, Enum):
    """Status of a machine in the system."""
    IDLE = "idle"  # Available, not processing
    BUSY = "busy"  # Currently processing a task
    DOWN = "down"  # Broken down, unavailable
    MAINTENANCE = "maintenance"  # Scheduled maintenance


@dataclass
class MachineStatistics:
    """Statistics for a machine's performance."""
    total_processing_time: float = 0.0
    total_idle_time: float = 0.0
    total_down_time: float = 0.0
    completed_tasks: int = 0
    total_queue_time: float = 0.0  # Sum of waiting times
    max_queue_length: int = 0
    breakdown_count: int = 0

    @property
    def utilization(self) -> float:
        """Calculate machine utilization rate."""
        total_time = self.total_processing_time + self.total_idle_time + self.total_down_time
        if total_time <= 0:
            return 0.0
        return self.total_processing_time / total_time

    @property
    def avg_queue_time(self) -> float:
        """Average time tasks spend in queue."""
        if self.completed_tasks <= 0:
            return 0.0
        return self.total_queue_time / self.completed_tasks

    def to_dict(self) -> dict:
        return {
            "total_processing_time": self.total_processing_time,
            "total_idle_time": self.total_idle_time,
            "total_down_time": self.total_down_time,
            "completed_tasks": self.completed_tasks,
            "total_queue_time": self.total_queue_time,
            "max_queue_length": self.max_queue_length,
            "breakdown_count": self.breakdown_count,
            "utilization": self.utilization,
            "avg_queue_time": self.avg_queue_time
        }


@dataclass
class Machine:
    """
    Represents a machine/resource in the workshop.

    In the thesis, this is an EFT (Entité Fixe de Traitement) - a fixed
    treatment entity that processes mobile product entities (EMPs).

    The machine has:
    - A queue of waiting tasks
    - Learning capabilities (strategy weights for task selection)
    - Decision memory for reinforcement learning

    Attributes:
        id: Unique identifier
        name: Human-readable name
        capabilities: Set of operation types this machine can process
        status: Current operational status
        queue: Tasks waiting to be processed
        current_task: Task currently being processed
        current_task_remaining: Time remaining on current task
        strategy_weights: Weights for each selection strategy (learning)
        statistics: Performance statistics
    """
    id: int
    name: str
    capabilities: set[int] = field(default_factory=set)
    status: MachineStatus = MachineStatus.IDLE
    queue: deque = field(default_factory=deque)
    current_task: Optional["Task"] = None
    current_task_remaining: float = 0.0
    current_task_start: Optional[float] = None

    # Learning components (from thesis)
    strategy_weights: dict[str, float] = field(default_factory=dict)
    decision_history: list[dict] = field(default_factory=list)

    # Breakdown tracking
    breakdown_start: Optional[float] = None
    scheduled_repair_end: Optional[float] = None

    # Statistics
    statistics: MachineStatistics = field(default_factory=MachineStatistics)
    last_status_change: float = 0.0

    def __post_init__(self):
        """Initialize default strategy weights if not provided."""
        if not self.strategy_weights:
            # Default machine strategies for task selection from queue
            self.strategy_weights = {
                "FIFO": 1.0,  # First In First Out
                "SPT": 1.0,   # Shortest Processing Time
                "LPT": 1.0,   # Longest Processing Time
                "EDD": 1.0,   # Earliest Due Date
                "PRIORITY": 1.0  # Priority-based
            }

    @property
    def is_idle(self) -> bool:
        """Check if machine is idle and available."""
        return self.status == MachineStatus.IDLE

    @property
    def is_busy(self) -> bool:
        """Check if machine is processing."""
        return self.status == MachineStatus.BUSY

    @property
    def is_available(self) -> bool:
        """Check if machine can accept new tasks."""
        return self.status in (MachineStatus.IDLE, MachineStatus.BUSY)

    @property
    def is_down(self) -> bool:
        """Check if machine is broken down."""
        return self.status == MachineStatus.DOWN

    @property
    def queue_length(self) -> int:
        """Number of tasks waiting in queue."""
        return len(self.queue)

    def can_process(self, operation_type: int) -> bool:
        """Check if this machine can process the given operation type."""
        # If capabilities is empty, machine can process anything
        if not self.capabilities:
            return True
        return operation_type in self.capabilities

    def add_to_queue(self, task: "Task", arrival_time: float) -> None:
        """Add a task to the machine's queue."""
        from .job import TaskStatus
        task.assigned_machine = self.id
        task.arrival_time = arrival_time
        task.status = TaskStatus.IN_QUEUE
        self.queue.append(task)

        # Update statistics
        if len(self.queue) > self.statistics.max_queue_length:
            self.statistics.max_queue_length = len(self.queue)

    def remove_from_queue(self, task: "Task") -> bool:
        """Remove a specific task from the queue (e.g., for reassignment)."""
        try:
            self.queue.remove(task)
            task.assigned_machine = None
            return True
        except ValueError:
            return False

    def get_expected_wait_time(self) -> float:
        """
        Estimate the waiting time for a new task.

        This is the sum of:
        - Remaining time on current task (if any)
        - Processing times of all tasks in queue
        """
        wait_time = 0.0

        # Add remaining time on current task
        if self.current_task is not None:
            wait_time += self.current_task_remaining

        # Add estimated processing time for queued tasks
        for task in self.queue:
            wait_time += task.get_processing_time(self.id)

        return wait_time

    def start_processing(self, task: "Task", current_time: float) -> float:
        """
        Start processing a task.

        Returns the expected completion time.
        """
        from .job import TaskStatus

        if self.status != MachineStatus.IDLE:
            raise RuntimeError(f"Machine {self.id} is not idle")

        processing_time = task.get_processing_time(self.id)

        self.current_task = task
        self.current_task_remaining = processing_time
        self.current_task_start = current_time
        self.status = MachineStatus.BUSY

        task.status = TaskStatus.PROCESSING
        task.start_time = current_time

        # Update statistics - record idle time since last status change
        idle_duration = current_time - self.last_status_change
        self.statistics.total_idle_time += idle_duration
        self.last_status_change = current_time

        # Record queue time for this task
        if task.arrival_time is not None:
            queue_time = current_time - task.arrival_time
            self.statistics.total_queue_time += queue_time

        return current_time + processing_time

    def complete_processing(self, current_time: float) -> Optional["Task"]:
        """
        Complete processing of current task.

        Returns the completed task.
        """
        from .job import TaskStatus

        if self.current_task is None:
            return None

        completed_task = self.current_task
        completed_task.status = TaskStatus.COMPLETED
        completed_task.end_time = current_time

        # Update statistics
        processing_duration = current_time - (self.current_task_start or current_time)
        self.statistics.total_processing_time += processing_duration
        self.statistics.completed_tasks += 1
        self.last_status_change = current_time

        # Clear current task
        self.current_task = None
        self.current_task_remaining = 0.0
        self.current_task_start = None
        self.status = MachineStatus.IDLE

        return completed_task

    def breakdown(self, current_time: float, repair_time: float) -> None:
        """
        Simulate machine breakdown.

        Any task in progress is interrupted and returned to waiting state.
        """
        from .job import TaskStatus

        self.breakdown_start = current_time
        self.scheduled_repair_end = current_time + repair_time
        self.status = MachineStatus.DOWN
        self.statistics.breakdown_count += 1

        # If processing, move current task back to queue
        if self.current_task is not None:
            self.current_task.status = TaskStatus.IN_QUEUE
            self.current_task.start_time = None
            self.queue.appendleft(self.current_task)  # Put back at front
            self.current_task = None

        # Update statistics - record whatever was happening before
        self.last_status_change = current_time

    def repair(self, current_time: float) -> None:
        """Complete repair and return to service."""
        if self.breakdown_start is not None:
            down_duration = current_time - self.breakdown_start
            self.statistics.total_down_time += down_duration

        self.breakdown_start = None
        self.scheduled_repair_end = None
        self.status = MachineStatus.IDLE
        self.last_status_change = current_time

    def update_strategy_weight(
        self,
        strategy: str,
        delta: float,
        min_weight: float = 0.1,
        max_weight: float = 10.0
    ) -> None:
        """Update a strategy weight (for reinforcement learning)."""
        if strategy in self.strategy_weights:
            new_weight = self.strategy_weights[strategy] + delta
            self.strategy_weights[strategy] = max(min_weight, min(max_weight, new_weight))

    def record_decision(
        self,
        strategy_used: str,
        task_selected: "Task",
        context: dict,
        current_time: float
    ) -> None:
        """Record a decision for learning purposes."""
        self.decision_history.append({
            "time": current_time,
            "strategy": strategy_used,
            "task_id": task_selected.id,
            "queue_length": self.queue_length,
            "context": context
        })

        # Keep history bounded
        max_history = 100
        if len(self.decision_history) > max_history:
            self.decision_history = self.decision_history[-max_history:]

    def get_normalized_weights(self) -> dict[str, float]:
        """Get strategy weights normalized to sum to 1."""
        total = sum(self.strategy_weights.values())
        if total <= 0:
            # Equal weights if all zero
            n = len(self.strategy_weights)
            return {k: 1.0 / n for k in self.strategy_weights}
        return {k: v / total for k, v in self.strategy_weights.items()}

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "id": self.id,
            "name": self.name,
            "capabilities": list(self.capabilities),
            "status": self.status.value,
            "queue_length": self.queue_length,
            "current_task_id": self.current_task.id if self.current_task else None,
            "current_task_remaining": self.current_task_remaining,
            "strategy_weights": self.strategy_weights,
            "statistics": self.statistics.to_dict()
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Machine":
        """Create from dictionary."""
        machine = cls(
            id=data["id"],
            name=data["name"],
            capabilities=set(data.get("capabilities", [])),
            status=MachineStatus(data.get("status", "idle"))
        )
        machine.strategy_weights = data.get("strategy_weights", {})
        return machine


def create_machines(
    num_machines: int,
    capabilities: Optional[dict[int, set[int]]] = None,
    names: Optional[list[str]] = None
) -> list[Machine]:
    """
    Factory function to create multiple machines.

    Args:
        num_machines: Number of machines to create
        capabilities: Optional dict mapping machine_id to set of operation types
        names: Optional list of machine names

    Returns:
        List of Machine instances
    """
    machines = []
    for i in range(num_machines):
        name = names[i] if names and i < len(names) else f"Machine {i + 1}"
        caps = capabilities.get(i, set()) if capabilities else set()
        machine = Machine(id=i, name=name, capabilities=caps)
        machines.append(machine)
    return machines
