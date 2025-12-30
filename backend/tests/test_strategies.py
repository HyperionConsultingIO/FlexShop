"""
Tests for scheduling strategies: Product and Machine strategies.
"""

import pytest
from typing import List
from app.models.job import Task, Job, OperationType
from app.models.machine import Machine, MachineStatus
from app.models.product import Product
from app.strategies.base import SchedulingContext
from app.strategies.product_strategies import (
    ShortestProcessingTime as ProductSPT,
    LongestProcessingTime as ProductLPT,
    FirstInFirstOut as ProductFIFO,
    ShortestQueueSize,
    LongestQueueSize,
    ShortestWaitingTime,
    LongestWaitingTime,
    MinimumCompletionTime,
    RandomSelection as ProductRandom,
    get_product_strategy,
)
from app.strategies.machine_strategies import (
    FirstComeFirstServe,
    ShortestProcessingTime as MachineSPT,
    LongestProcessingTime as MachineLPT,
    EarliestDueDate,
    PriorityBased,
    MinimumSlack,
    CriticalRatio,
    LeastWork,
    RandomSelection as MachineRandom,
    get_machine_strategy,
)


class TestProductStrategies:
    """Tests for product (machine selection) strategies."""

    @pytest.fixture
    def task_for_selection(self) -> Task:
        """Task that can run on multiple machines."""
        return Task(
            id=1,
            job_id=1,
            operation_index=0,
            operation_type=OperationType.PROCESSING,
            compatible_machines=[1, 2, 3],
            processing_times={1: 10.0, 2: 8.0, 3: 12.0},
        )

    @pytest.fixture
    def machines_for_selection(self) -> List[Machine]:
        """Machines with different queue states."""
        machines = [
            Machine(id=1, name="M1", capabilities={OperationType.PROCESSING}),
            Machine(id=2, name="M2", capabilities={OperationType.PROCESSING}),
            Machine(id=3, name="M3", capabilities={OperationType.PROCESSING}),
        ]
        # Add different queue lengths
        # M1: 2 tasks in queue
        # M2: 0 tasks in queue
        # M3: 3 tasks in queue
        for _ in range(2):
            dummy = Task(id=100, job_id=100, operation_index=0,
                        operation_type=OperationType.PROCESSING,
                        compatible_machines=[1], processing_times={1: 5.0})
            machines[0].add_to_queue(dummy)
        for _ in range(3):
            dummy = Task(id=100, job_id=100, operation_index=0,
                        operation_type=OperationType.PROCESSING,
                        compatible_machines=[3], processing_times={3: 5.0})
            machines[2].add_to_queue(dummy)
        return machines

    @pytest.fixture
    def context(self) -> SchedulingContext:
        """Create scheduling context."""
        return SchedulingContext(current_time=0.0)

    def test_spt_selects_shortest_time(
        self, task_for_selection: Task, machines_for_selection: List[Machine], context: SchedulingContext
    ):
        """SPT should select machine with shortest processing time."""
        strategy = ProductSPT()
        selected = strategy.select_machine(task_for_selection, machines_for_selection, context)
        # Machine 2 has processing time 8.0 (shortest)
        assert selected.id == 2

    def test_lpt_selects_longest_time(
        self, task_for_selection: Task, machines_for_selection: List[Machine], context: SchedulingContext
    ):
        """LPT should select machine with longest processing time."""
        strategy = ProductLPT()
        selected = strategy.select_machine(task_for_selection, machines_for_selection, context)
        # Machine 3 has processing time 12.0 (longest)
        assert selected.id == 3

    def test_sqs_selects_shortest_queue(
        self, task_for_selection: Task, machines_for_selection: List[Machine], context: SchedulingContext
    ):
        """SQS should select machine with shortest queue."""
        strategy = ShortestQueueSize()
        selected = strategy.select_machine(task_for_selection, machines_for_selection, context)
        # Machine 2 has 0 tasks in queue (shortest)
        assert selected.id == 2

    def test_lqs_selects_longest_queue(
        self, task_for_selection: Task, machines_for_selection: List[Machine], context: SchedulingContext
    ):
        """LQS should select machine with longest queue."""
        strategy = LongestQueueSize()
        selected = strategy.select_machine(task_for_selection, machines_for_selection, context)
        # Machine 3 has 3 tasks in queue (longest)
        assert selected.id == 3

    def test_random_selects_valid_machine(
        self, task_for_selection: Task, machines_for_selection: List[Machine], context: SchedulingContext
    ):
        """Random should select a valid machine."""
        strategy = ProductRandom()
        selected = strategy.select_machine(task_for_selection, machines_for_selection, context)
        assert selected in machines_for_selection

    def test_strategy_scores(
        self, task_for_selection: Task, machines_for_selection: List[Machine], context: SchedulingContext
    ):
        """Test that strategies calculate valid scores."""
        strategy = ProductSPT()
        for machine in machines_for_selection:
            score = strategy.calculate_score(task_for_selection, machine, context)
            assert isinstance(score, float)
            assert score >= 0

    def test_get_product_strategy(self):
        """Test getting strategies by code."""
        assert isinstance(get_product_strategy("SPT"), ProductSPT)
        assert isinstance(get_product_strategy("LPT"), ProductLPT)
        assert isinstance(get_product_strategy("SQS"), ShortestQueueSize)
        assert isinstance(get_product_strategy("RND"), ProductRandom)


