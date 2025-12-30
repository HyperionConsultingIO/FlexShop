"""
Tests for domain models: Task, Job, Machine, Product, Workshop.
"""

import pytest
from app.models.job import Task, Job, OperationType, TaskStatus
from app.models.machine import Machine, MachineStatus
from app.models.product import Product, ProductStatus
from app.models.workshop import Workshop


class TestTask:
    """Tests for the Task model."""

    def test_task_creation(self, simple_task: Task):
        """Test basic task creation."""
        assert simple_task.id == 1
        assert simple_task.job_id == 1
        assert simple_task.operation_index == 0
        assert simple_task.status == TaskStatus.PENDING
        assert len(simple_task.compatible_machines) == 3

    def test_task_processing_time(self, simple_task: Task):
        """Test getting processing time for a specific machine."""
        assert simple_task.get_processing_time(1) == 10.0
        assert simple_task.get_processing_time(2) == 12.0
        assert simple_task.get_processing_time(3) == 8.0

    def test_task_min_processing_time(self, simple_task: Task):
        """Test getting minimum processing time."""
        assert simple_task.min_processing_time == 8.0

    def test_task_max_processing_time(self, simple_task: Task):
        """Test getting maximum processing time."""
        assert simple_task.max_processing_time == 12.0

    def test_task_avg_processing_time(self, simple_task: Task):
        """Test getting average processing time."""
        expected = (10.0 + 12.0 + 8.0) / 3
        assert simple_task.avg_processing_time == expected

    def test_task_start(self, simple_task: Task):
        """Test starting a task."""
        simple_task.start(machine_id=1, time=5.0)
        assert simple_task.status == TaskStatus.PROCESSING
        assert simple_task.assigned_machine == 1
        assert simple_task.start_time == 5.0

    def test_task_complete(self, simple_task: Task):
        """Test completing a task."""
        simple_task.start(machine_id=1, time=5.0)
        simple_task.complete(time=15.0)
        assert simple_task.status == TaskStatus.COMPLETED
        assert simple_task.end_time == 15.0

    def test_task_is_compatible(self, simple_task: Task):
        """Test machine compatibility check."""
        assert simple_task.is_compatible_with(1) is True
        assert simple_task.is_compatible_with(2) is True
        assert simple_task.is_compatible_with(99) is False


class TestJob:
    """Tests for the Job model."""

    def test_job_creation(self, simple_job: Job):
        """Test basic job creation."""
        assert simple_job.id == 1
        assert simple_job.name == "Test Job"
        assert len(simple_job.tasks) == 3

    def test_job_total_processing_time(self, simple_job: Job):
        """Test calculating total minimum processing time."""
        # Min times: 10 (task1), 8 (task2), 5 (task3) = 23
        assert simple_job.total_min_processing_time == 23.0

    def test_job_task_order(self, simple_job: Job):
        """Test that tasks are in order by operation_index."""
        for i, task in enumerate(simple_job.tasks):
            assert task.operation_index == i


class TestMachine:
    """Tests for the Machine model."""

    def test_machine_creation(self, simple_machine: Machine):
        """Test basic machine creation."""
        assert simple_machine.id == 1
        assert simple_machine.name == "Machine 1"
        assert simple_machine.status == MachineStatus.IDLE

    def test_machine_add_to_queue(self, simple_machine: Machine, simple_task: Task):
        """Test adding task to machine queue."""
        simple_machine.add_to_queue(simple_task)
        assert simple_machine.queue_length == 1
        assert simple_task in simple_machine.queue

    def test_machine_start_task(self, simple_machine: Machine, simple_task: Task):
        """Test starting a task on the machine."""
        simple_machine.start_task(simple_task, time=0.0)
        assert simple_machine.status == MachineStatus.BUSY
        assert simple_machine.current_task == simple_task
        assert simple_task.status == TaskStatus.PROCESSING

    def test_machine_complete_task(self, simple_machine: Machine, simple_task: Task):
        """Test completing a task on the machine."""
        simple_machine.start_task(simple_task, time=0.0)
        completed = simple_machine.complete_task(time=10.0)
        assert completed == simple_task
        assert simple_machine.status == MachineStatus.IDLE
        assert simple_machine.current_task is None
        assert simple_task.status == TaskStatus.COMPLETED

    def test_machine_breakdown(self, simple_machine: Machine):
        """Test machine breakdown."""
        simple_machine.breakdown()
        assert simple_machine.status == MachineStatus.DOWN

    def test_machine_repair(self, simple_machine: Machine):
        """Test machine repair."""
        simple_machine.breakdown()
        simple_machine.repair()
        assert simple_machine.status == MachineStatus.IDLE

    def test_machine_utilization(self, simple_machine: Machine, simple_task: Task):
        """Test utilization calculation."""
        simple_machine.start_task(simple_task, time=0.0)
        simple_machine.complete_task(time=10.0)
        # After 10 time units, machine was busy for 10 = 100% utilization
        assert simple_machine.statistics.utilization == pytest.approx(1.0, rel=0.01)


