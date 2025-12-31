"""
Base Strategy Classes.

Defines the abstract interfaces for product and machine strategies.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Optional, TYPE_CHECKING
from uuid import UUID

if TYPE_CHECKING:
    from ..domain.entities import Machine, Product, Task


@dataclass
class Strategy(ABC):
    """
    Abstract base class for all scheduling strategies.

    Strategies are used by entities (products or machines) to make
    scheduling decisions. Each strategy implements a specific heuristic
    or rule from the thesis.

    Attributes:
        code: Short code for the strategy (e.g., "SPT")
        name: Full name of the strategy
        description: Human-readable description
    """
    code: str
    name: str
    description: str

    def __hash__(self):
        return hash(self.code)

    def __eq__(self, other):
        if not isinstance(other, Strategy):
            return False
        return self.code == other.code


@dataclass
class ProductStrategy(Strategy):
    """
    Strategy for product machine selection.

    Products use these strategies to decide which compatible machine
    to choose for their current task.

    From Thesis (Chapter III, Section 4.1):
    Products select machines using weighted combination of strategies.
    """

    @abstractmethod
    def select_machine(
        self,
        product: "Product",
        task: "Task",
        available_machines: List["Machine"],
        current_time: float
    ) -> Optional["Machine"]:
        """
        Select the best machine for a task.

        Args:
            product: Product making the decision
            task: Task to be scheduled
            available_machines: Machines that can process the task
            current_time: Current simulation time

        Returns:
            Selected Machine or None if no valid selection
        """
        pass

    @abstractmethod
    def calculate_score(
        self,
        product: "Product",
        task: "Task",
        machine: "Machine",
        current_time: float
    ) -> float:
        """
        Calculate selection score for a machine.

        Higher score = more preferred.

        Args:
            product: Product making the decision
            task: Task to be scheduled
            machine: Machine to evaluate
            current_time: Current simulation time

        Returns:
            Selection score (higher is better)
        """
        pass


@dataclass
class MachineStrategy(Strategy):
    """
    Strategy for machine task selection.

    Machines use these strategies to decide which task from their
    queue to process next.

    From Thesis (Chapter III, Section 3.1):
    Machines select tasks using weighted combination of strategies.
    """

    @abstractmethod
    def select_task(
        self,
        machine: "Machine",
        queue: List["Task"],
        current_time: float
    ) -> Optional["Task"]:
        """
        Select the next task to process from queue.

        Args:
            machine: Machine making the decision
            queue: Tasks waiting in the machine's queue
            current_time: Current simulation time

        Returns:
            Selected Task or None if queue is empty
        """
        pass

    @abstractmethod
    def calculate_score(
        self,
        machine: "Machine",
        task: "Task",
        current_time: float
    ) -> float:
        """
        Calculate selection score for a task.

        Higher score = more preferred (processed first).

        Args:
            machine: Machine making the decision
            task: Task to evaluate
            current_time: Current simulation time

        Returns:
            Selection score (higher is better)
        """
        pass


class StrategySelector:
    """
    Selects strategies based on learned weights.

    Uses roulette wheel selection to choose a strategy
    proportional to its weight.
    """

    def __init__(self, strategies: List[Strategy], weights: dict[str, float]):
        """
        Initialize selector.

        Args:
            strategies: Available strategies
            weights: Strategy code -> weight mapping
        """
        self.strategies = {s.code: s for s in strategies}
        self.weights = weights

    def select(self, rng=None) -> Strategy:
        """
        Select a strategy using roulette wheel selection.

        Args:
            rng: Random number generator (optional)

        Returns:
            Selected strategy
        """
        import random
        if rng is None:
            rng = random.Random()

        # Normalize weights
        total = sum(self.weights.get(code, 0) for code in self.strategies)
        if total == 0:
            # Uniform selection if all weights are zero
            return rng.choice(list(self.strategies.values()))

        # Roulette wheel selection
        r = rng.random() * total
        cumulative = 0.0

        for code, strategy in self.strategies.items():
            cumulative += self.weights.get(code, 0)
            if r <= cumulative:
                return strategy

        # Fallback
        return list(self.strategies.values())[-1]

    def get_strategy(self, code: str) -> Optional[Strategy]:
        """Get strategy by code."""
        return self.strategies.get(code)
