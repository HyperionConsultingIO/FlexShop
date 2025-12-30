"""
Task and Job models for the Job Shop Scheduling System.

A Job represents a product type with a sequence of Tasks (operations).
Each Task can be processed by one or more compatible machines.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
import copy


class TaskStatus(str, Enum):
    """Status of a task in the system."""
    PENDING = "pending"  # Not yet ready to be processed
    WAITING = "waiting"  # Ready and waiting for machine assignment
    IN_QUEUE = "in_queue"  # Assigned to machine, waiting in queue
    PROCESSING = "processing"  # Currently being processed
    COMPLETED = "completed"  # Finished processing


@dataclass
class Task:
    """
    Represents a single operation/task in a job.

    In the thesis terminology, this is an "opération" that needs to be
    executed on a compatible machine (EFT - Entité Fixe de Traitement).

    Attributes:
        id: Unique identifier for this task instance
        job_id: ID of the job this task belongs to
        operation_index: Position in the job's sequence (0-based)
        operation_type: Type identifier for this operation
        compatible_machines: List of machine IDs that can process this task
        processing_times: Dict mapping machine_id to processing duration
        status: Current status of the task
        assigned_machine: ID of machine this task is assigned to
        arrival_time: When the task arrived at its assigned machine
        start_time: When processing started
        end_time: When processing completed
        priority: Priority level (higher = more urgent)
    """
    id: int
    job_id: int
    operation_index: int
    operation_type: int
    compatible_machines: list[int]
    processing_times: dict[int, float]  # machine_id -> duration
    status: TaskStatus = TaskStatus.PENDING
    assigned_machine: Optional[int] = None
    arrival_time: Optional[float] = None
    start_time: Optional[float] = None
    end_time: Optional[float] = None
    priority: int = 0

    def get_processing_time(self, machine_id: int) -> float:
        """Get processing time for a specific machine."""
        if machine_id not in self.processing_times:
            raise ValueError(f"Machine {machine_id} cannot process task {self.id}")
        return self.processing_times[machine_id]

    def get_min_processing_time(self) -> tuple[int, float]:
        """Get the machine with minimum processing time and its duration."""
        if not self.processing_times:
            raise ValueError(f"Task {self.id} has no compatible machines")
        min_machine = min(self.processing_times, key=self.processing_times.get)
        return min_machine, self.processing_times[min_machine]

    def get_max_processing_time(self) -> tuple[int, float]:
        """Get the machine with maximum processing time and its duration."""
        if not self.processing_times:
            raise ValueError(f"Task {self.id} has no compatible machines")
        max_machine = max(self.processing_times, key=self.processing_times.get)
        return max_machine, self.processing_times[max_machine]

    def get_avg_processing_time(self) -> float:
        """Get average processing time across all compatible machines."""
        if not self.processing_times:
            return 0.0
        return sum(self.processing_times.values()) / len(self.processing_times)

    def is_compatible_with(self, machine_id: int) -> bool:
        """Check if this task can be processed by the given machine."""
        return machine_id in self.compatible_machines

    def can_start(self) -> bool:
        """Check if this task is ready to start processing."""
        return self.status in (TaskStatus.WAITING, TaskStatus.IN_QUEUE)

    def get_waiting_time(self, current_time: float) -> float:
        """Calculate how long this task has been waiting."""
        if self.arrival_time is None:
            return 0.0
        if self.start_time is not None:
            return self.start_time - self.arrival_time
        return current_time - self.arrival_time

    def get_flow_time(self) -> Optional[float]:
        """Calculate total time from arrival to completion."""
        if self.arrival_time is None or self.end_time is None:
            return None
        return self.end_time - self.arrival_time

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "id": self.id,
            "job_id": self.job_id,
            "operation_index": self.operation_index,
            "operation_type": self.operation_type,
            "compatible_machines": self.compatible_machines,
            "processing_times": self.processing_times,
            "status": self.status.value,
            "assigned_machine": self.assigned_machine,
            "arrival_time": self.arrival_time,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "priority": self.priority
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Task":
        """Create from dictionary."""
        return cls(
            id=data["id"],
            job_id=data["job_id"],
            operation_index=data["operation_index"],
            operation_type=data["operation_type"],
            compatible_machines=data["compatible_machines"],
            processing_times={int(k): v for k, v in data["processing_times"].items()},
            status=TaskStatus(data.get("status", "pending")),
            assigned_machine=data.get("assigned_machine"),
            arrival_time=data.get("arrival_time"),
            start_time=data.get("start_time"),
            end_time=data.get("end_time"),
            priority=data.get("priority", 0)
        )

    def clone(self, new_id: int, new_job_id: int) -> "Task":
        """Create a copy with new IDs (for product instantiation)."""
        return Task(
            id=new_id,
            job_id=new_job_id,
            operation_index=self.operation_index,
            operation_type=self.operation_type,
            compatible_machines=self.compatible_machines.copy(),
            processing_times=self.processing_times.copy(),
            status=TaskStatus.PENDING,
            priority=self.priority
        )


@dataclass
class Job:
    """
    Represents a job (product type) with a sequence of tasks.

    A Job is a template that defines the manufacturing process for a product.
    When a product enters the system, it creates instances of these tasks.

    In Job Shop scheduling, tasks must be processed in sequence order,
    but different products may have different routings through machines.

    Attributes:
        id: Unique identifier for this job type
        name: Human-readable name
        tasks: Ordered list of tasks (operations) in this job
        due_date: Optional deadline for completion
        release_time: Earliest time this job can start
        weight: Importance weight for scheduling decisions
    """
    id: int
    name: str
    tasks: list[Task] = field(default_factory=list)
    due_date: Optional[float] = None
    release_time: float = 0.0
    weight: float = 1.0

    def __post_init__(self):
        """Validate job after initialization."""
        # Ensure tasks are sorted by operation index
        self.tasks.sort(key=lambda t: t.operation_index)

    @property
    def num_tasks(self) -> int:
        """Number of tasks in this job."""
        return len(self.tasks)

    @property
    def total_processing_time(self) -> float:
        """Sum of minimum processing times for all tasks."""
        return sum(task.get_min_processing_time()[1] for task in self.tasks)

    def get_task(self, operation_index: int) -> Optional[Task]:
        """Get task by operation index."""
        for task in self.tasks:
            if task.operation_index == operation_index:
                return task
        return None

    def add_task(
        self,
        operation_type: int,
        compatible_machines: list[int],
        processing_times: dict[int, float],
        task_id: Optional[int] = None
    ) -> Task:
        """Add a new task to the job."""
        operation_index = len(self.tasks)
        task = Task(
            id=task_id or (self.id * 1000 + operation_index),
            job_id=self.id,
            operation_index=operation_index,
            operation_type=operation_type,
            compatible_machines=compatible_machines,
            processing_times=processing_times
        )
        self.tasks.append(task)
        return task

    def get_machines_used(self) -> set[int]:
        """Get all machines that can process tasks in this job."""
        machines = set()
        for task in self.tasks:
            machines.update(task.compatible_machines)
        return machines

    def create_task_instances(
        self,
        product_id: int,
        task_id_start: int
    ) -> list[Task]:
        """
        Create new task instances for a product.

        This clones the job's tasks with new IDs for a specific product instance.
        """
        instances = []
        for i, task in enumerate(self.tasks):
            new_task = task.clone(
                new_id=task_id_start + i,
                new_job_id=product_id
            )
            instances.append(new_task)
        return instances

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "id": self.id,
            "name": self.name,
            "tasks": [task.to_dict() for task in self.tasks],
            "due_date": self.due_date,
            "release_time": self.release_time,
            "weight": self.weight
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Job":
        """Create from dictionary."""
        job = cls(
            id=data["id"],
            name=data["name"],
            due_date=data.get("due_date"),
            release_time=data.get("release_time", 0.0),
            weight=data.get("weight", 1.0)
        )
        job.tasks = [Task.from_dict(t) for t in data.get("tasks", [])]
        return job

    def clone(self, new_id: Optional[int] = None) -> "Job":
        """Create a deep copy of this job."""
        new_job = Job(
            id=new_id if new_id is not None else self.id,
            name=self.name,
            due_date=self.due_date,
            release_time=self.release_time,
            weight=self.weight
        )
        new_job.tasks = [copy.deepcopy(task) for task in self.tasks]
        return new_job


# Factory functions for creating common job patterns

def create_job_from_matrix(
    job_id: int,
    name: str,
    processing_matrix: list[list[float]],
    machine_ids: Optional[list[int]] = None
) -> Job:
    """
    Create a job from a processing time matrix.

    Args:
        job_id: Job identifier
        name: Job name
        processing_matrix: 2D list where [i][j] is processing time of task i on machine j
                          Use -1 or None for incompatible machine
        machine_ids: Optional list of machine IDs (defaults to 0, 1, 2, ...)

    Returns:
        Job with tasks configured according to the matrix
    """
    job = Job(id=job_id, name=name)
    num_machines = len(processing_matrix[0]) if processing_matrix else 0
    machine_ids = machine_ids or list(range(num_machines))

    for op_idx, times in enumerate(processing_matrix):
        compatible = []
        proc_times = {}
        for m_idx, time in enumerate(times):
            if time is not None and time >= 0:
                machine_id = machine_ids[m_idx]
                compatible.append(machine_id)
                proc_times[machine_id] = time

        if compatible:  # Only add if there's at least one compatible machine
            job.add_task(
                operation_type=op_idx,
                compatible_machines=compatible,
                processing_times=proc_times
            )

    return job


def create_job_from_dict(data: dict) -> Job:
    """
    Create a job from a dictionary configuration.

    Args:
        data: Dictionary with job configuration containing:
            - id: Job identifier
            - name: Job name
            - tasks: List of task configurations with:
                - operation_index: Operation sequence number
                - operation_type: Type of operation
                - compatible_machines: List of machine IDs
                - processing_times: Dict of machine_id -> duration
            - due_date: Optional deadline
            - release_time: Optional earliest start time
            - weight: Optional importance weight

    Returns:
        Configured Job instance
    """
    job = Job(
        id=data["id"],
        name=data.get("name", f"Job {data['id']}"),
        due_date=data.get("due_date"),
        release_time=data.get("release_time", 0.0),
        weight=data.get("weight", 1.0)
    )

    for task_data in data.get("tasks", []):
        # Convert processing_times keys to int if they're strings
        processing_times = {
            int(k): v for k, v in task_data.get("processing_times", {}).items()
        }
        job.add_task(
            operation_type=task_data.get("operation_type", task_data.get("operation_index", 0)),
            compatible_machines=task_data.get("compatible_machines", []),
            processing_times=processing_times
        )

    return job


def create_flexible_job(
    job_id: int,
    name: str,
    num_tasks: int,
    num_machines: int,
    min_time: float = 1.0,
    max_time: float = 10.0,
    flexibility: float = 1.0,
    seed: Optional[int] = None
) -> Job:
    """
    Create a random flexible job shop job.

    Args:
        job_id: Job identifier
        name: Job name
        num_tasks: Number of operations in the job
        num_machines: Total number of machines available
        min_time: Minimum processing time
        max_time: Maximum processing time
        flexibility: Fraction of machines compatible with each task (0-1)
        seed: Random seed for reproducibility

    Returns:
        Randomly generated job
    """
    import random
    if seed is not None:
        random.seed(seed)

    job = Job(id=job_id, name=name)
    machine_ids = list(range(num_machines))

    for op_idx in range(num_tasks):
        # Determine how many machines can process this task
        num_compatible = max(1, int(num_machines * flexibility))
        compatible = random.sample(machine_ids, num_compatible)

        # Generate random processing times
        proc_times = {
            m: random.uniform(min_time, max_time)
            for m in compatible
        }

        job.add_task(
            operation_type=op_idx,
            compatible_machines=compatible,
            processing_times=proc_times
        )

    return job
