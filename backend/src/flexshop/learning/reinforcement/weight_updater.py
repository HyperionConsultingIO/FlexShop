"""
Reinforcement Learning Weight Updater.

Implements the weight update formulas from the thesis (Chapter III):
- Reinforcement: S_i = S_i + sigma * (1 - S_i)
- Penalization: S_i = S_i - sigma * S_i
- Forgetting: S_j = lambda * S_j
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from uuid import UUID
import logging

from ...domain.events import WeightsUpdated, publish_event

logger = logging.getLogger(__name__)


@dataclass
class LearningConfig:
    """
    Configuration for the learning system.

    From Thesis (Chapter III):
    - lambda (forgetting_factor): Rate of forgetting old experiences
    - theta (performance_threshold): Threshold for positive reinforcement
    - sigma (reinforcement_signal): Strength of weight updates
    - mu (mutation_rate): Probability of genetic mutation

    Attributes:
        forgetting_factor: λ - Decay rate for non-selected strategies (0.0-1.0)
        performance_threshold: θ - Threshold for positive reinforcement (0.0-1.0)
        reinforcement_signal: σ - Strength of weight updates (0.0-1.0)
        min_weight: Minimum weight to prevent strategy elimination
        normalize_after_update: Whether to normalize weights to sum to 1.0
    """
    forgetting_factor: float = 0.9       # lambda
    performance_threshold: float = 0.7   # theta
    reinforcement_signal: float = 0.1    # sigma
    min_weight: float = 0.001            # Prevent zero weights
    normalize_after_update: bool = True
    emit_events: bool = True

    def __post_init__(self):
        """Validate configuration."""
        if not 0.0 <= self.forgetting_factor <= 1.0:
            raise ValueError("forgetting_factor must be between 0.0 and 1.0")
        if not 0.0 <= self.performance_threshold <= 1.0:
            raise ValueError("performance_threshold must be between 0.0 and 1.0")
        if not 0.0 <= self.reinforcement_signal <= 1.0:
            raise ValueError("reinforcement_signal must be between 0.0 and 1.0")


@dataclass
class WeightUpdater:
    """
    Updates strategy weights based on performance feedback.

    Implements reinforcement learning from the thesis:
    1. After a decision, evaluate performance
    2. If performance >= theta: reinforce the selected strategy
    3. If performance < theta: penalize the selected strategy
    4. Apply forgetting to non-selected strategies

    From Thesis (Chapter III, Sections 3.3 and 4.3):
    "L'apprentissage par renforcement permet d'adapter les poids des
    stratégies en fonction de leur performance observée."
    """
    config: LearningConfig = field(default_factory=LearningConfig)

    # Statistics tracking
    total_updates: int = 0
    reinforcements: int = 0
    penalizations: int = 0
    update_history: List[Dict] = field(default_factory=list, repr=False)

    def update_weights(
        self,
        weights: Dict[str, float],
        selected_strategy: str,
        performance: float,
        entity_type: str = "unknown",
        entity_id: Optional[UUID] = None,
        current_time: float = 0.0
    ) -> Dict[str, float]:
        """
        Update strategy weights based on performance.

        From Thesis:
        - If performance >= theta (good):
            S_i = S_i + sigma * (1 - S_i)  [reinforcement]
        - If performance < theta (poor):
            S_i = S_i - sigma * S_i         [penalization]
        - For non-selected strategies:
            S_j = lambda * S_j              [forgetting]

        Args:
            weights: Current strategy weights
            selected_strategy: Strategy that was used
            performance: Performance score (0.0 to 1.0)
            entity_type: Type of entity ("product" or "machine")
            entity_id: ID of the entity
            current_time: Current simulation time

        Returns:
            Updated weights dictionary
        """
        if selected_strategy not in weights:
            logger.warning(f"Strategy '{selected_strategy}' not in weights")
            return weights

        old_weights = weights.copy()
        new_weights = {}
        update_type = ""

        # Determine update type based on performance threshold
        is_good_performance = performance >= self.config.performance_threshold

        for strategy, weight in weights.items():
            if strategy == selected_strategy:
                if is_good_performance:
                    # Reinforcement: increase weight
                    new_weight = weight + self.config.reinforcement_signal * (1.0 - weight)
                    update_type = "reinforcement"
                    self.reinforcements += 1
                else:
                    # Penalization: decrease weight
                    new_weight = weight - self.config.reinforcement_signal * weight
                    update_type = "penalization"
                    self.penalizations += 1
            else:
                # Apply forgetting factor to non-selected strategies
                new_weight = self.config.forgetting_factor * weight

            # Ensure minimum weight
            new_weights[strategy] = max(self.config.min_weight, new_weight)

        # Normalize if configured
        if self.config.normalize_after_update:
            new_weights = self._normalize(new_weights)

        # Update statistics
        self.total_updates += 1
        self.update_history.append({
            "time": current_time,
            "entity_type": entity_type,
            "entity_id": str(entity_id) if entity_id else None,
            "selected_strategy": selected_strategy,
            "performance": performance,
            "update_type": update_type,
            "old_weights": old_weights,
            "new_weights": new_weights.copy()
        })

        # Emit event if configured
        if self.config.emit_events:
            event = WeightsUpdated(
                simulation_time=current_time,
                entity_type=entity_type,
                entity_id=entity_id,
                old_weights=old_weights,
                new_weights=new_weights,
                selected_strategy=selected_strategy,
                performance_score=performance,
                performance_threshold=self.config.performance_threshold,
                reinforcement_signal=self.config.reinforcement_signal,
                forgetting_factor=self.config.forgetting_factor,
                update_type=update_type
            )
            publish_event(event)

        logger.debug(
            f"Weight update: {selected_strategy} "
            f"({update_type}, perf={performance:.3f})"
        )

        return new_weights

    def _normalize(self, weights: Dict[str, float]) -> Dict[str, float]:
        """Normalize weights to sum to 1.0."""
        total = sum(weights.values())
        if total == 0:
            # Uniform if all zero
            n = len(weights)
            return {k: 1.0 / n for k in weights}
        return {k: v / total for k, v in weights.items()}

    def batch_update(
        self,
        weights: Dict[str, float],
        decisions: List[Tuple[str, float]],
        entity_type: str = "unknown",
        entity_id: Optional[UUID] = None,
        current_time: float = 0.0
    ) -> Dict[str, float]:
        """
        Apply multiple updates in batch.

        Useful for delayed learning where multiple decisions
        are evaluated together.

        Args:
            weights: Current weights
            decisions: List of (strategy, performance) tuples
            entity_type: Type of entity
            entity_id: ID of entity
            current_time: Current simulation time

        Returns:
            Updated weights after all updates
        """
        current_weights = weights.copy()

        for strategy, performance in decisions:
            current_weights = self.update_weights(
                weights=current_weights,
                selected_strategy=strategy,
                performance=performance,
                entity_type=entity_type,
                entity_id=entity_id,
                current_time=current_time
            )

        return current_weights

    def reset_statistics(self) -> None:
        """Reset learning statistics."""
        self.total_updates = 0
        self.reinforcements = 0
        self.penalizations = 0
        self.update_history.clear()

    def get_statistics(self) -> Dict:
        """Get learning statistics."""
        return {
            "total_updates": self.total_updates,
            "reinforcements": self.reinforcements,
            "penalizations": self.penalizations,
            "reinforcement_rate": (
                self.reinforcements / self.total_updates
                if self.total_updates > 0 else 0.0
            ),
            "config": {
                "forgetting_factor": self.config.forgetting_factor,
                "performance_threshold": self.config.performance_threshold,
                "reinforcement_signal": self.config.reinforcement_signal
            }
        }

    def get_weight_evolution(
        self,
        strategy: Optional[str] = None
    ) -> List[Tuple[float, Dict[str, float]]]:
        """
        Get weight evolution over time.

        Args:
            strategy: Specific strategy to track (None for all)

        Returns:
            List of (time, weights) tuples
        """
        evolution = []
        for record in self.update_history:
            time = record["time"]
            weights = record["new_weights"]
            if strategy:
                evolution.append((time, {strategy: weights.get(strategy, 0.0)}))
            else:
                evolution.append((time, weights))
        return evolution