class TestMachineStrategies:
    """Tests for machine (task selection) strategies."""

    @pytest.fixture
    def tasks_in_queue(self) -> List[Task]:
        """Tasks with different characteristics."""
        tasks = [
            Task(
                id=1, job_id=1, operation_index=0,
                operation_type=OperationType.PROCESSING,
                compatible_machines=[1], processing_times={1: 10.0},
            ),
            Task(
                id=2, job_id=2, operation_index=0,
                operation_type=OperationType.PROCESSING,
                compatible_machines=[1], processing_times={1: 5.0},
            ),
            Task(
                id=3, job_id=3, operation_index=0,
                operation_type=OperationType.PROCESSING,
                compatible_machines=[1], processing_times={1: 15.0},
            ),
        ]
        # Set arrival times
        tasks[0].arrival_time = 0.0
        tasks[1].arrival_time = 5.0
        tasks[2].arrival_time = 2.0
        return tasks

    @pytest.fixture
    def products_for_tasks(self, tasks_in_queue: List[Task]) -> dict:
        """Products associated with tasks."""
        products = {}
        for i, task in enumerate(tasks_in_queue):
            job = Job(id=task.job_id, name=f"Job {task.job_id}", tasks=[task])
            product = Product(id=task.job_id, job=job, entry_time=task.arrival_time)
            product.due_date = 20.0 + i * 10  # Different due dates
            product.priority = i + 1  # Different priorities
            products[task.id] = product
        return products

    @pytest.fixture
    def machine_for_selection(self, tasks_in_queue: List[Task]) -> Machine:
        """Machine with tasks in queue."""
        machine = Machine(id=1, name="M1", capabilities={OperationType.PROCESSING})
        for task in tasks_in_queue:
            machine.add_to_queue(task)
        return machine

    @pytest.fixture
    def context(self, products_for_tasks: dict) -> SchedulingContext:
        """Context with product information."""
        return SchedulingContext(current_time=10.0, products=products_for_tasks)

    def test_fifo_selects_first_arrival(
        self, machine_for_selection: Machine, context: SchedulingContext
    ):
        """FIFO should select task that arrived first."""
        strategy = FirstComeFirstServe()
        selected = strategy.select_task(machine_for_selection.queue, machine_for_selection, context)
        # Task 1 arrived at time 0.0 (first)
        assert selected.id == 1

    def test_spt_selects_shortest_task(
        self, machine_for_selection: Machine, context: SchedulingContext
    ):
        """SPT should select task with shortest processing time."""
        strategy = MachineSPT()
        selected = strategy.select_task(machine_for_selection.queue, machine_for_selection, context)
        # Task 2 has processing time 5.0 (shortest)
        assert selected.id == 2

    def test_lpt_selects_longest_task(
        self, machine_for_selection: Machine, context: SchedulingContext
    ):
        """LPT should select task with longest processing time."""
        strategy = MachineLPT()
        selected = strategy.select_task(machine_for_selection.queue, machine_for_selection, context)
        # Task 3 has processing time 15.0 (longest)
        assert selected.id == 3

    def test_edd_selects_earliest_due_date(
        self, machine_for_selection: Machine, context: SchedulingContext
    ):
        """EDD should select task with earliest due date."""
        strategy = EarliestDueDate()
        selected = strategy.select_task(machine_for_selection.queue, machine_for_selection, context)
        # Product 1 has due date 20.0 (earliest)
        assert selected.id == 1

    def test_priority_selects_highest_priority(
        self, machine_for_selection: Machine, context: SchedulingContext
    ):
        """Priority should select task with highest priority (lowest number)."""
        strategy = PriorityBased()
        selected = strategy.select_task(machine_for_selection.queue, machine_for_selection, context)
        # Product 1 has priority 1 (highest)
        assert selected.id == 1

    def test_random_selects_valid_task(
        self, machine_for_selection: Machine, context: SchedulingContext
    ):
        """Random should select a valid task from queue."""
        strategy = MachineRandom()
        selected = strategy.select_task(machine_for_selection.queue, machine_for_selection, context)
        assert selected in machine_for_selection.queue

    def test_get_machine_strategy(self):
        """Test getting strategies by code."""
        assert isinstance(get_machine_strategy("FIFO"), FirstComeFirstServe)
        assert isinstance(get_machine_strategy("SPT"), MachineSPT)
        assert isinstance(get_machine_strategy("EDD"), EarliestDueDate)
        assert isinstance(get_machine_strategy("RND"), MachineRandom)


class TestStrategyRegistry:
    """Tests for strategy registry and discovery."""

    def test_all_product_strategies_available(self, product_strategies: List[str]):
        """All product strategies should be accessible."""
        for code in product_strategies:
            strategy = get_product_strategy(code)
            assert strategy is not None
            assert strategy.code == code

    def test_all_machine_strategies_available(self, machine_strategies: List[str]):
        """All machine strategies should be accessible."""
        for code in machine_strategies:
            strategy = get_machine_strategy(code)
            assert strategy is not None
            assert strategy.code == code

    def test_invalid_strategy_raises_error(self):
        """Invalid strategy code should raise error."""
        with pytest.raises(ValueError):
            get_product_strategy("INVALID")
        with pytest.raises(ValueError):
            get_machine_strategy("INVALID")


class TestStrategyContext:
    """Tests for scheduling context."""

    def test_context_creation(self):
        """Test context creation with default values."""
        context = SchedulingContext(current_time=10.0)
        assert context.current_time == 10.0
        assert context.products == {}

    def test_context_with_products(self):
        """Test context with product information."""
        products = {1: "product1", 2: "product2"}
        context = SchedulingContext(current_time=10.0, products=products)
        assert context.products == products
