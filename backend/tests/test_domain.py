"""
Tests for domain entities.
"""

import pytest
from uuid import UUID

from flexshop.domain.entities import Machine, Product, Task, Workshop, JobType, TaskTemplate
from flexshop.domain.entities.machine import MachineState
from flexshop.domain.entities.product import ProductState


class TestMachine:
    """Tests for Machine entity."""

    def test_create_machine(self):
        """Test machine creation."""
        machine = Machine(name="CNC Mill", capabilities=[1, 2, 3])

        assert isinstance(machine.id, UUID)
        assert machine.name == "CNC Mill"
        assert machine.capabilities == [1, 2, 3]
        assert machine.state == MachineState.IDLE

    def test_machine_can_process(self):
        """Test capability checking."""
        machine = Machine(capabilities=[1, 2, 3])
        task = Task(operation_type=2)

        assert machine.can_process(task) is True

        task_incompatible = Task(operation_type=5)
        assert machine.can_process(task_incompatible) is False

    def test_machine_queue(self):
        """Test task queue management."""
        machine = Machine(name="Test Machine")
        task1 = Task(operation_type=1)
        task2 = Task(operation_type=2)

        machine.add_to_queue(task1)
        machine.add_to_queue(task2)

        assert len(machine.queue) == 2
        assert machine.queue[0] == task1

    def test_machine_processing(self):
        """Test start and complete processing."""
        machine = Machine(name="Test Machine", capabilities=[1])
        task = Task(operation_type=1)
        task.processing_times[machine.id] = 10.0

        execution = machine.start_processing(task, current_time=0.0)

        assert machine.state == MachineState.PROCESSING
        assert machine.current_task == task
        assert execution.expected_duration == 10.0

        machine.complete_processing(current_time=10.0)

        assert machine.state == MachineState.IDLE
        assert machine.current_task is None
        assert machine.tasks_completed == 1

    def test_machine_utilization(self):
        """Test utilization calculation."""
        machine = Machine(name="Test Machine")
        machine._total_busy_time = 50.0
        machine._first_busy_time = 0.0
        machine._last_update_time = 100.0

        assert machine.utilization == 0.5


class TestProduct:
    """Tests for Product entity."""

    def test_create_product(self):
        """Test product creation."""
        product = Product(job_type_name="Assembly")

        assert isinstance(product.id, UUID)
        assert product.job_type_name == "Assembly"
        assert product.state == ProductState.WAITING

    def test_product_with_tasks(self):
        """Test product with tasks."""
        tasks = [
            Task(operation_type=1, operation_index=0),
            Task(operation_type=2, operation_index=1),
            Task(operation_type=3, operation_index=2),
        ]
        product = Product(tasks=tasks)

        assert len(product.tasks) == 3
        assert product.current_task == tasks[0]
        assert product.current_task_index == 0

    def test_product_advance_task(self):
        """Test advancing through tasks."""
        tasks = [
            Task(operation_type=1, operation_index=0),
            Task(operation_type=2, operation_index=1),
        ]
        product = Product(tasks=tasks)

        # Mock execution
        class MockExecution:
            task = tasks[0]
            start_time = 0.0
            end_time = 10.0
            actual_duration = 10.0

        has_more = product.advance_task(MockExecution())
        assert has_more is True
        assert product.current_task_index == 1

    def test_product_completion(self):
        """Test product completion."""
        product = Product(arrival_time=0.0, due_date=100.0)
        product.complete(completion_time=80.0)

        assert product.state == ProductState.COMPLETED
        assert product.completion_time == 80.0
        assert product.flow_time == 80.0
        assert product.tardiness == 0.0

    def test_product_tardiness(self):
        """Test tardiness calculation."""
        product = Product(arrival_time=0.0, due_date=50.0)
        product.complete(completion_time=70.0)

        assert product.tardiness == 20.0


class TestTask:
    """Tests for Task entity."""

    def test_create_task(self):
        """Test task creation."""
        task = Task(operation_type=1, operation_index=0)

        assert isinstance(task.id, UUID)
        assert task.operation_type == 1
        assert task.operation_index == 0
        assert task.status == "pending"

    def test_task_processing_time(self):
        """Test processing time lookup."""
        machine = Machine(name="Test")
        task = Task(operation_type=1)
        task.processing_times[machine.id] = 15.0

        assert task.get_processing_time(machine.id) == 15.0
        assert task.get_processing_time(UUID('00000000-0000-0000-0000-000000000001')) is None


class TestWorkshop:
    """Tests for Workshop entity."""

    def test_create_workshop(self):
        """Test workshop creation."""
        workshop = Workshop(name="Test Workshop")

        assert workshop.name == "Test Workshop"
        assert len(workshop.machines) == 0
        assert len(workshop.products) == 0

    def test_add_machine(self):
        """Test adding machines."""
        workshop = Workshop()
        machine = Machine(name="CNC Mill")

        workshop.add_machine(machine)

        assert len(workshop.machines) == 1
        assert workshop.get_machine(machine.id) == machine

    def test_add_job_type(self):
        """Test adding job types."""
        workshop = Workshop()
        job_type = JobType(
            name="Assembly",
            task_templates=[
                TaskTemplate(operation_type=1, operation_index=0)
            ]
        )

        workshop.add_job_type(job_type)

        assert len(workshop.job_types) == 1

    def test_create_product(self):
        """Test product creation from job type."""
        workshop = Workshop()

        machine = Machine(name="M1", capabilities=[1, 2])
        workshop.add_machine(machine)

        job_type = JobType(
            name="Test Job",
            task_templates=[
                TaskTemplate(
                    operation_type=1,
                    operation_index=0,
                    processing_times={"M1": 10.0}
                )
            ]
        )
        workshop.add_job_type(job_type)

        product = workshop.create_product(job_type, arrival_time=0.0)

        assert len(workshop.products) == 1
        assert product.job_type_name == "Test Job"
        assert len(product.tasks) == 1

    def test_get_machines_for_task(self):
        """Test finding compatible machines."""
        workshop = Workshop()
        m1 = Machine(name="M1", capabilities=[1, 2])
        m2 = Machine(name="M2", capabilities=[2, 3])
        m3 = Machine(name="M3", capabilities=[3, 4])

        workshop.add_machine(m1)
        workshop.add_machine(m2)
        workshop.add_machine(m3)

        task = Task(operation_type=2)
        compatible = workshop.get_machines_for_task(task)

        assert len(compatible) == 2
        assert m1 in compatible
        assert m2 in compatible
        assert m3 not in compatible


class TestJobType:
    """Tests for JobType entity."""

    def test_create_job_type(self):
        """Test job type creation."""
        templates = [
            TaskTemplate(operation_type=1, operation_index=0),
            TaskTemplate(operation_type=2, operation_index=1),
        ]
        job_type = JobType(
            name="Complex Assembly",
            description="A complex assembly job",
            task_templates=templates,
            tightness_factor=1.5
        )

        assert job_type.name == "Complex Assembly"
        assert len(job_type.task_templates) == 2
        assert job_type.tightness_factor == 1.5

    def test_create_tasks_from_job_type(self):
        """Test creating task instances from templates."""
        templates = [
            TaskTemplate(
                operation_type=1,
                operation_index=0,
                processing_times={"M1": 10.0}
            ),
        ]
        job_type = JobType(name="Test", task_templates=templates)

        tasks = job_type.create_tasks()

        assert len(tasks) == 1
        assert tasks[0].operation_type == 1
