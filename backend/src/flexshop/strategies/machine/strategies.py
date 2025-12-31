"""
Machine Strategy Implementations.

All 9 machine strategies from the thesis (Chapter III, Section 3):
- FIFO: First Come First Served
- SPT: Shortest Processing Time
- LPT: Longest Processing Time
- EDD: Earliest Due Date
- PRIORITY: Priority Based
- SLACK: Minimum Slack Time
- CR: Critical Ratio
- LW: Least Work Remaining
- RND: Random
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict
import random

from ..base import MachineStrategy

# Import types for type hints
from ...domain.entities.machine import Machine
from ...domain.entities.task import Task


@dataclass
class FIFO_MachineStrategy(MachineStrategy):
    """
    First Come First Served Strategy.

    Processes tasks in order of arrival.
    Simple and fair, but may not optimize throughput.

    From Thesis: "Traiter les tâches dans l'ordre d'arrivée"
    """
    code: str = field(default="FIFO", init=False)
    name: str = field(default="First Come First Served", init=False)
    description: str = field(
        default="Process tasks in arrival order",
        init=False
    )

    def select_task(
        self,
        machine: Machine,
        queue: List[Task],
        current_time: float
    ) -> Optional[Task]:
        if not queue:
            return None

        # First task in queue (arrived first)
        return queue[0]

    def calculate_score(
        self,
        machine: Machine,
        task: Task,
        current_time: float
    ) -> float:
        # Use operation_index as proxy for arrival order
        # Lower index = arrived earlier = higher priority
        return -task.operation_index


@dataclass
class SPT_MachineStrategy(MachineStrategy):
    """
    Shortest Processing Time Strategy.

    Selects the task with shortest processing time.
    Minimizes average flow time.

    From Thesis: "Traiter la tâche avec le temps opératoire le plus court"
    """
    code: str = field(default="SPT", init=False)
    name: str = field(default="Shortest Processing Time", init=False)
    description: str = field(
        default="Select task with shortest processing time",
        init=False
    )

    def select_task(
        self,
        machine: Machine,
        queue: List[Task],
        current_time: float
    ) -> Optional[Task]:
        if not queue:
            return None

        return min(queue, key=lambda t: t.get_processing_time(machine.id))

    def calculate_score(
        self,
        machine: Machine,
        task: Task,
        current_time: float
    ) -> float:
        # Shorter time = higher priority (lower value for min)
        return task.get_processing_time(machine.id)


@dataclass
class LPT_MachineStrategy(MachineStrategy):
    """
    Longest Processing Time Strategy.

    Selects the task with longest processing time.
    Can help with load balancing by processing big jobs first.

    From Thesis: "Traiter la tâche avec le temps opératoire le plus long"
    """
    code: str = field(default="LPT", init=False)
    name: str = field(default="Longest Processing Time", init=False)
    description: str = field(
        default="Select task with longest processing time",
        init=False
    )

    def select_task(
        self,
        machine: Machine,
        queue: List[Task],
        current_time: float
    ) -> Optional[Task]:
        if not queue:
            return None

        return max(queue, key=lambda t: t.get_processing_time(machine.id))

    def calculate_score(
        self,
        machine: Machine,
        task: Task,
        current_time: float
    ) -> float:
        # Longer time = higher priority
        return task.get_processing_time(machine.id)


@dataclass
class EDD_MachineStrategy(MachineStrategy):
    """
    Earliest Due Date Strategy.

    Selects the task whose product has the earliest due date.
    Minimizes maximum lateness.

    From Thesis: "Traiter la tâche dont le produit a la date due la plus proche"
    """
    code: str = field(default="EDD", init=False)
    name: str = field(default="Earliest Due Date", init=False)
    description: str = field(
        default="Select task with earliest product due date",
        init=False
    )

    def select_task(
        self,
        machine: Machine,
        queue: List[Task],
        current_time: float
    ) -> Optional[Task]:
        if not queue:
            return None

        # Need to access product due dates
        # For now, use task's product_id to look up
        # This requires access to products, which we don't have here
        # Use a placeholder: tasks with lower operation_index have earlier due dates
        return min(queue, key=lambda t: self._get_due_date(t))

    def _get_due_date(self, task: Task) -> float:
        """Get due date for task's product. Placeholder implementation."""
        # In real implementation, would look up product.due_date
        # For now, return infinity if not set
        return getattr(task, '_due_date', float('inf'))

    def calculate_score(
        self,
        machine: Machine,
        task: Task,
        current_time: float
    ) -> float:
        # Earlier due date = higher priority (lower value)
        return self._get_due_date(task)


@dataclass
class PRIORITY_MachineStrategy(MachineStrategy):
    """
    Priority Based Strategy.

    Selects the task with highest priority.
    Allows explicit prioritization of important jobs.

    From Thesis: "Traiter la tâche avec la priorité la plus élevée"
    """
    code: str = field(default="PRIORITY", init=False)
    name: str = field(default="Priority Based", init=False)
    description: str = field(
        default="Select highest priority task",
        init=False
    )

    def select_task(
        self,
        machine: Machine,
        queue: List[Task],
        current_time: float
    ) -> Optional[Task]:
        if not queue:
            return None

        return max(queue, key=lambda t: self._get_priority(t))

    def _get_priority(self, task: Task) -> int:
        """Get priority for task's product."""
        return getattr(task, '_priority', 1)

    def calculate_score(
        self,
        machine: Machine,
        task: Task,
        current_time: float
    ) -> float:
        # Higher priority = higher score
        return self._get_priority(task)


