"""Domain entities - Core business objects with identity."""

from .machine import Machine, MachineState
from .product import Product, ProductState
from .task import Task, TaskExecution, TaskTemplate
from .job import Job, JobType
from .workshop import Workshop

__all__ = [
    "Machine", "MachineState",
    "Product", "ProductState",
    "Task", "TaskExecution", "TaskTemplate",
    "Job", "JobType",
    "Workshop"
]
