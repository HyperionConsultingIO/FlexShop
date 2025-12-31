"""
Product Entity - EMP (Entité Mobile Produit)

Represents a mobile product entity that moves through the workshop,
making autonomous decisions about machine selection.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, TYPE_CHECKING
from uuid import UUID, uuid4
from enum import Enum

if TYPE_CHECKING:
    from .task import Task, TaskExecution
    from .job import JobType
    from ..value_objects.chromosome import Chromosome


class ProductState(Enum):
    """Possible states of a product."""
    CREATED = "created"          # Just created, not yet in system
    WAITING = "waiting"          # Waiting for machine selection
    IN_QUEUE = "in_queue"        # In a machine's queue
    PROCESSING = "processing"    # Being processed
    COMPLETED = "completed"      # All tasks finished
    BLOCKED = "blocked"          # Cannot proceed (no compatible machines)


@dataclass
class Product:
    """
    EMP (Entité Mobile Produit) - Mobile Product Entity.

    Represents a product moving through the workshop, making autonomous
    decisions about machine selection using learned strategies.

    From Thesis (Chapter III, Section 4):
    - Makes autonomous decisions about which machine to visit
    - Learns optimal strategy weights through reinforcement learning
    - Carries a genetic chromosome for evolutionary learning

    Attributes:
        id: Unique identifier
        job_type: Type of job (defines tasks to complete)
        arrival_time: When product entered the system
        due_date: Target completion time
        priority: Priority level (higher = more urgent)
        chromosome: Genetic encoding for strategy preferences
    """
    id: UUID = field(default_factory=uuid4)

    # Job definition
    job_type_id: Optional[UUID] = None
    job_type_name: str = ""

    # Tasks (instantiated from job type)
    tasks: List["Task"] = field(default_factory=list)
    current_task_index: int = 0

    # State tracking
    state: ProductState = ProductState.CREATED
    arrival_time: float = 0.0
    due_date: Optional[float] = None
    completion_time: Optional[float] = None

    # Priority and scheduling
    priority: int = 1  # 1 = normal, higher = more urgent

    # Learning components
    strategy_weights: Dict[str, float] = field(default_factory=dict)
    initial_strategy_weights: Dict[str, float] = field(default_factory=dict)
    chromosome: Optional["Chromosome"] = None

    # Execution history
    completed_tasks: List["TaskExecution"] = field(default_factory=list)
    strategy_history: List[dict] = field(default_factory=list)

    # Parent product (for genetic inheritance)
    parent_id: Optional[UUID] = None

    def __post_init__(self):
        """Initialize default strategy weights if not provided."""
        if not self.strategy_weights:
            self.strategy_weights = self._default_strategy_weights()
            self.initial_strategy_weights = self.strategy_weights.copy()

    @staticmethod
    def _default_strategy_weights() -> Dict[str, float]:
        """Return uniform weights for all product strategies."""
        strategies = ["SPT", "LPT", "FIFO", "SQS", "LQS", "SWT", "LWT", "MCT", "RND"]
        weight = 1.0 / len(strategies)
        return {s: weight for s in strategies}

    @property
    def current_task(self) -> Optional["Task"]:
        """Get current task to be processed."""
        if self.current_task_index < len(self.tasks):
            return self.tasks[self.current_task_index]
        return None

    @property
    def is_complete(self) -> bool:
        """Check if all tasks are completed."""
        return self.current_task_index >= len(self.tasks)

    @property
    def remaining_tasks(self) -> List["Task"]:
        """Get list of remaining tasks."""
        return self.tasks[self.current_task_index:]

    @property
    def remaining_processing_time(self) -> float:
        """Sum of minimum processing times for remaining tasks."""
        return sum(task.min_processing_time() for task in self.remaining_tasks)

    @property
    def total_processing_time(self) -> float:
        """Sum of minimum processing times for all tasks."""
        return sum(task.min_processing_time() for task in self.tasks)

    @property
    def flow_time(self) -> Optional[float]:
        """Time spent in the system (completion - arrival)."""
        if self.completion_time is None:
            return None
        return self.completion_time - self.arrival_time

    @property
    def tardiness(self) -> float:
        """
        Tardiness = max(0, completion_time - due_date).

        Returns 0 if no due date or not completed yet.
        """
        if self.due_date is None or self.completion_time is None:
            return 0.0
        return max(0.0, self.completion_time - self.due_date)

    @property
    def lateness(self) -> float:
        """
        Lateness = completion_time - due_date (can be negative if early).

        Returns 0 if no due date or not completed yet.
        """
        if self.due_date is None or self.completion_time is None:
            return 0.0
        return self.completion_time - self.due_date

    @property
    def slack_time(self) -> float:
        """
        Slack = due_date - current_time - remaining_processing_time.

        Positive slack means ahead of schedule.
        """
        if self.due_date is None:
            return float('inf')
        # This would need current_time passed in for real calculation
        return self.due_date - self.remaining_processing_time

    def calculate_slack(self, current_time: float) -> float:
        """Calculate slack time given current simulation time."""
        if self.due_date is None:
            return float('inf')
        return self.due_date - current_time - self.remaining_processing_time

    def critical_ratio(self, current_time: float) -> float:
        """
        Critical Ratio = (due_date - current_time) / remaining_processing_time.

        CR < 1: Behind schedule
        CR = 1: On schedule
        CR > 1: Ahead of schedule
        """
        if self.due_date is None:
            return float('inf')
        remaining = self.remaining_processing_time
        if remaining <= 0:
            return float('inf')
        return (self.due_date - current_time) / remaining

    def advance_task(self, execution: "TaskExecution") -> bool:
        """
        Advance to next task after completing current one.

        Args:
            execution: Completed task execution record

        Returns:
            True if product has more tasks, False if complete
        """
        self.completed_tasks.append(execution)
        self.current_task_index += 1

        if self.is_complete:
            self.state = ProductState.COMPLETED
            return False

        self.state = ProductState.WAITING
        return True

    def complete(self, completion_time: float) -> None:
        """Mark product as completed."""
        self.state = ProductState.COMPLETED
        self.completion_time = completion_time

    def get_performance_score(self) -> float:
        """
        Calculate performance score for learning feedback.

        Based on flow time and tardiness metrics.
        Score between 0.0 and 1.0 (higher is better).
        """
        if not self.is_complete:
            return 0.0

        # Score based on tardiness (no tardiness = 1.0)
        if self.due_date:
            if self.tardiness == 0:
                tardiness_score = 1.0
            else:
                # Exponential decay based on relative tardiness
                relative_tardiness = self.tardiness / max(self.flow_time or 1.0, 1.0)
                tardiness_score = max(0.0, 1.0 - relative_tardiness)
        else:
            tardiness_score = 1.0

        return tardiness_score

    def record_strategy_selection(
        self,
        strategy_name: str,
        selected_machine_id: UUID,
        current_time: float
    ) -> None:
        """Record a strategy selection for learning analysis."""
        self.strategy_history.append({
            "time": current_time,
            "task_index": self.current_task_index,
            "strategy": strategy_name,
            "machine_id": str(selected_machine_id),
            "weights": self.strategy_weights.copy()
        })

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "id": str(self.id),
            "job_type_id": str(self.job_type_id) if self.job_type_id else None,
            "job_type_name": self.job_type_name,
            "state": self.state.value,
            "arrival_time": self.arrival_time,
            "due_date": self.due_date,
            "completion_time": self.completion_time,
            "priority": self.priority,
            "current_task_index": self.current_task_index,
            "total_tasks": len(self.tasks),
            "is_complete": self.is_complete,
            "remaining_processing_time": self.remaining_processing_time,
            "flow_time": self.flow_time,
            "tardiness": self.tardiness,
            "strategy_weights": self.strategy_weights,
            "completed_tasks_count": len(self.completed_tasks)
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Product":
        """Create from dictionary."""
        product = cls(
            id=UUID(data["id"]) if "id" in data else uuid4(),
            job_type_id=UUID(data["job_type_id"]) if data.get("job_type_id") else None,
            job_type_name=data.get("job_type_name", ""),
            state=ProductState(data.get("state", "created")),
            arrival_time=data.get("arrival_time", 0.0),
            due_date=data.get("due_date"),
            priority=data.get("priority", 1)
        )
        if "strategy_weights" in data:
            product.strategy_weights = data["strategy_weights"]
        return product

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, Product):
            return False
        return self.id == other.id

    def __repr__(self):
        return f"Product(id={self.id}, job={self.job_type_name}, task={self.current_task_index}/{len(self.tasks)}, state={self.state.value})"
