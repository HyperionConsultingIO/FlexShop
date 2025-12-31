"""
Domain Layer - Pure business logic with no external dependencies.

This layer contains:
- Entities: Core business objects with identity
- Value Objects: Immutable objects without identity
- Domain Events: Events that represent domain state changes
- Domain Services: Operations that don't belong to a single entity
- Repository Interfaces: Abstract definitions for data access
"""

from .entities import Machine, Product, Task, Job, JobType, Workshop
from .value_objects import Chromosome, StrategyWeight, ProcessingTime
from .events import DomainEvent, TaskStarted, TaskCompleted, StrategySelected

__all__ = [
    "Machine", "Product", "Task", "Job", "JobType", "Workshop",
    "Chromosome", "StrategyWeight", "ProcessingTime",
    "DomainEvent", "TaskStarted", "TaskCompleted", "StrategySelected"
]
