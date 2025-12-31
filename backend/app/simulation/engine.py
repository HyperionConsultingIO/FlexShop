"""
Main simulation engine for the Job Shop Scheduling System.

This is the core component that orchestrates the discrete event simulation,
integrating the domain models, strategies, and learning components.
"""

import asyncio
import random
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Optional, Callable, Any, TYPE_CHECKING

from .events import Event, EventType, EventQueue, create_task_complete_event
from .clock import SimulationClock, TimeUtils
from .statistics import SimulationStatistics, MetricsCollector
from ..config import SimulationConfig, ProductEntryMode, SimulationMode
from ..models.workshop import Workshop
from ..models.product import Product, ProductStatus
from ..models.machine import Machine
from ..models.job import Task, TaskStatus
from ..strategies.base import SchedulingContext
from ..strategies.product_strategies import get_product_strategy, PRODUCT_STRATEGIES
from ..strategies.machine_strategies import get_machine_strategy, MACHINE_STRATEGIES
from ..learning.reinforcement import ReinforcementLearner, LearningParameters, PerformanceCalculator
from ..learning.genetic import GeneticOperator, ChromosomeEncoder, InheritanceManager

if TYPE_CHECKING:
    from ..models.job import Job


class SimulationState(Enum):
    """Possible states of the simulation."""
    IDLE = auto()       # Not started
    RUNNING = auto()    # Active simulation
    PAUSED = auto()     # Temporarily paused
    COMPLETED = auto()  # Finished
    ERROR = auto()      # Error occurred


@dataclass
class SimulationResult:
    """Results of a completed simulation."""
    success: bool
    state: SimulationState
    statistics: dict
    error_message: Optional[str] = None
    final_time: float = 0.0
    products_completed: int = 0

    def to_dict(self) -> dict:
        return {
            "success": self.success,
            "state": self.state.name,
            "statistics": self.statistics,
            "error_message": self.error_message,
            "final_time": self.final_time,
            "products_completed": self.products_completed
        }


