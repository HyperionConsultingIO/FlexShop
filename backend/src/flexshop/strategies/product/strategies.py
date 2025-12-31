"""
Product Strategy Implementations.

All 9 product strategies from the thesis (Chapter III, Section 4):
- SPT: Shortest Processing Time
- LPT: Longest Processing Time
- FIFO: First In First Out
- SQS: Shortest Queue Size
- LQS: Longest Queue Size
- SWT: Shortest Waiting Time
- LWT: Longest Waiting Time
- MCT: Minimum Completion Time
- RND: Random
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict
import random

from ..base import ProductStrategy

# Import types for type hints
from ...domain.entities.machine import Machine
from ...domain.entities.product import Product
from ...domain.entities.task import Task


@dataclass
class SPT_ProductStrategy(ProductStrategy):
    """
    Shortest Processing Time Strategy.

    Selects the machine with the shortest processing time for the task.
    Minimizes processing time, potentially at cost of queue time.

    From Thesis: "Choisir la ressource qui minimise le temps opératoire"
    """
    code: str = field(default="SPT", init=False)
    name: str = field(default="Shortest Processing Time", init=False)
    description: str = field(
        default="Select machine with shortest processing time for task",
        init=False
    )

    def select_machine(
        self,
        product: Product,
        task: Task,
        available_machines: List[Machine],
        current_time: float
    ) -> Optional[Machine]:
        if not available_machines:
            return None

        return min(
            available_machines,
            key=lambda m: self.calculate_score(product, task, m, current_time)
        )

    def calculate_score(
        self,
        product: Product,
        task: Task,
        machine: Machine,
        current_time: float
    ) -> float:
        # Lower processing time = better (lower score)
        # Invert for selection: we return negative so min() works
        return task.get_processing_time(machine.id)


@dataclass
class LPT_ProductStrategy(ProductStrategy):
    """
    Longest Processing Time Strategy.

    Selects the machine with the longest processing time for the task.
    May be useful for load balancing in certain scenarios.

    From Thesis: "Choisir la ressource qui maximise le temps opératoire"
    """
    code: str = field(default="LPT", init=False)
    name: str = field(default="Longest Processing Time", init=False)
    description: str = field(
        default="Select machine with longest processing time for task",
        init=False
    )

    def select_machine(
        self,
        product: Product,
        task: Task,
        available_machines: List[Machine],
        current_time: float
    ) -> Optional[Machine]:
        if not available_machines:
            return None

        return max(
            available_machines,
            key=lambda m: task.get_processing_time(m.id)
        )

    def calculate_score(
        self,
        product: Product,
        task: Task,
        machine: Machine,
        current_time: float
    ) -> float:
        # Higher processing time = better (higher score)
        return task.get_processing_time(machine.id)


@dataclass
class FIFO_ProductStrategy(ProductStrategy):
    """
    First In First Out Strategy.

    Selects the first available (idle) machine.
    Order based on machine list order.

    From Thesis: "Choisir la première ressource disponible"
    """
    code: str = field(default="FIFO", init=False)
    name: str = field(default="First In First Out", init=False)
    description: str = field(
        default="Select first available machine (by list order)",
        init=False
    )

    def select_machine(
        self,
        product: Product,
        task: Task,
        available_machines: List[Machine],
        current_time: float
    ) -> Optional[Machine]:
        if not available_machines:
            return None

        # Return first in list (assumed to be ordered by availability)
        return available_machines[0]

    def calculate_score(
        self,
        product: Product,
        task: Task,
        machine: Machine,
        current_time: float
    ) -> float:
        # All machines get same base score; selection by order
        return 1.0


@dataclass
class SQS_ProductStrategy(ProductStrategy):
    """
    Shortest Queue Size Strategy.

    Selects the machine with the fewest tasks in its queue.
    Balances load across machines.

    From Thesis: "Choisir la ressource avec la file d'attente la plus courte"
    """
    code: str = field(default="SQS", init=False)
    name: str = field(default="Shortest Queue Size", init=False)
    description: str = field(
        default="Select machine with shortest queue",
        init=False
    )

    def select_machine(
        self,
        product: Product,
        task: Task,
        available_machines: List[Machine],
        current_time: float
    ) -> Optional[Machine]:
        if not available_machines:
            return None

        return min(
            available_machines,
            key=lambda m: m.queue_length()
        )

    def calculate_score(
        self,
        product: Product,
        task: Task,
        machine: Machine,
        current_time: float
    ) -> float:
        # Lower queue = better (lower score for min)
        return machine.queue_length()


@dataclass
class LQS_ProductStrategy(ProductStrategy):
    """
    Longest Queue Size Strategy.

    Selects the machine with the most tasks in its queue.
    Counter-intuitive but can help maintain momentum on busy machines.

    From Thesis: "Choisir la ressource avec la file d'attente la plus longue"
    """
    code: str = field(default="LQS", init=False)
    name: str = field(default="Longest Queue Size", init=False)
    description: str = field(
        default="Select machine with longest queue",
        init=False
    )

    def select_machine(
        self,
        product: Product,
        task: Task,
        available_machines: List[Machine],
        current_time: float
    ) -> Optional[Machine]:
        if not available_machines:
            return None

        return max(
            available_machines,
            key=lambda m: m.queue_length()
        )

    def calculate_score(
        self,
        product: Product,
        task: Task,
        machine: Machine,
        current_time: float
    ) -> float:
        # Higher queue = better (higher score for max)
        return machine.queue_length()


@dataclass
class SWT_ProductStrategy(ProductStrategy):
    """
    Shortest Waiting Time Strategy.

    Selects the machine with the shortest expected waiting time.
    Accounts for both queue length and processing times.

    From Thesis: "Choisir la ressource qui minimise le temps d'attente"
    """
    code: str = field(default="SWT", init=False)
    name: str = field(default="Shortest Waiting Time", init=False)
    description: str = field(
        default="Select machine with minimum expected waiting time",
        init=False
    )

    def select_machine(
        self,
        product: Product,
        task: Task,
        available_machines: List[Machine],
        current_time: float
    ) -> Optional[Machine]:
        if not available_machines:
            return None

        return min(
            available_machines,
            key=lambda m: m.expected_waiting_time()
        )

    def calculate_score(
        self,
        product: Product,
        task: Task,
        machine: Machine,
        current_time: float
    ) -> float:
        # Lower waiting time = better
        return machine.expected_waiting_time()


@dataclass
class LWT_ProductStrategy(ProductStrategy):
    """
    Longest Waiting Time Strategy.

    Selects the machine with the longest expected waiting time.
    Can help distribute load in certain scenarios.

    From Thesis: "Choisir la ressource qui maximise le temps d'attente"
    """
    code: str = field(default="LWT", init=False)
    name: str = field(default="Longest Waiting Time", init=False)
    description: str = field(
        default="Select machine with maximum expected waiting time",
        init=False
    )

    def select_machine(
        self,
        product: Product,
        task: Task,
        available_machines: List[Machine],
        current_time: float
    ) -> Optional[Machine]:
        if not available_machines:
            return None

        return max(
            available_machines,
            key=lambda m: m.expected_waiting_time()
        )

    def calculate_score(
        self,
        product: Product,
        task: Task,
        machine: Machine,
        current_time: float
    ) -> float:
        # Higher waiting time = higher score
        return machine.expected_waiting_time()


@dataclass
class MCT_ProductStrategy(ProductStrategy):
    """
    Minimum Completion Time Strategy.

    Selects the machine that will complete the task earliest.
    Considers both waiting time and processing time.

    From Thesis: "Choisir la ressource qui minimise le temps de fin"
    Completion = current_time + waiting_time + processing_time
    """
    code: str = field(default="MCT", init=False)
    name: str = field(default="Minimum Completion Time", init=False)
    description: str = field(
        default="Select machine with earliest expected completion",
        init=False
    )

    def select_machine(
        self,
        product: Product,
        task: Task,
        available_machines: List[Machine],
        current_time: float
    ) -> Optional[Machine]:
        if not available_machines:
            return None

        return min(
            available_machines,
            key=lambda m: self._completion_time(task, m, current_time)
        )

    def _completion_time(
        self,
        task: Task,
        machine: Machine,
        current_time: float
    ) -> float:
        """Calculate expected completion time."""
        waiting = machine.expected_waiting_time()
        processing = task.get_processing_time(machine.id)
        return current_time + waiting + processing

    def calculate_score(
        self,
        product: Product,
        task: Task,
        machine: Machine,
        current_time: float
    ) -> float:
        # Lower completion time = better
        return self._completion_time(task, machine, current_time)


@dataclass
class RND_ProductStrategy(ProductStrategy):
    """
    Random Strategy.

    Selects a random machine from available options.
    Baseline for comparison with other strategies.

    From Thesis: "Choisir une ressource au hasard"
    """
    code: str = field(default="RND", init=False)
    name: str = field(default="Random", init=False)
    description: str = field(
        default="Select a random machine",
        init=False
    )
    _rng: random.Random = field(default_factory=random.Random, repr=False)

    def select_machine(
        self,
        product: Product,
        task: Task,
        available_machines: List[Machine],
        current_time: float
    ) -> Optional[Machine]:
        if not available_machines:
            return None

        return self._rng.choice(available_machines)

    def calculate_score(
        self,
        product: Product,
        task: Task,
        machine: Machine,
        current_time: float
    ) -> float:
        # Random score
        return self._rng.random()


# Registry of all product strategies
PRODUCT_STRATEGIES: Dict[str, ProductStrategy] = {
    "SPT": SPT_ProductStrategy(),
    "LPT": LPT_ProductStrategy(),
    "FIFO": FIFO_ProductStrategy(),
    "SQS": SQS_ProductStrategy(),
    "LQS": LQS_ProductStrategy(),
    "SWT": SWT_ProductStrategy(),
    "LWT": LWT_ProductStrategy(),
    "MCT": MCT_ProductStrategy(),
    "RND": RND_ProductStrategy()
}


def get_product_strategy(code: str) -> Optional[ProductStrategy]:
    """Get a product strategy by code."""
    return PRODUCT_STRATEGIES.get(code.upper())
