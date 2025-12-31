"""
FlexShop - Intelligent Job Shop Scheduler

A modern implementation of a heterarchical manufacturing control system
with reinforcement learning and genetic algorithms.

Based on PhD thesis: "Approche de pilotage d'un système flexible de production
par l'utilisation d'un système multi-agent évolutif auto-adaptatif"
by Salah Ben Hédi Bousbia (2006)

Example usage:
    from flexshop import SimulationEngine, Workshop, Machine, JobType
    from flexshop.strategies import PRODUCT_STRATEGIES, MACHINE_STRATEGIES

    # Create workshop
    workshop = Workshop(name="My Workshop")
    workshop.add_machine(Machine(name="M1", capabilities=[1, 2, 3]))

    # Create engine
    engine = SimulationEngine(workshop=workshop)

    # Run simulation
    import asyncio
    asyncio.run(engine.run())
"""

__version__ = "2.0.0"
__author__ = "Salah Ben Hédi Bousbia"

# Domain entities
from .domain.entities import (
    Machine,
    Product,
    Task,
    Workshop,
    JobType,
    TaskTemplate
)

# Simulation
from .simulation.engine import SimulationEngine, SimulationMode, EngineState
from .simulation.clock import SimulationClock
from .simulation.event_queue import EventQueue, SimulationEvent, EventType

# Learning
from .learning.reinforcement import WeightUpdater, LearningConfig, PerformanceEvaluator
from .learning.genetic import GeneticOperators, Population, Individual

# Strategies
from .strategies import PRODUCT_STRATEGIES, MACHINE_STRATEGIES

# Configuration
from .config import load_config, FlexShopConfig

__all__ = [
    # Version info
    "__version__",
    "__author__",

    # Domain entities
    "Machine",
    "Product",
    "Task",
    "Workshop",
    "JobType",
    "TaskTemplate",

    # Simulation
    "SimulationEngine",
    "SimulationMode",
    "EngineState",
    "SimulationClock",
    "EventQueue",
    "SimulationEvent",
    "EventType",

    # Learning
    "WeightUpdater",
    "LearningConfig",
    "PerformanceEvaluator",
    "GeneticOperators",
    "Population",
    "Individual",

    # Strategies
    "PRODUCT_STRATEGIES",
    "MACHINE_STRATEGIES",

    # Configuration
    "load_config",
    "FlexShopConfig",
]
