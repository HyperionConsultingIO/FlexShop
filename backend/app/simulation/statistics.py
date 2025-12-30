"""
Statistics collection and metrics for the simulation.

Implements comprehensive metrics collection as described in the thesis,
including flow time, makespan, utilization, tardiness, and learning metrics.
"""

from dataclasses import dataclass, field
from typing import Optional, TYPE_CHECKING
from collections import defaultdict
import statistics as stats

if TYPE_CHECKING:
    from ..models.product import Product
    from ..models.machine import Machine


@dataclass
class PerformanceSnapshot:
    """
    A snapshot of performance metrics at a point in time.

    Used for tracking performance over time and plotting learning curves.
    """
    time: float
    makespan: float = 0.0
    avg_flow_time: float = 0.0
    avg_tardiness: float = 0.0
    avg_utilization: float = 0.0
    throughput: float = 0.0
    products_completed: int = 0
    tardy_products: int = 0

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "time": self.time,
            "makespan": self.makespan,
            "avg_flow_time": self.avg_flow_time,
            "avg_tardiness": self.avg_tardiness,
            "avg_utilization": self.avg_utilization,
            "throughput": self.throughput,
            "products_completed": self.products_completed,
            "tardy_products": self.tardy_products
        }


@dataclass
class StrategyUsageStats:
    """Statistics for strategy usage and performance."""
    times_selected: int = 0
    times_successful: int = 0  # Led to good performance
    total_performance: float = 0.0
    performance_history: list[float] = field(default_factory=list)

    @property
    def avg_performance(self) -> float:
        """Average performance when this strategy was used."""
        if self.times_selected == 0:
            return 0.0
        return self.total_performance / self.times_selected

    @property
    def success_rate(self) -> float:
        """Rate of successful outcomes."""
        if self.times_selected == 0:
            return 0.0
        return self.times_successful / self.times_selected

    def to_dict(self) -> dict:
        return {
            "times_selected": self.times_selected,
            "times_successful": self.times_successful,
            "avg_performance": self.avg_performance,
            "success_rate": self.success_rate,
            "recent_performance": (
                self.performance_history[-10:]
                if self.performance_history else []
            )
        }


