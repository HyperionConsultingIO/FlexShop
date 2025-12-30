"""
Base classes for scheduling strategies.

Defines the abstract interfaces for product and machine strategies,
as well as the context object that provides information for decision-making.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Optional, Any

if TYPE_CHECKING:
    from ..models.job import Task
    from ..models.machine import Machine
    from ..models.product import Product


@dataclass
class SchedulingContext:
    """
    Context information available when making scheduling decisions.

    This provides all the information a strategy needs to make a decision,
    without requiring direct access to the workshop object.
    """
    current_time: float
    all_machines: dict[int, "Machine"] = field(default_factory=dict)
    all_products: dict[int, "Product"] = field(default_factory=dict)
    pending_products_count: int = 0
    completed_products_count: int = 0

    # Performance metrics that might influence decisions
    avg_queue_length: float = 0.0
    avg_utilization: float = 0.0
    system_load: float = 0.0  # Products in system / machines

    # Additional context
    extra: dict[str, Any] = field(default_factory=dict)

    def get_machine(self, machine_id: int) -> Optional["Machine"]:
        """Get a machine by ID."""
        return self.all_machines.get(machine_id)

    def get_product(self, product_id: int) -> Optional["Product"]:
        """Get a product by ID."""
        return self.all_products.get(product_id)

    def calculate_metrics(self) -> None:
        """Calculate derived metrics from current state."""
        if self.all_machines:
            queue_lengths = [m.queue_length for m in self.all_machines.values()]
            self.avg_queue_length = sum(queue_lengths) / len(queue_lengths)

            utilizations = [m.statistics.utilization for m in self.all_machines.values()]
            self.avg_utilization = sum(utilizations) / len(utilizations)

            active_products = sum(
                1 for p in self.all_products.values()
                if p.status.value in ("active", "waiting")
            )
            self.system_load = active_products / len(self.all_machines) if self.all_machines else 0


class Strategy(ABC):
    """
    Base class for all scheduling strategies.

    A strategy encapsulates a decision-making rule that can be used
    by either products (for machine selection) or machines (for task selection).
    """
    name: str = "BaseStrategy"
    code: str = "BASE"
    description: str = "Base strategy class"

    def __init__(self):
        pass

    @abstractmethod
    def calculate_score(self, *args, **kwargs) -> float:
        """
        Calculate a score for a candidate option.

        Higher scores indicate more preferred options.
        """
        pass

    def __str__(self) -> str:
        return f"{self.name} ({self.code})"

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}()"


class ProductStrategy(Strategy):
    """
    Strategy for products selecting which machine to use.

    Products (EMPs) use these strategies to decide which machine
    to send their current task to when multiple machines are available.
    """

    @abstractmethod
    def select_machine(
        self,
        task: "Task",
        available_machines: list["Machine"],
        context: SchedulingContext
    ) -> "Machine":
        """
        Select a machine for the given task.

        Args:
            task: The task that needs a machine assignment
            available_machines: List of machines that can process this task
            context: Current system context

        Returns:
            The selected machine
        """
        pass

    @abstractmethod
    def calculate_score(
        self,
        task: "Task",
        machine: "Machine",
        context: SchedulingContext
    ) -> float:
        """
        Calculate a score for assigning task to machine.

        Args:
            task: The task to be assigned
            machine: Candidate machine
            context: Current system context

        Returns:
            Score (higher = more preferred)
        """
        pass

    def rank_machines(
        self,
        task: "Task",
        available_machines: list["Machine"],
        context: SchedulingContext
    ) -> list[tuple["Machine", float]]:
        """
        Rank all available machines by their scores.

        Returns list of (machine, score) tuples sorted by score descending.
        """
        scored = [
            (machine, self.calculate_score(task, machine, context))
            for machine in available_machines
        ]
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored


class MachineStrategy(Strategy):
    """
    Strategy for machines selecting which task to process next.

    Machines (EFTs) use these strategies to decide which task
    from their queue to process when they become available.
    """

    @abstractmethod
    def select_task(
        self,
        machine: "Machine",
        queue: list["Task"],
        context: SchedulingContext
    ) -> "Task":
        """
        Select a task from the machine's queue.

        Args:
            machine: The machine making the selection
            queue: List of tasks waiting in queue
            context: Current system context

        Returns:
            The selected task
        """
        pass

    @abstractmethod
    def calculate_score(
        self,
        task: "Task",
        machine: "Machine",
        context: SchedulingContext
    ) -> float:
        """
        Calculate a score for processing a task.

        Args:
            task: Candidate task
            machine: The machine that will process it
            context: Current system context

        Returns:
            Score (higher = more preferred)
        """
        pass

    def rank_tasks(
        self,
        machine: "Machine",
        queue: list["Task"],
        context: SchedulingContext
    ) -> list[tuple["Task", float]]:
        """
        Rank all tasks in queue by their scores.

        Returns list of (task, score) tuples sorted by score descending.
        """
        scored = [
            (task, self.calculate_score(task, machine, context))
            for task in queue
        ]
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored


class StrategyRegistry:
    """
    Registry for managing available strategies.

    Provides factory methods for creating strategies by name/code.
    """
    _product_strategies: dict[str, type[ProductStrategy]] = {}
    _machine_strategies: dict[str, type[MachineStrategy]] = {}

    @classmethod
    def register_product_strategy(cls, strategy_class: type[ProductStrategy]) -> None:
        """Register a product strategy class."""
        cls._product_strategies[strategy_class.code] = strategy_class

    @classmethod
    def register_machine_strategy(cls, strategy_class: type[MachineStrategy]) -> None:
        """Register a machine strategy class."""
        cls._machine_strategies[strategy_class.code] = strategy_class

    @classmethod
    def get_product_strategy(cls, code: str) -> ProductStrategy:
        """Get a product strategy by code."""
        if code not in cls._product_strategies:
            raise ValueError(f"Unknown product strategy: {code}")
        return cls._product_strategies[code]()

    @classmethod
    def get_machine_strategy(cls, code: str) -> MachineStrategy:
        """Get a machine strategy by code."""
        if code not in cls._machine_strategies:
            raise ValueError(f"Unknown machine strategy: {code}")
        return cls._machine_strategies[code]()

    @classmethod
    def get_all_product_strategies(cls) -> list[ProductStrategy]:
        """Get instances of all registered product strategies."""
        return [s() for s in cls._product_strategies.values()]

    @classmethod
    def get_all_machine_strategies(cls) -> list[MachineStrategy]:
        """Get instances of all registered machine strategies."""
        return [s() for s in cls._machine_strategies.values()]

    @classmethod
    def list_product_strategy_codes(cls) -> list[str]:
        """List all registered product strategy codes."""
        return list(cls._product_strategies.keys())

    @classmethod
    def list_machine_strategy_codes(cls) -> list[str]:
        """List all registered machine strategy codes."""
        return list(cls._machine_strategies.keys())


def weighted_strategy_selection(
    strategies: dict[str, Strategy],
    weights: dict[str, float],
    select_func: callable,
    *args,
    **kwargs
) -> tuple[Any, str]:
    """
    Select using weighted combination of strategies.

    This implements the roulette wheel selection from the thesis,
    where strategies are selected based on their weights.

    Args:
        strategies: Dict of code -> Strategy instance
        weights: Dict of code -> weight
        select_func: Function to call on selected strategy
        *args, **kwargs: Arguments to pass to select_func

    Returns:
        Tuple of (selection result, strategy code used)
    """
    import random

    # Normalize weights
    total_weight = sum(weights.get(code, 0) for code in strategies.keys())
    if total_weight <= 0:
        # Equal selection if no valid weights
        code = random.choice(list(strategies.keys()))
    else:
        # Roulette wheel selection
        r = random.random() * total_weight
        cumulative = 0
        code = list(strategies.keys())[0]  # Default
        for c, strategy in strategies.items():
            cumulative += weights.get(c, 0)
            if cumulative >= r:
                code = c
                break

    # Apply the selected strategy
    result = select_func(strategies[code], *args, **kwargs)
    return result, code


def score_based_selection(
    strategies: dict[str, Strategy],
    weights: dict[str, float],
    score_func: callable,
    candidates: list,
    *args,
    **kwargs
) -> tuple[Any, dict[str, float]]:
    """
    Select candidate using weighted scores from multiple strategies.

    Each strategy scores all candidates, then scores are combined
    using the strategy weights to select the best candidate.

    Args:
        strategies: Dict of code -> Strategy instance
        weights: Dict of code -> weight
        score_func: Function to calculate score (strategy, candidate, *args) -> float
        candidates: List of candidates to score
        *args, **kwargs: Additional arguments for score_func

    Returns:
        Tuple of (best candidate, dict of all scores)
    """
    if not candidates:
        return None, {}

    # Calculate weighted scores for each candidate
    candidate_scores = {i: 0.0 for i in range(len(candidates))}

    for code, strategy in strategies.items():
        weight = weights.get(code, 0)
        if weight <= 0:
            continue

        for i, candidate in enumerate(candidates):
            score = score_func(strategy, candidate, *args, **kwargs)
            candidate_scores[i] += weight * score

    # Select candidate with highest total score
    best_idx = max(candidate_scores.keys(), key=lambda i: candidate_scores[i])
    return candidates[best_idx], candidate_scores
