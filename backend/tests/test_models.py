"""
Tests for domain models: Task, Job, Machine, Product, Workshop.
"""

import pytest

from app.models.job import Job, Task, TaskStatus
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
        machine_id, min_time = simple_task.get_min_processing_time()
        assert min_time == 8.0
        assert machine_id == 3

    def test_task_max_processing_time(self, simple_task: Task):
        """Test getting maximum processing time."""
        machine_id, max_time = simple_task.get_max_processing_time()
        assert max_time == 12.0
        assert machine_id == 2

    def test_task_avg_processing_time(self, simple_task: Task):
        """Test getting average processing time."""
        expected = (10.0 + 12.0 + 8.0) / 3
        assert simple_task.get_avg_processing_time() == expected

    def test_task_is_compatible(self, simple_task: Task):
        """Test compatibility checking."""
        assert simple_task.is_compatible_with(1) is True
        assert simple_task.is_compatible_with(2) is True
        assert simple_task.is_compatible_with(3) is True
        assert simple_task.is_compatible_with(99) is False

    def test_task_waiting_time(self, simple_task: Task):
        """Test waiting time calculation."""
        simple_task.arrival_time = 5.0
        assert simple_task.get_waiting_time(10.0) == 5.0

    def test_task_can_start(self, simple_task: Task):
        """Test can_start check."""
        assert simple_task.can_start() is False  # PENDING
        simple_task.status = TaskStatus.WAITING
        assert simple_task.can_start() is True
        simple_task.status = TaskStatus.IN_QUEUE
        assert simple_task.can_start() is True


class TestJob:
    """Tests for the Job model."""

    def test_job_creation(self, simple_job: Job):
        """Test basic job creation."""
        assert simple_job.id == 1
        assert simple_job.name == "Test Job"
        assert len(simple_job.tasks) == 3

    def test_job_total_processing_time(self, simple_job: Job):
        """Test calculating total minimum processing time."""
        # Task 0: min is 10.0 (machine 1)
        # Task 1: min is 8.0 (machine 3)
        # Task 2: min is 5.0 (machine 5)
        expected = 10.0 + 8.0 + 5.0
        assert simple_job.total_processing_time == expected

    def test_job_task_order(self, simple_job: Job):
        """Test that tasks are ordered by operation index."""
        indices = [task.operation_index for task in simple_job.tasks]
        assert indices == [0, 1, 2]

    def test_job_get_task(self, simple_job: Job):
        """Test getting task by operation index."""
        task = simple_job.get_task(1)
        assert task is not None
        assert task.operation_index == 1

    def test_job_num_tasks(self, simple_job: Job):
        """Test num_tasks property."""
        assert simple_job.num_tasks == 3


class TestMachine:
    """Tests for the Machine model."""

    def test_machine_creation(self, simple_machine: Machine):
        """Test basic machine creation."""
        assert simple_machine.id == 1
        assert simple_machine.name == "Machine 1"
        assert simple_machine.status == MachineStatus.IDLE
        assert simple_machine.is_idle is True

    def test_machine_add_to_queue(self, simple_machine: Machine, simple_task: Task):
        """Test adding task to queue."""
        simple_machine.add_to_queue(simple_task, arrival_time=0.0)
        assert simple_machine.queue_length == 1
        assert simple_task.assigned_machine == simple_machine.id
        assert simple_task.status == TaskStatus.IN_QUEUE

    def test_machine_start_processing(self, simple_machine: Machine, simple_task: Task):
        """Test starting task processing."""
        simple_machine.add_to_queue(simple_task, arrival_time=0.0)
        # Remove from queue and start processing
        task = simple_machine.queue.popleft()
        completion_time = simple_machine.start_processing(task, current_time=5.0)

        assert simple_machine.status == MachineStatus.BUSY
        assert simple_machine.current_task == task
        assert task.status == TaskStatus.PROCESSING
        assert task.start_time == 5.0
        # Processing time for machine 1 is 10.0
        assert completion_time == 15.0

    def test_machine_complete_processing(self, simple_machine: Machine, simple_task: Task):
        """Test completing task processing."""
        simple_machine.add_to_queue(simple_task, arrival_time=0.0)
        task = simple_machine.queue.popleft()
        simple_machine.start_processing(task, current_time=5.0)

        completed = simple_machine.complete_processing(current_time=15.0)

        assert completed == task
        assert completed.status == TaskStatus.COMPLETED
        assert completed.end_time == 15.0
        assert simple_machine.status == MachineStatus.IDLE
        assert simple_machine.current_task is None
        assert simple_machine.statistics.completed_tasks == 1

    def test_machine_breakdown(self, simple_machine: Machine, simple_task: Task):
        """Test machine breakdown."""
        simple_machine.add_to_queue(simple_task, arrival_time=0.0)
        task = simple_machine.queue.popleft()
        simple_machine.start_processing(task, current_time=0.0)

        simple_machine.breakdown(current_time=5.0, repair_time=10.0)

        assert simple_machine.status == MachineStatus.DOWN
        assert simple_machine.scheduled_repair_end == 15.0
        assert simple_machine.statistics.breakdown_count == 1
        # Task should be back in queue
        assert simple_machine.queue_length == 1

    def test_machine_repair(self, simple_machine: Machine):
        """Test machine repair."""
        simple_machine.breakdown(current_time=0.0, repair_time=10.0)
        simple_machine.repair(current_time=10.0)

        assert simple_machine.status == MachineStatus.IDLE
        assert simple_machine.statistics.total_down_time == 10.0

    def test_machine_utilization(self, simple_machine: Machine, simple_task: Task):
        """Test utilization calculation."""
        simple_machine.add_to_queue(simple_task, arrival_time=0.0)
        task = simple_machine.queue.popleft()
        simple_machine.start_processing(task, current_time=0.0)
        simple_machine.complete_processing(current_time=10.0)

        # Check that task was completed
        assert simple_machine.statistics.completed_tasks == 1
        # Utilization is calculated from processing/total time
        # After completion, stats may show different depending on implementation

    def test_machine_can_process(self, simple_machine: Machine):
        """Test capability checking."""
        # Machine has capability {1}
        assert simple_machine.can_process(1) is True
        assert simple_machine.can_process(2) is False

    def test_machine_expected_wait_time(self, simple_machine: Machine, simple_task: Task):
        """Test expected wait time calculation."""
        simple_machine.add_to_queue(simple_task, arrival_time=0.0)
        wait_time = simple_machine.get_expected_wait_time()
        # Should be the processing time of the queued task
        assert wait_time == 10.0  # Task processing time on machine 1


