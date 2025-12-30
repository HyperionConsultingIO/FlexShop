"""
Reinforcement learning module for strategy weight adaptation.

Implements the learning algorithm from the thesis by Salah Ben Hédi Bousbia (2006),
Chapter III: "Modele d'apprentissage par renforcement".

Key concepts:
- Strategy weights (coefficients) evolve based on performance
- Good performance reinforces the chosen strategy
- Poor performance penalizes the chosen strategy
- Forgetting factor ensures recent decisions have more weight
"""

import random
from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional, Callable

if TYPE_CHECKING:
    from ..models.product import Product
    from ..models.machine import Machine


@dataclass
class LearningParameters:
    """
    Parameters for the reinforcement learning algorithm.

    From the thesis:
    - lambda (forgetting_factor): Decay factor for old decisions
    - theta (performance_threshold): Threshold for good/bad performance
    - sigma (reinforcement_signal): Strength of weight updates
    - mu (mutation_rate): Probability of random mutation (for genetic ops)

    Attributes:
        forgetting_factor: Lambda - decay for old decisions (0.8-0.99)
        performance_threshold: Theta - what's considered good (0.5-0.9)
        reinforcement_signal: Sigma - update strength (0.05-0.2)
        min_weight: Minimum allowed weight for any strategy
        max_weight: Maximum allowed weight for any strategy
    """
    forgetting_factor: float = 0.9
    performance_threshold: float = 0.7
    reinforcement_signal: float = 0.1
    min_weight: float = 0.01
    max_weight: float = 1.0

    def validate(self) -> None:
        """Validate parameter values."""
        if not 0 < self.forgetting_factor <= 1:
            raise ValueError("forgetting_factor must be in (0, 1]")
        if not 0 < self.performance_threshold < 1:
            raise ValueError("performance_threshold must be in (0, 1)")
        if not 0 < self.reinforcement_signal < 1:
            raise ValueError("reinforcement_signal must be in (0, 1)")
        if self.min_weight >= self.max_weight:
            raise ValueError("min_weight must be less than max_weight")


class PerformanceCalculator:
    """
    Calculates performance metrics for learning feedback.

    Different metrics can be used depending on the optimization objective:
    - Flow time minimization
    - Makespan minimization
    - Tardiness minimization
    - Utilization maximization
    """

    @staticmethod
    def calculate_flow_time_performance(
        actual_flow_time: float,
        expected_flow_time: float
    ) -> float:
        """
        Calculate performance based on flow time.

        Performance = expected / actual (capped at 1.0)
        Better (shorter) flow time = higher performance.

        Args:
            actual_flow_time: Actual time product spent in system
            expected_flow_time: Estimated/target flow time

        Returns:
            Performance score in [0, 1]
        """
        if actual_flow_time <= 0:
            return 1.0
        if expected_flow_time <= 0:
            return 0.5

        ratio = expected_flow_time / actual_flow_time
        return min(ratio, 1.0)

    @staticmethod
    def calculate_tardiness_performance(
        completion_time: float,
        due_date: Optional[float]
    ) -> float:
        """
        Calculate performance based on meeting due date.

        On-time or early = 1.0
        Late = decreasing based on how late

        Args:
            completion_time: When product completed
            due_date: Target completion time (None = no deadline)

        Returns:
            Performance score in [0, 1]
        """
        if due_date is None:
            return 0.8  # No deadline = neutral performance

        if completion_time <= due_date:
            return 1.0  # On time

        # Late: penalize based on lateness
        lateness = completion_time - due_date
        # Performance decreases with lateness, minimum 0.1
        return max(0.1, 1.0 - (lateness / due_date))

    @staticmethod
    def calculate_utilization_performance(utilization: float) -> float:
        """
        Calculate performance based on machine utilization.

        Higher utilization = better performance.

        Args:
            utilization: Machine utilization ratio [0, 1]

        Returns:
            Performance score in [0, 1]
        """
        return min(max(utilization, 0), 1.0)

    @staticmethod
    def calculate_queue_performance(
        queue_time: float,
        processing_time: float
    ) -> float:
        """
        Calculate performance based on queue wait time.

        Low queue time relative to processing = good performance.

        Args:
            queue_time: Time spent waiting in queue
            processing_time: Actual processing time

        Returns:
            Performance score in [0, 1]
        """
        if processing_time <= 0:
            return 0.5

        # Ratio of processing to total time
        total_time = queue_time + processing_time
        return processing_time / total_time

    @staticmethod
    def calculate_composite_performance(
        flow_time_perf: float = 0.0,
        tardiness_perf: float = 0.0,
        utilization_perf: float = 0.0,
        queue_perf: float = 0.0,
        weights: Optional[dict[str, float]] = None
    ) -> float:
        """
        Calculate weighted composite performance.

        Args:
            flow_time_perf: Flow time performance component
            tardiness_perf: Tardiness performance component
            utilization_perf: Utilization performance component
            queue_perf: Queue time performance component
            weights: Optional weights for each component

        Returns:
            Weighted average performance in [0, 1]
        """
        if weights is None:
            weights = {
                "flow_time": 0.3,
                "tardiness": 0.3,
                "utilization": 0.2,
                "queue": 0.2
            }

        total = (
            weights.get("flow_time", 0) * flow_time_perf +
            weights.get("tardiness", 0) * tardiness_perf +
            weights.get("utilization", 0) * utilization_perf +
            weights.get("queue", 0) * queue_perf
        )

        weight_sum = sum(weights.values())
        return total / weight_sum if weight_sum > 0 else 0.5


