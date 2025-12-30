"""
Tests for the simulation engine: Events, Clock, Statistics, Engine.
"""

import pytest
import asyncio
from typing import List
from app.simulation.events import Event, EventType, EventQueue
from app.simulation.clock import SimulationClock, TimeUtils
from app.simulation.statistics import (
    SimulationStatistics,
    MetricsCollector,
    PerformanceSnapshot,
)
from app.simulation.engine import (
    SimulationEngine,
    SimulationState,
    SimulationConfig,
)
from app.models.workshop import Workshop
from app.models.machine import Machine
from app.models.job import Job, Task, OperationType


class TestEvent:
    """Tests for simulation events."""

    def test_event_creation(self):
        """Test creating an event."""
        event = Event(
            time=10.0,
            event_type=EventType.PRODUCT_ARRIVAL,
            entity_id=1,
            data={"product_id": 1},
        )

        assert event.time == 10.0
        assert event.event_type == EventType.PRODUCT_ARRIVAL
        assert event.entity_id == 1
        assert event.data["product_id"] == 1

    def test_event_comparison(self):
        """Events should compare by time."""
        event1 = Event(time=5.0, event_type=EventType.TASK_START, entity_id=1)
        event2 = Event(time=10.0, event_type=EventType.TASK_START, entity_id=2)

        assert event1 < event2

    def test_event_types(self):
        """All expected event types should exist."""
        expected_types = [
            "PRODUCT_ARRIVAL",
            "PRODUCT_DEPARTURE",
            "TASK_START",
            "TASK_COMPLETE",
            "MACHINE_BREAKDOWN",
            "MACHINE_REPAIR",
            "LEARNING_UPDATE",
        ]

        for name in expected_types:
            assert hasattr(EventType, name)


class TestEventQueue:
    """Tests for event queue."""

    def test_push_pop_order(self):
        """Events should be popped in time order."""
        queue = EventQueue()

        queue.push(Event(time=10.0, event_type=EventType.TASK_START, entity_id=1))
        queue.push(Event(time=5.0, event_type=EventType.TASK_START, entity_id=2))
        queue.push(Event(time=15.0, event_type=EventType.TASK_START, entity_id=3))

        assert queue.pop().time == 5.0
        assert queue.pop().time == 10.0
        assert queue.pop().time == 15.0

    def test_peek(self):
        """Peek should return next event without removing."""
        queue = EventQueue()
        queue.push(Event(time=10.0, event_type=EventType.TASK_START, entity_id=1))

        peeked = queue.peek()
        assert peeked.time == 10.0
        assert not queue.is_empty()

    def test_is_empty(self):
        """Queue should correctly report empty state."""
        queue = EventQueue()
        assert queue.is_empty()

        queue.push(Event(time=10.0, event_type=EventType.TASK_START, entity_id=1))
        assert not queue.is_empty()

        queue.pop()
        assert queue.is_empty()

    def test_clear(self):
        """Clear should remove all events."""
        queue = EventQueue()
        queue.push(Event(time=10.0, event_type=EventType.TASK_START, entity_id=1))
        queue.push(Event(time=20.0, event_type=EventType.TASK_START, entity_id=2))

        queue.clear()

        assert queue.is_empty()


class TestSimulationClock:
    """Tests for simulation clock."""

    def test_initial_time(self, simulation_clock: SimulationClock):
        """Clock should start at time 0."""
        assert simulation_clock.current_time == 0.0

    def test_advance_to(self, simulation_clock: SimulationClock):
        """Clock should advance to specified time."""
        simulation_clock.advance_to(10.0)
        assert simulation_clock.current_time == 10.0

    def test_advance_by(self, simulation_clock: SimulationClock):
        """Clock should advance by specified delta."""
        simulation_clock.advance_by(5.0)
        assert simulation_clock.current_time == 5.0

        simulation_clock.advance_by(3.0)
        assert simulation_clock.current_time == 8.0

    def test_cannot_go_backwards(self, simulation_clock: SimulationClock):
        """Clock should not go backwards in time."""
        simulation_clock.advance_to(10.0)

        with pytest.raises(ValueError):
            simulation_clock.advance_to(5.0)

    def test_reset(self, simulation_clock: SimulationClock):
        """Clock should reset to 0."""
        simulation_clock.advance_to(10.0)
        simulation_clock.reset()
        assert simulation_clock.current_time == 0.0


class TestTimeUtils:
    """Tests for time utilities."""

    def test_format_time(self):
        """Test time formatting."""
        assert TimeUtils.format_time(0.0) == "0.00"
        assert TimeUtils.format_time(10.5) == "10.50"
        assert TimeUtils.format_time(100.123) == "100.12"

    def test_parse_duration(self):
        """Test parsing duration strings."""
        assert TimeUtils.parse_duration("10") == 10.0
        assert TimeUtils.parse_duration("10.5") == 10.5


