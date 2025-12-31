"""
Population Management for Genetic Algorithms.

Manages a population of chromosomes through evolutionary generations.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple, Callable
from uuid import UUID, uuid4
import random
import statistics

from ...domain.value_objects.chromosome import Chromosome
from ...domain.events import GenerationCompleted, publish_event
from .operators import GeneticOperators, SelectionMethod


@dataclass
class Individual:
    """
    An individual in the genetic population.

    Represents a product or entity with a chromosome.
    """
    id: UUID = field(default_factory=uuid4)
    chromosome: Chromosome = None
    fitness: float = 0.0
    generation: int = 0
    parent_ids: List[UUID] = field(default_factory=list)

    # Performance tracking
    decisions_made: int = 0
    cumulative_performance: float = 0.0

    @property
    def average_performance(self) -> float:
        """Average performance across all decisions."""
        if self.decisions_made == 0:
            return 0.0
        return self.cumulative_performance / self.decisions_made

    def record_performance(self, performance: float) -> None:
        """Record a performance observation."""
        self.decisions_made += 1
        self.cumulative_performance += performance

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": str(self.id),
            "chromosome": self.chromosome.to_dict() if self.chromosome else None,
            "fitness": self.fitness,
            "generation": self.generation,
            "parent_ids": [str(p) for p in self.parent_ids],
            "decisions_made": self.decisions_made,
            "average_performance": self.average_performance
        }


@dataclass
class Population:
    """
    Manages a population of chromosomes for genetic evolution.

    Handles:
    - Population initialization
    - Generation evolution
    - Fitness tracking
    - Statistics collection

    From Thesis (Chapter III):
    The population evolves over time, with better-performing
    strategy combinations being preserved and propagated.
    """
    strategy_names: List[str] = field(default_factory=list)
    population_size: int = 50
    operators: GeneticOperators = field(default_factory=GeneticOperators)
    emit_events: bool = True

    # Population state
    individuals: List[Individual] = field(default_factory=list)
    generation: int = 0

    # History tracking
    generation_history: List[Dict] = field(default_factory=list, repr=False)
    best_individual: Optional[Individual] = None
    best_fitness_ever: float = 0.0

    _rng: random.Random = field(default_factory=random.Random, repr=False)

    def __post_init__(self):
        """Initialize population if empty."""
        if not self.individuals and self.strategy_names:
            self.initialize()

    def initialize(self, method: str = "random") -> None:
        """
        Initialize population with random or uniform chromosomes.

        Args:
            method: "random" for random weights, "uniform" for equal weights
        """
        self.individuals = []

        for _ in range(self.population_size):
            if method == "random":
                chromosome = Chromosome.random(self.strategy_names)
            else:
                chromosome = Chromosome.uniform(self.strategy_names)

            individual = Individual(
                chromosome=chromosome,
                generation=0
            )
            self.individuals.append(individual)

        self.generation = 0

    def set_seed(self, seed: int) -> None:
        """Set random seed for reproducibility."""
        self._rng = random.Random(seed)
        self.operators.set_seed(seed)

    def evaluate_fitness(
        self,
        fitness_function: Callable[[Individual], float]
    ) -> None:
        """
        Evaluate fitness of all individuals.

        Args:
            fitness_function: Function that takes Individual and returns fitness
        """
        for individual in self.individuals:
            individual.fitness = fitness_function(individual)

        # Track best
        current_best = max(self.individuals, key=lambda i: i.fitness)
        if current_best.fitness > self.best_fitness_ever:
            self.best_fitness_ever = current_best.fitness
            self.best_individual = current_best

    def update_fitness_from_performance(self) -> None:
        """Update fitness based on accumulated performance."""
        for individual in self.individuals:
            individual.fitness = individual.average_performance

        # Track best
        if self.individuals:
            current_best = max(self.individuals, key=lambda i: i.fitness)
            if current_best.fitness > self.best_fitness_ever:
                self.best_fitness_ever = current_best.fitness
                self.best_individual = current_best

    def evolve(self) -> None:
        """
        Evolve population to next generation.

        Steps:
        1. Select elite individuals to preserve
        2. Select parents using selection method
        3. Create offspring through crossover
        4. Apply mutation
        5. Form new population
        """
        if not self.individuals:
            return

        # Prepare population with fitness
        population_with_fitness = [
            (ind.chromosome, ind.fitness) for ind in self.individuals
        ]

        # Statistics before evolution
        fitness_values = [ind.fitness for ind in self.individuals]

        # Get elite individuals
        elite = self.operators.get_elite(population_with_fitness)
        new_individuals = []

        # Preserve elite
        for chromosome in elite:
            new_individuals.append(Individual(
                chromosome=chromosome,
                generation=self.generation + 1
            ))

        # Fill rest of population
        while len(new_individuals) < self.population_size:
            # Select parents
            parents = self.operators.select(population_with_fitness, count=2)

            if len(parents) < 2:
                break

            parent1, parent2 = parents[0], parents[1]

            # Crossover
            child1, child2 = self.operators.crossover(parent1, parent2)

            # Mutation
            child1 = self.operators.mutate(child1)
            child2 = self.operators.mutate(child2)

            # Create individuals
            new_individuals.append(Individual(
                chromosome=child1,
                generation=self.generation + 1
            ))

            if len(new_individuals) < self.population_size:
                new_individuals.append(Individual(
                    chromosome=child2,
                    generation=self.generation + 1
                ))

        # Update population
        self.individuals = new_individuals[:self.population_size]
        self.generation += 1

        # Record generation statistics
        self._record_generation(fitness_values)

    def _record_generation(self, fitness_values: List[float]) -> None:
        """Record statistics for completed generation."""
        if not fitness_values:
            return

        stats = {
            "generation": self.generation - 1,
            "population_size": len(fitness_values),
            "best_fitness": max(fitness_values),
            "average_fitness": statistics.mean(fitness_values),
            "worst_fitness": min(fitness_values),
            "fitness_std_dev": statistics.stdev(fitness_values) if len(fitness_values) > 1 else 0.0,
            "diversity": self.operators.calculate_diversity(
                [ind.chromosome for ind in self.individuals]
            )
        }

        self.generation_history.append(stats)

        # Emit event if configured
        if self.emit_events:
            best_ind = max(self.individuals, key=lambda i: i.fitness)
            event = GenerationCompleted(
                generation_number=self.generation - 1,
                population_size=len(fitness_values),
                best_fitness=stats["best_fitness"],
                average_fitness=stats["average_fitness"],
                worst_fitness=stats["worst_fitness"],
                fitness_std_dev=stats["fitness_std_dev"],
                elite_preserved=self.operators.elitism_count,
                best_individual_id=best_ind.id,
                best_chromosome_genes=best_ind.chromosome.genes if best_ind.chromosome else (),
                population_diversity=stats["diversity"]
            )
            publish_event(event)

    def get_random_chromosome(self) -> Chromosome:
        """Get a random chromosome from population."""
        if not self.individuals:
            return Chromosome.uniform(self.strategy_names)
        individual = self._rng.choice(self.individuals)
        return individual.chromosome

    def get_best_chromosome(self) -> Optional[Chromosome]:
        """Get chromosome with best fitness."""
        if not self.individuals:
            return None
        best = max(self.individuals, key=lambda i: i.fitness)
        return best.chromosome

    def get_individual(self, individual_id: UUID) -> Optional[Individual]:
        """Get individual by ID."""
        for ind in self.individuals:
            if ind.id == individual_id:
                return ind
        return None

    def add_individual(
        self,
        chromosome: Chromosome,
        parent_ids: Optional[List[UUID]] = None
    ) -> Individual:
        """
        Add new individual to population.

        If population is at capacity, removes worst individual.
        """
        individual = Individual(
            chromosome=chromosome,
            generation=self.generation,
            parent_ids=parent_ids or []
        )

        self.individuals.append(individual)

        # Remove worst if over capacity
        if len(self.individuals) > self.population_size:
            self.individuals.sort(key=lambda i: i.fitness, reverse=True)
            self.individuals = self.individuals[:self.population_size]

        return individual

    def get_statistics(self) -> Dict:
        """Get population statistics."""
        if not self.individuals:
            return {"generation": self.generation, "population_size": 0}

        fitness_values = [ind.fitness for ind in self.individuals]

        return {
            "generation": self.generation,
            "population_size": len(self.individuals),
            "best_fitness": max(fitness_values),
            "average_fitness": statistics.mean(fitness_values),
            "worst_fitness": min(fitness_values),
            "fitness_std_dev": statistics.stdev(fitness_values) if len(fitness_values) > 1 else 0.0,
            "best_fitness_ever": self.best_fitness_ever,
            "diversity": self.operators.calculate_diversity(
                [ind.chromosome for ind in self.individuals]
            ),
            "generations_evolved": len(self.generation_history)
        }

    def get_convergence_history(self) -> List[Dict]:
        """Get history of fitness across generations."""
        return self.generation_history

    def is_converged(
        self,
        threshold: float = 0.01,
        generations: int = 10
    ) -> bool:
        """
        Check if population has converged.

        Converged if fitness improvement over last N generations
        is below threshold.
        """
        if len(self.generation_history) < generations:
            return False

        recent = self.generation_history[-generations:]
        fitness_values = [g["best_fitness"] for g in recent]

        if len(fitness_values) < 2:
            return False

        improvement = (fitness_values[-1] - fitness_values[0]) / max(abs(fitness_values[0]), 0.001)
        return abs(improvement) < threshold

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "strategy_names": self.strategy_names,
            "population_size": self.population_size,
            "generation": self.generation,
            "individuals": [ind.to_dict() for ind in self.individuals],
            "statistics": self.get_statistics(),
            "best_fitness_ever": self.best_fitness_ever
        }