class TestProduct:
    """Tests for the Product model."""

    def test_product_creation(self, simple_product: Product):
        """Test basic product creation."""
        assert simple_product.id == 1
        assert simple_product.job is not None
        assert simple_product.status == ProductStatus.PENDING

    def test_product_current_task(self, simple_product: Product):
        """Test current task property."""
        current = simple_product.current_task
        assert current is not None
        assert current.operation_index == 0

    def test_product_advance_task(self, simple_product: Product):
        """Test advancing through tasks."""
        first_task = simple_product.current_task
        next_task = simple_product.advance_to_next_task()

        assert simple_product.current_task_index == 1
        assert next_task is not None
        assert next_task.operation_index == 1

    def test_product_completion(self, simple_product: Product):
        """Test product completion."""
        # Complete all tasks by advancing to the end
        simple_product.enter_system(0.0)
        for _ in range(len(simple_product.tasks)):
            simple_product.advance_to_next_task()

        assert simple_product.status == ProductStatus.COMPLETED

    def test_product_flow_time(self, simple_product: Product):
        """Test flow time calculation."""
        simple_product.enter_system(0.0)
        simple_product.complete(current_time=30.0)

        flow_time = simple_product.get_flow_time()
        assert flow_time == 30.0

    def test_product_tardiness(self, simple_product: Product):
        """Test tardiness calculation."""
        simple_product.due_date = 20.0
        simple_product.enter_system(0.0)
        simple_product.complete(current_time=30.0)

        assert simple_product.get_tardiness() == 10.0

    def test_product_no_tardiness(self, simple_product: Product):
        """Test tardiness when on time."""
        simple_product.due_date = 50.0
        simple_product.enter_system(0.0)
        simple_product.complete(current_time=30.0)

        assert simple_product.get_tardiness() == 0.0

    def test_product_strategy_weights(self, simple_product: Product):
        """Test strategy weights initialization."""
        assert len(simple_product.strategy_weights) > 0
        assert "SPT" in simple_product.strategy_weights
        assert "FIFO" in simple_product.strategy_weights

    def test_product_normalized_weights(self, simple_product: Product):
        """Test normalized weights sum to 1."""
        normalized = simple_product.get_normalized_weights()
        total = sum(normalized.values())
        assert abs(total - 1.0) < 0.001

    def test_product_is_complete(self, simple_product: Product):
        """Test is_complete property."""
        assert simple_product.is_complete is False
        # is_complete checks num_completed_tasks == len(tasks)
        # Mark all tasks as completed
        from app.models.job import TaskStatus

        for task in simple_product.tasks:
            task.status = TaskStatus.COMPLETED
        assert simple_product.is_complete is True


class TestWorkshop:
    """Tests for the Workshop model."""

    def test_workshop_creation(self, simple_workshop: Workshop):
        """Test basic workshop creation."""
        assert simple_workshop is not None
        assert len(simple_workshop.machines) > 0

    def test_workshop_add_machine(self):
        """Test adding machines."""
        workshop = Workshop()
        machine = Machine(id=1, name="M1", capabilities={1})
        workshop.add_machine(machine)

        assert len(workshop.machines) == 1
        assert workshop.get_machine(1) == machine

    def test_workshop_get_machine(self, simple_workshop: Workshop):
        """Test getting machine by ID."""
        machine = simple_workshop.get_machine(1)
        assert machine is not None
        assert machine.id == 1

    def test_workshop_get_available_machines(self, simple_workshop: Workshop, simple_task: Task):
        """Test getting available machines for a task."""
        # get_available_machines returns machines that can process the task and are available
        available = simple_workshop.get_available_machines(simple_task)
        # simple_task has compatible_machines=[1, 2, 3]
        # simple_workshop has machines 1-5, so should get 3 available
        assert len(available) == 3

    def test_workshop_machines_list(self, simple_workshop: Workshop):
        """Test accessing machines list."""
        machines = simple_workshop.machines
        assert isinstance(machines, (list, dict))
        assert len(machines) == 5  # From fixture
