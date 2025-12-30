"""
Genetic algorithm operations for strategy evolution.

Implements the genetic operators described in the thesis by
Salah Ben Hédi Bousbia (2006) for evolving strategy preferences.

The genetic algorithm allows:
- Inheritance of successful strategies from parent products
- Mutation for exploration of new strategy combinations
- Crossover to combine successful strategies from multiple parents
"""

import random
from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional, Tuple
import math

if TYPE_CHECKING:
    from ..models.product import Product


@dataclass
class GeneticParameters:
    """
    Parameters for genetic algorithm operations.

    Attributes:
        mutation_rate: Probability of mutating a gene (0.01-0.1)
        mutation_strength: How much to change during mutation (0.1-0.3)
        crossover_rate: Probability of crossover (0.5-0.9)
        crossover_type: 'single_point', 'two_point', or 'uniform'
        selection_pressure: For tournament selection (1.5-3.0)
        elitism_rate: Fraction of best individuals to preserve (0-0.2)
    """
    mutation_rate: float = 0.05
    mutation_strength: float = 0.2
    crossover_rate: float = 0.7
    crossover_type: str = "uniform"
    selection_pressure: float = 2.0
    elitism_rate: float = 0.1

    def validate(self) -> None:
        """Validate parameter values."""
        if not 0 <= self.mutation_rate <= 1:
            raise ValueError("mutation_rate must be in [0, 1]")
        if not 0 < self.mutation_strength <= 1:
            raise ValueError("mutation_strength must be in (0, 1]")
        if not 0 <= self.crossover_rate <= 1:
            raise ValueError("crossover_rate must be in [0, 1]")
        if self.crossover_type not in ("single_point", "two_point", "uniform"):
            raise ValueError("Invalid crossover_type")
        if not 1 <= self.selection_pressure <= 5:
            raise ValueError("selection_pressure must be in [1, 5]")


class ChromosomeEncoder:
    """
    Encodes and decodes strategy weights as chromosomes.

    A chromosome is a list of floats representing strategy preferences.
    The order is fixed based on strategy codes sorted alphabetically.
    """

    def __init__(self, strategy_codes: list[str]):
        """
        Initialize encoder with strategy codes.

        Args:
            strategy_codes: List of strategy codes (defines gene order)
        """
        self.strategy_codes = sorted(strategy_codes)
        self.num_genes = len(strategy_codes)

    def encode(self, weights: dict[str, float]) -> list[float]:
        """
        Encode strategy weights as chromosome.

        Args:
            weights: Dict mapping strategy code to weight

        Returns:
            List of weights in standard order
        """
        chromosome = []
        for code in self.strategy_codes:
            chromosome.append(weights.get(code, 0.5))
        return chromosome

    def decode(self, chromosome: list[float]) -> dict[str, float]:
        """
        Decode chromosome back to strategy weights.

        Args:
            chromosome: List of weights

        Returns:
            Dict mapping strategy code to weight
        """
        if len(chromosome) != self.num_genes:
            raise ValueError(
                f"Chromosome length {len(chromosome)} doesn't match "
                f"expected {self.num_genes}"
            )

        weights = {}
        for i, code in enumerate(self.strategy_codes):
            weights[code] = chromosome[i]

        return self._normalize(weights)

    def _normalize(self, weights: dict[str, float]) -> dict[str, float]:
        """Normalize weights to sum to 1.0."""
        total = sum(weights.values())
        if total <= 0:
            n = len(weights)
            return {k: 1.0 / n for k in weights}
        return {k: v / total for k, v in weights.items()}

    def create_random_chromosome(self) -> list[float]:
        """Create a random chromosome."""
        chromosome = [random.random() for _ in range(self.num_genes)]
        # Normalize
        total = sum(chromosome)
        return [g / total for g in chromosome]


