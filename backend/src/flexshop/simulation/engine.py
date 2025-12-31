"""
Simulation Engine.

Core discrete event simulation engine that orchestrates
the job shop scheduling simulation.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Callable, Any
from uuid import UUID, uuid4
from enum import Enum
import asyncio
import logging
import random

from .clock import SimulationClock
from .event_queue import EventQueue, SimulationEvent, EventType
from ..domain.entities import Workshop, Machine, Product, Task, JobType
from ..domain.entities.machine import MachineState
from ..domain.entities.product import ProductState
from ..domain.entities.task import TaskExecution
from ..domain.events import (
    SimulationStarted, SimulationPaused, SimulationResumed, SimulationCompleted,
    ProductArrived, ProductCompleted, TaskStarted, TaskCompleted,
    MachineIdle, StrategySelected, publish_event
)
from ..strategies import PRODUCT_STRATEGIES, MACHINE_STRATEGIES
from ..strategies.base import StrategySelector
from ..learning.reinforcement import WeightUpdater, LearningConfig, PerformanceEvaluator

logger = logging.getLogger(__name__)


class SimulationMode(Enum):
    """Simulation execution modes."""
    FAST = "fast"           # Run as fast as possible
    REAL_TIME = "real_time" # Sync with wall clock
    STEP = "step"           # Manual step-by-step


class EngineState(Enum):
    """Engine state."""
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    STOPPED = "stopped"
    COMPLETED = "completed"
    ERROR = "error"


@dataclass
class SimulationEngine:
    """
    Discrete Event Simulation Engine for Job Shop Scheduling.

    Orchestrates the simulation by:
    1. Managing the event queue
    2. Processing events in chronological order
    3. Coordinating product and machine decisions
    4. Applying learning updates
    5. Collecting statistics

    Attributes:
        workshop: The workshop being simulated
        clock: Simulation time manager
        event_queue: Priority queue of events
        mode: Simulation execution mode
        learning_enabled: Whether to apply learning updates
    """
    id: UUID = field(default_factory=uuid4)
    name: str = "Simulation"

    # Core components
    workshop: Workshop = field(default_factory=Workshop)
    clock: SimulationClock = field(default_factory=SimulationClock)
    event_queue: EventQueue = field(default_factory=EventQueue)

    # Configuration
    mode: SimulationMode = SimulationMode.FAST
    learning_enabled: bool = True
    max_simulation_time: Optional[float] = None
    max_products: Optional[int] = None

    # Learning components
    weight_updater: WeightUpdater = field(default_factory=WeightUpdater)
    performance_evaluator: PerformanceEvaluator = field(default_factory=PerformanceEvaluator)

    # State
    state: EngineState = EngineState.IDLE
    _stop_requested: bool = field(default=False, repr=False)
    _step_mode: bool = field(default=False, repr=False)

    # Statistics
    events_processed: int = 0
    products_completed: int = 0
    total_flow_time: float = 0.0

    # Callbacks
    _on_event: Optional[Callable[[SimulationEvent], None]] = field(
        default=None, repr=False
    )
    _on_state_change: Optional[Callable[[EngineState], None]] = field(
        default=None, repr=False
    )

    _rng: random.Random = field(default_factory=random.Random, repr=False)

    def set_seed(self, seed: int) -> None:
        """Set random seed for reproducibility."""
        self._rng = random.Random(seed)

    def configure_learning(self, config: LearningConfig) -> None:
        """Configure learning parameters."""
        self.weight_updater = WeightUpdater(config=config)

    # Lifecycle Methods

    def start(self) -> None:
        """Start the simulation."""
        if self.state not in [EngineState.IDLE, EngineState.STOPPED]:
            logger.warning(f"Cannot start from state {self.state}")
            return

        logger.info(f"Starting simulation {self.name}")
        self._stop_requested = False
        self._set_state(EngineState.RUNNING)
        self.clock.start()

        # Emit start event
        publish_event(SimulationStarted(
            simulation_time=self.clock.current_time,
            aggregate_id=self.id,
            simulation_id=self.id,
            simulation_name=self.name,
            mode=self.mode.value,
            num_machines=len(self.workshop.machines),
            num_job_types=len(self.workshop.job_types)
        ))

    def stop(self) -> None:
        """Stop the simulation."""
        logger.info(f"Stopping simulation {self.name}")
        self._stop_requested = True
        self._set_state(EngineState.STOPPED)
        self.clock.stop()

        publish_event(SimulationCompleted(
            simulation_time=self.clock.current_time,
            aggregate_id=self.id,
            simulation_id=self.id,
            total_products=len(self.workshop.products),
            total_time=self.clock.get_elapsed_simulation_time(),
            makespan=self.workshop.makespan()
        ))

    def pause(self) -> None:
        """Pause the simulation."""
        if self.state != EngineState.RUNNING:
            return

        logger.info(f"Pausing simulation {self.name}")
        self._set_state(EngineState.PAUSED)
        self.clock.pause()

        publish_event(SimulationPaused(
            simulation_time=self.clock.current_time,
            aggregate_id=self.id,
            simulation_id=self.id
        ))

    def resume(self) -> None:
        """Resume the simulation."""
        if self.state != EngineState.PAUSED:
            return

        logger.info(f"Resuming simulation {self.name}")
        self._set_state(EngineState.RUNNING)
        self.clock.resume()

        publish_event(SimulationResumed(
            simulation_time=self.clock.current_time,
            aggregate_id=self.id,
            simulation_id=self.id
        ))

    def reset(self) -> None:
        """Reset simulation to initial state."""
        logger.info(f"Resetting simulation {self.name}")
        self.clock.reset()
        self.event_queue.clear()
        self.workshop.products.clear()
        self.workshop._product_by_id.clear()
        self.events_processed = 0
        self.products_completed = 0
        self.total_flow_time = 0.0
        self._stop_requested = False
        self._set_state(EngineState.IDLE)

    def _set_state(self, new_state: EngineState) -> None:
        """Update engine state and notify callbacks."""
        old_state = self.state
        self.state = new_state
        self.workshop.state = new_state.value

        if self._on_state_change and old_state != new_state:
            self._on_state_change(new_state)

    # Event Processing

    async def run(self) -> None:
        """
        Run the simulation until completion or stop.

        Processes events from the queue in chronological order.
        """
        self.start()

        try:
            while self._should_continue():
                if self.state == EngineState.PAUSED:
                    await asyncio.sleep(0.1)
                    continue

                # Get next event
                event = self.event_queue.pop()
                if event is None:
                    if self._has_pending_work():
                        await asyncio.sleep(0.01)
                        continue
                    break

                # Advance clock to event time
                if self.mode == SimulationMode.REAL_TIME:
                    await self.clock.wait_for_real_time(event.time)

                self.clock.advance_to(event.time)
                self.workshop.current_time = event.time

                # Process event
                await self._process_event(event)
                self.events_processed += 1

                # Check termination conditions
                if self._should_terminate():
                    break

                # Step mode: pause after each event
                if self._step_mode:
                    self.pause()
                    self._step_mode = False

        except Exception as e:
            logger.error(f"Simulation error: {e}", exc_info=True)
            self._set_state(EngineState.ERROR)
            raise
        finally:
            if self.state not in [EngineState.ERROR, EngineState.STOPPED]:
                self._set_state(EngineState.COMPLETED)
                self.clock.stop()

    def step(self) -> Optional[SimulationEvent]:
        """
        Process a single event (for step mode).

        Returns:
            Processed event or None if queue is empty
        """
        event = self.event_queue.pop()
        if event is None:
            return None

        self.clock.advance_to(event.time)
        self.workshop.current_time = event.time

        # Process synchronously
        asyncio.get_event_loop().run_until_complete(
            self._process_event(event)
        )
        self.events_processed += 1

        return event

    async def _process_event(self, event: SimulationEvent) -> None:
        """Process a single simulation event."""
        logger.debug(f"Processing {event.event_type.value} at t={event.time:.2f}")

        # Call event callback if present
        if event.callback:
            try:
                result = event.callback(event)
                if asyncio.iscoroutine(result):
                    await result
            except Exception as e:
                logger.error(f"Event callback error: {e}")

        # Notify listener
        if self._on_event:
            try:
                self._on_event(event)
            except Exception as e:
                logger.error(f"Event listener error: {e}")

        # Handle event by type
        handlers = {
            EventType.PRODUCT_ARRIVAL: self._handle_product_arrival,
            EventType.TASK_START: self._handle_task_start,
            EventType.TASK_COMPLETE: self._handle_task_complete,
            EventType.MACHINE_SELECTION: self._handle_machine_selection,
            EventType.TASK_SELECTION: self._handle_task_selection,
            EventType.MACHINE_BREAKDOWN: self._handle_machine_breakdown,
            EventType.MACHINE_RESTORE: self._handle_machine_restore,
        }

        handler = handlers.get(event.event_type)
        if handler:
            await handler(event)

    def _should_continue(self) -> bool:
        """Check if simulation should continue."""
        if self._stop_requested:
            return False
        if self.state == EngineState.ERROR:
            return False
        return True

    def _should_terminate(self) -> bool:
        """Check termination conditions."""
        if self.max_simulation_time and self.clock.current_time >= self.max_simulation_time:
            return True
        if self.max_products and self.products_completed >= self.max_products:
            return True
        return False

    def _has_pending_work(self) -> bool:
        """Check if there's still work to do."""
        # Active products not yet completed
        active = self.workshop.get_active_products()
        return len(active) > 0

    # Event Handlers

    async def _handle_product_arrival(self, event: SimulationEvent) -> None:
        """Handle product arrival event."""
        product_id = event.entity_id
        product = self.workshop.get_product(product_id)
        if not product:
            logger.warning(f"Product {product_id} not found")
            return

        logger.debug(f"Product {product.id} arrived at t={event.time:.2f}")

        # Emit domain event
        publish_event(ProductArrived(
            simulation_time=self.clock.current_time,
            aggregate_id=self.id,
            product_id=product.id,
            job_type_id=product.job_type_id,
            job_type_name=product.job_type_name,
            arrival_time=product.arrival_time,
            due_date=product.due_date,
            priority=product.priority,
            total_tasks=len(product.tasks)
        ))

        # Schedule machine selection for first task
        if product.current_task:
            self._schedule_machine_selection(product)

    async def _handle_machine_selection(self, event: SimulationEvent) -> None:
        """Handle product selecting a machine."""
        product_id = event.entity_id
        product = self.workshop.get_product(product_id)
        if not product or not product.current_task:
            return

        task = product.current_task

        # Get available machines
        available = self.workshop.get_machines_for_task(task)
        if not available:
            logger.warning(f"No machines available for task {task.id}")
            product.state = ProductState.BLOCKED
            return

        # Select strategy using weights
        strategy = self._select_product_strategy(product)

        # Select machine using strategy
        selected = strategy.select_machine(
            product=product,
            task=task,
            available_machines=available,
            current_time=self.clock.current_time
        )

        if not selected:
            selected = self._rng.choice(available)

        logger.debug(
            f"Product {product.id} selected machine {selected.name} "
            f"using {strategy.code}"
        )

        # Record selection
        product.record_strategy_selection(
            strategy_name=strategy.code,
            selected_machine_id=selected.id,
            current_time=self.clock.current_time
        )

        # Emit strategy selected event
        publish_event(StrategySelected(
            simulation_time=self.clock.current_time,
            aggregate_id=self.id,
            entity_type="product",
            entity_id=product.id,
            strategy_name=strategy.code,
            strategy_weights=product.strategy_weights,
            selected_option_id=selected.id
        ))

        # Add task to machine queue
        self._add_task_to_machine(product, task, selected)

    async def _handle_task_selection(self, event: SimulationEvent) -> None:
        """Handle machine selecting a task from queue."""
        machine_id = event.entity_id
        machine = self.workshop.get_machine(machine_id)
        if not machine or not machine.queue:
            return

        # Select strategy using weights
        strategy = self._select_machine_strategy(machine)

        # Select task using strategy
        selected = strategy.select_task(
            machine=machine,
            queue=machine.queue,
            current_time=self.clock.current_time
        )

        if not selected:
            selected = machine.queue[0]

        logger.debug(
            f"Machine {machine.name} selected task {selected.id} "
            f"using {strategy.code}"
        )

        # Record selection
        machine.record_strategy_selection(
            strategy_name=strategy.code,
            selected_task_id=selected.id,
            current_time=self.clock.current_time
        )

        # Start processing
        self._start_task_processing(machine, selected)

    async def _handle_task_start(self, event: SimulationEvent) -> None:
        """Handle task starting on machine."""
        # Task start is handled in _start_task_processing
        pass

    async def _handle_task_complete(self, event: SimulationEvent) -> None:
        """Handle task completion."""
        machine_id = event.data.get("machine_id")
        product_id = event.data.get("product_id")

        machine = self.workshop.get_machine(UUID(machine_id) if isinstance(machine_id, str) else machine_id)
        product = self.workshop.get_product(UUID(product_id) if isinstance(product_id, str) else product_id)

        if not machine or not product:
            return

        # Complete task on machine
        execution = machine.complete_processing(self.clock.current_time)
        if not execution:
            return

        logger.debug(
            f"Task completed on machine {machine.name} for product {product.id}"
        )

        # Emit task completed event
        publish_event(TaskCompleted(
            simulation_time=self.clock.current_time,
            aggregate_id=self.id,
            machine_id=machine.id,
            machine_name=machine.name,
            product_id=product.id,
            task_id=execution.task.id,
            task_index=execution.task.operation_index,
            actual_duration=execution.actual_duration,
            expected_duration=execution.expected_duration,
            is_final_task=product.current_task_index >= len(product.tasks) - 1
        ))

        # Apply learning if enabled
        if self.learning_enabled:
            self._apply_learning_update(product, machine, execution)

        # Advance product to next task
        has_more = product.advance_task(execution)

        if has_more:
            # Schedule next machine selection
            self._schedule_machine_selection(product)
        else:
            # Product completed
            self._handle_product_completed(product)

        # Check if machine has more tasks in queue
        if machine.queue:
            self._schedule_task_selection(machine)
        else:
            machine.state = MachineState.IDLE
            publish_event(MachineIdle(
                simulation_time=self.clock.current_time,
                aggregate_id=self.id,
                machine_id=machine.id,
                machine_name=machine.name,
                idle_since=self.clock.current_time,
                tasks_completed_total=machine.tasks_completed
            ))

    async def _handle_machine_breakdown(self, event: SimulationEvent) -> None:
        """Handle machine breakdown."""
        machine_id = event.entity_id
        machine = self.workshop.get_machine(machine_id)
        if not machine:
            return

        duration = event.data.get("duration", 10.0)
        machine.set_breakdown(self.clock.current_time, duration)

        # Schedule restore
        self.event_queue.schedule(
            time=self.clock.current_time + duration,
            event_type=EventType.MACHINE_RESTORE,
            entity_id=machine_id,
            priority=-1
        )

    async def _handle_machine_restore(self, event: SimulationEvent) -> None:
        """Handle machine restoration."""
        machine_id = event.entity_id
        machine = self.workshop.get_machine(machine_id)
        if not machine:
            return

        machine.restore_from_breakdown(self.clock.current_time)

        # Resume processing if queue not empty
        if machine.queue:
            self._schedule_task_selection(machine)

    # Helper Methods

    def _select_product_strategy(self, product: Product):
        """Select a strategy for product machine selection."""
        selector = StrategySelector(
            strategies=list(PRODUCT_STRATEGIES.values()),
            weights=product.strategy_weights
        )
        return selector.select(self._rng)

    def _select_machine_strategy(self, machine: Machine):
        """Select a strategy for machine task selection."""
        selector = StrategySelector(
            strategies=list(MACHINE_STRATEGIES.values()),
            weights=machine.strategy_weights
        )
        return selector.select(self._rng)

    def _schedule_machine_selection(self, product: Product) -> None:
        """Schedule machine selection event for product."""
        self.event_queue.schedule(
            time=self.clock.current_time,
            event_type=EventType.MACHINE_SELECTION,
            entity_id=product.id,
            priority=1
        )

    def _schedule_task_selection(self, machine: Machine) -> None:
        """Schedule task selection event for machine."""
        self.event_queue.schedule(
            time=self.clock.current_time,
            event_type=EventType.TASK_SELECTION,
            entity_id=machine.id,
            priority=0
        )

    def _add_task_to_machine(
        self,
        product: Product,
        task: Task,
        machine: Machine
    ) -> None:
        """Add task to machine queue or start immediately."""
        product.state = ProductState.IN_QUEUE

        if machine.state == MachineState.IDLE:
            # Start immediately
            self._start_task_processing(machine, task)
        else:
            # Add to queue
            machine.add_to_queue(task)

    def _start_task_processing(self, machine: Machine, task: Task) -> None:
        """Start processing a task on a machine."""
        product = self.workshop.get_product(task.product_id)
        if not product:
            return

        product.state = ProductState.PROCESSING
        execution = machine.start_processing(task, self.clock.current_time)

        # Emit task started event
        publish_event(TaskStarted(
            simulation_time=self.clock.current_time,
            aggregate_id=self.id,
            machine_id=machine.id,
            machine_name=machine.name,
            product_id=product.id,
            task_id=task.id,
            task_index=task.operation_index,
            operation_type=task.operation_type,
            expected_duration=execution.expected_duration
        ))

        # Schedule completion
        completion_time = self.clock.current_time + execution.expected_duration
        self.event_queue.schedule(
            time=completion_time,
            event_type=EventType.TASK_COMPLETE,
            entity_id=task.id,
            data={
                "machine_id": str(machine.id),
                "product_id": str(product.id)
            },
            priority=-1
        )

    def _handle_product_completed(self, product: Product) -> None:
        """Handle product completion."""
        product.complete(self.clock.current_time)
        self.products_completed += 1

        if product.flow_time:
            self.total_flow_time += product.flow_time

        logger.info(
            f"Product {product.id} completed at t={self.clock.current_time:.2f} "
            f"(flow_time={product.flow_time:.2f})"
        )

        # Emit event
        publish_event(ProductCompleted(
            simulation_time=self.clock.current_time,
            aggregate_id=self.id,
            product_id=product.id,
            job_type_name=product.job_type_name,
            arrival_time=product.arrival_time,
            completion_time=product.completion_time,
            due_date=product.due_date,
            flow_time=product.flow_time or 0.0,
            tardiness=product.tardiness,
            tasks_completed=len(product.completed_tasks)
        ))

    def _apply_learning_update(
        self,
        product: Product,
        machine: Machine,
        execution: TaskExecution
    ) -> None:
        """Apply learning update based on task execution."""
        # Evaluate performance
        performance = self.performance_evaluator.evaluate_machine_selection(
            actual_completion_time=execution.end_time or 0,
            expected_completion_time=execution.start_time + execution.expected_duration,
            queue_time=execution.waiting_time,
            processing_time=execution.actual_duration or 0
        )

        # Get last strategy used by product
        if product.strategy_history:
            last_selection = product.strategy_history[-1]
            strategy_name = last_selection["strategy"]

            # Update product weights
            product.strategy_weights = self.weight_updater.update_weights(
                weights=product.strategy_weights,
                selected_strategy=strategy_name,
                performance=performance,
                entity_type="product",
                entity_id=product.id,
                current_time=self.clock.current_time
            )

    # Product Scheduling

    def schedule_product(
        self,
        job_type: JobType,
        arrival_time: Optional[float] = None,
        priority: Optional[int] = None,
        due_date: Optional[float] = None
    ) -> Product:
        """
        Schedule a new product to enter the simulation.

        Args:
            job_type: Type of job for the product
            arrival_time: When product arrives (default: current time)
            priority: Product priority
            due_date: Target completion time

        Returns:
            Created Product
        """
        if arrival_time is None:
            arrival_time = self.clock.current_time

        # Create product
        product = self.workshop.create_product(
            job_type=job_type,
            arrival_time=arrival_time,
            priority=priority,
            due_date=due_date
        )

        # Schedule arrival event
        self.event_queue.schedule(
            time=arrival_time,
            event_type=EventType.PRODUCT_ARRIVAL,
            entity_id=product.id,
            priority=2
        )

        logger.debug(f"Scheduled product {product.id} for arrival at t={arrival_time:.2f}")
        return product

    def schedule_products_batch(
        self,
        job_type: JobType,
        count: int,
        start_time: Optional[float] = None,
        interval: float = 0.0
    ) -> List[Product]:
        """
        Schedule a batch of products.

        Args:
            job_type: Type of job for products
            count: Number of products
            start_time: First arrival time
            interval: Time between arrivals (0 = all at once)

        Returns:
            List of created Products
        """
        if start_time is None:
            start_time = self.clock.current_time

        products = []
        for i in range(count):
            arrival_time = start_time + i * interval
            product = self.schedule_product(job_type, arrival_time)
            products.append(product)

        return products

    # State Access

    def get_state(self) -> dict:
        """Get current simulation state."""
        return {
            "id": str(self.id),
            "name": self.name,
            "state": self.state.value,
            "mode": self.mode.value,
            "clock": self.clock.to_dict(),
            "workshop": self.workshop.to_dict(),
            "events_pending": len(self.event_queue),
            "events_processed": self.events_processed,
            "products_completed": self.products_completed,
            "learning_enabled": self.learning_enabled
        }

    def get_statistics(self) -> dict:
        """Get simulation statistics."""
        return {
            "simulation_time": self.clock.current_time,
            "wall_time": self.clock.get_elapsed_wall_time(),
            "events_processed": self.events_processed,
            "products_completed": self.products_completed,
            "products_active": len(self.workshop.get_active_products()),
            "average_flow_time": (
                self.total_flow_time / self.products_completed
                if self.products_completed > 0 else 0.0
            ),
            "makespan": self.workshop.makespan(),
            "utilization": self.workshop.total_machine_utilization(),
            "throughput": self.workshop.total_throughput(),
            "learning": self.weight_updater.get_statistics()
        }
