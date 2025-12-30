"""
Product model for the Job Shop Scheduling System.

A Product represents an item flowing through the manufacturing system.
In the thesis terminology, this is an EMP (Entité Mobile Produit).
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from .job import Job, Task


class ProductStatus(str, Enum):
    """Status of a product in the system."""
    PENDING = "pending"  # Not yet entered the system
    ACTIVE = "active"  # In the system, processing tasks
    WAITING = "waiting"  # Waiting for next task to start
    COMPLETED = "completed"  # All tasks finished
    BLOCKED = "blocked"  # Cannot proceed (e.g., all machines down)


@dataclass
class ProductStatistics:
    """Statistics for a product's journey through the system."""
    total_processing_time: float = 0.0
    total_waiting_time: float = 0.0
    total_queue_time: float = 0.0
    machines_visited: list[int] = field(default_factory=list)
    strategies_used: list[str] = field(default_factory=list)
    decisions_made: int = 0

    @property
    def flow_time(self) -> float:
        """Total time in the system."""
        return self.total_processing_time + self.total_waiting_time + self.total_queue_time

    @property
    def efficiency(self) -> float:
        """Ratio of processing time to total flow time."""
        if self.flow_time <= 0:
            return 0.0
        return self.total_processing_time / self.flow_time

    def to_dict(self) -> dict:
        return {
            "total_processing_time": self.total_processing_time,
            "total_waiting_time": self.total_waiting_time,
            "total_queue_time": self.total_queue_time,
            "flow_time": self.flow_time,
            "efficiency": self.efficiency,
            "machines_visited": self.machines_visited,
            "strategies_used": self.strategies_used,
            "decisions_made": self.decisions_made
        }


@dataclass
class DecisionRecord:
    """Record of a decision made by a product."""
    timestamp: float
    task_index: int
    strategy_used: str
    machine_selected: int
    available_machines: list[int]
    context: dict  # Queue lengths, processing times, etc.
    performance: Optional[float] = None  # Filled in after completion

    def to_dict(self) -> dict:
        return {
            "timestamp": self.timestamp,
            "task_index": self.task_index,
            "strategy_used": self.strategy_used,
            "machine_selected": self.machine_selected,
            "available_machines": self.available_machines,
            "context": self.context,
            "performance": self.performance
        }


