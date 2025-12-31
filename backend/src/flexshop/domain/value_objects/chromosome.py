"""
Chromosome Value Object - Genetic encoding of strategy preferences.

Implements the genetic algorithm chromosome from the thesis (Chapter III).
Each gene represents the weight/preference for a scheduling strategy.
"""

from dataclasses import dataclass
from typing import List, Dict, Tuple, Optional, Any
import random as random_module
import math


@dataclass(frozen=True)
class Chromosome:
    """
    Genetic encoding of strategy preferences.

    Immutable value object representing a product's or machine's
    strategy preferences encoded as a chromosome for genetic operations.

    From Thesis (Chapter III, Section 4.3):
    - Each gene represents preference weight for a strategy
    - Supports crossover and mutation operations
    - Enables evolutionary learning across product generations

    Attributes:
        genes: Tuple of strategy weights (normalized to sum to 1.0)
        strategy_names: Tuple of strategy names corresponding to genes
    """
    genes: Tuple[float, ...]
    strategy_names: Tuple[str, ...]

    def __post_init__(self):
        """Validate chromosome."""
        if len(self.genes) != len(self.strategy_names):
            raise ValueError(
                f"Gene count ({len(self.genes)}) must match "
                f"strategy count ({len(self.strategy_names)})"
            )

    @classmethod
    def random(cls, strategy_names: List[str]) -> "Chromosome":
        """
        Create chromosome with random normalized weights.

        Args:
            strategy_names: List of strategy names

        Returns:
            Chromosome with random weights summing to 1.0
        """
        raw_genes = [random_module.random() for _ in strategy_names]
        total = sum(raw_genes)
        genes = tuple(g / total for g in raw_genes)
        return cls(genes=genes, strategy_names=tuple(strategy_names))

    @classmethod
    def uniform(cls, strategy_names: List[str]) -> "Chromosome":
        """
        Create chromosome with equal weights.

        Args:
            strategy_names: List of strategy names

        Returns:
            Chromosome with uniform weights (1/n each)
        """
        n = len(strategy_names)
        genes = tuple(1.0 / n for _ in strategy_names)
        return cls(genes=genes, strategy_names=tuple(strategy_names))

    @classmethod
    def from_weights(
        cls,
        weights: Dict[str, float],
        normalize: bool = True
    ) -> "Chromosome":
        """
        Create chromosome from weight dictionary.

        Args:
            weights: Dictionary of strategy -> weight
            normalize: Whether to normalize weights to sum to 1.0

        Returns:
            Chromosome with specified weights
        """
        strategy_names = tuple(sorted(weights.keys()))
        raw_genes = [weights[s] for s in strategy_names]

        if normalize:
            total = sum(raw_genes)
            if total > 0:
                genes = tuple(g / total for g in raw_genes)
            else:
                genes = tuple(1.0 / len(raw_genes) for _ in raw_genes)
        else:
            genes = tuple(raw_genes)

        return cls(genes=genes, strategy_names=strategy_names)

    def get_weight(self, strategy: str) -> float:
        """
        Get weight for a specific strategy.

        Args:
            strategy: Strategy name

        Returns:
            Weight value (0.0 to 1.0)

        Raises:
            ValueError: If strategy not in chromosome
        """
        try:
            idx = self.strategy_names.index(strategy)
            return self.genes[idx]
        except ValueError:
            raise ValueError(f"Strategy '{strategy}' not in chromosome")

    def to_dict(self) -> Dict[str, float]:
        """Convert to strategy->weight mapping."""
        return dict(zip(self.strategy_names, self.genes))

    def select_strategy(self, rng: Any = None) -> str:
        """
        Select a strategy using roulette wheel selection.

        Higher weight = higher probability of selection.

        Args:
            rng: Random number generator (optional, random.Random instance)

        Returns:
            Selected strategy name
        """
        if rng is None:
            rng = random_module.Random()

        r = rng.random()
        cumulative = 0.0

        for strategy, weight in zip(self.strategy_names, self.genes):
            cumulative += weight
            if r <= cumulative:
                return strategy

        # Fallback to last strategy (shouldn't happen with normalized weights)
        return self.strategy_names[-1]

    def crossover(
        self,
        other: "Chromosome",
        crossover_point: Optional[int] = None,
        rng: Any = None
    ) -> Tuple["Chromosome", "Chromosome"]:
        """
        Single-point crossover with another chromosome.

        From Thesis: Combines genetic material from two parents
        to create offspring with mixed characteristics.

        Args:
            other: Other parent chromosome
            crossover_point: Point to split (random if None)
            rng: Random number generator (random.Random instance)

        Returns:
            Tuple of two offspring chromosomes
        """
        if self.strategy_names != other.strategy_names:
            raise ValueError("Chromosomes must have same strategies")

        if rng is None:
            rng = random_module.Random()

        n = len(self.genes)
        if crossover_point is None:
            crossover_point = rng.randint(1, n - 1)

        # Create children by swapping genes at crossover point
        child1_genes = self.genes[:crossover_point] + other.genes[crossover_point:]
        child2_genes = other.genes[:crossover_point] + self.genes[crossover_point:]

        # Normalize
        def normalize(genes: Tuple[float, ...]) -> Tuple[float, ...]:
            total = sum(genes)
            return tuple(g / total for g in genes)

        return (
            Chromosome(genes=normalize(child1_genes), strategy_names=self.strategy_names),
            Chromosome(genes=normalize(child2_genes), strategy_names=self.strategy_names)
        )

    def mutate(
        self,
        mutation_rate: float = 0.05,
        mutation_strength: float = 0.1,
        rng: Any = None
    ) -> "Chromosome":
        """
        Mutate chromosome genes.

        From Thesis: Introduces variation by randomly modifying genes.
        Each gene has mutation_rate probability of being mutated.

        Args:
            mutation_rate: Probability of mutating each gene (mu from thesis)
            mutation_strength: Magnitude of mutations
            rng: Random number generator (random.Random instance)

        Returns:
            Mutated chromosome
        """
        if rng is None:
            rng = random_module.Random()

        genes = list(self.genes)
        mutated = False

        for i in range(len(genes)):
            if rng.random() < mutation_rate:
                # Gaussian perturbation
                delta = rng.gauss(0, mutation_strength)
                genes[i] = max(0.001, genes[i] + delta)  # Keep positive
                mutated = True

        if mutated:
            # Normalize
            total = sum(genes)
            genes = [g / total for g in genes]

        return Chromosome(genes=tuple(genes), strategy_names=self.strategy_names)

    def distance(self, other: "Chromosome") -> float:
        """
        Calculate Euclidean distance to another chromosome.

        Useful for measuring diversity in population.
        """
        if self.strategy_names != other.strategy_names:
            raise ValueError("Chromosomes must have same strategies")

        return math.sqrt(
            sum((a - b) ** 2 for a, b in zip(self.genes, other.genes))
        )

    def entropy(self) -> float:
        """
        Calculate entropy of the weight distribution.

        Higher entropy = more uniform distribution.
        Lower entropy = more concentrated preferences.
        """
        return -sum(
            g * math.log(g) if g > 0 else 0
            for g in self.genes
        )

    def dominant_strategy(self) -> Tuple[str, float]:
        """Get the strategy with highest weight."""
        max_idx = self.genes.index(max(self.genes))
        return self.strategy_names[max_idx], self.genes[max_idx]

    def __len__(self) -> int:
        return len(self.genes)

    def __repr__(self) -> str:
        pairs = [f"{s}:{w:.3f}" for s, w in zip(self.strategy_names, self.genes)]
        return f"Chromosome({', '.join(pairs)})"
