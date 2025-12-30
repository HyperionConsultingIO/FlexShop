"""
Product strategies for machine selection.

These strategies are used by products (EMPs) to decide which machine
to send their current task to when multiple machines are available.

Based on the thesis by Salah Ben Hédi Bousbia (2006).
"""

import random
from typing import TYPE_CHECKING

from .base import ProductStrategy, SchedulingContext, StrategyRegistry

if TYPE_CHECKING:
    from ..models.job import Task
    from ..models.machine import Machine


class ShortestProcessingTime(ProductStrategy):
    """
    Select the machine with the shortest processing time for this task.

    This strategy minimizes the actual processing time without
    considering queue delays.
    """
    name = "Shortest Processing Time"
    code = "SPT"
    description = "Choose the machine that processes this task fastest"

    def calculate_score(
        self,
        task: "Task",
        machine: "Machine",
        context: SchedulingContext
    ) -> float:
        """
        Score inversely proportional to processing time.
        Lower processing time = higher score.
        """
        processing_time = task.get_processing_time(machine.id)
        if processing_time <= 0:
            return float('inf')
        # Inverse so shorter time = higher score
        return 1.0 / processing_time

    def select_machine(
        self,
        task: "Task",
        available_machines: list["Machine"],
        context: SchedulingContext
    ) -> "Machine":
        """Select machine with shortest processing time."""
        if not available_machines:
            raise ValueError("No available machines")

        return min(
            available_machines,
            key=lambda m: task.get_processing_time(m.id)
        )


class LongestProcessingTime(ProductStrategy):
    """
    Select the machine with the longest processing time for this task.

    This might be useful in scenarios where longer processing
    implies higher quality or when trying to balance load.
    """
    name = "Longest Processing Time"
    code = "LPT"
    description = "Choose the machine that takes longest to process this task"

    def calculate_score(
        self,
        task: "Task",
        machine: "Machine",
        context: SchedulingContext
    ) -> float:
        """
        Score proportional to processing time.
        Longer processing time = higher score.
        """
        return task.get_processing_time(machine.id)

    def select_machine(
        self,
        task: "Task",
        available_machines: list["Machine"],
        context: SchedulingContext
    ) -> "Machine":
        """Select machine with longest processing time."""
        if not available_machines:
            raise ValueError("No available machines")

        return max(
            available_machines,
            key=lambda m: task.get_processing_time(m.id)
        )


class FirstAvailable(ProductStrategy):
    """
    Select the first available (idle) machine.

    If all machines are busy, selects based on machine ID order.
    This represents FIFO behavior for machine selection.
    """
    name = "First Available"
    code = "FIFO"
    description = "Choose the first idle machine, or first in list if all busy"

    def calculate_score(
        self,
        task: "Task",
        machine: "Machine",
        context: SchedulingContext
    ) -> float:
        """
        Score based on availability and machine order.
        Idle machines score higher, then by lower machine ID.
        """
        base_score = 1000.0 if machine.is_idle else 0.0
        # Subtract a small amount based on ID to maintain ordering
        return base_score - (machine.id * 0.01)

    def select_machine(
        self,
        task: "Task",
        available_machines: list["Machine"],
        context: SchedulingContext
    ) -> "Machine":
        """Select first idle machine, or first in list."""
        if not available_machines:
            raise ValueError("No available machines")

        # Prefer idle machines
        idle_machines = [m for m in available_machines if m.is_idle]
        if idle_machines:
            return min(idle_machines, key=lambda m: m.id)

        # Otherwise, first available
        return min(available_machines, key=lambda m: m.id)


class ShortestQueueSize(ProductStrategy):
    """
    Select the machine with the shortest queue.

    This strategy tries to balance load across machines
    by choosing the one with fewer waiting tasks.
    """
    name = "Shortest Queue Size"
    code = "SQS"
    description = "Choose the machine with the fewest tasks in queue"

    def calculate_score(
        self,
        task: "Task",
        machine: "Machine",
        context: SchedulingContext
    ) -> float:
        """
        Score inversely proportional to queue length.
        Shorter queue = higher score.
        """
        queue_length = machine.queue_length
        # Add 1 to avoid division by zero, and include current task if busy
        effective_length = queue_length + (1 if machine.is_busy else 0)
        return 1.0 / (effective_length + 1)

    def select_machine(
        self,
        task: "Task",
        available_machines: list["Machine"],
        context: SchedulingContext
    ) -> "Machine":
        """Select machine with shortest queue."""
        if not available_machines:
            raise ValueError("No available machines")

        def effective_queue(m: "Machine") -> int:
            # Count both queue and current task
            return m.queue_length + (1 if m.is_busy else 0)

        return min(available_machines, key=effective_queue)


class LongestQueueSize(ProductStrategy):
    """
    Select the machine with the longest queue.

    This counter-intuitive strategy might be useful when
    popular machines indicate higher capability or when
    trying to consolidate work.
    """
    name = "Longest Queue Size"
    code = "LQS"
    description = "Choose the machine with the most tasks in queue"

    def calculate_score(
        self,
        task: "Task",
        machine: "Machine",
        context: SchedulingContext
    ) -> float:
        """
        Score proportional to queue length.
        Longer queue = higher score.
        """
        queue_length = machine.queue_length
        effective_length = queue_length + (1 if machine.is_busy else 0)
        return float(effective_length)

    def select_machine(
        self,
        task: "Task",
        available_machines: list["Machine"],
        context: SchedulingContext
    ) -> "Machine":
        """Select machine with longest queue."""
        if not available_machines:
            raise ValueError("No available machines")

        def effective_queue(m: "Machine") -> int:
            return m.queue_length + (1 if m.is_busy else 0)

        return max(available_machines, key=effective_queue)