class GeneticOperator:
    """
    Genetic algorithm operator for evolving strategy preferences.

    Provides operations:
    - Mutation: Random changes to strategy weights
    - Crossover: Combining strategies from two parents
    - Selection: Choosing parents based on fitness
    """

    def __init__(
        self,
        encoder: ChromosomeEncoder,
        params: Optional[GeneticParameters] = None
    ):
        """
        Initialize genetic operator.

        Args:
            encoder: Chromosome encoder for strategy codes
            params: Genetic algorithm parameters
        """
        self.encoder = encoder
        self.params = params or GeneticParameters()
        self.params.validate()

        # Statistics
        self.total_mutations = 0
        self.total_crossovers = 0

    def mutate(self, chromosome: list[float]) -> list[float]:
        """
        Apply mutation to a chromosome.

        Each gene has mutation_rate probability of being mutated.
        Mutation adds/subtracts a random amount based on mutation_strength.

        Args:
            chromosome: Input chromosome

        Returns:
            Mutated chromosome (normalized)
        """
        mutated = chromosome.copy()

        for i in range(len(mutated)):
            if random.random() < self.params.mutation_rate:
                # Gaussian mutation
                delta = random.gauss(0, self.params.mutation_strength)
                mutated[i] = max(0.01, min(1.0, mutated[i] + delta))
                self.total_mutations += 1

        # Normalize
        total = sum(mutated)
        if total > 0:
            mutated = [g / total for g in mutated]

        return mutated

    def crossover(
        self,
        parent1: list[float],
        parent2: list[float]
    ) -> Tuple[list[float], list[float]]:
        """
        Perform crossover between two parent chromosomes.

        Args:
            parent1: First parent chromosome
            parent2: Second parent chromosome

        Returns:
            Tuple of two offspring chromosomes
        """
        if random.random() > self.params.crossover_rate:
            return parent1.copy(), parent2.copy()

        self.total_crossovers += 1

        if self.params.crossover_type == "single_point":
            return self._single_point_crossover(parent1, parent2)
        elif self.params.crossover_type == "two_point":
            return self._two_point_crossover(parent1, parent2)
        else:  # uniform
            return self._uniform_crossover(parent1, parent2)

    def _single_point_crossover(
        self,
        parent1: list[float],
        parent2: list[float]
    ) -> Tuple[list[float], list[float]]:
        """Single-point crossover."""
        point = random.randint(1, len(parent1) - 1)

        child1 = parent1[:point] + parent2[point:]
        child2 = parent2[:point] + parent1[point:]

        return self._normalize_chromosome(child1), self._normalize_chromosome(child2)

    def _two_point_crossover(
        self,
        parent1: list[float],
        parent2: list[float]
    ) -> Tuple[list[float], list[float]]:
        """Two-point crossover."""
        n = len(parent1)
        point1 = random.randint(0, n - 2)
        point2 = random.randint(point1 + 1, n)

        child1 = parent1[:point1] + parent2[point1:point2] + parent1[point2:]
        child2 = parent2[:point1] + parent1[point1:point2] + parent2[point2:]

        return self._normalize_chromosome(child1), self._normalize_chromosome(child2)

    def _uniform_crossover(
        self,
        parent1: list[float],
        parent2: list[float]
    ) -> Tuple[list[float], list[float]]:
        """Uniform crossover - each gene randomly from either parent."""
        child1 = []
        child2 = []

        for g1, g2 in zip(parent1, parent2):
            if random.random() < 0.5:
                child1.append(g1)
                child2.append(g2)
            else:
                child1.append(g2)
                child2.append(g1)

        return self._normalize_chromosome(child1), self._normalize_chromosome(child2)

    def _normalize_chromosome(self, chromosome: list[float]) -> list[float]:
        """Normalize chromosome to sum to 1.0."""
        total = sum(chromosome)
        if total <= 0:
            n = len(chromosome)
            return [1.0 / n] * n
        return [g / total for g in chromosome]

    def select_parents(
        self,
        population: list[list[float]],
        fitness_scores: list[float]
    ) -> Tuple[list[float], list[float]]:
        """
        Select two parents using tournament selection.

        Args:
            population: List of chromosomes
            fitness_scores: Fitness score for each chromosome

        Returns:
            Two selected parent chromosomes
        """
        parent1 = self._tournament_select(population, fitness_scores)
        parent2 = self._tournament_select(population, fitness_scores)

        # Ensure different parents if possible
        attempts = 0
        while parent2 == parent1 and attempts < 10 and len(population) > 1:
            parent2 = self._tournament_select(population, fitness_scores)
            attempts += 1

        return parent1, parent2

    def _tournament_select(
        self,
        population: list[list[float]],
        fitness_scores: list[float],
        tournament_size: int = 3
    ) -> list[float]:
        """Tournament selection."""
        tournament_size = min(tournament_size, len(population))
        indices = random.sample(range(len(population)), tournament_size)

        best_idx = max(indices, key=lambda i: fitness_scores[i])
        return population[best_idx].copy()

    def roulette_select(
        self,
        population: list[list[float]],
        fitness_scores: list[float]
    ) -> list[float]:
        """Roulette wheel selection based on fitness."""
        # Ensure all fitness scores are positive
        min_fitness = min(fitness_scores)
        adjusted_scores = [f - min_fitness + 0.01 for f in fitness_scores]
        total_fitness = sum(adjusted_scores)

        r = random.random() * total_fitness
        cumulative = 0.0

        for i, score in enumerate(adjusted_scores):
            cumulative += score
            if cumulative >= r:
                return population[i].copy()

        return population[-1].copy()

    def evolve_population(
        self,
        population: list[list[float]],
        fitness_scores: list[float]
    ) -> list[list[float]]:
        """
        Evolve a population through selection, crossover, and mutation.

        Args:
            population: Current population of chromosomes
            fitness_scores: Fitness score for each individual

        Returns:
            New population after evolution
        """
        pop_size = len(population)
        new_population = []

        # Elitism: keep best individuals
        num_elite = int(self.params.elitism_rate * pop_size)
        if num_elite > 0:
            # Get indices of best individuals
            elite_indices = sorted(
                range(len(fitness_scores)),
                key=lambda i: fitness_scores[i],
                reverse=True
            )[:num_elite]
            for idx in elite_indices:
                new_population.append(population[idx].copy())

        # Generate rest of population through crossover and mutation
        while len(new_population) < pop_size:
            parent1, parent2 = self.select_parents(population, fitness_scores)
            child1, child2 = self.crossover(parent1, parent2)

            child1 = self.mutate(child1)
            child2 = self.mutate(child2)

            new_population.append(child1)
            if len(new_population) < pop_size:
                new_population.append(child2)

        return new_population[:pop_size]

    def get_statistics(self) -> dict:
        """Get genetic operator statistics."""
        return {
            "total_mutations": self.total_mutations,
            "total_crossovers": self.total_crossovers
        }

    def reset_statistics(self) -> None:
        """Reset statistics."""
        self.total_mutations = 0
        self.total_crossovers = 0