class TestProduct:
    """Tests for the Product model."""

    def test_product_creation(self, simple_product: Product):
        """Test basic product creation."""
        assert simple_product.id == 1
        assert simple_product.status == ProductStatus.PENDING
        assert simple_product.current_task_index == 0
        assert simple_product.entry_time == 0.0

    def test_product_current_task(self, simple_product: Product):
        """Test getting current task."""
        current = simple_product.current_task
        assert current is not None
        assert current.operation_index == 0

    def test_product_advance_task(self, simple_product: Product):
        """Test advancing to next task."""
        simple_product.advance_to_next_task()
        assert simple_product.current_task_index == 1
        current = simple_product.current_task
        assert current.operation_index == 1

    def test_product_completion(self, simple_product: Product):
        """Test product completion after all tasks."""
        # Advance through all 3 tasks
        simple_product.advance_to_next_task()
        simple_product.advance_to_next_task()
        simple_product.advance_to_next_task()
        assert simple_product.is_complete is True
        assert simple_product.current_task is None

    def test_product_flow_time(self, simple_product: Product):
        """Test flow time calculation."""
        simple_product.entry_time = 0.0
        simple_product.exit_time = 25.0
        assert simple_product.flow_time == 25.0

    def test_product_tardiness(self, simple_product: Product):
        """Test tardiness calculation."""
        simple_product.due_date = 20.0
        simple_product.exit_time = 25.0
        assert simple_product.tardiness == 5.0

    def test_product_no_tardiness(self, simple_product: Product):
        """Test no tardiness when completed early."""
        simple_product.due_date = 30.0
        simple_product.exit_time = 25.0
        assert simple_product.tardiness == 0.0

    def test_product_strategy_weights(self, simple_product: Product, initial_weights):
        """Test product strategy weights."""
        simple_product.product_strategy_weights = initial_weights.copy()
        assert len(simple_product.product_strategy_weights) == len(initial_weights)


class TestWorkshop:
    """Tests for the Workshop model."""

    def test_workshop_creation(self, simple_workshop: Workshop):
        """Test basic workshop creation."""
        assert len(simple_workshop.machines) == 5

    def test_workshop_add_machine(self, simple_machine: Machine):
        """Test adding a machine to workshop."""
        workshop = Workshop()
        workshop.add_machine(simple_machine)
        assert 1 in workshop.machines
        assert workshop.machines[1] == simple_machine

    def test_workshop_add_product(self, simple_workshop: Workshop, simple_product: Product):
        """Test adding a product to workshop."""
        simple_workshop.add_product(simple_product)
        assert 1 in simple_workshop.products
        assert simple_product in simple_workshop.active_products

    def test_workshop_get_compatible_machines(
        self, simple_workshop: Workshop, simple_task: Task
    ):
        """Test getting compatible machines for a task."""
        compatible = simple_workshop.get_compatible_machines(simple_task)
        # Task is compatible with machines 1, 2, 3
        assert len(compatible) == 3

    def test_workshop_product_completion(
        self, simple_workshop: Workshop, simple_product: Product
    ):
        """Test completing a product in workshop."""
        simple_workshop.add_product(simple_product)
        simple_workshop.complete_product(simple_product, time=50.0)
        assert simple_product not in simple_workshop.active_products
        assert simple_product in simple_workshop.completed_products
        assert simple_product.exit_time == 50.0

    def test_workshop_statistics(self, workshop_with_products: Workshop):
        """Test workshop statistics aggregation."""
        stats = workshop_with_products.get_statistics()
        assert "total_machines" in stats
        assert "total_products" in stats
        assert stats["total_machines"] == 5