@dataclass
class SLACK_MachineStrategy(MachineStrategy):
    """
    Minimum Slack Time Strategy.

    Selects the task with minimum slack time.
    Slack = due_date - current_time - remaining_processing_time.

    From Thesis: "Traiter la tâche avec le temps de marge minimum"
    """
    code: str = field(default="SLACK", init=False)
    name: str = field(default="Minimum Slack", init=False)
    description: str = field(
        default="Select task with minimum slack time",
        init=False
    )

    def select_task(
        self,
        machine: Machine,
        queue: List[Task],
        current_time: float
    ) -> Optional[Task]:
        if not queue:
            return None

        return min(queue, key=lambda t: self._calculate_slack(t, current_time))

    def _calculate_slack(self, task: Task, current_time: float) -> float:
        """Calculate slack time for task's product."""
        due_date = getattr(task, '_due_date', float('inf'))
        remaining = getattr(task, '_remaining_processing_time', 0.0)
        return due_date - current_time - remaining

    def calculate_score(
        self,
        machine: Machine,
        task: Task,
        current_time: float
    ) -> float:
        # Lower slack = higher priority (urgent)
        return self._calculate_slack(task, current_time)


@dataclass
class CR_MachineStrategy(MachineStrategy):
    """
    Critical Ratio Strategy.

    Selects task with lowest critical ratio.
    CR = (due_date - current_time) / remaining_processing_time.
    CR < 1: Behind schedule (urgent)
    CR = 1: On schedule
    CR > 1: Ahead of schedule

    From Thesis: "Traiter la tâche avec le ratio critique minimum"
    """
    code: str = field(default="CR", init=False)
    name: str = field(default="Critical Ratio", init=False)
    description: str = field(
        default="Select task with lowest critical ratio",
        init=False
    )

    def select_task(
        self,
        machine: Machine,
        queue: List[Task],
        current_time: float
    ) -> Optional[Task]:
        if not queue:
            return None

        return min(queue, key=lambda t: self._calculate_cr(t, current_time))

    def _calculate_cr(self, task: Task, current_time: float) -> float:
        """Calculate critical ratio for task."""
        due_date = getattr(task, '_due_date', float('inf'))
        remaining = getattr(task, '_remaining_processing_time', 1.0)

        if remaining <= 0:
            return float('inf')

        time_remaining = due_date - current_time
        return time_remaining / remaining

    def calculate_score(
        self,
        machine: Machine,
        task: Task,
        current_time: float
    ) -> float:
        # Lower CR = more urgent = higher priority
        return self._calculate_cr(task, current_time)


@dataclass
class LW_MachineStrategy(MachineStrategy):
    """
    Least Work Remaining Strategy.

    Selects the task whose product has least remaining work.
    Helps complete products that are almost done.

    From Thesis: "Traiter la tâche dont le produit a le moins de travail restant"
    """
    code: str = field(default="LW", init=False)
    name: str = field(default="Least Work Remaining", init=False)
    description: str = field(
        default="Select task with least remaining work on product",
        init=False
    )

    def select_task(
        self,
        machine: Machine,
        queue: List[Task],
        current_time: float
    ) -> Optional[Task]:
        if not queue:
            return None

        return min(queue, key=lambda t: self._get_remaining_work(t))

    def _get_remaining_work(self, task: Task) -> float:
        """Get remaining work for task's product."""
        return getattr(task, '_remaining_processing_time', float('inf'))

    def calculate_score(
        self,
        machine: Machine,
        task: Task,
        current_time: float
    ) -> float:
        # Less remaining work = higher priority (lower score for min)
        return self._get_remaining_work(task)


@dataclass
class RND_MachineStrategy(MachineStrategy):
    """
    Random Strategy.

    Selects a random task from the queue.
    Baseline for comparison with other strategies.

    From Thesis: "Choisir une tâche au hasard"
    """
    code: str = field(default="RND", init=False)
    name: str = field(default="Random", init=False)
    description: str = field(
        default="Select a random task",
        init=False
    )
    _rng: random.Random = field(default_factory=random.Random, repr=False)

    def select_task(
        self,
        machine: Machine,
        queue: List[Task],
        current_time: float
    ) -> Optional[Task]:
        if not queue:
            return None

        return self._rng.choice(queue)

    def calculate_score(
        self,
        machine: Machine,
        task: Task,
        current_time: float
    ) -> float:
        return self._rng.random()


# Registry of all machine strategies
MACHINE_STRATEGIES: Dict[str, MachineStrategy] = {
    "FIFO": FIFO_MachineStrategy(),
    "SPT": SPT_MachineStrategy(),
    "LPT": LPT_MachineStrategy(),
    "EDD": EDD_MachineStrategy(),
    "PRIORITY": PRIORITY_MachineStrategy(),
    "SLACK": SLACK_MachineStrategy(),
    "CR": CR_MachineStrategy(),
    "LW": LW_MachineStrategy(),
    "RND": RND_MachineStrategy()
}


def get_machine_strategy(code: str) -> Optional[MachineStrategy]:
    """Get a machine strategy by code."""
    return MACHINE_STRATEGIES.get(code.upper())
