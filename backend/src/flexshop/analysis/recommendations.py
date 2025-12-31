"""
Recommendation Engine.

Generates actionable recommendations based on simulation analysis.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional
from enum import Enum

from .insights import SimulationInsights, Insight, InsightLevel
from ..simulation.engine import SimulationEngine


class RecommendationPriority(Enum):
    """Priority level for recommendations."""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class RecommendationCategory(Enum):
    """Category of recommendation."""
    STRATEGY = "strategy"
    CAPACITY = "capacity"
    SCHEDULING = "scheduling"
    LEARNING = "learning"
    CONFIGURATION = "configuration"


@dataclass
class Recommendation:
    """A single recommendation."""
    title: str
    description: str
    action: str
    priority: RecommendationPriority
    category: RecommendationCategory
    expected_impact: str
    implementation_notes: Optional[str] = None
    related_metrics: Dict[str, float] = field(default_factory=dict)


@dataclass
class RecommendationEngine:
    """
    Generates recommendations based on simulation insights.

    Uses the insights from SimulationInsights to create actionable
    recommendations for improving the scheduling system.
    """

    engine: SimulationEngine

    def generate_recommendations(self) -> List[Recommendation]:
        """Generate all recommendations based on simulation results."""
        recommendations = []

        # Get insights first
        insights_analyzer = SimulationInsights(engine=self.engine)
        insights = insights_analyzer.analyze()

        # Generate recommendations based on insights
        recommendations.extend(self._recommendations_from_insights(insights))

        # Add general recommendations based on statistics
        recommendations.extend(self._general_recommendations())

        # Sort by priority
        priority_order = {
            RecommendationPriority.HIGH: 0,
            RecommendationPriority.MEDIUM: 1,
            RecommendationPriority.LOW: 2
        }
        recommendations.sort(key=lambda r: priority_order[r.priority])

        return recommendations

    def _recommendations_from_insights(self, insights: List[Insight]) -> List[Recommendation]:
        """Generate recommendations from insights."""
        recommendations = []

        for insight in insights:
            if insight.level == InsightLevel.CRITICAL:
                rec = self._critical_insight_recommendation(insight)
                if rec:
                    recommendations.append(rec)
            elif insight.level == InsightLevel.WARNING:
                rec = self._warning_insight_recommendation(insight)
                if rec:
                    recommendations.append(rec)

        return recommendations

    def _critical_insight_recommendation(self, insight: Insight) -> Optional[Recommendation]:
        """Generate recommendation for critical insights."""
        if "Bottleneck" in insight.title:
            return Recommendation(
                title="Address Production Bottlenecks",
                description=insight.description,
                action="Add parallel machine capacity or redistribute workload",
                priority=RecommendationPriority.HIGH,
                category=RecommendationCategory.CAPACITY,
                expected_impact="Reduce queue times by 30-50%, increase throughput",
                implementation_notes=(
                    "1. Identify bottleneck machine capabilities\n"
                    "2. Add a parallel machine with same capabilities\n"
                    "3. Or redistribute some operations to less-loaded machines\n"
                    "4. Consider using SQS (Shortest Queue) strategy to balance load"
                )
            )
        elif "Missing" in insight.title:
            return Recommendation(
                title="Add Missing Machine Capabilities",
                description=insight.description,
                action="Configure machines to handle missing operation types",
                priority=RecommendationPriority.HIGH,
                category=RecommendationCategory.CAPACITY,
                expected_impact="Enable completion of all product types",
                implementation_notes=(
                    "Some products cannot complete because no machine "
                    "can perform required operations. Add machines or "
                    "expand existing machine capabilities."
                )
            )
        elif "Late" in insight.title:
            return Recommendation(
                title="Reduce Late Deliveries",
                description=insight.description,
                action="Adjust strategy weights to prioritize due dates",
                priority=RecommendationPriority.HIGH,
                category=RecommendationCategory.STRATEGY,
                expected_impact="Improve on-time delivery rate",
                implementation_notes=(
                    "1. Increase weight of EDD (Earliest Due Date) strategy\n"
                    "2. Increase weight of SLACK (Minimum Slack) strategy\n"
                    "3. Consider tighter due date factors for job types\n"
                    "4. Review if production capacity matches demand rate"
                )
            )

        return None

    def _warning_insight_recommendation(self, insight: Insight) -> Optional[Recommendation]:
        """Generate recommendation for warning insights."""
        if "Low Overall Utilization" in insight.title:
            return Recommendation(
                title="Improve Resource Utilization",
                description=insight.description,
                action="Increase product arrival rate or reduce machine count",
                priority=RecommendationPriority.MEDIUM,
                category=RecommendationCategory.CAPACITY,
                expected_impact="Better return on machine investment",
                implementation_notes=(
                    "Options:\n"
                    "1. Increase product arrival rate (reduce interval)\n"
                    "2. Take some machines offline for maintenance\n"
                    "3. Consolidate operations on fewer machines"
                ),
                related_metrics={"current_utilization": insight.metric_value or 0}
            )
        elif "Underutilized" in insight.title:
            return Recommendation(
                title="Reassign Underutilized Machines",
                description=insight.description,
                action="Expand capabilities or reduce capacity",
                priority=RecommendationPriority.MEDIUM,
                category=RecommendationCategory.CAPACITY,
                expected_impact="Reduce idle time, improve efficiency",
                implementation_notes=(
                    "Review the capabilities of underutilized machines. "
                    "They may need additional operation types to receive more work."
                )
            )
        elif "Underperforming Strategy" in insight.title:
            return Recommendation(
                title="Reduce Underperforming Strategy Weight",
                description=insight.description,
                action="Let the learning system reduce weight or manually adjust",
                priority=RecommendationPriority.LOW,
                category=RecommendationCategory.STRATEGY,
                expected_impact="Fewer poor scheduling decisions",
                implementation_notes=(
                    "The reinforcement learning system should automatically "
                    "reduce weights for poor-performing strategies. If not, "
                    "check the learning configuration parameters."
                )
            )
        elif "High Flow Time Variability" in insight.title:
            return Recommendation(
                title="Stabilize Flow Times",
                description=insight.description,
                action="Use more consistent scheduling strategies",
                priority=RecommendationPriority.MEDIUM,
                category=RecommendationCategory.SCHEDULING,
                expected_impact="More predictable delivery times",
                implementation_notes=(
                    "High variability often comes from:\n"
                    "1. Random (RND) strategy usage - reduce its weight\n"
                    "2. Queue buildup at bottlenecks - address capacity\n"
                    "3. Mixed job complexity - consider priority-based scheduling"
                )
            )
        elif "Frequent Penalization" in insight.title:
            return Recommendation(
                title="Improve Learning Configuration",
                description=insight.description,
                action="Adjust learning parameters for better convergence",
                priority=RecommendationPriority.MEDIUM,
                category=RecommendationCategory.LEARNING,
                expected_impact="Faster adaptation to optimal strategies",
                implementation_notes=(
                    "If penalizations are frequent, consider:\n"
                    "1. Lower performance threshold (theta) to be less strict\n"
                    "2. Increase reinforcement signal (sigma) for faster learning\n"
                    "3. Run simulation longer for weights to converge"
                )
            )

        return None

    def _general_recommendations(self) -> List[Recommendation]:
        """Generate general recommendations based on statistics."""
        recommendations = []
        stats = self.engine.get_statistics()
        workshop = self.engine.workshop

        # Check if learning is making progress
        learning_stats = stats.get("learning", {})
        if learning_stats.get("total_updates", 0) > 100:
            reinforcement_rate = learning_stats.get("reinforcement_rate", 0.5)

            if reinforcement_rate > 0.8:
                recommendations.append(Recommendation(
                    title="Consider Reducing Exploration",
                    description="High reinforcement rate suggests good strategy weights.",
                    action="Reduce mutation rate or freeze high-performing strategy weights",
                    priority=RecommendationPriority.LOW,
                    category=RecommendationCategory.LEARNING,
                    expected_impact="Lock in good performance, reduce variability",
                    implementation_notes=(
                        "When strategies are performing well consistently, "
                        "you can reduce exploration by lowering mutation_rate "
                        "in the genetic algorithm configuration."
                    )
                ))

        # Check for strategy diversity
        active_strategies = set()
        for machine in workshop.machines:
            for record in machine.strategy_history:
                if record.get("strategy"):
                    active_strategies.add(record["strategy"])

        if len(active_strategies) < 3 and workshop.machines:
            recommendations.append(Recommendation(
                title="Increase Strategy Diversity",
                description=f"Only {len(active_strategies)} strategies are being used regularly.",
                action="Adjust weights to explore more strategies",
                priority=RecommendationPriority.LOW,
                category=RecommendationCategory.STRATEGY,
                expected_impact="Potentially discover better strategies",
                implementation_notes=(
                    "Low diversity may indicate premature convergence. "
                    "Consider increasing mutation rate or resetting to "
                    "uniform weights occasionally."
                )
            ))

        # Throughput recommendation
        throughput = stats.get("throughput", 0)
        if throughput > 0 and stats.get("products_completed", 0) > 5:
            recommendations.append(Recommendation(
                title="Monitor Throughput Trends",
                description=f"Current throughput: {throughput:.3f} products/time unit",
                action="Track throughput over multiple runs to identify trends",
                priority=RecommendationPriority.LOW,
                category=RecommendationCategory.CONFIGURATION,
                expected_impact="Data-driven capacity planning",
                implementation_notes=(
                    "Compare throughput across different configurations:\n"
                    "- Different learning parameters\n"
                    "- Different initial strategy weights\n"
                    "- Different arrival patterns"
                ),
                related_metrics={"throughput": throughput}
            ))

        return recommendations

    def get_top_recommendations(self, n: int = 5) -> List[Recommendation]:
        """Get the top N most important recommendations."""
        all_recommendations = self.generate_recommendations()
        return all_recommendations[:n]

    def get_quick_wins(self) -> List[Recommendation]:
        """Get recommendations that are easy to implement with high impact."""
        all_recommendations = self.generate_recommendations()
        quick_wins = [
            r for r in all_recommendations
            if r.priority == RecommendationPriority.HIGH
            and r.category in [RecommendationCategory.STRATEGY, RecommendationCategory.LEARNING]
        ]
        return quick_wins

    def format_recommendations(self, recommendations: List[Recommendation]) -> str:
        """Format recommendations as readable text."""
        if not recommendations:
            return "No specific recommendations at this time."

        lines = ["=" * 60, "  RECOMMENDATIONS", "=" * 60, ""]

        for i, rec in enumerate(recommendations, 1):
            priority_symbol = {
                RecommendationPriority.HIGH: "[!]",
                RecommendationPriority.MEDIUM: "[*]",
                RecommendationPriority.LOW: "[-]"
            }[rec.priority]

            lines.append(f"{i}. {priority_symbol} {rec.title}")
            lines.append(f"   Category: {rec.category.value.title()}")
            lines.append(f"   Priority: {rec.priority.value.upper()}")
            lines.append(f"   {rec.description}")
            lines.append(f"   Action: {rec.action}")
            lines.append(f"   Expected Impact: {rec.expected_impact}")
            if rec.implementation_notes:
                lines.append(f"   Notes: {rec.implementation_notes}")
            lines.append("")

        return "\n".join(lines)