class InheritanceManager:
    """
    Manages inheritance of strategy weights between products.

    When a new product enters the system, it can inherit strategy
    preferences from successful previous products of the same type.
    """

    def __init__(
        self,
        encoder: ChromosomeEncoder,
        genetic_operator: GeneticOperator
    ):
        """
        Initialize inheritance manager.

        Args:
            encoder: Chromosome encoder
            genetic_operator: Genetic operator for mutations
        """
        self.encoder = encoder
        self.genetic = genetic_operator

        # Archive of successful chromosomes by job type
        self.archives: dict[int, list[Tuple[list[float], float]]] = {}
        self.max_archive_size = 20

    def archive_chromosome(
        self,
        job_id: int,
        chromosome: list[float],
        fitness: float
    ) -> None:
        """
        Archive a chromosome for potential inheritance.

        Args:
            job_id: Job type ID
            chromosome: Chromosome to archive
            fitness: Fitness score
        """
        if job_id not in self.archives:
            self.archives[job_id] = []

        self.archives[job_id].append((chromosome.copy(), fitness))

        # Keep only best chromosomes
        self.archives[job_id].sort(key=lambda x: x[1], reverse=True)
        self.archives[job_id] = self.archives[job_id][:self.max_archive_size]

    def get_inherited_chromosome(
        self,
        job_id: int,
        apply_mutation: bool = True
    ) -> Optional[list[float]]:
        """
        Get a chromosome to inherit for a new product.

        Selects from archive with probability proportional to fitness,
        then optionally applies mutation.

        Args:
            job_id: Job type ID
            apply_mutation: Whether to mutate the inherited chromosome

        Returns:
            Inherited chromosome, or None if no archive exists
        """
        if job_id not in self.archives or not self.archives[job_id]:
            return None

        archive = self.archives[job_id]

        # Select based on fitness (roulette wheel)
        total_fitness = sum(f for _, f in archive)
        if total_fitness <= 0:
            selected = random.choice(archive)[0]
        else:
            r = random.random() * total_fitness
            cumulative = 0.0
            selected = archive[0][0]  # Default
            for chromosome, fitness in archive:
                cumulative += fitness
                if cumulative >= r:
                    selected = chromosome
                    break

        chromosome = selected.copy()

        if apply_mutation:
            chromosome = self.genetic.mutate(chromosome)

        return chromosome

    def get_hybrid_chromosome(
        self,
        job_id: int,
        parent1_weights: dict[str, float],
        parent2_id: Optional[int] = None
    ) -> list[float]:
        """
        Create a hybrid chromosome from a parent and archived chromosomes.

        Args:
            job_id: Job type ID for archive lookup
            parent1_weights: Direct parent's weights
            parent2_id: Optional specific parent product ID

        Returns:
            Hybrid chromosome
        """
        parent1 = self.encoder.encode(parent1_weights)

        # Get second parent from archive
        parent2 = self.get_inherited_chromosome(job_id, apply_mutation=False)
        if parent2 is None:
            # No archive, just mutate parent1
            return self.genetic.mutate(parent1)

        # Crossover
        child1, _ = self.genetic.crossover(parent1, parent2)

        # Mutate
        return self.genetic.mutate(child1)

    def clear_archive(self, job_id: Optional[int] = None) -> None:
        """Clear archive(s)."""
        if job_id is not None:
            self.archives.pop(job_id, None)
        else:
            self.archives.clear()


def create_product_encoder() -> ChromosomeEncoder:
    """Create encoder for product strategy chromosomes."""
    from ..strategies.product_strategies import PRODUCT_STRATEGIES
    return ChromosomeEncoder(list(PRODUCT_STRATEGIES.keys()))


def create_machine_encoder() -> ChromosomeEncoder:
    """Create encoder for machine strategy chromosomes."""
    from ..strategies.machine_strategies import MACHINE_STRATEGIES
    return ChromosomeEncoder(list(MACHINE_STRATEGIES.keys()))
