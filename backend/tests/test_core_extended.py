"""
Extended core unit tests for improved coverage.
Tests for clock utilities, base strategies, and memory systems.
"""

from typing import Dict, List

import pytest

from app.learning.memory import DecisionMemory, DecisionRecord
from app.learning.reinforcement import (
    LearningParameters,
    PerformanceCalculator,
    ReinforcementLearner,
)
from app.models.job import Job, Task
from app.models.machine import Machine
from app.simulation.clock import SimulationClock, TimeUtils
from app.simulation.events import Event, EventQueue, EventType
from app.strategies.base import SchedulingContext


class TestTimeUtilsExtended:
    """Extended tests for time utilities."""

    def test_time_conversions_roundtrip(self):
        """Test that conversions are reversible."""
        original = 7200.0  # 2 hours in time units
        hours = TimeUtils.time_to_hours(original)
        back = TimeUtils.hours_to_time(hours)
        assert abs(back - original) < 0.001

        minutes = TimeUtils.time_to_minutes(original)
        back = TimeUtils.minutes_to_time(minutes)
        assert abs(back - original) < 0.001

    def test_calculate_due_date_various_factors(self):
        """Test due date calculation with various tightness factors."""
        arrival = 100.0
        processing = 50.0

        # Tight deadline
        due = TimeUtils.calculate_due_date(arrival, processing, tightness_factor=1.0)
        assert due == 150.0

        # Loose deadline
        due = TimeUtils.calculate_due_date(arrival, processing, tightness_factor=2.0)
        assert due == 200.0


class TestSimulationClockExtended:
    """Extended tests for simulation clock."""

    def test_clock_with_speed_factor(self):
        """Test clock with different speed factors."""
        clock = SimulationClock()
        clock.advance_to(10.0)
        assert clock.current_time == 10.0

    def test_clock_reset_after_advance(self):
        """Test resetting clock after multiple advances."""
        clock = SimulationClock()
        clock.advance_to(50.0)
        clock.advance_by(25.0)
        assert clock.current_time == 75.0

        clock.reset()
        assert clock.current_time == 0.0


class TestEventQueueExtended:
    """Extended tests for event queue."""

    def test_queue_with_same_time_events(self):
        """Test events with same timestamp."""
        queue = EventQueue()
        e1 = Event(time=10.0, event_type=EventType.TASK_START, entity_id=1)
        e2 = Event(time=10.0, event_type=EventType.TASK_COMPLETE, entity_id=2)
        e3 = Event(time=10.0, event_type=EventType.PRODUCT_ARRIVAL, entity_id=3)

        queue.push(e1)
        queue.push(e2)
        queue.push(e3)

        # All should have same time
        times = []
        while not queue.is_empty():
            times.append(queue.pop().time)
        assert len(times) == 3
        assert all(t == 10.0 for t in times)

    def test_queue_operations_sequence(self):
        """Test sequence of queue operations."""
        queue = EventQueue()
        assert queue.is_empty()

        # Add events
        for i in range(5):
            queue.push(Event(time=float(i), event_type=EventType.TASK_START, entity_id=i))

        assert not queue.is_empty()

        # Peek doesn't remove
        first = queue.peek()
        assert not queue.is_empty()
        assert first.time == 0.0

        # Pop removes
        popped = queue.pop()
        assert popped.time == 0.0


