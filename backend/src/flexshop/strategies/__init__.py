"""
Scheduling Strategies Module.

Contains all scheduling strategies for products and machines
as defined in the thesis.

Product Strategies (Machine Selection):
- SPT: Shortest Processing Time
- LPT: Longest Processing Time
- FIFO: First In First Out (first available)
- SQS: Shortest Queue Size
- LQS: Longest Queue Size
- SWT: Shortest Waiting Time
- LWT: Longest Waiting Time
- MCT: Minimum Completion Time
- RND: Random Selection

Machine Strategies (Task Selection):
- FIFO: First Come First Served
- SPT: Shortest Processing Time
- LPT: Longest Processing Time
- EDD: Earliest Due Date
- PRIORITY: Priority Based
- SLACK: Minimum Slack Time
- CR: Critical Ratio
- LW: Least Work Remaining
- RND: Random Selection
"""

from .base import Strategy, ProductStrategy, MachineStrategy
from .product import (
    SPT_ProductStrategy,
    LPT_ProductStrategy,
    FIFO_ProductStrategy,
    SQS_ProductStrategy,
    LQS_ProductStrategy,
    SWT_ProductStrategy,
    LWT_ProductStrategy,
    MCT_ProductStrategy,
    RND_ProductStrategy,
    PRODUCT_STRATEGIES
)
from .machine import (
    FIFO_MachineStrategy,
    SPT_MachineStrategy,
    LPT_MachineStrategy,
    EDD_MachineStrategy,
    PRIORITY_MachineStrategy,
    SLACK_MachineStrategy,
    CR_MachineStrategy,
    LW_MachineStrategy,
    RND_MachineStrategy,
    MACHINE_STRATEGIES
)

__all__ = [
    "Strategy", "ProductStrategy", "MachineStrategy",
    "PRODUCT_STRATEGIES", "MACHINE_STRATEGIES",
    # Product strategies
    "SPT_ProductStrategy", "LPT_ProductStrategy", "FIFO_ProductStrategy",
    "SQS_ProductStrategy", "LQS_ProductStrategy", "SWT_ProductStrategy",
    "LWT_ProductStrategy", "MCT_ProductStrategy", "RND_ProductStrategy",
    # Machine strategies
    "FIFO_MachineStrategy", "SPT_MachineStrategy", "LPT_MachineStrategy",
    "EDD_MachineStrategy", "PRIORITY_MachineStrategy", "SLACK_MachineStrategy",
    "CR_MachineStrategy", "LW_MachineStrategy", "RND_MachineStrategy"
]
