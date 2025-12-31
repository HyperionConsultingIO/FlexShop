"""
Genetic Algorithm Operators.

Implements genetic operations from the thesis (Chapter III):
- Selection: Tournament, Roulette Wheel, Rank-based
- Crossover: Single-point, Two-point, Uniform
- Mutation: Gaussian, Uniform, Creep
"""

from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Callable
from enum import Enum
import random
import math

from ...domain.value_objects.chromosome import Chromosome
from ...domain.events import ChromosomeMutated, ChromosomeCrossover, publish_event


class SelectionMethod(Enum):
    """Selection methods for genetic algorithms."""
    TOURNAMENT = "tournament"
    ROULETTE_WHEEL = "roulette_wheel"
    RANK = "rank"
    ELITIST = "elitist"


class CrossoverMethod(Enum):
    """Crossover methods."""
    SINGLE_POINT = "single_point"
    TWO_POINT = "two_point"
    UNIFORM = "uniform"
    ARITHMETIC = "arithmetic"


class MutationMethod(Enum):
    """Mutation methods."""
    GAUSSIAN = "gaussian"
    UNIFORM = "uniform"
    CREEP = "creep"


@dataclass
class GeneticOperators:
    """
    Genetic algorithm operators for strategy chromosome evolution.

    From Thesis (Chapter III, Section 4.3):
    "L'algorithme génétique permet d'explorer l'espace des solutions
    en combinant les meilleures stratégies observées."

    Parameters:
        mutation_rate: Probability of gene mutation (mu from thesis)
        crossover_rate: Probability of crossover
        mutation_strength: Magnitude of mutations
        selection_method: How to select parents
        crossover_method: How to perform crossover
        mutation_method: How to perform mutation
        elitism_count: Number of best individuals to preserve
    """
    mutation_rate: float = 0.05
    crossover_rate: float = 0.8
    mutation_strength: float = 0.1
    selection_method: SelectionMethod = SelectionMethod.TOURNAMENT
    crossover_method: CrossoverMethod = CrossoverMethod.SINGLE_POINT
    mutation_method: MutationMethod = MutationMethod.GAUSSIAN
    elitism_count: int = 2
    tournament_size: int = 3
    emit_events: bool = True

    _rng: random.Random = field(default_factory=random.Random, repr=False)

    def set_seed(self, seed: int) -> None:
        """Set random seed for reproducibility."""
        self._rng = random.Random(seed)

    # Selection Operations

    def select(
        self,
        population: List[Tuple[Chromosome, float]],
        count: int = 1
    ) -> List[Chromosome]:
        """
        Select chromosomes from population based on fitness.

        Args:
            population: List of (chromosome, fitness) tuples
            count: Number of chromosomes to select

        Returns:
            List of selected chromosomes
        """
        if not population:
            return []

        if self.selection_method == SelectionMethod.TOURNAMENT:
            return [self._tournament_select(population) for _ in range(count)]
        elif self.selection_method == SelectionMethod.ROULETTE_WHEEL:
            return [self._roulette_select(population) for _ in range(count)]
        elif self.selection_method == SelectionMethod.RANK:
            return [self._rank_select(population) for _ in range(count)]
        else:
            return [self._tournament_select(population) for _ in range(count)]

    def _tournament_select(
        self,
        population: List[Tuple[Chromosome, float]]
    ) -> Chromosome:
        """Tournament selection: pick best from random subset."""
        tournament = self._rng.sample(
            population,
            min(self.tournament_size, len(population))
        )
        winner = max(tournament, key=lambda x: x[1])
        return winner[0]

    def _roulette_select(
        self,
        population: List[Tuple[Chromosome, float]]
    ) -> Chromosome:
        """Roulette wheel selection: probability proportional to fitness."""
        total_fitness = sum(f for _, f in population)
        if total_fitness <= 0:
            return self._rng.choice(population)[0]

        r = self._rng.random() * total_fitness
        cumulative = 0.0

        for chromosome, fitness in population:
            cumulative += fitness
            if r <= cumulative:
                return chromosome

        return population[-1][0]

    def _rank_select(
        self,
        population: List[Tuple[Chromosome, float]]
    ) -> Chromosome:
        """Rank-based selection: probability based on rank, not raw fitness."""
        sorted_pop = sorted(population, key=lambda x: x[1])
        n = len(sorted_pop)

        # Linear ranking
        ranks = list(range(1, n + 1))
        total_rank = sum(ranks)

        r = self._rng.random() * total_rank
        cumulative = 0.0

        for i, (chromosome, _) in enumerate(sorted_pop):
            cumulative += ranks[i]
            if r <= cumulative:
                return chromosome

        return sorted_pop[-1][0]

    # Crossover Operations

    def crossover(
        self,
        parent1: Chromosome,
        parent2: Chromosome
    ) -> Tuple[Chromosome, Chromosome]:
        """
        Perform crossover between two parent chromosomes.

        From Thesis: Combines genetic material from two parents
        to create offspring with mixed characteristics.

        Args:
            parent1: First parent chromosome
            parent2: Second parent chromosome

        Returns:
            Tuple of two offspring chromosomes
        """
        # Check if crossover should occur
        if self._rng.random() > self.crossover_rate:
            return parent1, parent2

        if parent1.strategy_names != parent2.strategy_names:
            raise ValueError("Parents must have same strategy names")

        if self.crossover_method == CrossoverMethod.SINGLE_POINT:
            children = self._single_point_crossover(parent1, parent2)
        elif self.crossover_method == CrossoverMethod.TWO_POINT:
            children = self._two_point_crossover(parent1, parent2)
        elif self.crossover_method == CrossoverMethod.UNIFORM:
            children = self._uniform_crossover(parent1, parent2)
        elif self.crossover_method == CrossoverMethod.ARITHMETIC:
            children = self._arithmetic_crossover(parent1, parent2)
        else:
            children = self._single_point_crossover(parent1, parent2)

        # Emit event if configured
        if self.emit_events:
            event = ChromosomeCrossover(
                crossover_point=len(parent1.genes) // 2,
                parent1_genes=parent1.genes,
                parent2_genes=parent2.genes,
                child1_genes=children[0].genes,
                child2_genes=children[1].genes
            )
            publish_event(event)

        return children

    def _single_point_crossover(
        self,
        parent1: Chromosome,
        parent2: Chromosome
    ) -> Tuple[Chromosome, Chromosome]:
        """Single-point crossover."""
        n = len(parent1.genes)
        point = self._rng.randint(1, n - 1)

        child1_genes = parent1.genes[:point] + parent2.genes[point:]
        child2_genes = parent2.genes[:point] + parent1.genes[point:]

        return (
            self._normalize_chromosome(child1_genes, parent1.strategy_names),
            self._normalize_chromosome(child2_genes, parent1.strategy_names)
        )

    def _two_point_crossover(
        self,
        parent1: Chromosome,
        parent2: Chromosome
    ) -> Tuple[Chromosome, Chromosome]:
        """Two-point crossover."""
        n = len(parent1.genes)
        point1 = self._rng.randint(0, n - 2)
        point2 = self._rng.randint(point1 + 1, n)

        child1_genes = (
            parent1.genes[:point1] +
            parent2.genes[point1:point2] +
            parent1.genes[point2:]
        )
        child2_genes = (
            parent2.genes[:point1] +
            parent1.genes[point1:point2] +
            parent2.genes[point2:]
        )

        return (
            self._normalize_chromosome(child1_genes, parent1.strategy_names),
            self._normalize_chromosome(child2_genes, parent1.strategy_names)
        )

    def _uniform_crossover(
        self,
        parent1: Chromosome,
        parent2: Chromosome
    ) -> Tuple[Chromosome, Chromosome]:
        """Uniform crossover: each gene randomly from either parent."""
        child1_genes = []
        child2_genes = []

        for g1, g2 in zip(parent1.genes, parent2.genes):
            if self._rng.random() < 0.5:
                child1_genes.append(g1)
                child2_genes.append(g2)
            else:
                child1_genes.append(g2)
                child2_genes.append(g1)

        return (
            self._normalize_chromosome(tuple(child1_genes), parent1.strategy_names),
            self._normalize_chromosome(tuple(child2_genes), parent1.strategy_names)
        )

    def _arithmetic_crossover(
        self,
        parent1: Chromosome,
        parent2: Chromosome
    ) -> Tuple[Chromosome, Chromosome]:
        """Arithmetic crossover: weighted average of parents."""
        alpha = self._rng.random()

        child1_genes = tuple(
            alpha * g1 + (1 - alpha) * g2
            for g1, g2 in zip(parent1.genes, parent2.genes)
        )
        child2_genes = tuple(
            (1 - alpha) * g1 + alpha * g2
            for g1, g2 in zip(parent1.genes, parent2.genes)
        )

        return (
            self._normalize_chromosome(child1_genes, parent1.strategy_names),
            self._normalize_chromosome(child2_genes, parent1.strategy_names)
        )

    # Mutation Operations

    def mutate(self, chromosome: Chromosome) -> Chromosome:
        """
        Mutate chromosome genes.

        From Thesis: Introduces variation by randomly modifying genes.
        Each gene has mutation_rate probability of being mutated.

        Args:
            chromosome: Chromosome to mutate

        Returns:
            Mutated chromosome (may be same as input if no mutation)
        """
        genes = list(chromosome.genes)
        mutated = False
        genes_mutated = 0
        total_magnitude = 0.0

        for i in range(len(genes)):
            if self._rng.random() < self.mutation_rate:
                old_value = genes[i]

                if self.mutation_method == MutationMethod.GAUSSIAN:
                    delta = self._rng.gauss(0, self.mutation_strength)
                elif self.mutation_method == MutationMethod.UNIFORM:
                    delta = self._rng.uniform(
                        -self.mutation_strength,
                        self.mutation_strength
                    )
                elif self.mutation_method == MutationMethod.CREEP:
                    delta = self._rng.choice([-1, 1]) * self.mutation_strength * 0.5
                else:
                    delta = self._rng.gauss(0, self.mutation_strength)

                genes[i] = max(0.001, genes[i] + delta)
                mutated = True
                genes_mutated += 1
                total_magnitude += abs(genes[i] - old_value)

        if not mutated:
            return chromosome

        # Normalize
        total = sum(genes)
        normalized_genes = tuple(g / total for g in genes)

        new_chromosome = Chromosome(
            genes=normalized_genes,
            strategy_names=chromosome.strategy_names
        )

        # Emit event if configured
        if self.emit_events:
            event = ChromosomeMutated(
                old_genes=chromosome.genes,
                new_genes=new_chromosome.genes,
                strategy_names=chromosome.strategy_names,
                mutation_rate=self.mutation_rate,
                genes_mutated=genes_mutated,
                mutation_magnitude=total_magnitude / genes_mutated if genes_mutated > 0 else 0.0
            )
            publish_event(event)

        return new_chromosome

    # Utility Methods

    def _normalize_chromosome(
        self,
        genes: Tuple[float, ...],
        strategy_names: Tuple[str, ...]
    ) -> Chromosome:
        """Create normalized chromosome from genes."""
        genes_list = [max(0.001, g) for g in genes]
        total = sum(genes_list)
        normalized = tuple(g / total for g in genes_list)
        return Chromosome(genes=normalized, strategy_names=strategy_names)

    def calculate_diversity(
        self,
        population: List[Chromosome]
    ) -> float:
        """
        Calculate population diversity.

        Average pairwise distance between chromosomes.
        """
        if len(population) < 2:
            return 0.0

        total_distance = 0.0
        count = 0

        for i, c1 in enumerate(population):
            for c2 in population[i + 1:]:
                total_distance += c1.distance(c2)
                count += 1

        return total_distance / count if count > 0 else 0.0

    def get_elite(
        self,
        population: List[Tuple[Chromosome, float]]
    ) -> List[Chromosome]:
        """Get elite individuals (best fitness)."""
        sorted_pop = sorted(population, key=lambda x: x[1], reverse=True)
        return [c for c, _ in sorted_pop[:self.elitism_count]]
