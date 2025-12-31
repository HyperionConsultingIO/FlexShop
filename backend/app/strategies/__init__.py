"""
Scheduling strategies for the Job Shop Scheduling System.

This module implements the various decision strategies used by:
- Products (EMP) for selecting machines
- Machines (EFT) for selecting tasks from their queue

Based on the thesis, products and machines can use different strategies
with weights that evolve through reinforcement learning.
"""

from .base import MachineStrategy, ProductStrategy, SchedulingContext, Strategy, StrategyRegistry
from .machine_strategies import (
    FIFO,
    MACHINE_STRATEGIES,
    EarliestDueDate,
    MachineLPT,
    MachineSPT,
    PriorityBased,
)
from .product_strategies import (
    PRODUCT_STRATEGIES,
    FirstAvailable,
    LongestProcessingTime,
    LongestQueueSize,
    LongestWaitingTime,
    RandomMachine,
    ShortestProcessingTime,
    ShortestQueueSize,
    ShortestWaitingTime,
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