@dataclass
class SimulationStatistics:
    """
    Comprehensive statistics for a simulation run.

    Tracks all metrics from the thesis plus additional useful data.
    """
    # Overall metrics
    total_products_entered: int = 0
    total_products_completed: int = 0
    total_tardy_products: int = 0

    # Time-based metrics
    makespan: float = 0.0  # Total time to complete all
    total_flow_time: float = 0.0  # Sum of all product flow times
    total_tardiness: float = 0.0  # Sum of all tardinesses
    total_lateness: float = 0.0  # Sum of all lateness (can be negative)

    # Product metrics
    flow_times: list[float] = field(default_factory=list)
    tardinesses: list[float] = field(default_factory=list)
    wait_times: list[float] = field(default_factory=list)

    # Machine metrics
    machine_utilizations: dict[int, float] = field(default_factory=dict)
    machine_queue_times: dict[int, list[float]] = field(default_factory=lambda: defaultdict(list))

    # Strategy metrics
    product_strategy_stats: dict[str, StrategyUsageStats] = field(
        default_factory=lambda: defaultdict(StrategyUsageStats)
    )
    machine_strategy_stats: dict[str, StrategyUsageStats] = field(
        default_factory=lambda: defaultdict(StrategyUsageStats)
    )

    # Learning metrics
    learning_updates: int = 0
    weight_history: list[dict[str, float]] = field(default_factory=list)

    # Snapshots over time
    snapshots: list[PerformanceSnapshot] = field(default_factory=list)

    # Timing
    simulation_start_time: Optional[float] = None
    simulation_end_time: Optional[float] = None

    @property
    def avg_flow_time(self) -> float:
        """Average flow time per completed product."""
        if not self.flow_times:
            return 0.0
        return stats.mean(self.flow_times)

    @property
    def std_flow_time(self) -> float:
        """Standard deviation of flow times."""
        if len(self.flow_times) < 2:
            return 0.0
        return stats.stdev(self.flow_times)

    @property
    def avg_tardiness(self) -> float:
        """Average tardiness per product."""
        if not self.tardinesses:
            return 0.0
        return stats.mean(self.tardinesses)

    @property
    def avg_wait_time(self) -> float:
        """Average queue wait time."""
        if not self.wait_times:
            return 0.0
        return stats.mean(self.wait_times)

    @property
    def throughput(self) -> float:
        """Products completed per unit time."""
        if self.makespan <= 0:
            return 0.0
        return self.total_products_completed / self.makespan

    @property
    def tardiness_rate(self) -> float:
        """Percentage of products that were tardy."""
        if self.total_products_completed <= 0:
            return 0.0
        return self.total_tardy_products / self.total_products_completed

    @property
    def avg_utilization(self) -> float:
        """Average machine utilization."""
        if not self.machine_utilizations:
            return 0.0
        return stats.mean(self.machine_utilizations.values())

    def record_product_completion(
        self,
        product: "Product",
        completion_time: float
    ) -> None:
        """Record a product completion."""
        self.total_products_completed += 1

        # Flow time
        flow_time = product.get_flow_time()
        if flow_time is not None:
            self.flow_times.append(flow_time)
            self.total_flow_time += flow_time

        # Tardiness
        tardiness = product.get_tardiness()
        self.tardinesses.append(tardiness)
        self.total_tardiness += tardiness
        if tardiness > 0:
            self.total_tardy_products += 1

        # Wait time
        if product.statistics.total_queue_time > 0:
            self.wait_times.append(product.statistics.total_queue_time)

        # Update makespan
        if completion_time > self.makespan:
            self.makespan = completion_time

    def record_strategy_use(
        self,
        strategy_code: str,
        is_product_strategy: bool,
        performance: float,
        threshold: float = 0.7
    ) -> None:
        """Record strategy usage and performance."""
        if is_product_strategy:
            stat = self.product_strategy_stats[strategy_code]
        else:
            stat = self.machine_strategy_stats[strategy_code]

        stat.times_selected += 1
        stat.total_performance += performance
        stat.performance_history.append(performance)

        if performance >= threshold:
            stat.times_successful += 1

        # Keep history bounded
        if len(stat.performance_history) > 100:
            stat.performance_history = stat.performance_history[-100:]

    def update_machine_utilization(
        self,
        machine_id: int,
        utilization: float
    ) -> None:
        """Update utilization for a machine."""
        self.machine_utilizations[machine_id] = utilization

    def record_queue_time(
        self,
        machine_id: int,
        queue_time: float
    ) -> None:
        """Record queue time for a machine."""
        self.machine_queue_times[machine_id].append(queue_time)

    def record_weight_snapshot(self, weights: dict[str, float]) -> None:
        """Record current strategy weights for learning analysis."""
        self.weight_history.append(weights.copy())

    def take_snapshot(self, time: float) -> PerformanceSnapshot:
        """Take a performance snapshot at current time."""
        snapshot = PerformanceSnapshot(
            time=time,
            makespan=self.makespan,
            avg_flow_time=self.avg_flow_time,
            avg_tardiness=self.avg_tardiness,
            avg_utilization=self.avg_utilization,
            throughput=self.throughput,
            products_completed=self.total_products_completed,
            tardy_products=self.total_tardy_products
        )
        self.snapshots.append(snapshot)
        return snapshot

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "summary": {
                "total_products_entered": self.total_products_entered,
                "total_products_completed": self.total_products_completed,
                "total_tardy_products": self.total_tardy_products,
                "makespan": self.makespan,
                "avg_flow_time": self.avg_flow_time,
                "std_flow_time": self.std_flow_time,
                "avg_tardiness": self.avg_tardiness,
                "avg_wait_time": self.avg_wait_time,
                "throughput": self.throughput,
                "tardiness_rate": self.tardiness_rate,
                "avg_utilization": self.avg_utilization
            },
            "machine_utilizations": self.machine_utilizations,
            "product_strategies": {
                k: v.to_dict() for k, v in self.product_strategy_stats.items()
            },
            "machine_strategies": {
                k: v.to_dict() for k, v in self.machine_strategy_stats.items()
            },
            "learning_updates": self.learning_updates,
            "snapshots": [s.to_dict() for s in self.snapshots[-100:]],  # Last 100
            "simulation_time": {
                "start": self.simulation_start_time,
                "end": self.simulation_end_time,
                "duration": (
                    self.simulation_end_time - self.simulation_start_time
                    if self.simulation_start_time and self.simulation_end_time
                    else None
                )
            }
        }

    def reset(self) -> None:
        """Reset all statistics."""
        self.total_products_entered = 0
        self.total_products_completed = 0
        self.total_tardy_products = 0
        self.makespan = 0.0
        self.total_flow_time = 0.0
        self.total_tardiness = 0.0
        self.total_lateness = 0.0
        self.flow_times.clear()
        self.tardinesses.clear()
        self.wait_times.clear()
        self.machine_utilizations.clear()
        self.machine_queue_times.clear()
        self.product_strategy_stats.clear()
        self.machine_strategy_stats.clear()
        self.learning_updates = 0
        self.weight_history.clear()
        self.snapshots.clear()
        self.simulation_start_time = None
        self.simulation_end_time = None