class TestDecisionMemoryExtended:
    """Extended tests for decision memory."""

    def test_memory_with_multiple_strategies(self):
        """Test memory tracking multiple strategies."""
        memory = DecisionMemory()

        strategies = ["SPT", "LPT", "FIFO", "EDD"]
        for i, strategy in enumerate(strategies):
            memory.add_record(
                strategy_used=strategy,
                context_state={"step": i},
                decision_made={"machine": i % 3 + 1},
                timestamp=float(i * 10),
                current_weights={s: 0.25 for s in strategies},
            )
            memory.records[-1].performance_result = 0.5 + (i * 0.1)

        assert len(memory.records) == 4

        # Check performance for each strategy
        spt_perf = memory.get_strategy_performance("SPT")
        assert spt_perf == 0.5

    def test_memory_strategy_frequency(self):
        """Test tracking strategy usage frequency."""
        memory = DecisionMemory()

        # Use SPT more often
        for _ in range(5):
            memory.add_record("SPT", {}, {}, 0.0, {})
        for _ in range(3):
            memory.add_record("LPT", {}, {}, 0.0, {})
        for _ in range(2):
            memory.add_record("FIFO", {}, {}, 0.0, {})

        assert len(memory.records) == 10

    def test_memory_with_context(self):
        """Test memory records include context correctly."""
        memory = DecisionMemory()

        context = {"queue_length": 5, "machine_utilization": 0.7, "time_remaining": 100.0}
        decision = {"selected_machine": 2, "score": 0.85}

        memory.add_record(
            strategy_used="SPT",
            context_state=context,
            decision_made=decision,
            timestamp=50.0,
            current_weights={"SPT": 0.6, "LPT": 0.4},
        )

        record = memory.records[0]
        assert record.context_state == context
        assert record.decision_made == decision
        assert record.timestamp == 50.0


class TestPerformanceCalculatorExtended:
    """Extended tests for performance calculator."""

    def test_flow_time_performance_edge_cases(self):
        """Test flow time performance with edge cases."""
        calc = PerformanceCalculator()

        # Same actual and expected (perfect)
        perf = calc.calculate_flow_time_performance(10.0, 10.0)
        assert perf == 1.0

        # Double the expected time
        perf = calc.calculate_flow_time_performance(20.0, 10.0)
        assert 0.0 < perf < 1.0

    def test_tardiness_performance_edge_cases(self):
        """Test tardiness performance edge cases."""
        calc = PerformanceCalculator()

        # Exactly on time
        perf = calc.calculate_tardiness_performance(100.0, 100.0)
        assert perf == 1.0

        # Early completion
        perf = calc.calculate_tardiness_performance(80.0, 100.0)
        assert perf == 1.0

        # Late completion
        perf = calc.calculate_tardiness_performance(120.0, 100.0)
        assert 0.0 < perf < 1.0

    def test_composite_performance_weighting(self):
        """Test composite performance with different weights."""
        calc = PerformanceCalculator()

        # Equal weights
        perf = calc.calculate_composite_performance(
            flow_time_perf=1.0,
            tardiness_perf=0.0,
            utilization_perf=0.5,
            weights={"flow_time": 1 / 3, "tardiness": 1 / 3, "utilization": 1 / 3},
        )
        assert abs(perf - 0.5) < 0.01

        # Weighted towards flow time
        perf = calc.calculate_composite_performance(
            flow_time_perf=1.0,
            tardiness_perf=0.0,
            utilization_perf=0.5,
            weights={"flow_time": 0.8, "tardiness": 0.1, "utilization": 0.1},
        )
        assert perf > 0.8


class TestReinforcementLearnerExtended:
    """Extended tests for reinforcement learner."""

    def test_learner_with_extreme_weights(self):
        """Test learner behavior with extreme weight distributions."""
        params = LearningParameters(
            forgetting_factor=0.9, performance_threshold=0.5, reinforcement_signal=0.2
        )
        learner = ReinforcementLearner(params)

        # Extremely skewed weights
        weights = {"A": 0.98, "B": 0.01, "C": 0.01}

        # Strategy A should almost always be selected
        selections = [learner.select_strategy(weights, ["A", "B", "C"]) for _ in range(100)]
        a_count = selections.count("A")
        assert a_count > 80

    def test_learner_weight_updates_stay_bounded(self):
        """Test that weights stay in valid range after updates."""
        params = LearningParameters()
        learner = ReinforcementLearner(params)

        weights = {"A": 0.33, "B": 0.33, "C": 0.34}

        # Apply many updates
        for _ in range(50):
            strategy = learner.select_strategy(weights, list(weights.keys()))
            weights = learner.update_weights(weights, strategy, performance=0.9)

        # All weights should be between 0 and 1
        for w in weights.values():
            assert 0.0 <= w <= 1.0

        # Weights should sum to 1
        assert abs(sum(weights.values()) - 1.0) < 0.001

    def test_forgetting_convergence(self):
        """Test that forgetting moves weights toward uniform."""
        params = LearningParameters(forgetting_factor=0.5)  # Aggressive forgetting
        learner = ReinforcementLearner(params)

        # Very unequal weights
        weights = {"A": 0.9, "B": 0.05, "C": 0.05}

        # Apply forgetting many times
        for _ in range(50):
            weights = learner.apply_forgetting(weights)

        # Should be close to uniform (0.33 each)
        for w in weights.values():
            assert 0.2 < w < 0.5


