"""
Machine strategies for task selection.

These strategies are used by machines (EFTs) to decide which task
to process next from their queue.

Based on the thesis by Salah Ben Hédi Bousbia (2006).
"""

import random
from typing import TYPE_CHECKING, Optional

from .base import MachineStrategy, SchedulingContext, StrategyRegistry

if TYPE_CHECKING:
    from ..models.job import Task
    from ..models.machine import Machine
    from ..models.product import Product


class FIFO(MachineStrategy):
    """
    First In First Out - process tasks in arrival order.

    This is the most common and fair scheduling rule,
    processing tasks in the order they arrived.
    """
    name = "First In First Out"
    code = "FIFO"
    description = "Process tasks in the order they arrived"

    def calculate_score(
        self,
        task: "Task",
        machine: "Machine",
        context: SchedulingContext
    ) -> float:
        """
        Score based on arrival order (earlier = higher score).
        """
        if task.arrival_time is None:
            return 0.0
        # Earlier arrival = higher score (negative arrival time)
        return -task.arrival_time

    def select_task(
        self,
        machine: "Machine",
        queue: list["Task"],
        context: SchedulingContext
    ) -> "Task":
        """Select the task that arrived first."""
        if not queue:
            raise ValueError("No tasks in queue")

        return min(queue, key=lambda t: t.arrival_time or float('inf'))


class MachineSPT(MachineStrategy):
    """
    Shortest Processing Time - process shortest task first.

    This strategy minimizes average flow time and work-in-progress
    by completing quick tasks first.
    """
    name = "Shortest Processing Time"
    code = "SPT"
    description = "Process the task with shortest processing time first"

    def calculate_score(
        self,
        task: "Task",
        machine: "Machine",
        context: SchedulingContext
    ) -> float:
        """
        Score inversely proportional to processing time.
        """
        processing_time = task.get_processing_time(machine.id)
        if processing_time <= 0:
            return float('inf')
        return 1.0 / processing_time

    def select_task(
        self,
        machine: "Machine",
        queue: list["Task"],
        context: SchedulingContext
    ) -> "Task":
        """Select the task with shortest processing time."""
        if not queue:
            raise ValueError("No tasks in queue")

        return min(queue, key=lambda t: t.get_processing_time(machine.id))


class MachineLPT(MachineStrategy):
    """
    Longest Processing Time - process longest task first.

    This strategy might be useful for minimizing makespan
    when tasks are independent, or for batch processing.
    """
    name = "Longest Processing Time"
    code = "LPT"
    description = "Process the task with longest processing time first"

    def calculate_score(
        self,
        task: "Task",
        machine: "Machine",
        context: SchedulingContext
    ) -> float:
        """
        Score proportional to processing time.
        """
        return task.get_processing_time(machine.id)

    def select_task(
        self,
        machine: "Machine",
        queue: list["Task"],
        context: SchedulingContext
    ) -> "Task":
        """Select the task with longest processing time."""
        if not queue:
            raise ValueError("No tasks in queue")

        return max(queue, key=lambda t: t.get_processing_time(machine.id))


class EarliestDueDate(MachineStrategy):
    """
    Earliest Due Date - process tasks with nearest deadline first.

    This strategy minimizes maximum lateness and helps
    meet delivery commitments.
    """
    name = "Earliest Due Date"
    code = "EDD"
    description = "Process the task whose product has the earliest due date"

    def _get_task_due_date(
        self,
        task: "Task",
        context: SchedulingContext
    ) -> float:
        """Get the due date for a task's product."""
        product = context.get_product(task.job_id)
        if product and product.due_date is not None:
            return product.due_date
        return float('inf')  # No due date = lowest priority

    def calculate_score(
        self,
        task: "Task",
        machine: "Machine",
        context: SchedulingContext
    ) -> float:
        """
        Score inversely proportional to due date.
        Earlier due date = higher score.
        """
        due_date = self._get_task_due_date(task, context)
        if due_date == float('inf'):
            return 0.0
        # Negative so earlier = higher
        return -due_date

    def select_task(
        self,
        machine: "Machine",
        queue: list["Task"],
        context: SchedulingContext
    ) -> "Task":
        """Select the task with earliest due date."""
        if not queue:
            raise ValueError("No tasks in queue")

        return min(queue, key=lambda t: self._get_task_due_date(t, context))


class PriorityBased(MachineStrategy):
    """
    Priority-based selection - process highest priority task first.

    Tasks/products can have assigned priorities, and this strategy
    always selects the highest priority task.
    """
    name = "Priority Based"
    code = "PRIORITY"
    description = "Process the task with highest priority first"

    def _get_task_priority(
        self,
        task: "Task",
        context: SchedulingContext
    ) -> int:
        """Get priority for a task (considers both task and product priority)."""
        # Start with task's own priority
        priority = task.priority

        # Add product's priority if available
        product = context.get_product(task.job_id)
        if product:
            priority += product.priority

        return priority

    def calculate_score(
        self,
        task: "Task",
        machine: "Machine",
        context: SchedulingContext
    ) -> float:
        """
        Score proportional to priority.
        Higher priority = higher score.
        """
        return float(self._get_task_priority(task, context))

    def select_task(
        self,
        machine: "Machine",
        queue: list["Task"],
        context: SchedulingContext
    ) -> "Task":
        """Select the highest priority task."""
        if not queue:
            raise ValueError("No tasks in queue")

        return max(queue, key=lambda t: self._get_task_priority(t, context))