class MetricsCollector:
    """
    Real-time metrics collection with configurable intervals.

    Collects periodic snapshots for visualization and analysis.
    """

    def __init__(
        self,
        stats: SimulationStatistics,
        snapshot_interval: float = 10.0
    ):
        """
        Initialize metrics collector.

        Args:
            stats: Statistics object to update
            snapshot_interval: Time between snapshots
        """
        self.stats = stats
        self.snapshot_interval = snapshot_interval
        self._last_snapshot_time = 0.0

    def should_take_snapshot(self, current_time: float) -> bool:
        """Check if it's time for a snapshot."""
        return current_time - self._last_snapshot_time >= self.snapshot_interval

    def maybe_take_snapshot(self, current_time: float) -> Optional[PerformanceSnapshot]:
        """Take snapshot if interval has passed."""
        if self.should_take_snapshot(current_time):
            self._last_snapshot_time = current_time
            return self.stats.take_snapshot(current_time)
        return None

    def get_learning_curve_data(self) -> dict:
        """
        Get data for plotting learning curves.

        Returns dict with:
        - time_points: List of snapshot times
        - metrics: Dict mapping metric name to list of values
        - strategy_weights: Evolution of strategy weights
        """
        if not self.stats.snapshots:
            return {"time_points": [], "metrics": {}, "strategy_weights": []}

        time_points = [s.time for s in self.stats.snapshots]

        metrics = {
            "makespan": [s.makespan for s in self.stats.snapshots],
            "avg_flow_time": [s.avg_flow_time for s in self.stats.snapshots],
            "avg_tardiness": [s.avg_tardiness for s in self.stats.snapshots],
            "throughput": [s.throughput for s in self.stats.snapshots],
            "utilization": [s.avg_utilization for s in self.stats.snapshots],
            "products_completed": [s.products_completed for s in self.stats.snapshots]
        }

        return {
            "time_points": time_points,
            "metrics": metrics,
            "strategy_weights": self.stats.weight_history
        }

    def get_strategy_comparison(self) -> dict:
        """
        Get comparison data for different strategies.

        Useful for analyzing which strategies performed best.
        """
        product_comparison = {}
        for code, stat in self.stats.product_strategy_stats.items():
            product_comparison[code] = {
                "usage_count": stat.times_selected,
                "avg_performance": stat.avg_performance,
                "success_rate": stat.success_rate
            }

        machine_comparison = {}
        for code, stat in self.stats.machine_strategy_stats.items():
            machine_comparison[code] = {
                "usage_count": stat.times_selected,
                "avg_performance": stat.avg_performance,
                "success_rate": stat.success_rate
            }

        return {
            "product_strategies": product_comparison,
            "machine_strategies": machine_comparison
        }

    def reset(self) -> None:
        """Reset collector state."""
        self._last_snapshot_time = 0.0
