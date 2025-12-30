"""
Scheduling strategies for the Job Shop Scheduling System.

This module implements the various decision strategies used by:
- Products (EMP) for selecting machines
- Machines (EFT) for selecting tasks from their queue

Based on the thesis, products and machines can use different strategies
with weights that evolve through reinforcement learning.
"""

from .base import (
    Strategy,
    ProductStrategy,
    MachineStrategy,
    SchedulingContext,
    StrategyRegistry
)
from .product_strategies import (
    ShortestProcessingTime,
    LongestProcessingTime,
    FirstAvailable,
    ShortestQueueSize,
    LongestQueueSize,
    ShortestWaitingTime,
    LongestWaitingTime,
    RandomMachine,
    PRODUCT_STRATEGIES
)
from .machine_strategies import (
    FIFO,
    MachineSPT,
    MachineLPT,
    EarliestDueDate,
    PriorityBased,
    MACHINE_STRATEGIES
)

__all__ = [
    # Base classes
    "Strategy",
    "ProductStrategy",
    "MachineStrategy",
    "SchedulingContext",
    "StrategyRegistry",
    # Product strategies
    "ShortestProcessingTime",
    "LongestProcessingTime",
    "FirstAvailable",
    "ShortestQueueSize",
    "LongestQueueSize",
    "ShortestWaitingTime",
    "LongestWaitingTime",
    "RandomMachine",
    "PRODUCT_STRATEGIES",
    # Machine strategies
    "FIFO",
    "MachineSPT",
    "MachineLPT",
    "EarliestDueDate",
    "PriorityBased",
    "MACHINE_STRATEGIES",
]
