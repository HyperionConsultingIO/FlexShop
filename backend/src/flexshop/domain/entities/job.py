"""
Job and JobType Entities.

JobType defines the template for creating products.
Job is an instance of work to be scheduled (deprecated, use Product).
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional
from uuid import UUID, uuid4

from .task import Task, TaskTemplate


@dataclass
class JobType:
    """
    Defines a type of job/product that can be manufactured.

    A JobType is a template that defines:
    - The sequence of tasks (operations)
    - Which machines can perform each task
    - Processing times on each compatible machine

    When a product enters the system, it is created from a JobType,
    instantiating concrete Task objects from the templates.

    Attributes:
        id: Unique identifier
        name: Human-readable name
        task_templates: Templates for tasks in this job type
        default_priority: Default priority for products of this type
        tightness_factor: Multiplier for due date calculation
    """
    id: UUID = field(default_factory=uuid4)
    name: str = ""
    description: str = ""

    # Task definitions
    task_templates: List[TaskTemplate] = field(default_factory=list)

    # Default settings for products
    default_priority: int = 1
    tightness_factor: float = 1.5  # For due date calculation

    # Statistics
    products_created: int = 0
    average_flow_time: float = 0.0

    def total_processing_time(self) -> float:
        """
        Get minimum total processing time for this job type.

        Sum of minimum processing times across all tasks.
        """
        total = 0.0
        for template in self.task_templates:
            if template.processing_times_by_name:
                total += min(template.processing_times_by_name.values())
        return total

    def num_tasks(self) -> int:
        """Get number of tasks in this job type."""
        return len(self.task_templates)

    def create_tasks(self, machine_mapping: Dict[str, UUID]) -> List[Task]:
        """
        Create task instances from templates.

        Args:
            machine_mapping: Map of machine names to UUIDs

        Returns:
            List of Task instances
        """
        tasks = []
        for template in self.task_templates:
            task = template.create_task(machine_mapping)
            tasks.append(task)
        return tasks

    def calculate_due_date(self, arrival_time: float) -> float:
        """
        Calculate due date for a product of this type.

        due_date = arrival_time + total_processing_time * tightness_factor
        """
        return arrival_time + self.total_processing_time() * self.tightness_factor

    def add_task_template(
        self,
        operation_type: int,
        compatible_machines: List[str],
        processing_times: Dict[str, float]
    ) -> TaskTemplate:
        """
        Add a new task template to this job type.

        Args:
            operation_type: Type of operation
            compatible_machines: Machine names that can perform this task
            processing_times: Processing time on each machine

        Returns:
            Created TaskTemplate
        """
        template = TaskTemplate(
            operation_index=len(self.task_templates),
            operation_type=operation_type,
            compatible_machine_names=compatible_machines,
            processing_times_by_name=processing_times
        )
        self.task_templates.append(template)
        return template

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "id": str(self.id),
            "name": self.name,
            "description": self.description,
            "task_templates": [t.to_dict() for t in self.task_templates],
            "default_priority": self.default_priority,
            "tightness_factor": self.tightness_factor,
            "num_tasks": self.num_tasks(),
            "total_processing_time": self.total_processing_time(),
            "products_created": self.products_created
        }

    @classmethod
    def from_dict(cls, data: dict) -> "JobType":
        """Create from dictionary."""
        job_type = cls(
            id=UUID(data["id"]) if "id" in data else uuid4(),
            name=data.get("name", ""),
            description=data.get("description", ""),
            default_priority=data.get("default_priority", 1),
            tightness_factor=data.get("tightness_factor", 1.5)
        )

        for template_data in data.get("task_templates", []):
            job_type.task_templates.append(TaskTemplate.from_dict(template_data))

        return job_type

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, JobType):
            return False
        return self.id == other.id


@dataclass
class Job:
    """
    Deprecated: Use Product instead.

    Legacy class for backward compatibility.
    A Job represents a specific instance of work to be done.
    """
    id: UUID = field(default_factory=uuid4)
    job_type: Optional[JobType] = None
    tasks: List[Task] = field(default_factory=list)
    priority: int = 1
    due_date: Optional[float] = None
    arrival_time: float = 0.0

    def __post_init__(self):
        import warnings
        warnings.warn(
            "Job class is deprecated. Use Product instead.",
            DeprecationWarning,
            stacklevel=2
        )