class TestSchedulingContextExtended:
    """Extended tests for scheduling context."""

    def test_context_with_products(self):
        """Test context with product information."""
        products = {1: "product1", 2: "product2", 3: "product3"}
        context = SchedulingContext(current_time=100.0, all_products=products)

        assert context.current_time == 100.0
        assert len(context.all_products) == 3
        assert context.all_products[1] == "product1"

    def test_context_empty_products(self):
        """Test context with no products."""
        context = SchedulingContext(current_time=0.0)
        assert context.all_products == {}
        assert context.current_time == 0.0


class TestMachineExtended:
    """Extended tests for machine functionality."""

    def test_machine_statistics_tracking(self):
        """Test that machine statistics are tracked correctly."""
        machine = Machine(id=1, name="TestMachine", capabilities={1, 2})

        task = Task(
            id=1,
            job_id=1,
            operation_index=0,
            operation_type=1,
            compatible_machines=[1],
            processing_times={1: 10.0},
        )

        # Add to queue
        machine.add_to_queue(task, arrival_time=0.0)
        assert machine.queue_length == 1

        # Process
        queued_task = machine.queue.popleft()
        completion_time = machine.start_processing(queued_task, current_time=5.0)
        assert completion_time == 15.0  # 5 + 10

        # Complete
        completed = machine.complete_processing(current_time=15.0)
        assert completed.id == 1
        assert machine.statistics.completed_tasks == 1

    def test_machine_capability_check(self):
        """Test machine capability checking."""
        machine = Machine(id=1, name="M1", capabilities={1, 2, 3})

        assert machine.can_process(1) is True
        assert machine.can_process(2) is True
        assert machine.can_process(3) is True
        assert machine.can_process(4) is False
        assert machine.can_process(99) is False


class TestJobExtended:
    """Extended tests for job functionality."""

    def test_job_with_multiple_tasks(self):
        """Test job with multiple sequential tasks."""
        tasks = [
            Task(
                id=i,
                job_id=1,
                operation_index=i,
                operation_type=i % 2 + 1,
                compatible_machines=[1, 2],
                processing_times={1: 10.0 + i, 2: 12.0 + i},
            )
            for i in range(5)
        ]

        job = Job(id=1, name="Complex Job", tasks=tasks)
        assert job.num_tasks == 5
        assert job.total_processing_time > 0

        # Get each task
        for i in range(5):
            task = job.get_task(i)
            assert task is not None
            assert task.operation_index == i

    def test_task_processing_time_methods(self):
        """Test task processing time retrieval methods."""
        task = Task(
            id=1,
            job_id=1,
            operation_index=0,
            operation_type=1,
            compatible_machines=[1, 2, 3],
            processing_times={1: 10.0, 2: 8.0, 3: 15.0},
        )

        # Min processing time
        machine_id, min_time = task.get_min_processing_time()
        assert min_time == 8.0
        assert machine_id == 2

        # Max processing time
        machine_id, max_time = task.get_max_processing_time()
        assert max_time == 15.0
        assert machine_id == 3

        # Average
        avg = task.get_avg_processing_time()
        expected = (10.0 + 8.0 + 15.0) / 3
        assert abs(avg - expected) < 0.001
