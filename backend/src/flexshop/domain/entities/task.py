"""
Task Entity - Represents a single operation in a job.

Tasks are the fundamental unit of work that machines process.
Each task has compatible machines and processing times.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, TYPE_CHECKING
from uuid import UUID, uuid4
from enum import Enum

if TYPE_CHECKING:
    from .machine import Machine
    from .product import Product


class TaskState(Enum):
    """Possible states of a task."""
    PENDING = "pending"          # Not yet started
    WAITING = "waiting"          # In machine queue
    PROCESSING = "processing"    # Being processed
    COMPLETED = "completed"      # Finished


@dataclass
class Task:
    """
    Represents a single operation/task in a job.

    A task defines:
    - What operation needs to be performed (operation_type)
    - Which machines can perform it (compatible_machines)
    - How long it takes on each machine (processing_times)

    Attributes:
        id: Unique identifier
        operation_index: Position in job sequence (0-indexed)
        operation_type: Type of operation (links to machine capabilities)
        compatible_machines: Machine IDs that can process this task
        processing_times: Processing time on each compatible machine
        state: Current task state
    """
    id: UUID = field(default_factory=uuid4)
    operation_index: int = 0
    operation_type: int = 0

    # Machine compatibility
    compatible_machines: List[UUID] = field(default_factory=list)
    processing_times: Dict[UUID, float] = field(default_factory=dict)

    # State tracking
    state: TaskState = TaskState.PENDING

    # Parent references (set when assigned to product)
    product_id: Optional[UUID] = None
    job_type_id: Optional[UUID] = None

    def get_processing_time(self, machine_id: UUID) -> float:
        """
        Get processing time for a specific machine.

        Args:
            machine_id: Machine to get time for

        Returns:
            Processing time, or infinity if machine not compatible
        """
        return self.processing_times.get(machine_id, float('inf'))

    def min_processing_time(self) -> float:
        """Get minimum processing time across all compatible machines."""
        if not self.processing_times:
            return float('inf')
        return min(self.processing_times.values())

    def max_processing_time(self) -> float:
        """Get maximum processing time across all compatible machines."""
        if not self.processing_times:
            return float('inf')
        return max(self.processing_times.values())

    def avg_processing_time(self) -> float:
        """Get average processing time across compatible machines."""
        if not self.processing_times:
            return float('inf')
        return sum(self.processing_times.values()) / len(self.processing_times)

    def fastest_machine(self) -> Optional[UUID]:
        """Get machine ID with shortest processing time."""
        if not self.processing_times:
            return None
        return min(self.processing_times.keys(), key=lambda m: self.processing_times[m])

    def is_compatible_with(self, machine_id: UUID) -> bool:
        """Check if task can be processed by given machine."""
        return machine_id in self.compatible_machines

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "id": str(self.id),
            "operation_index": self.operation_index,
            "operation_type": self.operation_type,
            "compatible_machines": [str(m) for m in self.compatible_machines],
            "processing_times": {str(k): v for k, v in self.processing_times.items()},
            "state": self.state.value,
            "product_id": str(self.product_id) if self.product_id else None,
            "min_processing_time": self.min_processing_time(),
            "max_processing_time": self.max_processing_time()
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Task":
        """Create from dictionary."""
        return cls(
            id=UUID(data["id"]) if "id" in data else uuid4(),
            operation_index=data.get("operation_index", 0),
            operation_type=data.get("operation_type", 0),
            compatible_machines=[
                UUID(m) if isinstance(m, str) else m
                for m in data.get("compatible_machines", [])
            ],
            processing_times={
                UUID(k) if isinstance(k, str) else k: v
                for k, v in data.get("processing_times", {}).items()
            },
            state=TaskState(data.get("state", "pending"))
        )

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, Task):
            return False
        return self.id == other.id


@dataclass
class TaskExecution:
    """
    Record of a task execution on a machine.

    Tracks timing and performance metrics for a specific
    task being processed on a specific machine.

    Attributes:
        task: The task being executed
        machine_id: Machine performing the task
        start_time: When processing started
        end_time: When processing completed
        expected_duration: Planned processing time
        actual_duration: Actual processing time
    """
    task: Task
    machine_id: UUID
    start_time: float = 0.0
    end_time: Optional[float] = None
    expected_duration: float = 0.0
    actual_duration: Optional[float] = None

    # Strategy used for selection
    selected_by_strategy: Optional[str] = None

    # Performance metrics
    waiting_time: float = 0.0  # Time in queue before processing

    @property
    def remaining_time(self) -> float:
        """Get remaining processing time (estimate)."""
        if self.end_time is not None:
            return 0.0
        return max(0.0, self.expected_duration)

    @property
    def is_complete(self) -> bool:
        """Check if execution is complete."""
        return self.end_time is not None

    @property
    def duration(self) -> float:
        """Get actual or expected duration."""
        if self.actual_duration is not None:
            return self.actual_duration
        return self.expected_duration

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "task_id": str(self.task.id),
            "machine_id": str(self.machine_id),
            "start_time": self.start_time,
            "end_time": self.end_time,
            "expected_duration": self.expected_duration,
            "actual_duration": self.actual_duration,
            "waiting_time": self.waiting_time,
            "selected_by_strategy": self.selected_by_strategy
        }


@dataclass
class TaskTemplate:
    """
    Template for creating task instances.

    Used in JobType to define tasks that will be instantiated
    when creating a new Product.
    """
    operation_index: int = 0
    operation_type: int = 0
    compatible_machine_names: List[str] = field(default_factory=list)
    processing_times_by_name: Dict[str, float] = field(default_factory=dict)

    def create_task(self, machine_mapping: Dict[str, UUID]) -> Task:
        """
        Create a Task instance from this template.

        Args:
            machine_mapping: Map of machine names to UUIDs

        Returns:
            New Task instance
        """
        compatible = [
            machine_mapping[name]
            for name in self.compatible_machine_names
            if name in machine_mapping
        ]
        times = {
            machine_mapping[name]: time
            for name, time in self.processing_times_by_name.items()
            if name in machine_mapping
        }

        return Task(
            operation_index=self.operation_index,
            operation_type=self.operation_type,
            compatible_machines=compatible,
            processing_times=times
        )

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "operation_index": self.operation_index,
            "operation_type": self.operation_type,
            "compatible_machine_names": self.compatible_machine_names,
            "processing_times_by_name": self.processing_times_by_name
        }

    @classmethod
    def from_dict(cls, data: dict) -> "TaskTemplate":
        """Create from dictionary."""
        return cls(
            operation_index=data.get("operation_index", 0),
            operation_type=data.get("operation_type", 0),
            compatible_machine_names=data.get("compatible_machine_names", []),
            processing_times_by_name=data.get("processing_times_by_name", {})
        )
