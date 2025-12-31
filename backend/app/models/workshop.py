"""
Workshop model for the Job Shop Scheduling System.

The Workshop is the container for the entire manufacturing system,
holding all machines, products, and configuration.
"""

import uuid
from collections import deque
from dataclasses import dataclass, field
from typing import Optional

from .job import Job, Task, TaskStatus
from .machine import Machine, MachineStatus
from .product import Product, ProductStatus


@dataclass
class WorkshopStatistics:
    """Global statistics for the workshop."""

    total_products_entered: int = 0
    total_products_completed: int = 0
    total_products_in_system: int = 0
    total_makespan: float = 0.0  # Time to complete all products
    total_flow_time: float = 0.0  # Sum of all product flow times
    total_tardiness: float = 0.0  # Sum of all tardinesses
    tardy_products: int = 0  # Count of late products

    @property
    def avg_flow_time(self) -> float:
        """Average flow time per product."""
        if self.total_products_completed <= 0:
            return 0.0
        return self.total_flow_time / self.total_products_completed

    @property
    def throughput(self) -> float:
        """Products completed per unit time."""
        if self.total_makespan <= 0:
            return 0.0
        return self.total_products_completed / self.total_makespan

    @property
    def avg_tardiness(self) -> float:
        """Average tardiness per product."""
        if self.total_products_completed <= 0:
            return 0.0
        return self.total_tardiness / self.total_products_completed

    def to_dict(self) -> dict:
        return {
            "total_products_entered": self.total_products_entered,
            "total_products_completed": self.total_products_completed,
            "total_products_in_system": self.total_products_in_system,
            "total_makespan": self.total_makespan,
            "total_flow_time": self.total_flow_time,
            "avg_flow_time": self.avg_flow_time,
            "throughput": self.throughput,
            "total_tardiness": self.total_tardiness,
            "avg_tardiness": self.avg_tardiness,
            "tardy_products": self.tardy_products,
        }


