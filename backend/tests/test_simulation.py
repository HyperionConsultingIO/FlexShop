"""
Tests for the simulation engine: Events, Clock, Statistics, Engine.
"""

import asyncio
from typing import List

import pytest

from app.config import ProductEntryMode, SimulationConfig, SimulationMode
from app.models.job import Job, Task
from app.models.machine import Machine
from app.models.product import Product
from app.models.workshop import Workshop
from app.simulation.clock import SimulationClock, TimeUtils
from app.simulation.engine import (
    SimulationEngine,
    SimulationState,
)
from app.simulation.events import Event, EventQueue, EventType
from app.simulation.statistics import (
    MetricsCollector,
    PerformanceSnapshot,
    SimulationStatistics,
)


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

    def test_time_to_minutes(self):
        """Test converting time units to minutes."""
        assert TimeUtils.time_to_minutes(60.0) == 1.0
        assert TimeUtils.time_to_minutes(120.0) == 2.0

    def test_minutes_to_time(self):
        """Test converting minutes to time units."""
        assert TimeUtils.minutes_to_time(1.0) == 60.0
        assert TimeUtils.minutes_to_time(2.0) == 120.0

    def test_time_to_hours(self):
        """Test converting time units to hours."""
        assert TimeUtils.time_to_hours(3600.0) == 1.0
        assert TimeUtils.time_to_hours(7200.0) == 2.0

    def test_hours_to_time(self):
        """Test converting hours to time units."""
        assert TimeUtils.hours_to_time(1.0) == 3600.0
        assert TimeUtils.hours_to_time(2.0) == 7200.0

    def test_calculate_due_date(self):
        """Test due date calculation."""
        # arrival_time + processing_time * tightness_factor
        due_date = TimeUtils.calculate_due_date(
            arrival_time=0.0, total_processing_time=100.0, tightness_factor=1.5
        )
        assert due_date == 150.0


class TestSimulationStatistics:
    """Tests for simulation statistics."""

    def test_initial_stats(self):
        """Initial statistics should be zero."""
        stats = SimulationStatistics()

        assert stats.total_products_entered == 0
        assert stats.total_products_completed == 0
        assert stats.makespan == 0.0
        assert stats.avg_flow_time == 0.0

    def test_product_entry_tracking(self):
        """Test tracking product entry."""
        stats = SimulationStatistics()
        stats.total_products_entered = 5

        assert stats.total_products_entered == 5

    def test_flow_time_calculation(self):
        """Test average flow time calculation."""
        stats = SimulationStatistics()
        stats.flow_times = [10.0, 15.0, 20.0]

        expected = (10.0 + 15.0 + 20.0) / 3
        assert abs(stats.avg_flow_time - expected) < 0.001

    def test_tardiness_rate_calculation(self):
        """Test tardiness rate calculation."""
        stats = SimulationStatistics()
        stats.total_products_completed = 10
        stats.total_tardy_products = 4

        assert stats.tardiness_rate == 0.4

    def test_machine_utilization(self):
        """Test recording machine utilization."""
        stats = SimulationStatistics()
        stats.update_machine_utilization(machine_id=1, utilization=0.8)
        stats.update_machine_utilization(machine_id=2, utilization=0.6)

        expected_avg = (0.8 + 0.6) / 2
        assert abs(stats.avg_utilization - expected_avg) < 0.001

    def test_to_dict(self):
        """Test converting stats to dictionary."""
        stats = SimulationStatistics()
        stats.total_products_entered = 5
        stats.total_products_completed = 3

        result = stats.to_dict()
        assert "summary" in result
        assert result["summary"]["total_products_completed"] == 3

    def test_take_snapshot(self):
        """Test taking performance snapshot."""
        stats = SimulationStatistics()
        stats.total_products_completed = 5
        stats.makespan = 100.0

        snapshot = stats.take_snapshot(time=100.0)

        assert isinstance(snapshot, PerformanceSnapshot)
        assert snapshot.time == 100.0
        assert snapshot.products_completed == 5

    def test_reset(self):
        """Test resetting statistics."""
        stats = SimulationStatistics()
        stats.total_products_completed = 5
        stats.flow_times = [10.0, 20.0]

        stats.reset()

        assert stats.total_products_completed == 0
        assert len(stats.flow_times) == 0


