"""
Performance Evaluator.

Evaluates decision performance for reinforcement learning feedback.
Maps various metrics to a normalized performance score (0.0 to 1.0).
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Callable
from enum import Enum
import math


class PerformanceMetric(Enum):
    """Available performance metrics for evaluation."""
    FLOW_TIME = "flow_time"           # Time in system
    TARDINESS = "tardiness"           # Delay beyond due date
    UTILIZATION = "utilization"       # Machine busy percentage
    QUEUE_TIME = "queue_time"         # Time spent waiting
    THROUGHPUT = "throughput"         # Products per time
    MAKESPAN = "makespan"             # Total completion time
    PROCESSING_TIME = "processing_time"  # Actual processing duration
    SLACK = "slack"                   # Time until deadline


@dataclass
class PerformanceEvaluator:
    """
    Evaluates performance of scheduling decisions.

    Converts raw metrics into normalized performance scores
    suitable for reinforcement learning updates.

    From Thesis (Chapter III):
    Performance is evaluated based on:
    - Product completion metrics (flow time, tardiness)
    - Machine efficiency metrics (utilization)
    - Comparison to expected/baseline performance

    Attributes:
        primary_metric: Main metric for scoring
        weights: Weights for multi-objective evaluation
        baseline_values: Expected baseline for normalization
        history_window: Recent decisions for comparison
    """
    primary_metric: PerformanceMetric = PerformanceMetric.FLOW_TIME
    metric_weights: Dict[PerformanceMetric, float] = field(default_factory=dict)
    baseline_values: Dict[PerformanceMetric, float] = field(default_factory=dict)
    history_window: int = 100

    # Tracking for adaptive baselines
    _history: Dict[PerformanceMetric, List[float]] = field(
        default_factory=dict, repr=False
    )

    def __post_init__(self):
        """Initialize default weights."""
        if not self.metric_weights:
            self.metric_weights = {
                PerformanceMetric.FLOW_TIME: 0.4,
                PerformanceMetric.TARDINESS: 0.3,
                PerformanceMetric.UTILIZATION: 0.2,
                PerformanceMetric.THROUGHPUT: 0.1
            }

        # Initialize history
        for metric in PerformanceMetric:
            self._history[metric] = []

    def evaluate(
        self,
        metrics: Dict[PerformanceMetric, float],
        context: Optional[Dict] = None
    ) -> float:
        """
        Evaluate overall performance from metrics.

        Args:
            metrics: Dictionary of metric values
            context: Additional context (e.g., product, machine)

        Returns:
            Normalized performance score (0.0 to 1.0)
        """
        if not metrics:
            return 0.5  # Neutral score if no metrics

        # Single metric evaluation
        if len(metrics) == 1:
            metric, value = next(iter(metrics.items()))
            return self._normalize_metric(metric, value)

        # Multi-objective weighted evaluation
        weighted_sum = 0.0
        total_weight = 0.0

        for metric, weight in self.metric_weights.items():
            if metric in metrics:
                normalized = self._normalize_metric(metric, metrics[metric])
                weighted_sum += weight * normalized
                total_weight += weight

        if total_weight == 0:
            return 0.5

        return weighted_sum / total_weight

    def evaluate_product_completion(
        self,
        flow_time: float,
        expected_flow_time: float,
        tardiness: float = 0.0,
        due_date: Optional[float] = None
    ) -> float:
        """
        Evaluate product completion performance.

        Args:
            flow_time: Actual flow time (completion - arrival)
            expected_flow_time: Expected/baseline flow time
            tardiness: Delay beyond due date (0 if on time)
            due_date: Product due date

        Returns:
            Performance score (0.0 to 1.0)
        """
        # Flow time score (better if lower than expected)
        if expected_flow_time > 0:
            flow_ratio = flow_time / expected_flow_time
            flow_score = self._ratio_to_score(flow_ratio, better_if_lower=True)
        else:
            flow_score = 0.5

        # Tardiness score (0 tardiness = perfect)
        if due_date and due_date > 0:
            if tardiness == 0:
                tardiness_score = 1.0
            else:
                # Exponential decay based on relative tardiness
                relative_tardiness = tardiness / due_date
                tardiness_score = math.exp(-2 * relative_tardiness)
        else:
            tardiness_score = 1.0

        # Combine scores
        return 0.6 * flow_score + 0.4 * tardiness_score

    def evaluate_machine_selection(
        self,
        actual_completion_time: float,
        expected_completion_time: float,
        queue_time: float = 0.0,
        processing_time: float = 0.0
    ) -> float:
        """
        Evaluate machine selection performance.

        Used to evaluate product strategies.

        Args:
            actual_completion_time: When task actually completed
            expected_completion_time: When task was expected to complete
            queue_time: Time spent waiting in queue
            processing_time: Actual processing time

        Returns:
            Performance score (0.0 to 1.0)
        """
        if expected_completion_time > 0:
            ratio = actual_completion_time / expected_completion_time
            completion_score = self._ratio_to_score(ratio, better_if_lower=True)
        else:
            completion_score = 0.5

        # Bonus for low queue time
        if processing_time > 0:
            queue_ratio = queue_time / processing_time
            if queue_ratio < 0.5:
                queue_bonus = 0.1 * (1 - queue_ratio)
            else:
                queue_bonus = 0.0
        else:
            queue_bonus = 0.0

        return min(1.0, completion_score + queue_bonus)

    def evaluate_task_selection(
        self,
        utilization_after: float,
        utilization_before: float,
        tasks_completed: int,
        total_time: float
    ) -> float:
        """
        Evaluate task selection performance.

        Used to evaluate machine strategies.

        Args:
            utilization_after: Machine utilization after decision
            utilization_before: Machine utilization before decision
            tasks_completed: Number of tasks completed
            total_time: Total elapsed time

        Returns:
            Performance score (0.0 to 1.0)
        """
        # Utilization improvement
        if utilization_before > 0:
            utilization_change = (utilization_after - utilization_before) / utilization_before
            util_score = 0.5 + 0.5 * min(1.0, max(-1.0, utilization_change))
        else:
            util_score = utilization_after

        # Throughput component
        if total_time > 0:
            throughput = tasks_completed / total_time
            self._update_history(PerformanceMetric.THROUGHPUT, throughput)
            throughput_score = self._normalize_metric(
                PerformanceMetric.THROUGHPUT, throughput
            )
        else:
            throughput_score = 0.5

        return 0.6 * util_score + 0.4 * throughput_score

    def _normalize_metric(self, metric: PerformanceMetric, value: float) -> float:
        """
        Normalize a metric value to 0.0-1.0 range.

        Uses baseline values and historical data for normalization.
        """
        # Update history
        self._update_history(metric, value)

        # Get baseline
        baseline = self._get_baseline(metric)

        if baseline == 0:
            return 0.5

        # Metrics where lower is better
        lower_is_better = metric in [
            PerformanceMetric.FLOW_TIME,
            PerformanceMetric.TARDINESS,
            PerformanceMetric.QUEUE_TIME,
            PerformanceMetric.MAKESPAN,
            PerformanceMetric.PROCESSING_TIME
        ]

        ratio = value / baseline

        return self._ratio_to_score(ratio, better_if_lower=lower_is_better)

    def _ratio_to_score(
        self,
        ratio: float,
        better_if_lower: bool = True
    ) -> float:
        """Convert a ratio to a 0-1 score."""
        if better_if_lower:
            # ratio < 1 is good, ratio > 1 is bad
            if ratio <= 0:
                return 1.0
            elif ratio <= 1:
                return 1.0 - 0.3 * ratio  # 0.7 to 1.0
            else:
                return max(0.0, 0.7 - 0.2 * (ratio - 1))  # Decay above 1
        else:
            # ratio > 1 is good
            if ratio <= 0:
                return 0.0
            elif ratio >= 1:
                return min(1.0, 0.7 + 0.3 * (ratio - 1))
            else:
                return 0.7 * ratio

    def _update_history(self, metric: PerformanceMetric, value: float) -> None:
        """Update historical tracking for a metric."""
        history = self._history.get(metric, [])
        history.append(value)

        # Keep only recent values
        if len(history) > self.history_window:
            history = history[-self.history_window:]

        self._history[metric] = history

    def _get_baseline(self, metric: PerformanceMetric) -> float:
        """Get baseline value for normalization."""
        # First check explicit baseline
        if metric in self.baseline_values:
            return self.baseline_values[metric]

        # Use historical average
        history = self._history.get(metric, [])
        if history:
            return sum(history) / len(history)

        # Default baselines
        defaults = {
            PerformanceMetric.FLOW_TIME: 100.0,
            PerformanceMetric.TARDINESS: 10.0,
            PerformanceMetric.UTILIZATION: 0.7,
            PerformanceMetric.QUEUE_TIME: 20.0,
            PerformanceMetric.THROUGHPUT: 1.0,
            PerformanceMetric.MAKESPAN: 500.0,
            PerformanceMetric.PROCESSING_TIME: 10.0,
            PerformanceMetric.SLACK: 50.0
        }
        return defaults.get(metric, 1.0)

    def set_baseline(self, metric: PerformanceMetric, value: float) -> None:
        """Set explicit baseline for a metric."""
        self.baseline_values[metric] = value

    def get_statistics(self) -> Dict:
        """Get evaluator statistics."""
        stats = {}
        for metric, history in self._history.items():
            if history:
                stats[metric.value] = {
                    "count": len(history),
                    "mean": sum(history) / len(history),
                    "min": min(history),
                    "max": max(history),
                    "baseline": self._get_baseline(metric)
                }
        return stats