@dataclass
class Product:
    """
    Represents a product (job instance) in the workshop.

    In the thesis, this is an EMP (Entité Mobile Produit) - a mobile
    product entity that moves through the system and makes decisions
    about which machines to use.

    The product has:
    - A sequence of tasks to complete (from its job definition)
    - Learning capabilities (strategy weights for machine selection)
    - Decision memory for reinforcement learning

    Attributes:
        id: Unique identifier
        job: Job definition (template)
        tasks: List of task instances for this product
        current_task_index: Index of current/next task to process
        status: Current status
        entry_time: When product entered the system
        exit_time: When product completed (if finished)
        due_date: Optional deadline
        priority: Priority level (higher = more urgent)
        strategy_weights: Weights for each selection strategy (learning)
        decision_memory: History of decisions for learning
        chromosome: Genetic representation for evolution
        statistics: Performance statistics
    """
    id: int
    job: "Job"
    tasks: list["Task"] = field(default_factory=list)
    current_task_index: int = 0
    status: ProductStatus = ProductStatus.PENDING
    entry_time: Optional[float] = None
    exit_time: Optional[float] = None
    due_date: Optional[float] = None
    priority: int = 0

    # Learning components (from thesis)
    strategy_weights: dict[str, float] = field(default_factory=dict)
    decision_memory: list[DecisionRecord] = field(default_factory=list)
    chromosome: list[float] = field(default_factory=list)

    # Performance tracking
    statistics: ProductStatistics = field(default_factory=ProductStatistics)

    # Parent reference for inheritance (genetic algorithm)
    parent_ids: list[int] = field(default_factory=list)

    def __post_init__(self):
        """Initialize default strategy weights and create task instances."""
        # Default product strategies for machine selection
        if not self.strategy_weights:
            self.strategy_weights = {
                "SPT": 1.0,   # Shortest Processing Time
                "LPT": 1.0,   # Longest Processing Time
                "FIFO": 1.0,  # First available (First In First Out)
                "SQS": 1.0,   # Shortest Queue Size
                "LQS": 1.0,   # Longest Queue Size
                "SWT": 1.0,   # Shortest Waiting Time
                "LWT": 1.0,   # Longest Waiting Time
                "RND": 1.0,   # Random
            }

        # Initialize chromosome from weights if not provided
        if not self.chromosome:
            self.chromosome = list(self.strategy_weights.values())

        # Create task instances from job if not provided
        if not self.tasks and self.job:
            self._create_tasks()

    def _create_tasks(self) -> None:
        """Create task instances from the job definition."""
        task_id_start = self.id * 1000  # Unique task IDs per product
        self.tasks = self.job.create_task_instances(self.id, task_id_start)

    @property
    def current_task(self) -> Optional["Task"]:
        """Get the current task to be processed."""
        if 0 <= self.current_task_index < len(self.tasks):
            return self.tasks[self.current_task_index]
        return None

    @property
    def num_completed_tasks(self) -> int:
        """Number of tasks completed."""
        from .job import TaskStatus
        return sum(1 for t in self.tasks if t.status == TaskStatus.COMPLETED)

    @property
    def num_remaining_tasks(self) -> int:
        """Number of tasks remaining."""
        return len(self.tasks) - self.num_completed_tasks

    @property
    def is_complete(self) -> bool:
        """Check if all tasks are completed."""
        return self.num_completed_tasks == len(self.tasks)

    @property
    def progress(self) -> float:
        """Completion progress (0.0 to 1.0)."""
        if not self.tasks:
            return 1.0
        return self.num_completed_tasks / len(self.tasks)

    def enter_system(self, current_time: float) -> None:
        """Mark product as entering the system."""
        self.entry_time = current_time
        self.status = ProductStatus.ACTIVE

    def advance_to_next_task(self) -> Optional["Task"]:
        """Move to the next task after completing current one."""
        self.current_task_index += 1
        if self.current_task_index >= len(self.tasks):
            self.status = ProductStatus.COMPLETED
            return None
        return self.current_task

    def complete(self, current_time: float) -> None:
        """Mark product as completed."""
        self.exit_time = current_time
        self.status = ProductStatus.COMPLETED

        # Calculate final statistics
        if self.entry_time is not None:
            total_time = current_time - self.entry_time
            # Processing time is already accumulated
            # Calculate waiting/queue time as remainder
            non_processing = total_time - self.statistics.total_processing_time
            # Split between waiting and queue based on recorded queue times
            self.statistics.total_waiting_time = max(0, non_processing - self.statistics.total_queue_time)

    def get_flow_time(self) -> Optional[float]:
        """Get total time in system (if completed)."""
        if self.entry_time is None:
            return None
        end = self.exit_time if self.exit_time is not None else 0
        return end - self.entry_time

    def get_tardiness(self) -> float:
        """
        Calculate tardiness (lateness beyond due date).

        Returns 0 if completed before due date or no due date set.
        """
        if self.due_date is None or self.exit_time is None:
            return 0.0
        return max(0.0, self.exit_time - self.due_date)

    def get_lateness(self) -> Optional[float]:
        """
        Calculate lateness (positive if late, negative if early).

        Returns None if no due date or not completed.
        """
        if self.due_date is None or self.exit_time is None:
            return None
        return self.exit_time - self.due_date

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
            # Update chromosome to match
            self._sync_chromosome()

    def _sync_chromosome(self) -> None:
        """Synchronize chromosome with strategy weights."""
        self.chromosome = list(self.strategy_weights.values())

    def apply_chromosome(self, chromosome: list[float]) -> None:
        """Apply a chromosome to update strategy weights."""
        strategies = list(self.strategy_weights.keys())
        if len(chromosome) != len(strategies):
            raise ValueError("Chromosome length doesn't match number of strategies")
        self.chromosome = chromosome.copy()
        for i, strategy in enumerate(strategies):
            self.strategy_weights[strategy] = chromosome[i]

    def get_normalized_weights(self) -> dict[str, float]:
        """Get strategy weights normalized to sum to 1."""
        total = sum(self.strategy_weights.values())
        if total <= 0:
            # Equal weights if all zero
            n = len(self.strategy_weights)
            return {k: 1.0 / n for k in self.strategy_weights}
        return {k: v / total for k, v in self.strategy_weights.items()}

    def record_decision(
        self,
        task_index: int,
        strategy_used: str,
        machine_selected: int,
        available_machines: list[int],
        context: dict,
        current_time: float
    ) -> DecisionRecord:
        """Record a decision for learning purposes."""
        record = DecisionRecord(
            timestamp=current_time,
            task_index=task_index,
            strategy_used=strategy_used,
            machine_selected=machine_selected,
            available_machines=available_machines,
            context=context
        )
        self.decision_memory.append(record)
        self.statistics.strategies_used.append(strategy_used)
        self.statistics.decisions_made += 1
        return record

    def update_decision_performance(
        self,
        decision_index: int,
        performance: float
    ) -> None:
        """Update the performance result for a past decision."""
        if 0 <= decision_index < len(self.decision_memory):
            self.decision_memory[decision_index].performance = performance

    def get_recent_performance(self, n: int = 10) -> float:
        """Get average performance of recent decisions."""
        recent = [d.performance for d in self.decision_memory[-n:] if d.performance is not None]
        if not recent:
            return 0.0
        return sum(recent) / len(recent)

    def inherit_weights(
        self,
        parent: "Product",
        inheritance_factor: float = 0.5
    ) -> None:
        """
        Inherit strategy weights from a parent product.

        This implements the knowledge transfer between products
        as described in the thesis.
        """
        for strategy in self.strategy_weights:
            if strategy in parent.strategy_weights:
                parent_weight = parent.strategy_weights[strategy]
                own_weight = self.strategy_weights[strategy]
                # Blend own and parent weights
                self.strategy_weights[strategy] = (
                    inheritance_factor * parent_weight +
                    (1 - inheritance_factor) * own_weight
                )
        self._sync_chromosome()
        self.parent_ids.append(parent.id)

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "id": self.id,
            "job_id": self.job.id if self.job else None,
            "job_name": self.job.name if self.job else None,
            "current_task_index": self.current_task_index,
            "status": self.status.value,
            "entry_time": self.entry_time,
            "exit_time": self.exit_time,
            "due_date": self.due_date,
            "priority": self.priority,
            "progress": self.progress,
            "num_completed_tasks": self.num_completed_tasks,
            "num_remaining_tasks": self.num_remaining_tasks,
            "strategy_weights": self.strategy_weights,
            "statistics": self.statistics.to_dict(),
            "tasks": [t.to_dict() for t in self.tasks]
        }

    def to_summary_dict(self) -> dict:
        """Convert to a lightweight summary dictionary."""
        return {
            "id": self.id,
            "job_id": self.job.id if self.job else None,
            "status": self.status.value,
            "progress": self.progress,
            "current_task_index": self.current_task_index,
            "entry_time": self.entry_time,
            "exit_time": self.exit_time
        }


def create_product(
    product_id: int,
    job: "Job",
    entry_time: Optional[float] = None,
    due_date: Optional[float] = None,
    priority: int = 0,
    inherit_from: Optional[Product] = None,
    inheritance_factor: float = 0.5
) -> Product:
    """
    Factory function to create a product.

    Args:
        product_id: Unique identifier
        job: Job definition
        entry_time: When product enters system (None = immediate)
        due_date: Optional deadline
        priority: Priority level
        inherit_from: Optional parent product to inherit weights from
        inheritance_factor: How much to weight parent's strategies (0-1)

    Returns:
        New Product instance
    """
    product = Product(
        id=product_id,
        job=job,
        due_date=due_date,
        priority=priority
    )

    if inherit_from is not None:
        product.inherit_weights(inherit_from, inheritance_factor)

    if entry_time is not None:
        product.enter_system(entry_time)

    return product