class TestSimulationStatistics:
    """Tests for simulation statistics."""

    def test_initial_stats(self):
        """Initial statistics should be zero."""
        stats = SimulationStatistics()
        summary = stats.get_summary()

        assert summary["total_products_entered"] == 0
        assert summary["total_products_completed"] == 0
        assert summary["makespan"] == 0.0

    def test_record_product_entry(self):
        """Test recording product entry."""
        stats = SimulationStatistics()
        stats.record_product_entry(product_id=1, time=0.0)

        summary = stats.get_summary()
        assert summary["total_products_entered"] == 1

    def test_record_product_completion(self):
        """Test recording product completion."""
        stats = SimulationStatistics()
        stats.record_product_entry(product_id=1, time=0.0)
        stats.record_product_completion(
            product_id=1,
            time=20.0,
            flow_time=20.0,
            tardiness=0.0,
        )

        summary = stats.get_summary()
        assert summary["total_products_completed"] == 1
        assert summary["makespan"] == 20.0
        assert summary["avg_flow_time"] == 20.0

    def test_average_calculations(self):
        """Test average flow time calculation."""
        stats = SimulationStatistics()

        # Enter and complete multiple products
        for i, (entry, exit, flow) in enumerate([
            (0.0, 10.0, 10.0),
            (5.0, 20.0, 15.0),
            (10.0, 25.0, 15.0),
        ]):
            stats.record_product_entry(product_id=i, time=entry)
            stats.record_product_completion(
                product_id=i, time=exit, flow_time=flow, tardiness=0.0
            )

        summary = stats.get_summary()
        expected_avg = (10.0 + 15.0 + 15.0) / 3
        assert abs(summary["avg_flow_time"] - expected_avg) < 0.001

    def test_record_machine_stats(self):
        """Test recording machine statistics."""
        stats = SimulationStatistics()
        stats.record_machine_utilization(machine_id=1, utilization=0.8)
        stats.record_machine_utilization(machine_id=2, utilization=0.6)

        summary = stats.get_summary()
        expected_avg = (0.8 + 0.6) / 2
        assert abs(summary["avg_utilization"] - expected_avg) < 0.001

    def test_tardiness_rate(self):
        """Test tardiness rate calculation."""
        stats = SimulationStatistics()

        # 2 tardy, 3 on time
        for i in range(5):
            stats.record_product_entry(product_id=i, time=0.0)
            tardiness = 5.0 if i < 2 else 0.0
            stats.record_product_completion(
                product_id=i, time=20.0, flow_time=20.0, tardiness=tardiness
            )

        summary = stats.get_summary()
        assert summary["tardiness_rate"] == 0.4  # 2/5


class TestMetricsCollector:
    """Tests for metrics collection."""

    def test_collect_snapshot(self):
        """Test collecting performance snapshot."""
        collector = MetricsCollector()

        stats = SimulationStatistics()
        stats.record_product_entry(1, 0.0)
        stats.record_product_completion(1, 10.0, 10.0, 0.0)

        snapshot = collector.collect_snapshot(stats, time=10.0)

        assert isinstance(snapshot, PerformanceSnapshot)
        assert snapshot.time == 10.0
        assert snapshot.completed_products == 1

    def test_snapshot_history(self):
        """Test maintaining snapshot history."""
        collector = MetricsCollector()
        stats = SimulationStatistics()

        # Collect multiple snapshots
        for t in [10.0, 20.0, 30.0]:
            stats.record_product_entry(int(t), 0.0)
            stats.record_product_completion(int(t), t, t, 0.0)
            collector.collect_snapshot(stats, time=t)

        history = collector.get_history()
        assert len(history) == 3


class TestSimulationState:
    """Tests for simulation state."""

    def test_state_transitions(self):
        """Test valid state transitions."""
        state = SimulationState.IDLE

        assert state == SimulationState.IDLE
        # Valid transitions: IDLE -> RUNNING -> PAUSED -> RUNNING -> COMPLETED

    def test_all_states_exist(self):
        """All expected states should exist."""
        expected = ["IDLE", "RUNNING", "PAUSED", "COMPLETED", "ERROR"]
        for name in expected:
            assert hasattr(SimulationState, name)


