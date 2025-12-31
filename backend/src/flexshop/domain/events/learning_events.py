"""
Learning Domain Events.

Events related to learning system operations: strategy selection,
weight updates, and genetic algorithm operations.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from uuid import UUID

from .base import DomainEvent


@dataclass
class StrategySelected(DomainEvent):
    """
    Emitted when an entity selects a strategy for decision-making.

    Records the strategy chosen and the weights at time of selection
    for learning analysis.
    """
    entity_type: str = ""  # "product" or "machine"
    entity_id: UUID = None
    strategy_name: str = ""
    strategy_weights: Dict[str, float] = field(default_factory=dict)
    selection_method: str = "roulette"  # How strategy was selected

    # Decision context
    available_options: List[UUID] = field(default_factory=list)
    selected_option_id: UUID = None
    decision_context: Dict[str, float] = field(default_factory=dict)


@dataclass
class WeightsUpdated(DomainEvent):
    """
    Emitted when strategy weights are updated through reinforcement learning.

    From thesis: Records the weight update operation for analysis.
    """
    entity_type: str = ""  # "product" or "machine"
    entity_id: UUID = None

    # Weight changes
    old_weights: Dict[str, float] = field(default_factory=dict)
    new_weights: Dict[str, float] = field(default_factory=dict)

    # Update parameters
    selected_strategy: str = ""
    performance_score: float = 0.0
    performance_threshold: float = 0.7  # theta
    reinforcement_signal: float = 0.1  # sigma
    forgetting_factor: float = 0.9  # lambda

    # Update type
    update_type: str = ""  # "reinforcement" or "penalization"


@dataclass
class ChromosomeMutated(DomainEvent):
    """
    Emitted when a chromosome undergoes mutation.

    From thesis: Records genetic mutation for evolutionary tracking.
    """
    entity_id: UUID = None

    # Chromosome data
    old_genes: Tuple[float, ...] = field(default_factory=tuple)
    new_genes: Tuple[float, ...] = field(default_factory=tuple)
    strategy_names: Tuple[str, ...] = field(default_factory=tuple)

    # Mutation parameters
    mutation_rate: float = 0.05  # mu
    genes_mutated: int = 0
    mutation_magnitude: float = 0.0  # Average magnitude of changes


@dataclass
class ChromosomeCrossover(DomainEvent):
    """
    Emitted when two chromosomes perform crossover.

    From thesis: Records genetic crossover for evolutionary tracking.
    """
    parent1_id: UUID = None
    parent2_id: UUID = None
    child1_id: UUID = None
    child2_id: UUID = None

    # Crossover details
    crossover_point: int = 0
    parent1_genes: Tuple[float, ...] = field(default_factory=tuple)
    parent2_genes: Tuple[float, ...] = field(default_factory=tuple)
    child1_genes: Tuple[float, ...] = field(default_factory=tuple)
    child2_genes: Tuple[float, ...] = field(default_factory=tuple)


@dataclass
class GenerationCompleted(DomainEvent):
    """
    Emitted when a generation of genetic evolution completes.

    Summary of evolutionary progress.
    """
    generation_number: int = 0

    # Population statistics
    population_size: int = 0
    best_fitness: float = 0.0
    average_fitness: float = 0.0
    worst_fitness: float = 0.0
    fitness_std_dev: float = 0.0

    # Genetic operation counts
    crossovers_performed: int = 0
    mutations_performed: int = 0
    elite_preserved: int = 0

    # Best individual
    best_individual_id: UUID = None
    best_chromosome_genes: Tuple[float, ...] = field(default_factory=tuple)

    # Diversity metrics
    population_diversity: float = 0.0  # Average pairwise distance


@dataclass
class LearningCycleCompleted(DomainEvent):
    """
    Emitted when a learning cycle (evaluation period) completes.

    Summarizes learning progress over a period.
    """
    cycle_number: int = 0
    cycle_start_time: float = 0.0
    cycle_end_time: float = 0.0

    # Performance metrics
    products_completed: int = 0
    average_flow_time: float = 0.0
    average_tardiness: float = 0.0
    machine_utilization: float = 0.0

    # Learning metrics
    weight_updates: int = 0
    average_performance_score: float = 0.0

    # Strategy usage
    strategy_usage_counts: Dict[str, int] = field(default_factory=dict)
    dominant_strategies: Dict[str, str] = field(default_factory=dict)


@dataclass
class DeepRLTrainingStep(DomainEvent):
    """
    Emitted during Deep RL training (modern enhancement).

    Records training progress for neural network-based learning.
    """
    step_number: int = 0
    episode_number: int = 0

    # Training metrics
    loss: float = 0.0
    reward: float = 0.0
    average_reward: float = 0.0

    # Policy metrics
    entropy: float = 0.0
    value_loss: float = 0.0
    policy_loss: float = 0.0

    # Learning rate
    learning_rate: float = 0.0


@dataclass
class StrategyPerformanceRecorded(DomainEvent):
    """
    Emitted when strategy performance is recorded for analysis.

    Used to track which strategies perform best under various conditions.
    """
    strategy_name: str = ""
    entity_type: str = ""

    # Performance metrics
    performance_score: float = 0.0
    context_features: Dict[str, float] = field(default_factory=dict)

    # Outcome
    decision_outcome: str = ""  # "success", "failure", "neutral"
    outcome_details: Dict[str, float] = field(default_factory=dict)
