"""
Machine Strategies - Task Selection Heuristics.

All 9 machine strategies from the thesis for selecting which
task from the queue a machine should process next.
"""

from .strategies import (
    FIFO_MachineStrategy,
    SPT_MachineStrategy,
    LPT_MachineStrategy,
    EDD_MachineStrategy,
    PRIORITY_MachineStrategy,
    SLACK_MachineStrategy,
    CR_MachineStrategy,
    LW_MachineStrategy,
    RND_MachineStrategy,
    MACHINE_STRATEGIES,
    get_machine_strategy
)

__all__ = [
    "FIFO_MachineStrategy",
    "SPT_MachineStrategy",
    "LPT_MachineStrategy",
    "EDD_MachineStrategy",
    "PRIORITY_MachineStrategy",
    "SLACK_MachineStrategy",
    "CR_MachineStrategy",
    "LW_MachineStrategy",
    "RND_MachineStrategy",
    "MACHINE_STRATEGIES",
    "get_machine_strategy"
]
