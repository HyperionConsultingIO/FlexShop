"""
Workshop Entity - Aggregate Root for the simulation domain.

The Workshop contains all machines, products, and job types,
and serves as the entry point for domain operations.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Iterator
from uuid import UUID, uuid4
from enum import Enum

from .machine import Machine, MachineState
from .product import Product, ProductState
from .task import Task
from .job import JobType


class SimulationMode(Enum):
    """Simulation execution modes."""
    FAST = "fast"           # Run as fast as possible
    REAL_TIME = "real_time" # Sync with wall clock
    STEP = "step"           # Manual step-by-step


class SimulationState(Enum):
    """Current state of the simulation."""
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    ERROR = "error"


@dataclass
class Workshop:
    """
    Workshop - Aggregate Root for the simulation domain.

    Contains and manages all entities in the job shop:
    - Machines (EFT entities)
    - Products (EMP entities)
    - Job Types (product templates)

    The Workshop maintains the overall state of the simulation
    and provides methods for creating and managing entities.

    Attributes:
        id: Unique identifier for this workshop instance
        name: Human-readable name
        machines: All machines in the workshop
        products: All products (active and completed)
        job_types: Available job type definitions
    """
    id: UUID = field(default_factory=uuid4)
    name: str = "Workshop"
    description: str = ""

    # Entity collections
    machines: List[Machine] = field(default_factory=list)
    products: List[Product] = field(default_factory=list)
    job_types: List[JobType] = field(default_factory=list)

    # Lookup dictionaries (built lazily)
    _machine_by_id: Dict[UUID, Machine] = field(default_factory=dict, repr=False)
    _machine_by_name: Dict[str, Machine] = field(default_factory=dict, repr=False)
    _product_by_id: Dict[UUID, Product] = field(default_factory=dict, repr=False)
    _job_type_by_id: Dict[UUID, JobType] = field(default_factory=dict, repr=False)
    _job_type_by_name: Dict[str, JobType] = field(default_factory=dict, repr=False)

    # Simulation state
    state: SimulationState = SimulationState.IDLE
    mode: SimulationMode = SimulationMode.FAST
    current_time: float = 0.0

    # Configuration
    realtime_speed: float = 1.0  # Speed factor for real-time mode

    def __post_init__(self):
        """Build lookup dictionaries."""
        self._rebuild_lookups()

    def _rebuild_lookups(self) -> None:
        """Rebuild all lookup dictionaries."""
        self._machine_by_id = {m.id: m for m in self.machines}
        self._machine_by_name = {m.name: m for m in self.machines if m.name}
        self._product_by_id = {p.id: p for p in self.products}
        self._job_type_by_id = {j.id: j for j in self.job_types}
        self._job_type_by_name = {j.name: j for j in self.job_types if j.name}

    # Machine operations

    def add_machine(self, machine: Machine) -> None:
        """Add a machine to the workshop."""
        self.machines.append(machine)
        self._machine_by_id[machine.id] = machine
        if machine.name:
            self._machine_by_name[machine.name] = machine

    def get_machine(self, machine_id: UUID) -> Optional[Machine]:
        """Get machine by ID."""
        return self._machine_by_id.get(machine_id)

    def get_machine_by_name(self, name: str) -> Optional[Machine]:
        """Get machine by name."""
        return self._machine_by_name.get(name)

    def get_machines_for_operation(self, operation_type: int) -> List[Machine]:
        """Get all machines capable of an operation type."""
        return [m for m in self.machines if m.can_process(operation_type)]

    def get_machines_for_task(self, task: Task) -> List[Machine]:
        """Get all machines compatible with a task."""
        return [
            m for m in self.machines
            if m.id in task.compatible_machines
        ]

    def get_idle_machines(self) -> List[Machine]:
        """Get all machines in IDLE state."""
        return [m for m in self.machines if m.state == MachineState.IDLE]

    def get_available_machines_for_task(self, task: Task) -> List[Machine]:
        """Get idle machines compatible with a task."""
        return [
            m for m in self.get_machines_for_task(task)
            if m.state == MachineState.IDLE
        ]

    # Job Type operations

    def add_job_type(self, job_type: JobType) -> None:
        """Add a job type to the workshop."""
        self.job_types.append(job_type)
        self._job_type_by_id[job_type.id] = job_type
        if job_type.name:
            self._job_type_by_name[job_type.name] = job_type

    def get_job_type(self, job_type_id: UUID) -> Optional[JobType]:
        """Get job type by ID."""
        return self._job_type_by_id.get(job_type_id)

    def get_job_type_by_name(self, name: str) -> Optional[JobType]:
        """Get job type by name."""
        return self._job_type_by_name.get(name)

    # Product operations

    def create_product(
        self,
        job_type: JobType,
        arrival_time: float,
        priority: Optional[int] = None,
        due_date: Optional[float] = None
    ) -> Product:
        """
        Create a new product from a job type.

        Args:
            job_type: Job type to instantiate
            arrival_time: When product enters the system
            priority: Override priority (optional)
            due_date: Override due date (optional)

        Returns:
            Created Product
        """
        # Build machine name to ID mapping (include external_id if available)
        machine_mapping = {}
        for m in self.machines:
            machine_mapping[m.name] = m.id
            # Also map by external_id if it exists (used by config files)
            if hasattr(m, 'external_id') and m.external_id:
                machine_mapping[m.external_id] = m.id

        # Create tasks from templates
        tasks = job_type.create_tasks(machine_mapping)

        # Calculate due date if not provided
        if due_date is None:
            due_date = job_type.calculate_due_date(arrival_time)

        # Create product
        product = Product(
            job_type_id=job_type.id,
            job_type_name=job_type.name,
            tasks=tasks,
            arrival_time=arrival_time,
            due_date=due_date,
            priority=priority or job_type.default_priority,
            state=ProductState.WAITING
        )

        # Set product reference in tasks
        for task in tasks:
            task.product_id = product.id
            task.job_type_id = job_type.id

        # Add to workshop
        self.products.append(product)
        self._product_by_id[product.id] = product

        # Update job type statistics
        job_type.products_created += 1

        return product

    def get_product(self, product_id: UUID) -> Optional[Product]:
        """Get product by ID."""
        return self._product_by_id.get(product_id)

    def get_active_products(self) -> List[Product]:
        """Get all products not yet completed."""
        return [
            p for p in self.products
            if p.state != ProductState.COMPLETED
        ]

    def get_completed_products(self) -> List[Product]:
        """Get all completed products."""
        return [
            p for p in self.products
            if p.state == ProductState.COMPLETED
        ]

    def get_waiting_products(self) -> List[Product]:
        """Get products waiting for machine selection."""
        return [
            p for p in self.products
            if p.state == ProductState.WAITING
        ]

    # Statistics

    def total_machine_utilization(self) -> float:
        """Calculate average utilization across all machines."""
        if not self.machines or self.current_time <= 0:
            return 0.0

        utilizations = [m.utilization(self.current_time) for m in self.machines]
        return sum(utilizations) / len(utilizations)

    def total_throughput(self) -> float:
        """Calculate throughput (products per time unit)."""
        completed = len(self.get_completed_products())
        if self.current_time <= 0:
            return 0.0
        return completed / self.current_time

    def average_flow_time(self) -> float:
        """Calculate average flow time for completed products."""
        completed = self.get_completed_products()
        if not completed:
            return 0.0

        flow_times = [
            p.flow_time for p in completed
            if p.flow_time is not None
        ]
        if not flow_times:
            return 0.0
        return sum(flow_times) / len(flow_times)

    def average_tardiness(self) -> float:
        """Calculate average tardiness for completed products."""
        completed = self.get_completed_products()
        if not completed:
            return 0.0

        tardiness = [p.tardiness for p in completed]
        return sum(tardiness) / len(tardiness)

    def makespan(self) -> float:
        """
        Calculate makespan (time to complete all products).

        Returns the latest completion time among all completed products.
        """
        completed = self.get_completed_products()
        if not completed:
            return 0.0

        completion_times = [
            p.completion_time for p in completed
            if p.completion_time is not None
        ]
        if not completion_times:
            return 0.0
        return max(completion_times)

    # Serialization

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "id": str(self.id),
            "name": self.name,
            "description": self.description,
            "state": self.state.value,
            "mode": self.mode.value,
            "current_time": self.current_time,
            "realtime_speed": self.realtime_speed,
            "machines": [m.to_dict() for m in self.machines],
            "products": [p.to_dict() for p in self.products],
            "job_types": [j.to_dict() for j in self.job_types],
            "statistics": {
                "total_machines": len(self.machines),
                "total_products": len(self.products),
                "active_products": len(self.get_active_products()),
                "completed_products": len(self.get_completed_products()),
                "utilization": self.total_machine_utilization(),
                "throughput": self.total_throughput(),
                "average_flow_time": self.average_flow_time(),
                "makespan": self.makespan()
            }
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Workshop":
        """Create from dictionary."""
        workshop = cls(
            id=UUID(data["id"]) if "id" in data else uuid4(),
            name=data.get("name", "Workshop"),
            description=data.get("description", ""),
            state=SimulationState(data.get("state", "idle")),
            mode=SimulationMode(data.get("mode", "fast")),
            current_time=data.get("current_time", 0.0),
            realtime_speed=data.get("realtime_speed", 1.0)
        )

        # Load machines
        for m_data in data.get("machines", []):
            workshop.machines.append(Machine.from_dict(m_data))

        # Load job types
        for j_data in data.get("job_types", []):
            workshop.job_types.append(JobType.from_dict(j_data))

        # Rebuild lookups
        workshop._rebuild_lookups()

        return workshop

    def __repr__(self):
        return f"Workshop(name={self.name}, machines={len(self.machines)}, products={len(self.products)})"