class SlackTimeBased(MachineStrategy):
    """
    Minimum Slack Time - process task with least time to spare.

    Slack = due_date - current_time - remaining_processing_time
    Lower slack = more urgent.
    """
    name = "Minimum Slack Time"
    code = "SLACK"
    description = "Process the task with minimum slack time (most urgent)"

    def _calculate_slack(
        self,
        task: "Task",
        machine: "Machine",
        context: SchedulingContext
    ) -> float:
        """Calculate slack time for a task."""
        product = context.get_product(task.job_id)
        if product is None or product.due_date is None:
            return float('inf')

        # Estimate remaining processing time for product
        remaining_time = 0.0
        for t in product.tasks[product.current_task_index:]:
            remaining_time += t.get_avg_processing_time()

        slack = product.due_date - context.current_time - remaining_time
        return slack

    def calculate_score(
        self,
        task: "Task",
        machine: "Machine",
        context: SchedulingContext
    ) -> float:
        """
        Score inversely proportional to slack time.
        Lower slack = higher score.
        """
        slack = self._calculate_slack(task, machine, context)
        if slack == float('inf'):
            return 0.0
        # Negative slack = very urgent = very high score
        return -slack

    def select_task(
        self,
        machine: "Machine",
        queue: list["Task"],
        context: SchedulingContext
    ) -> "Task":
        """Select the task with minimum slack time."""
        if not queue:
            raise ValueError("No tasks in queue")

        return min(queue, key=lambda t: self._calculate_slack(t, machine, context))


class CriticalRatio(MachineStrategy):
    """
    Critical Ratio - process task with lowest critical ratio first.

    CR = (due_date - current_time) / remaining_processing_time
    CR < 1 means the task is behind schedule.
    """
    name = "Critical Ratio"
    code = "CR"
    description = "Process the task with lowest critical ratio (most behind)"

    def _calculate_critical_ratio(
        self,
        task: "Task",
        machine: "Machine",
        context: SchedulingContext
    ) -> float:
        """Calculate critical ratio for a task."""
        product = context.get_product(task.job_id)
        if product is None or product.due_date is None:
            return float('inf')

        time_remaining = product.due_date - context.current_time
        if time_remaining <= 0:
            return 0.0  # Already past due

        # Estimate remaining processing time
        processing_remaining = 0.0
        for t in product.tasks[product.current_task_index:]:
            processing_remaining += t.get_avg_processing_time()

        if processing_remaining <= 0:
            return float('inf')

        return time_remaining / processing_remaining

    def calculate_score(
        self,
        task: "Task",
        machine: "Machine",
        context: SchedulingContext
    ) -> float:
        """
        Score inversely proportional to critical ratio.
        Lower CR = higher score.
        """
        cr = self._calculate_critical_ratio(task, machine, context)
        if cr == float('inf'):
            return 0.0
        if cr <= 0:
            return float('inf')  # Past due = highest priority
        return 1.0 / cr

    def select_task(
        self,
        machine: "Machine",
        queue: list["Task"],
        context: SchedulingContext
    ) -> "Task":
        """Select the task with lowest critical ratio."""
        if not queue:
            raise ValueError("No tasks in queue")

        return min(queue, key=lambda t: self._calculate_critical_ratio(t, machine, context))


class RandomTask(MachineStrategy):
    """
    Random selection - choose a random task from queue.

    Provides a baseline and adds exploration.
    """
    name = "Random"
    code = "RND"
    description = "Select a random task from the queue"

    def calculate_score(
        self,
        task: "Task",
        machine: "Machine",
        context: SchedulingContext
    ) -> float:
        """Random score."""
        return random.random()

    def select_task(
        self,
        machine: "Machine",
        queue: list["Task"],
        context: SchedulingContext
    ) -> "Task":
        """Select a random task."""
        if not queue:
            raise ValueError("No tasks in queue")

        return random.choice(queue)


class LongestWaitingTask(MachineStrategy):
    """
    Longest Waiting Task - process task that waited longest in queue.

    Similar to FIFO but explicitly prioritizes by wait time,
    which might differ if tasks are added/removed dynamically.
    """
    name = "Longest Waiting"
    code = "LW"
    description = "Process the task that has been waiting longest"

    def calculate_score(
        self,
        task: "Task",
        machine: "Machine",
        context: SchedulingContext
    ) -> float:
        """
        Score proportional to waiting time.
        """
        return task.get_waiting_time(context.current_time)

    def select_task(
        self,
        machine: "Machine",
        queue: list["Task"],
        context: SchedulingContext
    ) -> "Task":
        """Select the task with longest waiting time."""
        if not queue:
            raise ValueError("No tasks in queue")

        return max(queue, key=lambda t: t.get_waiting_time(context.current_time))


# Dictionary of all machine strategies for easy access
MACHINE_STRATEGIES: dict[str, type[MachineStrategy]] = {
    "FIFO": FIFO,
    "SPT": MachineSPT,
    "LPT": MachineLPT,
    "EDD": EarliestDueDate,
    "PRIORITY": PriorityBased,
    "SLACK": SlackTimeBased,
    "CR": CriticalRatio,
    "RND": RandomTask,
    "LW": LongestWaitingTask,
}

# Register all strategies
for code, strategy_class in MACHINE_STRATEGIES.items():
    StrategyRegistry.register_machine_strategy(strategy_class)


def get_machine_strategy(code: str) -> MachineStrategy:
    """Get a machine strategy instance by code."""
    if code not in MACHINE_STRATEGIES:
        raise ValueError(f"Unknown machine strategy: {code}")
    return MACHINE_STRATEGIES[code]()


def get_all_machine_strategies() -> list[MachineStrategy]:
    """Get instances of all machine strategies."""
    return [cls() for cls in MACHINE_STRATEGIES.values()]


def get_default_machine_weights() -> dict[str, float]:
    """Get default equal weights for all machine strategies."""
    return {code: 1.0 for code in MACHINE_STRATEGIES.keys()}