class TestSimulationEngine:
    """Tests for the simulation engine."""

    @pytest.fixture
    def simple_workshop_setup(self) -> Workshop:
        """Create a simple workshop for engine testing."""
        workshop = Workshop()

        # Add machines
        for i in range(3):
            machine = Machine(
                id=i + 1,
                name=f"M{i + 1}",
                capabilities={OperationType.PROCESSING},
            )
            workshop.add_machine(machine)

        return workshop

    @pytest.fixture
    def simple_job_setup(self) -> Job:
        """Create a simple job for testing."""
        return Job(
            id=1,
            name="Test Job",
            tasks=[
                Task(
                    id=1, job_id=1, operation_index=0,
                    operation_type=OperationType.PROCESSING,
                    compatible_machines=[1, 2],
                    processing_times={1: 10.0, 2: 12.0},
                ),
            ],
        )

    @pytest.fixture
    def engine(self, simple_workshop_setup: Workshop) -> SimulationEngine:
        """Create simulation engine for testing."""
        config = SimulationConfig(
            mode="fast",
            learning_enabled=True,
        )
        return SimulationEngine(simple_workshop_setup, config)

    def test_engine_creation(self, engine: SimulationEngine):
        """Test engine creation."""
        assert engine.state == SimulationState.IDLE
        assert engine.clock.current_time == 0.0

    def test_schedule_products(
        self, engine: SimulationEngine, simple_job_setup: Job
    ):
        """Test scheduling products for simulation."""
        engine.workshop.jobs[simple_job_setup.id] = simple_job_setup

        engine.schedule_products(
            job_ids=[1, 1, 1],
            entry_mode="one_by_one",
        )

        # Should have events scheduled
        assert not engine.event_queue.is_empty()

    def test_step_execution(
        self, engine: SimulationEngine, simple_job_setup: Job
    ):
        """Test single step execution."""
        engine.workshop.jobs[simple_job_setup.id] = simple_job_setup
        engine.schedule_products(job_ids=[1], entry_mode="one_by_one")

        # Execute one step
        event = engine.step()

        assert event is not None
        assert engine.clock.current_time >= 0

    def test_pause_resume(self, engine: SimulationEngine):
        """Test pausing and resuming simulation."""
        engine.pause()
        assert engine.state == SimulationState.PAUSED

        engine.resume()
        assert engine.state == SimulationState.RUNNING

    def test_stop(self, engine: SimulationEngine):
        """Test stopping simulation."""
        engine.stop()
        assert engine.state == SimulationState.COMPLETED

    def test_reset(
        self, engine: SimulationEngine, simple_job_setup: Job
    ):
        """Test resetting simulation."""
        engine.workshop.jobs[simple_job_setup.id] = simple_job_setup
        engine.schedule_products(job_ids=[1], entry_mode="one_by_one")
        engine.step()

        engine.reset()

        assert engine.state == SimulationState.IDLE
        assert engine.clock.current_time == 0.0
        assert engine.event_queue.is_empty()

    def test_get_snapshot(self, engine: SimulationEngine):
        """Test getting simulation snapshot."""
        snapshot = engine.get_snapshot()

        assert "current_time" in snapshot
        assert "state" in snapshot
        assert "machines" in snapshot
        assert "products" in snapshot

    @pytest.mark.asyncio
    async def test_run_simulation(
        self, engine: SimulationEngine, simple_job_setup: Job
    ):
        """Test running a complete simulation."""
        engine.workshop.jobs[simple_job_setup.id] = simple_job_setup
        engine.schedule_products(job_ids=[1], entry_mode="one_by_one")

        result = await engine.run(max_time=100.0)

        assert engine.state == SimulationState.COMPLETED
        assert result is not None

    def test_product_entry_modes(
        self, engine: SimulationEngine, simple_job_setup: Job
    ):
        """Test different product entry modes."""
        engine.workshop.jobs[simple_job_setup.id] = simple_job_setup

        # One by one mode
        engine.schedule_products(job_ids=[1, 1], entry_mode="one_by_one")
        events_count = 0
        while not engine.event_queue.is_empty():
            events_count += 1
            engine.event_queue.pop()
        assert events_count >= 2  # At least one event per product

        # Constant interval mode
        engine.event_queue.clear()
        engine.schedule_products(
            job_ids=[1, 1, 1],
            entry_mode="constant",
            interval=10.0,
        )

        # Should have events at different times
        times = []
        while not engine.event_queue.is_empty():
            event = engine.event_queue.pop()
            if event.event_type == EventType.PRODUCT_ARRIVAL:
                times.append(event.time)

        assert len(times) == 3
        # Check intervals
        for i in range(1, len(times)):
            assert times[i] - times[i-1] == pytest.approx(10.0, rel=0.1)


class TestSimulationConfig:
    """Tests for simulation configuration."""

    def test_default_config(self):
        """Test default configuration."""
        config = SimulationConfig()
        assert config.mode == "fast"
        assert config.learning_enabled is True

    def test_custom_config(self):
        """Test custom configuration."""
        config = SimulationConfig(
            mode="real_time",
            learning_enabled=False,
            speed_multiplier=2.0,
        )
        assert config.mode == "real_time"
        assert config.learning_enabled is False
        assert config.speed_multiplier == 2.0
