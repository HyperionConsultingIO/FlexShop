"""
Learning Module - Reinforcement Learning and Genetic Algorithms.

Implements the learning mechanisms from the thesis:
- Reinforcement Learning: Weight updates based on performance
- Genetic Algorithms: Evolutionary optimization of strategy preferences
- Deep RL: Modern neural network-based learning (enhancement)
"""

from .reinforcement import (
    WeightUpdater,
    PerformanceEvaluator,
    LearningConfig
)
from .genetic import (
    GeneticOperators,
    Population,
    Individual,
    SelectionMethod
)

__all__ = [
    "WeightUpdater",
    "PerformanceEvaluator",
    "LearningConfig",
    "GeneticOperators",
    "Population",
    "Individual",
    "SelectionMethod"
]