class ShortestWaitingTime(ProductStrategy):
    """
    Select the machine with the shortest expected waiting time.

    This strategy estimates how long a task will wait before
    processing starts, considering both queue length and
    processing times of queued tasks.
    """
    name = "Shortest Waiting Time"
    code = "SWT"
    description = "Choose the machine with minimum expected wait time"

    def calculate_score(
        self,
        task: "Task",
        machine: "Machine",
        context: SchedulingContext
    ) -> float:
        """
        Score inversely proportional to expected wait time.
        Shorter wait = higher score.
        """
        wait_time = machine.get_expected_wait_time()
        if wait_time <= 0:
            return float('inf')  # Idle machine = best score
        return 1.0 / wait_time

    def select_machine(
        self,
        task: "Task",
        available_machines: list["Machine"],
        context: SchedulingContext
    ) -> "Machine":
        """Select machine with shortest expected wait."""
        if not available_machines:
            raise ValueError("No available machines")

        return min(
            available_machines,
            key=lambda m: m.get_expected_wait_time()
        )


class LongestWaitingTime(ProductStrategy):
    """
    Select the machine with the longest expected waiting time.

    This strategy might be used to keep busy machines even busier,
    potentially for thermal efficiency or to avoid switching costs.
    """
    name = "Longest Waiting Time"
    code = "LWT"
    description = "Choose the machine with maximum expected wait time"

    def calculate_score(
        self,
        task: "Task",
        machine: "Machine",
        context: SchedulingContext
    ) -> float:
        """
        Score proportional to expected wait time.
        Longer wait = higher score.
        """
        return machine.get_expected_wait_time()

    def select_machine(
        self,
        task: "Task",
        available_machines: list["Machine"],
        context: SchedulingContext
    ) -> "Machine":
        """Select machine with longest expected wait."""
        if not available_machines:
            raise ValueError("No available machines")

        return max(
            available_machines,
            key=lambda m: m.get_expected_wait_time()
        )


class RandomMachine(ProductStrategy):
    """
    Select a random machine from available options.

    This strategy provides a baseline for comparison and
    adds exploration in the learning process.
    """
    name = "Random"
    code = "RND"
    description = "Choose a random machine from available options"

    def calculate_score(
        self,
        task: "Task",
        machine: "Machine",
        context: SchedulingContext
    ) -> float:
        """
        Random score for each machine.
        """
        return random.random()

    def select_machine(
        self,
        task: "Task",
        available_machines: list["Machine"],
        context: SchedulingContext
    ) -> "Machine":
        """Select a random machine."""
        if not available_machines:
            raise ValueError("No available machines")

        return random.choice(available_machines)


class MinimumCompletionTime(ProductStrategy):
    """
    Select machine that minimizes expected completion time.

    This combines processing time and waiting time to estimate
    when the task would actually complete.
    """
    name = "Minimum Completion Time"
    code = "MCT"
    description = "Choose machine with earliest expected task completion"

    def calculate_score(
        self,
        task: "Task",
        machine: "Machine",
        context: SchedulingContext
    ) -> float:
        """
        Score inversely proportional to expected completion time.
        """
        wait_time = machine.get_expected_wait_time()
        processing_time = task.get_processing_time(machine.id)
        completion_time = wait_time + processing_time

        if completion_time <= 0:
            return float('inf')
        return 1.0 / completion_time

    def select_machine(
        self,
        task: "Task",
        available_machines: list["Machine"],
        context: SchedulingContext
    ) -> "Machine":
        """Select machine with minimum expected completion time."""
        if not available_machines:
            raise ValueError("No available machines")

        def completion_time(m: "Machine") -> float:
            return m.get_expected_wait_time() + task.get_processing_time(m.id)

        return min(available_machines, key=completion_time)


# Dictionary of all product strategies for easy access
PRODUCT_STRATEGIES: dict[str, type[ProductStrategy]] = {
    "SPT": ShortestProcessingTime,
    "LPT": LongestProcessingTime,
    "FIFO": FirstAvailable,
    "SQS": ShortestQueueSize,
    "LQS": LongestQueueSize,
    "SWT": ShortestWaitingTime,
    "LWT": LongestWaitingTime,
    "RND": RandomMachine,
    "MCT": MinimumCompletionTime,
}

# Register all strategies
for code, strategy_class in PRODUCT_STRATEGIES.items():
    StrategyRegistry.register_product_strategy(strategy_class)


def get_product_strategy(code: str) -> ProductStrategy:
    """Get a product strategy instance by code."""
    if code not in PRODUCT_STRATEGIES:
        raise ValueError(f"Unknown product strategy: {code}")
    return PRODUCT_STRATEGIES[code]()


def get_all_product_strategies() -> list[ProductStrategy]:
    """Get instances of all product strategies."""
    return [cls() for cls in PRODUCT_STRATEGIES.values()]


def get_default_product_weights() -> dict[str, float]:
    """Get default equal weights for all product strategies."""
    return {code: 1.0 for code in PRODUCT_STRATEGIES.keys()}
