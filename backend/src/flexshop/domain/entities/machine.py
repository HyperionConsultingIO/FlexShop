"""
Machine Entity - EFT (Entité Fixe de Traitement)

Represents a fixed treatment entity in the workshop that processes tasks.
Implements the thesis concepts of autonomous machine agents with learning capabilities.
"""

from dataclasses import dataclass, field
from typing import List, Optional, TYPE_CHECKING
from uuid import UUID, uuid4
from enum import Enum
from datetime import datetime

if TYPE_CHECKING:
    from .task import Task, TaskExecution


class MachineState(Enum):
    """Possible states of a machine."""
    IDLE = "idle"
    PROCESSING = "processing"
    BREAKDOWN = "breakdown"
    MAINTENANCE = "maintenance"
    SETUP = "setup"


@dataclass
class Machine:
    """
    EFT (Entité Fixe de Traitement) - Fixed Treatment Entity.

    Represents a processing resource in the workshop that can execute tasks
    and learn optimal task selection strategies through reinforcement learning.

    From Thesis (Chapter III, Section 3):
    - Makes autonomous decisions about task selection from its queue
    - Learns optimal strategy weights through experience
    - Maintains local performance statistics

    Attributes:
        id: Unique identifier
        name: Human-readable name
        capabilities: List of operation types this machine can perform
        state: Current operational state
        queue: Tasks waiting to be processed
        current_task: Task currently being processed
        strategy_weights: Learned weights for task selection strategies
        processing_times: History for estimating processing times
    """
    id: UUID = field(default_factory=uuid4)
    name: str = ""
    capabilities: List[int] = field(default_factory=list)
    state: MachineState = MachineState.IDLE

    # Queue management
    queue: List["Task"] = field(default_factory=list)
    current_task: Optional["TaskExecution"] = None

    # Strategy learning (from thesis)
    strategy_weights: dict[str, float] = field(default_factory=dict)
    initial_strategy_weights: dict[str, float] = field(default_factory=dict)

    # Performance tracking
    total_processing_time: float = 0.0
    total_idle_time: float = 0.0
    total_setup_time: float = 0.0
    tasks_completed: int = 0
    last_state_change: float = 0.0

    # History for analysis
    completed_tasks: List["TaskExecution"] = field(default_factory=list)
    strategy_history: List[dict] = field(default_factory=list)

    def __post_init__(self):
        """Initialize default strategy weights if not provided."""
        if not self.strategy_weights:
            self.strategy_weights = self._default_strategy_weights()
            self.initial_strategy_weights = self.strategy_weights.copy()

    @staticmethod
    def _default_strategy_weights() -> dict[str, float]:
        """Return uniform weights for all machine strategies."""
        strategies = ["FIFO", "SPT", "LPT", "EDD", "PRIORITY", "SLACK", "CR", "LW", "RND"]
        weight = 1.0 / len(strategies)
        return {s: weight for s in strategies}

    def can_process(self, operation_type: int) -> bool:
        """Check if machine can process given operation type."""
        return operation_type in self.capabilities

    def queue_length(self) -> int:
        """Get number of tasks in queue."""
        return len(self.queue)

    def expected_waiting_time(self) -> float:
        """
        Estimate waiting time for a new task.

        Sum of processing times of all tasks currently in queue
        plus remaining time of current task.
        """
        wait = sum(task.get_processing_time(self.id) for task in self.queue)
        if self.current_task and self.state == MachineState.PROCESSING:
            wait += self.current_task.remaining_time
        return wait

    def utilization(self, total_time: float) -> float:
        """
        Calculate machine utilization percentage.

        Utilization = Processing Time / Total Time
        """
        if total_time <= 0:
            return 0.0
        return min(1.0, self.total_processing_time / total_time)

    def add_to_queue(self, task: "Task") -> int:
        """
        Add task to machine queue.

        Returns:
            Position in queue (0-indexed)
        """
        self.queue.append(task)
        return len(self.queue) - 1

    def remove_from_queue(self, task: "Task") -> bool:
        """
        Remove task from queue.

        Returns:
            True if task was found and removed
        """
        try:
            self.queue.remove(task)
            return True
        except ValueError:
            return False

    def start_processing(
        self,
        task: "Task",
        current_time: float
    ) -> "TaskExecution":
        """
        Start processing a task.

        Args:
            task: Task to process
            current_time: Current simulation time

        Returns:
            TaskExecution record
        """
        from .task import TaskExecution

        # Update idle time
        if self.state == MachineState.IDLE:
            self.total_idle_time += current_time - self.last_state_change

        # Create execution record
        processing_time = task.get_processing_time(self.id)
        execution = TaskExecution(
            task=task,
            machine_id=self.id,
            start_time=current_time,
            expected_duration=processing_time
        )

        self.current_task = execution
        self.state = MachineState.PROCESSING
        self.last_state_change = current_time

        # Remove from queue if present
        self.remove_from_queue(task)

        return execution

    def complete_processing(self, current_time: float) -> Optional["TaskExecution"]:
        """
        Complete current task processing.

        Args:
            current_time: Current simulation time

        Returns:
            Completed TaskExecution or None if no task
        """
        if self.current_task is None:
            return None

        execution = self.current_task
        execution.end_time = current_time
        execution.actual_duration = current_time - execution.start_time

        # Update statistics
        self.total_processing_time += execution.actual_duration
        self.tasks_completed += 1
        self.completed_tasks.append(execution)

        # Clear current task
        self.current_task = None
        self.state = MachineState.IDLE
        self.last_state_change = current_time

        return execution

    def set_breakdown(self, current_time: float, duration: float) -> None:
        """
        Put machine into breakdown state.

        Args:
            current_time: When breakdown occurs
            duration: Expected breakdown duration
        """
        self.state = MachineState.BREAKDOWN
        self.last_state_change = current_time

    def restore_from_breakdown(self, current_time: float) -> None:
        """Restore machine from breakdown."""
        self.state = MachineState.IDLE
        self.last_state_change = current_time

    def get_performance_score(self) -> float:
        """
        Calculate performance score for learning feedback.

        Based on utilization and throughput metrics.
        Score between 0.0 and 1.0.
        """
        if self.tasks_completed == 0:
            return 0.0

        # Simple score based on tasks completed and utilization
        base_score = min(1.0, self.tasks_completed / 100)
        return base_score

    def record_strategy_selection(
        self,
        strategy_name: str,
        selected_task_id: UUID,
        current_time: float
    ) -> None:
        """Record a strategy selection for learning analysis."""
        self.strategy_history.append({
            "time": current_time,
            "strategy": strategy_name,
            "task_id": str(selected_task_id),
            "weights": self.strategy_weights.copy()
        })

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "id": str(self.id),
            "name": self.name,
            "capabilities": self.capabilities,
            "state": self.state.value,
            "queue_length": self.queue_length(),
            "expected_waiting_time": self.expected_waiting_time(),
            "strategy_weights": self.strategy_weights,
            "total_processing_time": self.total_processing_time,
            "total_idle_time": self.total_idle_time,
            "tasks_completed": self.tasks_completed,
            "has_current_task": self.current_task is not None
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Machine":
        """Create from dictionary."""
        machine = cls(
            id=UUID(data["id"]) if isinstance(data["id"], str) else data["id"],
            name=data.get("name", ""),
            capabilities=data.get("capabilities", []),
            state=MachineState(data.get("state", "idle"))
        )
        if "strategy_weights" in data:
            machine.strategy_weights = data["strategy_weights"]
        return machine

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, Machine):
            return False
        return self.id == other.id
