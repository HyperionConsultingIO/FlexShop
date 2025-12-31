"""
Domain models for the Job Shop Scheduling System.

These models represent the core entities:
- Task: Individual operations to be performed
- Job: Collection of tasks that form a product's manufacturing sequence
- Machine: Resources that process tasks (EFT - Entité Fixe de Traitement)
- Product: Items flowing through the system (EMP - Entité Mobile Produit)
- Workshop: Container for the entire manufacturing system
"""

from .job import Job, Task, TaskStatus
from .machine import Machine, MachineStatus
from .product import Product, ProductStatus
from .workshop import Workshop

__all__ = [
    "Task",
    "Job",
    "TaskStatus",
    "Machine",
    "MachineStatus",
    "Product",
    "ProductStatus",
    "Workshop",
]