@dataclass
class Workshop:
    """
    Represents the entire manufacturing workshop.

    Contains all machines and products, and manages their interactions.
    This is the main container for the simulation.

    Attributes:
        id: Unique identifier for this workshop/simulation
        name: Human-readable name
        machines: Dictionary of machine_id -> Machine
        job_types: Dictionary of job_id -> Job (templates)
        products: Dictionary of product_id -> Product
        pending_products: Queue of products waiting to enter
        completed_products: List of completed products
        current_time: Current simulation time
        statistics: Global statistics
    """

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = "Workshop"

    # Core entities
    machines: dict[int, Machine] = field(default_factory=dict)
    job_types: dict[int, Job] = field(default_factory=dict)
    products: dict[int, Product] = field(default_factory=dict)

    # Product queues
    pending_products: deque[Product] = field(default_factory=deque)
    completed_products: list[Product] = field(default_factory=list)

    # State
    current_time: float = 0.0
    is_running: bool = False
    start_time: Optional[float] = None
    end_time: Optional[float] = None

    # Counters for ID generation
    _next_product_id: int = 1
    _next_task_id: int = 1

    # Statistics
    statistics: WorkshopStatistics = field(default_factory=WorkshopStatistics)

    # Event log for replay
    event_log: list[dict] = field(default_factory=list)

    @property
    def num_machines(self) -> int:
        """Number of machines in the workshop."""
        return len(self.machines)

    @property
    def num_active_products(self) -> int:
        """Number of products currently in the system."""
        return sum(
            1
            for p in self.products.values()
            if p.status in (ProductStatus.ACTIVE, ProductStatus.WAITING)
        )

    @property
    def num_completed_products(self) -> int:
        """Number of completed products."""
        return len(self.completed_products)

    @property
    def all_machines_idle(self) -> bool:
        """Check if all machines are idle."""
        return all(m.is_idle for m in self.machines.values())

    @property
    def any_machine_busy(self) -> bool:
        """Check if any machine is busy."""
        return any(m.is_busy for m in self.machines.values())

    def add_machine(self, machine: Machine) -> None:
        """Add a machine to the workshop."""
        self.machines[machine.id] = machine

    def add_machines(self, machines: list[Machine]) -> None:
        """Add multiple machines to the workshop."""
        for machine in machines:
            self.add_machine(machine)

    def remove_machine(self, machine_id: int) -> Optional[Machine]:
        """Remove a machine from the workshop."""
        return self.machines.pop(machine_id, None)

    def get_machine(self, machine_id: int) -> Optional[Machine]:
        """Get a machine by ID."""
        return self.machines.get(machine_id)

    def add_job_type(self, job: Job) -> None:
        """Add a job type (product template) to the workshop."""
        self.job_types[job.id] = job

    def get_job_type(self, job_id: int) -> Optional[Job]:
        """Get a job type by ID."""
        return self.job_types.get(job_id)

    def create_product(
        self,
        job_id: int,
        due_date: Optional[float] = None,
        priority: int = 0,
        inherit_from: Optional[int] = None,
        enter_immediately: bool = False,
    ) -> Product:
        """
        Create a new product from a job type.

        Args:
            job_id: ID of the job type to instantiate
            due_date: Optional deadline
            priority: Priority level
            inherit_from: Optional product ID to inherit learning from
            enter_immediately: If True, enters system immediately

        Returns:
            New Product instance
        """
        job = self.job_types.get(job_id)
        if job is None:
            raise ValueError(f"Job type {job_id} not found")

        product_id = self._next_product_id
        self._next_product_id += 1

        product = Product(id=product_id, job=job, due_date=due_date, priority=priority)

        # Inherit learning from another product
        if inherit_from is not None and inherit_from in self.products:
            parent = self.products[inherit_from]
            product.inherit_weights(parent)

        # Register product
        self.products[product_id] = product

        if enter_immediately:
            self.enter_product(product)
        else:
            self.pending_products.append(product)

        return product

    def enter_product(self, product: Product) -> None:
        """Enter a product into the system."""
        product.enter_system(self.current_time)
        self.statistics.total_products_entered += 1
        self.statistics.total_products_in_system += 1

        # Log event
        self.log_event("product_entered", {"product_id": product.id, "job_id": product.job.id})

    def complete_product(self, product: Product) -> None:
        """Mark a product as completed."""
        product.complete(self.current_time)
        self.completed_products.append(product)

        # Remove from active products
        if product.id in self.products:
            del self.products[product.id]

        self.statistics.total_products_completed += 1
        self.statistics.total_products_in_system -= 1

        # Update flow time statistics
        flow_time = product.get_flow_time()
        if flow_time is not None:
            self.statistics.total_flow_time += flow_time

        # Update tardiness statistics
        tardiness = product.get_tardiness()
        if tardiness > 0:
            self.statistics.total_tardiness += tardiness
            self.statistics.tardy_products += 1

        # Log event
        self.log_event(
            "product_completed",
            {"product_id": product.id, "flow_time": flow_time, "tardiness": tardiness},
        )

    def get_available_machines(self, task: Task) -> list[Machine]:
        """Get list of available machines that can process a task."""
        available = []
        for machine_id in task.compatible_machines:
            machine = self.machines.get(machine_id)
            if machine and machine.is_available:
                available.append(machine)
        return available

    def get_idle_machines(self, task: Task) -> list[Machine]:
        """Get list of idle machines that can process a task."""
        idle = []
        for machine_id in task.compatible_machines:
            machine = self.machines.get(machine_id)
            if machine and machine.is_idle:
                idle.append(machine)
        return idle

    def assign_task_to_machine(self, task: Task, machine: Machine) -> None:
        """Assign a task to a machine's queue."""
        machine.add_to_queue(task, self.current_time)

        # Log event
        self.log_event(
            "task_assigned",
            {
                "task_id": task.id,
                "product_id": task.job_id,
                "machine_id": machine.id,
                "queue_position": machine.queue_length,
            },
        )

    def start_task_on_machine(
        self, machine: Machine, task: Optional[Task] = None
    ) -> Optional[float]:
        """
        Start processing a task on a machine.

        If no task provided, takes from front of queue.
        Returns expected completion time.
        """
        if task is None:
            if not machine.queue:
                return None
            task = machine.queue.popleft()

        completion_time = machine.start_processing(task, self.current_time)

        # Update product statistics
        product = self.products.get(task.job_id)
        if product:
            product.statistics.machines_visited.append(machine.id)

        # Log event
        self.log_event(
            "task_started",
            {
                "task_id": task.id,
                "product_id": task.job_id,
                "machine_id": machine.id,
                "expected_completion": completion_time,
            },
        )

        return completion_time

    def complete_task_on_machine(self, machine: Machine) -> Optional[Task]:
        """
        Complete the current task on a machine.

        Returns the completed task.
        """
        task = machine.complete_processing(self.current_time)
        if task is None:
            return None

        # Update product
        product = self.products.get(task.job_id)
        if product:
            # Calculate processing time for this task
            if task.start_time and task.end_time:
                processing_time = task.end_time - task.start_time
                product.statistics.total_processing_time += processing_time

            # Calculate queue time
            if task.arrival_time and task.start_time:
                queue_time = task.start_time - task.arrival_time
                product.statistics.total_queue_time += queue_time

            # Move to next task or complete product
            next_task = product.advance_to_next_task()
            if product.is_complete:
                self.complete_product(product)

        # Log event
        self.log_event(
            "task_completed",
            {
                "task_id": task.id,
                "product_id": task.job_id,
                "machine_id": machine.id,
                "processing_time": (
                    task.end_time - task.start_time if task.end_time and task.start_time else 0
                ),
            },
        )

        return task

    def trigger_breakdown(self, machine_id: int, repair_time: float) -> bool:
        """Trigger a machine breakdown."""
        machine = self.machines.get(machine_id)
        if machine is None or machine.is_down:
            return False

        machine.breakdown(self.current_time, repair_time)

        # Log event
        self.log_event(
            "machine_breakdown",
            {
                "machine_id": machine_id,
                "repair_time": repair_time,
                "expected_repair": self.current_time + repair_time,
            },
        )

        return True

    def repair_machine(self, machine_id: int) -> bool:
        """Repair a machine after breakdown."""
        machine = self.machines.get(machine_id)
        if machine is None or not machine.is_down:
            return False

        machine.repair(self.current_time)

        # Log event
        self.log_event("machine_repaired", {"machine_id": machine_id})

        return True

    def advance_time(self, new_time: float) -> None:
        """Advance simulation time."""
        if new_time < self.current_time:
            raise ValueError("Cannot move time backwards")
        self.current_time = new_time

    def log_event(self, event_type: str, data: dict) -> None:
        """Log an event for replay/analysis."""
        self.event_log.append({"time": self.current_time, "type": event_type, "data": data})

    def get_state_snapshot(self) -> dict:
        """Get a snapshot of current state for frontend."""
        return {
            "id": self.id,
            "name": self.name,
            "current_time": self.current_time,
            "is_running": self.is_running,
            "machines": [m.to_dict() for m in self.machines.values()],
            "products": {
                "active": [
                    p.to_summary_dict()
                    for p in self.products.values()
                    if p.status in (ProductStatus.ACTIVE, ProductStatus.WAITING)
                ],
                "pending": len(self.pending_products),
                "completed": len(self.completed_products),
            },
            "statistics": self.statistics.to_dict(),
        }

    def get_gantt_data(self) -> list[dict]:
        """Get data formatted for Gantt chart visualization."""
        gantt_data = []

        for machine in self.machines.values():
            # Add completed tasks from all products
            for product in list(self.products.values()) + self.completed_products:
                for task in product.tasks:
                    if task.assigned_machine == machine.id and task.start_time is not None:
                        gantt_data.append(
                            {
                                "machine_id": machine.id,
                                "machine_name": machine.name,
                                "product_id": product.id,
                                "task_id": task.id,
                                "operation_index": task.operation_index,
                                "start": task.start_time,
                                "end": task.end_time or self.current_time,
                                "status": task.status.value,
                            }
                        )

        # Sort by start time
        gantt_data.sort(key=lambda x: x["start"])
        return gantt_data

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "id": self.id,
            "name": self.name,
            "current_time": self.current_time,
            "is_running": self.is_running,
            "machines": {m_id: m.to_dict() for m_id, m in self.machines.items()},
            "job_types": {j_id: j.to_dict() for j_id, j in self.job_types.items()},
            "products": {p_id: p.to_dict() for p_id, p in self.products.items()},
            "pending_products_count": len(self.pending_products),
            "completed_products_count": len(self.completed_products),
            "statistics": self.statistics.to_dict(),
        }

    def reset(self) -> None:
        """Reset the workshop to initial state."""
        # Clear products
        self.products.clear()
        self.pending_products.clear()
        self.completed_products.clear()

        # Reset machines
        for machine in self.machines.values():
            machine.status = MachineStatus.IDLE
            machine.queue.clear()
            machine.current_task = None
            machine.statistics = type(machine.statistics)()

        # Reset state
        self.current_time = 0.0
        self.is_running = False
        self.start_time = None
        self.end_time = None

        # Reset counters
        self._next_product_id = 1
        self._next_task_id = 1

        # Clear statistics and logs
        self.statistics = WorkshopStatistics()
        self.event_log.clear()


def create_workshop(
    name: str,
    num_machines: int,
    jobs: Optional[list[Job]] = None,
    machine_names: Optional[list[str]] = None,
) -> Workshop:
    """
    Factory function to create a workshop.

    Args:
        name: Workshop name
        num_machines: Number of machines to create
        jobs: Optional list of job types to add
        machine_names: Optional list of machine names

    Returns:
        Configured Workshop instance
    """
    from .machine import create_machines

    workshop = Workshop(name=name)

    # Create machines
    machines = create_machines(num_machines, names=machine_names)
    workshop.add_machines(machines)

    # Add job types
    if jobs:
        for job in jobs:
            workshop.add_job_type(job)

    return workshop