class TestMetricsCollector:
    """Tests for metrics collection."""

    def test_creation(self):
        """Test creating metrics collector."""
        stats = SimulationStatistics()
        collector = MetricsCollector(stats, snapshot_interval=10.0)

        assert collector.stats == stats
        assert collector.snapshot_interval == 10.0

    def test_should_take_snapshot(self):
        """Test snapshot timing check."""
        stats = SimulationStatistics()
        collector = MetricsCollector(stats, snapshot_interval=10.0)

        # At 0, need 10 time units to pass (0 - 0 < 10)
        assert not collector.should_take_snapshot(5.0)

        # At time 10, should take snapshot
        assert collector.should_take_snapshot(10.0)

        # After taking at 10, shouldn't until 20
        collector.maybe_take_snapshot(10.0)
        assert not collector.should_take_snapshot(15.0)
        assert collector.should_take_snapshot(20.0)

    def test_maybe_take_snapshot(self):
        """Test conditional snapshot taking."""
        stats = SimulationStatistics()
        collector = MetricsCollector(stats, snapshot_interval=10.0)

        # At time 0, interval hasn't passed yet (0 - 0 < 10)
        snapshot = collector.maybe_take_snapshot(0.0)
        assert snapshot is None

        # At time 10, interval has passed
        snapshot = collector.maybe_take_snapshot(10.0)
        assert snapshot is not None

        # Too soon after taking at 10
        snapshot = collector.maybe_take_snapshot(15.0)
        assert snapshot is None

        # Time for next at 20
        snapshot = collector.maybe_take_snapshot(20.0)
        assert snapshot is not None

    def test_get_learning_curve_data(self):
        """Test learning curve data collection."""
        stats = SimulationStatistics()
        collector = MetricsCollector(stats)

        # Take some snapshots
        stats.total_products_completed = 1
        stats.take_snapshot(10.0)
        stats.total_products_completed = 2
        stats.take_snapshot(20.0)

        data = collector.get_learning_curve_data()
        assert "time_points" in data
        assert "metrics" in data
        assert len(data["time_points"]) == 2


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
                capabilities={1},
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
                    id=1,
                    job_id=1,
                    operation_index=0,
                    operation_type=1,
                    compatible_machines=[1, 2],
                    processing_times={1: 10.0, 2: 12.0},
                ),
            ],
        )

    @pytest.fixture
    def engine(self, simple_workshop_setup: Workshop) -> SimulationEngine:
        """Create simulation engine for testing."""
        config = SimulationConfig(
            mode=SimulationMode.FAST,
        )
        return SimulationEngine(simple_workshop_setup, config)

    def test_engine_creation(self, engine: SimulationEngine):
        """Test engine creation."""
        assert engine.state == SimulationState.IDLE
        assert engine.clock.current_time == 0.0

    def test_schedule_products(self, engine: SimulationEngine, simple_job_setup: Job):
        """Test scheduling products for simulation."""
        engine.workshop.job_types[simple_job_setup.id] = simple_job_setup

        engine.schedule_products(
            job_ids=[1, 1, 1],
            entry_mode=ProductEntryMode.ONE_BY_ONE,
        )

        # Should have events scheduled
        assert not engine.event_queue.is_empty()

    def test_step_execution(self, engine: SimulationEngine, simple_job_setup: Job):
        """Test single step execution."""
        engine.workshop.job_types[simple_job_setup.id] = simple_job_setup
        engine.schedule_products(job_ids=[1], entry_mode=ProductEntryMode.ONE_BY_ONE)

        # Execute one step
        event = engine.step()

        assert event is not None
        assert engine.clock.current_time >= 0

    def test_pause_resume(self, engine: SimulationEngine):
        """Test pausing and resuming simulation requests."""
        # pause() sets a request flag, doesn't change state immediately
        engine.pause()
        assert engine._pause_requested is True

        engine.resume()
        assert engine._pause_requested is False

    def test_stop(self, engine: SimulationEngine):
        """Test stopping simulation request."""
        # stop() sets a request flag, doesn't change state immediately
        engine.stop()
        assert engine._stop_requested is True

    def test_reset(self, engine: SimulationEngine, simple_job_setup: Job):
        """Test resetting simulation."""
        engine.workshop.job_types[simple_job_setup.id] = simple_job_setup
        engine.schedule_products(job_ids=[1], entry_mode=ProductEntryMode.ONE_BY_ONE)
        engine.step()

        engine.reset()

        assert engine.state == SimulationState.IDLE
        assert engine.clock.current_time == 0.0
        assert engine.event_queue.is_empty()

    def test_get_snapshot(self, engine: SimulationEngine):
        """Test getting simulation snapshot."""
        snapshot = engine.get_state_snapshot()

        assert "time" in snapshot
        assert "state" in snapshot
        assert "workshop" in snapshot
        assert "machines" in snapshot["workshop"]
        assert "products" in snapshot["workshop"]

    @pytest.mark.asyncio
    async def test_run_simulation(self, engine: SimulationEngine, simple_job_setup: Job):
        """Test running a complete simulation."""
        engine.workshop.job_types[simple_job_setup.id] = simple_job_setup
        engine.schedule_products(job_ids=[1], entry_mode=ProductEntryMode.ONE_BY_ONE)

        result = await engine.run(max_time=100.0)

        assert engine.state == SimulationState.COMPLETED
        assert result is not None

    def test_product_entry_modes(self, engine: SimulationEngine, simple_job_setup: Job):
        """Test different product entry modes."""
        engine.workshop.job_types[simple_job_setup.id] = simple_job_setup

        # One by one mode
        engine.schedule_products(job_ids=[1, 1], entry_mode=ProductEntryMode.ONE_BY_ONE)
        events_count = 0
        while not engine.event_queue.is_empty():
            events_count += 1
            engine.event_queue.pop()
        assert events_count >= 2  # At least one event per product

        # Constant interval mode
        engine.event_queue.clear()
        engine.schedule_products(
            job_ids=[1, 1, 1],
            entry_mode=ProductEntryMode.CONSTANT,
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
            assert times[i] - times[i - 1] == pytest.approx(10.0, rel=0.1)


class TestSimulationConfig:
    """Tests for simulation configuration."""

    def test_default_config(self):
        """Test default configuration."""
        config = SimulationConfig()
        assert config.mode == SimulationMode.REALTIME  # Default is realtime
        assert config.learning is not None

    def test_custom_config(self):
        """Test custom configuration."""
        config = SimulationConfig(
            mode=SimulationMode.FAST,
            realtime_speed=2.0,
            max_time=5000.0,
        )
        assert config.mode == SimulationMode.FAST
        assert config.realtime_speed == 2.0
        assert config.max_time == 5000.0