class ReinforcementLearner:
    """
    Reinforcement learning engine for strategy weight adaptation.

    Implements the core learning algorithm from the thesis:

    1. Entity makes decision using weighted strategy selection
    2. Performance is measured after decision outcome
    3. If performance >= threshold: reinforce chosen strategy
       Else: penalize chosen strategy
    4. Apply forgetting to all weights
    5. Normalize weights

    The update formulas (from thesis):
    - Reinforcement: S_i = S_i + sigma * (1 - S_i)
    - Penalization: S_i = S_i - sigma * S_i

    Where:
    - S_i is the weight for strategy i
    - sigma is the reinforcement signal strength
    """

    def __init__(self, params: Optional[LearningParameters] = None):
        """
        Initialize the reinforcement learner.

        Args:
            params: Learning parameters (uses defaults if None)
        """
        self.params = params or LearningParameters()
        self.params.validate()

        # Statistics
        self.total_updates = 0
        self.reinforcements = 0
        self.penalizations = 0

    def select_strategy(
        self,
        weights: dict[str, float],
        available_strategies: Optional[list[str]] = None
    ) -> str:
        """
        Select a strategy using roulette wheel selection.

        Probability of selection is proportional to weight.

        Args:
            weights: Dict of strategy_code -> weight
            available_strategies: Limit to these strategies (None = all)

        Returns:
            Selected strategy code
        """
        if available_strategies is not None:
            weights = {k: v for k, v in weights.items() if k in available_strategies}

        if not weights:
            raise ValueError("No strategies available for selection")

        # Roulette wheel selection
        total_weight = sum(weights.values())
        if total_weight <= 0:
            # Equal probability if all weights are zero
            return random.choice(list(weights.keys()))

        r = random.random() * total_weight
        cumulative = 0.0

        for strategy_code, weight in weights.items():
            cumulative += weight
            if cumulative >= r:
                return strategy_code

        # Fallback (shouldn't reach here)
        return list(weights.keys())[-1]

    def update_weights(
        self,
        weights: dict[str, float],
        chosen_strategy: str,
        performance: float
    ) -> dict[str, float]:
        """
        Update strategy weights based on performance.

        Args:
            weights: Current strategy weights
            chosen_strategy: Strategy that was used
            performance: Measured performance [0, 1]

        Returns:
            Updated weights dictionary
        """
        self.total_updates += 1
        updated_weights = weights.copy()
        sigma = self.params.reinforcement_signal

        if performance >= self.params.performance_threshold:
            # Reinforce: S_i = S_i + sigma * (1 - S_i)
            current = updated_weights.get(chosen_strategy, 0.5)
            updated_weights[chosen_strategy] = current + sigma * (1.0 - current)
            self.reinforcements += 1
        else:
            # Penalize: S_i = S_i - sigma * S_i
            current = updated_weights.get(chosen_strategy, 0.5)
            updated_weights[chosen_strategy] = current - sigma * current
            self.penalizations += 1

        # Clamp weights to valid range
        updated_weights = self._clamp_weights(updated_weights)

        # Normalize weights
        updated_weights = self._normalize_weights(updated_weights)

        return updated_weights

    def apply_forgetting(self, weights: dict[str, float]) -> dict[str, float]:
        """
        Apply forgetting factor to weights.

        This gradually reduces the influence of past learning,
        allowing adaptation to changing conditions.

        Args:
            weights: Current weights

        Returns:
            Decayed weights (moved toward neutral)
        """
        lambda_factor = self.params.forgetting_factor
        neutral = 1.0 / len(weights) if weights else 0.5

        decayed = {}
        for strategy, weight in weights.items():
            # Move weight toward neutral by factor lambda
            decayed[strategy] = lambda_factor * weight + (1 - lambda_factor) * neutral

        return self._normalize_weights(decayed)

    def _clamp_weights(self, weights: dict[str, float]) -> dict[str, float]:
        """Clamp weights to valid range."""
        return {
            k: max(self.params.min_weight, min(self.params.max_weight, v))
            for k, v in weights.items()
        }

    def _normalize_weights(self, weights: dict[str, float]) -> dict[str, float]:
        """Normalize weights to sum to 1.0."""
        total = sum(weights.values())
        if total <= 0:
            # Reset to equal weights
            n = len(weights)
            return {k: 1.0 / n for k in weights}

        return {k: v / total for k, v in weights.items()}

    def get_statistics(self) -> dict:
        """Get learning statistics."""
        return {
            "total_updates": self.total_updates,
            "reinforcements": self.reinforcements,
            "penalizations": self.penalizations,
            "reinforcement_rate": (
                self.reinforcements / self.total_updates
                if self.total_updates > 0 else 0
            )
        }

    def reset_statistics(self) -> None:
        """Reset learning statistics."""
        self.total_updates = 0
        self.reinforcements = 0
        self.penalizations = 0


