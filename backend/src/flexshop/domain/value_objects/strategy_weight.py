"""
StrategyWeight Value Object - Represents a strategy's learned weight.

Encapsulates the weight value and provides operations for reinforcement
learning updates as defined in the thesis.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional
import math


@dataclass(frozen=True)
class StrategyWeight:
    """
    Immutable value object representing a strategy weight.

    Weights are learned through reinforcement and used for
    probabilistic strategy selection.

    From Thesis (Chapter III):
    - Weights are updated based on performance feedback
    - Good decisions increase weight
    - Poor decisions decrease weight
    - Forgetting factor decays old weights

    Attributes:
        strategy_name: Name of the strategy
        weight: Current weight value (0.0 to 1.0)
        usage_count: How many times this strategy was selected
        last_updated: Last update timestamp (simulation time)
    """
    strategy_name: str
    weight: float
    usage_count: int = 0
    last_updated: float = 0.0

    def __post_init__(self):
        """Validate weight is in valid range."""
        if self.weight < 0.0:
            object.__setattr__(self, 'weight', 0.0)
        elif self.weight > 1.0:
            object.__setattr__(self, 'weight', 1.0)

    def reinforce(
        self,
        sigma: float,
        current_time: float
    ) -> "StrategyWeight":
        """
        Apply positive reinforcement.

        Formula from thesis: S_i = S_i + sigma * (1 - S_i)

        Args:
            sigma: Reinforcement signal strength
            current_time: Current simulation time

        Returns:
            New StrategyWeight with increased weight
        """
        new_weight = self.weight + sigma * (1.0 - self.weight)
        return StrategyWeight(
            strategy_name=self.strategy_name,
            weight=min(1.0, new_weight),
            usage_count=self.usage_count + 1,
            last_updated=current_time
        )

    def penalize(
        self,
        sigma: float,
        current_time: float
    ) -> "StrategyWeight":
        """
        Apply negative reinforcement (penalization).

        Formula from thesis: S_i = S_i - sigma * S_i

        Args:
            sigma: Penalization signal strength
            current_time: Current simulation time

        Returns:
            New StrategyWeight with decreased weight
        """
        new_weight = self.weight - sigma * self.weight
        return StrategyWeight(
            strategy_name=self.strategy_name,
            weight=max(0.001, new_weight),  # Minimum to avoid zero
            usage_count=self.usage_count + 1,
            last_updated=current_time
        )

    def apply_forgetting(
        self,
        lambda_factor: float,
        current_time: float
    ) -> "StrategyWeight":
        """
        Apply forgetting factor to decay weight.

        Formula from thesis: S_i = lambda * S_i

        Args:
            lambda_factor: Forgetting factor (0.0 to 1.0)
            current_time: Current simulation time

        Returns:
            New StrategyWeight with decayed weight
        """
        new_weight = lambda_factor * self.weight
        return StrategyWeight(
            strategy_name=self.strategy_name,
            weight=max(0.001, new_weight),
            usage_count=self.usage_count,
            last_updated=current_time
        )

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "strategy_name": self.strategy_name,
            "weight": self.weight,
            "usage_count": self.usage_count,
            "last_updated": self.last_updated
        }


@dataclass(frozen=True)
class StrategyWeightSet:
    """
    Immutable collection of strategy weights.

    Manages a normalized set of weights for all strategies.
    """
    weights: tuple  # Tuple of StrategyWeight objects

    @classmethod
    def uniform(cls, strategy_names: List[str]) -> "StrategyWeightSet":
        """Create with uniform weights."""
        n = len(strategy_names)
        weight = 1.0 / n
        weights = tuple(
            StrategyWeight(strategy_name=s, weight=weight)
            for s in strategy_names
        )
        return cls(weights=weights)

    @classmethod
    def from_dict(cls, weight_dict: Dict[str, float]) -> "StrategyWeightSet":
        """Create from dictionary, normalizing weights."""
        total = sum(weight_dict.values())
        if total == 0:
            total = 1.0

        weights = tuple(
            StrategyWeight(strategy_name=s, weight=w / total)
            for s, w in sorted(weight_dict.items())
        )
        return cls(weights=weights)

    def get_weight(self, strategy_name: str) -> float:
        """Get weight for a strategy."""
        for w in self.weights:
            if w.strategy_name == strategy_name:
                return w.weight
        raise ValueError(f"Strategy '{strategy_name}' not found")

    def to_dict(self) -> Dict[str, float]:
        """Convert to strategy->weight dictionary."""
        return {w.strategy_name: w.weight for w in self.weights}

    def update(
        self,
        selected_strategy: str,
        performance: float,
        theta: float,
        sigma: float,
        lambda_factor: float,
        current_time: float
    ) -> "StrategyWeightSet":
        """
        Update weights based on performance feedback.

        Args:
            selected_strategy: Strategy that was used
            performance: Performance score (0.0 to 1.0)
            theta: Performance threshold
            sigma: Reinforcement/penalization signal
            lambda_factor: Forgetting factor
            current_time: Current simulation time

        Returns:
            New StrategyWeightSet with updated weights
        """
        new_weights = []

        for w in self.weights:
            if w.strategy_name == selected_strategy:
                # Apply reinforcement or penalization
                if performance >= theta:
                    new_w = w.reinforce(sigma, current_time)
                else:
                    new_w = w.penalize(sigma, current_time)
            else:
                # Apply forgetting to non-selected strategies
                new_w = w.apply_forgetting(lambda_factor, current_time)

            new_weights.append(new_w)

        # Normalize
        total = sum(w.weight for w in new_weights)
        normalized = tuple(
            StrategyWeight(
                strategy_name=w.strategy_name,
                weight=w.weight / total,
                usage_count=w.usage_count,
                last_updated=w.last_updated
            )
            for w in new_weights
        )

        return StrategyWeightSet(weights=normalized)

    def normalize(self) -> "StrategyWeightSet":
        """Return normalized copy."""
        total = sum(w.weight for w in self.weights)
        if total == 0:
            total = 1.0

        normalized = tuple(
            StrategyWeight(
                strategy_name=w.strategy_name,
                weight=w.weight / total,
                usage_count=w.usage_count,
                last_updated=w.last_updated
            )
            for w in self.weights
        )
        return StrategyWeightSet(weights=normalized)

    def entropy(self) -> float:
        """Calculate entropy of the weight distribution."""
        return -sum(
            w.weight * math.log(w.weight) if w.weight > 0 else 0
            for w in self.weights
        )

    def dominant(self) -> StrategyWeight:
        """Get strategy with highest weight."""
        return max(self.weights, key=lambda w: w.weight)

    def __len__(self) -> int:
        return len(self.weights)

    def __iter__(self):
        return iter(self.weights)