class SimulationEngine:
    """
    Main discrete event simulation engine.

    Orchestrates the entire simulation including:
    - Event-driven simulation loop
    - Product and machine decision-making
    - Learning algorithm integration
    - Statistics collection
    - Real-time and fast-forward modes

    Usage:
        engine = SimulationEngine(workshop, config)
        engine.schedule_products(products)
        result = await engine.run()
    """

    def __init__(
        self,
        workshop: Workshop,
        config: Optional[SimulationConfig] = None
    ):
        """
        Initialize simulation engine.

        Args:
            workshop: Workshop with machines and job types
            config: Simulation configuration
        """
        self.workshop = workshop
        self.config = config or SimulationConfig()

        # Core simulation components
        self.clock = SimulationClock(
            is_real_time=(self.config.mode == SimulationMode.REALTIME),
            speed_factor=self.config.realtime_speed
        )
        self.event_queue = EventQueue()
        self.statistics = SimulationStatistics()
        self.metrics_collector = MetricsCollector(self.statistics)

        # Learning components
        self.learning_params = LearningParameters(
            forgetting_factor=self.config.learning.forgetting_factor,
            performance_threshold=self.config.learning.performance_threshold,
            reinforcement_signal=self.config.learning.reinforcement_signal
        )
        self.learner = ReinforcementLearner(self.learning_params)

        # Genetic algorithm components
        self.product_encoder = ChromosomeEncoder(list(PRODUCT_STRATEGIES.keys()))
        self.machine_encoder = ChromosomeEncoder(list(MACHINE_STRATEGIES.keys()))
        self.genetic_operator = GeneticOperator(
            self.product_encoder,
            params=None  # Use defaults
        )
        self.inheritance_manager = InheritanceManager(
            self.product_encoder,
            self.genetic_operator
        )

        # State
        self.state = SimulationState.IDLE
        self._stop_requested = False
        self._pause_requested = False

        # Event handlers
        self._event_handlers: dict[EventType, Callable] = {
            EventType.PRODUCT_ARRIVAL: self._handle_product_arrival,
            EventType.TASK_COMPLETE: self._handle_task_complete,
            EventType.MACHINE_IDLE: self._handle_machine_idle,
            EventType.MACHINE_BREAKDOWN: self._handle_machine_breakdown,
            EventType.MACHINE_REPAIR: self._handle_machine_repair,
            EventType.BATCH_ARRIVAL: self._handle_batch_arrival,
            EventType.SIMULATION_END: self._handle_simulation_end,
        }

        # Callbacks for external notifications
        self.on_state_change: Optional[Callable[[SimulationState], None]] = None
        self.on_event_processed: Optional[Callable[[Event], None]] = None
        self.on_statistics_update: Optional[Callable[[dict], None]] = None

    def reset(self) -> None:
        """Reset simulation to initial state."""
        self.workshop.reset()
        self.clock.reset()
        self.event_queue.clear()
        self.statistics.reset()
        self.metrics_collector.reset()
        self.learner.reset_statistics()
        self.genetic_operator.reset_statistics()
        self.inheritance_manager.clear_archive()
        self.state = SimulationState.IDLE
        self._stop_requested = False
        self._pause_requested = False

    def schedule_products(
        self,
        job_ids: list[int],
        entry_mode: Optional[ProductEntryMode] = None,
        **kwargs
    ) -> None:
        """
        Schedule products for entry into the system.

        Args:
            job_ids: List of job type IDs to create products from
            entry_mode: How products should enter (default from config)
            **kwargs: Mode-specific parameters
                - interval: Time between arrivals (CONSTANT mode)
                - batch_size: Products per batch (BATCH mode)
                - lambda_param: Arrival rate for Poisson (RANDOM mode)
        """
        entry_mode = entry_mode or self.config.product_entry_mode

        if entry_mode == ProductEntryMode.ONE_BY_ONE:
            self._schedule_one_by_one(job_ids)
        elif entry_mode == ProductEntryMode.BATCH:
            batch_size = kwargs.get("batch_size", len(job_ids))
            self._schedule_batch(job_ids, batch_size)
        elif entry_mode == ProductEntryMode.CONSTANT:
            interval = kwargs.get("interval", 10.0)
            self._schedule_constant(job_ids, interval)
        elif entry_mode == ProductEntryMode.RANDOM:
            lambda_param = kwargs.get("lambda_param", 0.1)
            self._schedule_random(job_ids, lambda_param)

    def _schedule_one_by_one(self, job_ids: list[int]) -> None:
        """Schedule products to arrive one at a time at start."""
        time = 0.0
        for job_id in job_ids:
            product = self.workshop.create_product(job_id)
            self.event_queue.push(Event(
                time=time,
                event_type=EventType.PRODUCT_ARRIVAL,
                entity_id=product.id,
                data={"job_id": job_id}
            ))
            time += 0.01  # Small offset to maintain order

    def _schedule_batch(self, job_ids: list[int], batch_size: int) -> None:
        """Schedule products in batches."""
        time = 0.0
        for i in range(0, len(job_ids), batch_size):
            batch = job_ids[i:i + batch_size]
            self.event_queue.push(Event(
                time=time,
                event_type=EventType.BATCH_ARRIVAL,
                data={"job_ids": batch}
            ))
            time += 10.0  # Time between batches

    def _schedule_constant(self, job_ids: list[int], interval: float) -> None:
        """Schedule products at constant intervals."""
        time = 0.0
        for job_id in job_ids:
            product = self.workshop.create_product(job_id)
            self.event_queue.push(Event(
                time=time,
                event_type=EventType.PRODUCT_ARRIVAL,
                entity_id=product.id,
                data={"job_id": job_id}
            ))
            time += interval

    def _schedule_random(self, job_ids: list[int], lambda_param: float) -> None:
        """Schedule products with Poisson arrivals."""
        time = 0.0
        for job_id in job_ids:
            # Exponential inter-arrival times
            time += random.expovariate(lambda_param)
            product = self.workshop.create_product(job_id)
            self.event_queue.push(Event(
                time=time,
                event_type=EventType.PRODUCT_ARRIVAL,
                entity_id=product.id,
                data={"job_id": job_id}
            ))

    async def run(self, max_time: Optional[float] = None) -> SimulationResult:
        """
        Run the simulation.

        Args:
            max_time: Maximum simulation time (None = run until complete)

        Returns:
            SimulationResult with final statistics
        """
        self.state = SimulationState.RUNNING
        self.clock.start()
        self.statistics.simulation_start_time = self.clock.current_time
        self._notify_state_change()

        try:
            while self.event_queue and not self._stop_requested:
                # Handle pause
                if self._pause_requested:
                    self.state = SimulationState.PAUSED
                    self.clock.pause()
                    self._notify_state_change()

                    while self._pause_requested and not self._stop_requested:
                        await asyncio.sleep(0.1)

                    if not self._stop_requested:
                        self.clock.resume()
                        self.state = SimulationState.RUNNING
                        self._notify_state_change()

                # Check max time
                next_event = self.event_queue.peek()
                if max_time and next_event and next_event.time > max_time:
                    break

                # Get and process next event
                event = self.event_queue.pop()

                # Wait for real-time if needed
                if self.clock.is_real_time:
                    await self.clock.wait_for_real_time(event.time)

                # Advance clock
                self.clock.advance_to(event.time)
                self.workshop.advance_time(event.time)

                # Process event
                await self._process_event(event)

                # Collect metrics
                self.metrics_collector.maybe_take_snapshot(self.clock.current_time)

                # Notify
                if self.on_event_processed:
                    self.on_event_processed(event)

            # Simulation complete
            self.clock.stop()
            self.statistics.simulation_end_time = self.clock.current_time
            self.state = SimulationState.COMPLETED
            self._notify_state_change()

            return SimulationResult(
                success=True,
                state=self.state,
                statistics=self.statistics.to_dict(),
                final_time=self.clock.current_time,
                products_completed=self.statistics.total_products_completed
            )

        except Exception as e:
            self.state = SimulationState.ERROR
            self._notify_state_change()
            return SimulationResult(
                success=False,
                state=self.state,
                statistics=self.statistics.to_dict(),
                error_message=str(e),
                final_time=self.clock.current_time,
                products_completed=self.statistics.total_products_completed
            )

    def step(self) -> Optional[Event]:
        """
        Execute a single simulation step.

        Returns:
            The event that was processed, or None if queue empty
        """
        if not self.event_queue:
            return None

        event = self.event_queue.pop()
        self.clock.advance_to(event.time)
        self.workshop.advance_time(event.time)

        # Process synchronously
        asyncio.get_event_loop().run_until_complete(
            self._process_event(event)
        )

        return event

    def pause(self) -> None:
        """Request simulation pause."""
        self._pause_requested = True

    def resume(self) -> None:
        """Resume paused simulation."""
        self._pause_requested = False

    def stop(self) -> None:
        """Request simulation stop."""
        self._stop_requested = True
        self._pause_requested = False

    async def _process_event(self, event: Event) -> None:
        """Process a single event."""
        handler = self._event_handlers.get(event.event_type)
        if handler:
            await handler(event)

    async def _handle_product_arrival(self, event: Event) -> None:
        """Handle product arrival in system."""
        product_id = event.entity_id
        product = self.workshop.products.get(product_id)

        if product is None:
            return

        # Enter product into system
        self.workshop.enter_product(product)
        self.statistics.total_products_entered += 1

        # Initialize product weights if learning enabled
        if self.config.learning.enabled:
            # Try to inherit from successful parent
            inherited = self.inheritance_manager.get_inherited_chromosome(
                product.job.id,
                apply_mutation=True
            )
            if inherited:
                product.strategy_weights = self.product_encoder.decode(inherited)

        # Route first task
        await self._route_product_task(product)

    async def _handle_batch_arrival(self, event: Event) -> None:
        """Handle batch of products arriving."""
        job_ids = event.data.get("job_ids", [])

        for job_id in job_ids:
            product = self.workshop.create_product(job_id)
            # Create individual arrival event
            self.event_queue.push(Event(
                time=event.time,
                event_type=EventType.PRODUCT_ARRIVAL,
                entity_id=product.id,
                data={"job_id": job_id}
            ))

    async def _handle_task_complete(self, event: Event) -> None:
        """Handle task completion on machine."""
        machine_id = event.data.get("machine_id")
        product_id = event.data.get("product_id")

        machine = self.workshop.get_machine(machine_id)
        product = self.workshop.products.get(product_id)

        if machine is None:
            return

        # Complete task on machine
        completed_task = self.workshop.complete_task_on_machine(machine)

        if completed_task and product:
            # Update learning if enabled
            if self.config.learning.enabled:
                await self._update_learning_for_product(product, completed_task)

            # Check if product complete
            if product.is_complete:
                # Record completion in statistics
                self.statistics.record_product_completion(
                    product,
                    self.clock.current_time
                )

                # Archive chromosome for future inheritance
                fitness = self._calculate_product_fitness(product)
                self.inheritance_manager.archive_chromosome(
                    product.job.id,
                    self.product_encoder.encode(product.strategy_weights),
                    fitness
                )
            else:
                # Route next task
                await self._route_product_task(product)

        # Update machine utilization
        self.statistics.update_machine_utilization(
            machine.id,
            machine.statistics.utilization
        )

        # Start next task on machine if available
        await self._process_machine_queue(machine)

    async def _handle_machine_idle(self, event: Event) -> None:
        """Handle machine becoming idle."""
        machine_id = event.entity_id
        machine = self.workshop.get_machine(machine_id)

        if machine:
            await self._process_machine_queue(machine)

    async def _handle_machine_breakdown(self, event: Event) -> None:
        """Handle machine breakdown."""
        machine_id = event.entity_id
        repair_time = event.data.get("repair_time", 10.0)

        self.workshop.trigger_breakdown(machine_id, repair_time)

        # Schedule repair event
        self.event_queue.push(Event(
            time=self.clock.current_time + repair_time,
            event_type=EventType.MACHINE_REPAIR,
            entity_id=machine_id
        ))

    async def _handle_machine_repair(self, event: Event) -> None:
        """Handle machine repair completion."""
        machine_id = event.entity_id
        self.workshop.repair_machine(machine_id)

        machine = self.workshop.get_machine(machine_id)
        if machine:
            await self._process_machine_queue(machine)

    async def _handle_simulation_end(self, event: Event) -> None:
        """Handle simulation end event."""
        self._stop_requested = True

    async def _route_product_task(self, product: Product) -> None:
        """Route product's current task to a machine."""
        task = product.current_task
        if task is None:
            return

        # Get available machines for this task
        available = self.workshop.get_available_machines(task)
        if not available:
            # No machines available, product waits
            product.status = ProductStatus.WAITING
            return

        # Create scheduling context
        context = self._create_scheduling_context()

        # Select machine using product's strategy
        if self.config.learning.enabled:
            # Weighted strategy selection
            strategy_code = self.learner.select_strategy(product.strategy_weights)
            strategy = get_product_strategy(strategy_code)
        else:
            # Default to first strategy
            strategy_code = list(PRODUCT_STRATEGIES.keys())[0]
            strategy = get_product_strategy(strategy_code)

        selected_machine = strategy.select_machine(task, available, context)

        # Record decision
        product.record_decision(
            task_index=product.current_task_index,
            strategy_used=strategy_code,
            machine_selected=selected_machine.id,
            available_machines=[m.id for m in available],
            context=context.__dict__,
            current_time=self.clock.current_time
        )

        # Assign task to machine
        task.arrival_time = self.clock.current_time
        self.workshop.assign_task_to_machine(task, selected_machine)

        # If machine is idle, start processing immediately
        if selected_machine.is_idle:
            await self._start_task_on_machine(selected_machine, task)

    async def _process_machine_queue(self, machine: Machine) -> None:
        """Process machine's queue and start next task if possible."""
        if not machine.is_idle or not machine.queue:
            return

        # Create scheduling context
        context = self._create_scheduling_context()

        # Select task using machine's strategy
        if self.config.learning.enabled:
            strategy_code = self.learner.select_strategy(machine.strategy_weights)
            strategy = get_machine_strategy(strategy_code)
        else:
            strategy_code = "FIFO"
            strategy = get_machine_strategy(strategy_code)

        queue_list = list(machine.queue)
        if not queue_list:
            return

        selected_task = strategy.select_task(machine, queue_list, context)

        # Remove from queue and start
        machine.queue.remove(selected_task)
        await self._start_task_on_machine(machine, selected_task)

    async def _start_task_on_machine(self, machine: Machine, task: Task) -> None:
        """Start a task on a machine."""
        completion_time = self.workshop.start_task_on_machine(machine, task)

        if completion_time:
            # Schedule completion event
            self.event_queue.push(create_task_complete_event(
                time=completion_time,
                task_id=task.id,
                machine_id=machine.id,
                product_id=task.job_id
            ))

            # Record queue time statistics
            if task.arrival_time is not None:
                queue_time = self.clock.current_time - task.arrival_time
                self.statistics.record_queue_time(machine.id, queue_time)

    async def _update_learning_for_product(
        self,
        product: Product,
        completed_task: Task
    ) -> None:
        """Update learning after task completion."""
        # Calculate performance for this task
        performance = self._calculate_task_performance(product, completed_task)

        # Get last decision
        if product.decision_memory:
            last_decision = product.decision_memory[-1]
            last_decision.performance_result = performance

            # Update strategy weights
            product.strategy_weights = self.learner.update_weights(
                product.strategy_weights,
                last_decision.strategy_used,
                performance
            )

            # Apply forgetting
            product.strategy_weights = self.learner.apply_forgetting(
                product.strategy_weights
            )

            # Record statistics
            self.statistics.record_strategy_use(
                last_decision.strategy_used,
                is_product_strategy=True,
                performance=performance,
                threshold=self.learning_params.performance_threshold
            )

            # Record weight snapshot periodically
            if len(product.decision_memory) % 10 == 0:
                self.statistics.record_weight_snapshot(product.strategy_weights)

            self.statistics.learning_updates += 1

    def _calculate_task_performance(
        self,
        product: Product,
        task: Task
    ) -> float:
        """Calculate performance for a completed task."""
        if task.start_time is None or task.end_time is None:
            return 0.5

        # Queue time performance
        queue_time = task.start_time - (task.arrival_time or task.start_time)
        processing_time = task.end_time - task.start_time
        queue_perf = PerformanceCalculator.calculate_queue_performance(
            queue_time, processing_time
        )

        # Due date performance (if applicable)
        tardiness_perf = PerformanceCalculator.calculate_tardiness_performance(
            task.end_time,
            product.due_date
        )

        # Composite
        return PerformanceCalculator.calculate_composite_performance(
            queue_perf=queue_perf,
            tardiness_perf=tardiness_perf,
            weights={"queue": 0.6, "tardiness": 0.4, "flow_time": 0, "utilization": 0}
        )

    def _calculate_product_fitness(self, product: Product) -> float:
        """Calculate fitness of a completed product for genetic inheritance."""
        flow_time = product.get_flow_time() or 0
        tardiness = product.get_tardiness()

        # Estimate expected flow time
        expected = sum(t.get_avg_processing_time() for t in product.tasks) * 2

        flow_perf = PerformanceCalculator.calculate_flow_time_performance(
            flow_time, expected
        )
        tard_perf = PerformanceCalculator.calculate_tardiness_performance(
            product.exit_time or 0,
            product.due_date
        )

        return 0.6 * flow_perf + 0.4 * tard_perf

    def _create_scheduling_context(self) -> SchedulingContext:
        """Create scheduling context for decision-making."""
        context = SchedulingContext(
            current_time=self.clock.current_time,
            all_machines=self.workshop.machines,
            all_products=self.workshop.products,
            pending_products_count=len(self.workshop.pending_products),
            completed_products_count=len(self.workshop.completed_products)
        )
        context.calculate_metrics()
        return context

    def _notify_state_change(self) -> None:
        """Notify listeners of state change."""
        if self.on_state_change:
            self.on_state_change(self.state)

    def get_state_snapshot(self) -> dict:
        """Get current simulation state for API/frontend."""
        return {
            "state": self.state.name,
            "time": self.clock.current_time,
            "clock": self.clock.to_dict(),
            "workshop": self.workshop.get_state_snapshot(),
            "statistics": self.statistics.to_dict(),
            "events_pending": len(self.event_queue),
            "learning": {
                "enabled": self.config.learning.enabled,
                "updates": self.statistics.learning_updates,
                "learner_stats": self.learner.get_statistics()
            }
        }

    def get_gantt_data(self) -> list[dict]:
        """Get data for Gantt chart visualization."""
        return self.workshop.get_gantt_data()


def create_simulation(
    workshop: Workshop,
    mode: SimulationMode = SimulationMode.FAST,
    learning_enabled: bool = True,
    **kwargs
) -> SimulationEngine:
    """
    Factory function to create a configured simulation engine.

    Args:
        workshop: Workshop instance
        mode: Simulation mode
        learning_enabled: Whether to enable learning
        **kwargs: Additional configuration options

    Returns:
        Configured SimulationEngine
    """
    from ..config import LearningConfig

    learning_config = LearningConfig(enabled=learning_enabled)

    # Valid SimulationConfig parameters
    valid_params = {'realtime_speed', 'max_time', 'product_entry_mode', 'batch_size', 'arrival_interval'}
    filtered_kwargs = {k: v for k, v in kwargs.items() if k in valid_params}

    config = SimulationConfig(
        mode=mode,
        learning=learning_config,
        **filtered_kwargs
    )

    return SimulationEngine(workshop, config)