class AdaptiveLearner(ReinforcementLearner):
    """
    Extended reinforcement learner with adaptive parameters.

    Adjusts learning parameters based on observed performance trends.
    """

    def __init__(
        self,
        params: Optional[LearningParameters] = None,
        adaptation_window: int = 20
    ):
        """
        Initialize adaptive learner.

        Args:
            params: Base learning parameters
            adaptation_window: Number of recent performances to consider
        """
        super().__init__(params)
        self.adaptation_window = adaptation_window
        self.performance_history: list[float] = []

    def update_weights(
        self,
        weights: dict[str, float],
        chosen_strategy: str,
        performance: float
    ) -> dict[str, float]:
        """Update weights with adaptive parameter adjustment."""
        # Track performance
        self.performance_history.append(performance)
        if len(self.performance_history) > self.adaptation_window:
            self.performance_history.pop(0)

        # Adapt parameters based on trend
        self._adapt_parameters()

        # Use parent's update logic
        return super().update_weights(weights, chosen_strategy, performance)

    def _adapt_parameters(self) -> None:
        """Adapt learning parameters based on performance trend."""
        if len(self.performance_history) < self.adaptation_window // 2:
            return

        # Calculate recent average
        recent = self.performance_history[-self.adaptation_window // 2:]
        older = self.performance_history[:-self.adaptation_window // 2]

        recent_avg = sum(recent) / len(recent) if recent else 0
        older_avg = sum(older) / len(older) if older else 0

        # If performance is improving, reduce exploration (lower sigma)
        if recent_avg > older_avg + 0.05:
            self.params.reinforcement_signal = max(
                0.02, self.params.reinforcement_signal * 0.95
            )
        # If performance is declining, increase exploration
        elif recent_avg < older_avg - 0.05:
            self.params.reinforcement_signal = min(
                0.3, self.params.reinforcement_signal * 1.05
            )


def create_default_product_weights() -> dict[str, float]:
    """Create default equal weights for product strategies."""
    from ..strategies.product_strategies import PRODUCT_STRATEGIES
    n = len(PRODUCT_STRATEGIES)
    return {code: 1.0 / n for code in PRODUCT_STRATEGIES.keys()}


def create_default_machine_weights() -> dict[str, float]:
    """Create default equal weights for machine strategies."""
    from ..strategies.machine_strategies import MACHINE_STRATEGIES
    n = len(MACHINE_STRATEGIES)
    return {code: 1.0 / n for code in MACHINE_STRATEGIES.keys()}
