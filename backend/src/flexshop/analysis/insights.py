"""
Simulation Insights Generator.

Analyzes simulation results to provide actionable insights
about strategy performance, bottlenecks, and optimization opportunities.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from enum import Enum
import statistics

from ..simulation.engine import SimulationEngine
from ..domain.entities import Workshop, Machine, Product
from ..domain.entities.machine import MachineState


class InsightLevel(Enum):
    """Severity/importance level of an insight."""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"
    SUCCESS = "success"


@dataclass
class Insight:
    """A single insight from the analysis."""
    category: str
    title: str
    description: str
    level: InsightLevel
    metric_value: Optional[float] = None
    metric_name: Optional[str] = None
    details: Dict = field(default_factory=dict)


@dataclass
class SimulationInsights:
    """
    Generates insights from simulation results.

    Analyzes:
    - Strategy effectiveness
    - Machine utilization and bottlenecks
    - Product flow efficiency
    - Learning progress
    """

    engine: SimulationEngine

    def analyze(self) -> List[Insight]:
        """Run complete analysis and return all insights."""
        insights = []

        insights.extend(self._analyze_machine_utilization())
        insights.extend(self._analyze_strategy_performance())
        insights.extend(self._analyze_product_flow())
        insights.extend(self._analyze_learning_progress())
        insights.extend(self._analyze_bottlenecks())

        return insights

    def _analyze_machine_utilization(self) -> List[Insight]:
        """Analyze machine utilization patterns."""
        insights = []
        workshop = self.engine.workshop
        current_time = self.engine.clock.current_time

        if current_time <= 0 or not workshop.machines:
            return insights

        utilizations = []
        for machine in workshop.machines:
            util = machine.utilization(current_time) if hasattr(machine, 'utilization') else 0
            if machine.total_processing_time > 0:
                util = machine.total_processing_time / current_time
            utilizations.append((machine, util))

        # Sort by utilization
        utilizations.sort(key=lambda x: x[1], reverse=True)

        avg_util = statistics.mean([u for _, u in utilizations]) if utilizations else 0

        # Overall utilization insight
        if avg_util < 0.3:
            insights.append(Insight(
                category="Utilization",
                title="Low Overall Utilization",
                description=f"Average machine utilization is only {avg_util:.1%}. "
                           "Consider reducing machine count or increasing product arrival rate.",
                level=InsightLevel.WARNING,
                metric_value=avg_util,
                metric_name="Average Utilization"
            ))
        elif avg_util > 0.85:
            insights.append(Insight(
                category="Utilization",
                title="High Overall Utilization",
                description=f"Average utilization of {avg_util:.1%} indicates good resource use, "
                           "but may cause queuing delays.",
                level=InsightLevel.INFO,
                metric_value=avg_util,
                metric_name="Average Utilization"
            ))
        else:
            insights.append(Insight(
                category="Utilization",
                title="Balanced Utilization",
                description=f"Average utilization of {avg_util:.1%} indicates healthy system balance.",
                level=InsightLevel.SUCCESS,
                metric_value=avg_util,
                metric_name="Average Utilization"
            ))

        # Identify underutilized machines
        underutilized = [(m, u) for m, u in utilizations if u < 0.2]
        if underutilized:
            names = [m.name or str(m.id)[:8] for m, _ in underutilized[:3]]
            insights.append(Insight(
                category="Utilization",
                title="Underutilized Machines",
                description=f"Machines {', '.join(names)} have utilization below 20%. "
                           "Consider reassigning capabilities or removing from production.",
                level=InsightLevel.WARNING,
                details={"machines": [(m.name, u) for m, u in underutilized]}
            ))

        return insights

    def _analyze_strategy_performance(self) -> List[Insight]:
        """Analyze which strategies performed best."""
        insights = []

        # Collect strategy usage from machines
        strategy_performance: Dict[str, List[float]] = {}

        for machine in self.engine.workshop.machines:
            for record in machine.strategy_history:
                strategy = record.get("strategy")
                # Use performance if available, otherwise use a proxy
                perf = record.get("performance", 0.5)
                if strategy:
                    if strategy not in strategy_performance:
                        strategy_performance[strategy] = []
                    strategy_performance[strategy].append(perf)

        if not strategy_performance:
            # Fall back to analyzing current weights
            insights.append(Insight(
                category="Strategy",
                title="Limited Strategy Data",
                description="Not enough strategy decisions recorded for detailed analysis. "
                           "Run longer simulations for strategy insights.",
                level=InsightLevel.INFO
            ))
            return insights

        # Calculate average performance per strategy
        avg_performance = {
            s: statistics.mean(perfs)
            for s, perfs in strategy_performance.items()
            if perfs
        }

        if avg_performance:
            best_strategy = max(avg_performance, key=avg_performance.get)
            worst_strategy = min(avg_performance, key=avg_performance.get)

            insights.append(Insight(
                category="Strategy",
                title="Best Performing Strategy",
                description=f"Strategy '{best_strategy}' achieved highest average performance "
                           f"({avg_performance[best_strategy]:.2%}). Consider increasing its weight.",
                level=InsightLevel.SUCCESS,
                metric_value=avg_performance[best_strategy],
                metric_name=f"{best_strategy} Performance",
                details={"all_strategies": avg_performance}
            ))

            if avg_performance[worst_strategy] < 0.5:
                insights.append(Insight(
                    category="Strategy",
                    title="Underperforming Strategy",
                    description=f"Strategy '{worst_strategy}' shows low performance "
                               f"({avg_performance[worst_strategy]:.2%}). "
                               "The learning system should reduce its weight over time.",
                    level=InsightLevel.WARNING,
                    metric_value=avg_performance[worst_strategy],
                    metric_name=f"{worst_strategy} Performance"
                ))

        return insights

    def _analyze_product_flow(self) -> List[Insight]:
        """Analyze product flow through the system."""
        insights = []
        workshop = self.engine.workshop

        completed = workshop.get_completed_products()
        active = workshop.get_active_products()

        if not completed:
            if active:
                insights.append(Insight(
                    category="Flow",
                    title="No Products Completed",
                    description=f"{len(active)} products are still in progress. "
                               "Run simulation longer to see completion metrics.",
                    level=InsightLevel.INFO
                ))
            return insights

        # Flow time analysis
        flow_times = [p.flow_time for p in completed if p.flow_time is not None]
        if flow_times:
            avg_flow = statistics.mean(flow_times)
            std_flow = statistics.stdev(flow_times) if len(flow_times) > 1 else 0

            # Calculate expected flow time (sum of min processing times)
            expected_flows = []
            for p in completed:
                expected = sum(t.min_processing_time() for t in p.tasks
                             if t.min_processing_time() < float('inf'))
                if expected > 0:
                    expected_flows.append(expected)

            if expected_flows:
                avg_expected = statistics.mean(expected_flows)
                efficiency = avg_expected / avg_flow if avg_flow > 0 else 0

                insights.append(Insight(
                    category="Flow",
                    title="Flow Efficiency",
                    description=f"Products complete in {avg_flow:.1f} time units on average "
                               f"(theoretical minimum: {avg_expected:.1f}). "
                               f"Flow efficiency: {efficiency:.1%}",
                    level=InsightLevel.SUCCESS if efficiency > 0.7 else InsightLevel.WARNING,
                    metric_value=efficiency,
                    metric_name="Flow Efficiency"
                ))

            # Variability analysis
            if std_flow > avg_flow * 0.5:
                insights.append(Insight(
                    category="Flow",
                    title="High Flow Time Variability",
                    description=f"Flow time standard deviation ({std_flow:.1f}) is high relative "
                               f"to mean ({avg_flow:.1f}). This indicates inconsistent processing.",
                    level=InsightLevel.WARNING,
                    metric_value=std_flow / avg_flow,
                    metric_name="Coefficient of Variation"
                ))

        # Tardiness analysis
        tardy_products = [p for p in completed if p.tardiness > 0]
        if tardy_products:
            tardy_rate = len(tardy_products) / len(completed)
            avg_tardiness = statistics.mean([p.tardiness for p in tardy_products])

            insights.append(Insight(
                category="Flow",
                title="Late Deliveries",
                description=f"{tardy_rate:.1%} of products were delivered late "
                           f"(average delay: {avg_tardiness:.1f} time units). "
                           "Consider using EDD or SLACK strategies more.",
                level=InsightLevel.CRITICAL if tardy_rate > 0.3 else InsightLevel.WARNING,
                metric_value=tardy_rate,
                metric_name="Tardiness Rate"
            ))
        else:
            insights.append(Insight(
                category="Flow",
                title="On-Time Delivery",
                description="All completed products met their due dates.",
                level=InsightLevel.SUCCESS,
                metric_value=1.0,
                metric_name="On-Time Rate"
            ))

        return insights

    def _analyze_learning_progress(self) -> List[Insight]:
        """Analyze how well the learning system is performing."""
        insights = []

        if not self.engine.learning_enabled:
            insights.append(Insight(
                category="Learning",
                title="Learning Disabled",
                description="Reinforcement learning is disabled. Enable it to allow "
                           "the system to adapt strategy weights based on performance.",
                level=InsightLevel.INFO
            ))
            return insights

        stats = self.engine.weight_updater.get_statistics()
        total_updates = stats.get("total_updates", 0)
        reinforcements = stats.get("reinforcements", 0)
        penalizations = stats.get("penalizations", 0)

        if total_updates == 0:
            insights.append(Insight(
                category="Learning",
                title="No Learning Updates",
                description="No weight updates occurred. This may indicate the simulation "
                           "is too short or performance evaluation isn't triggering.",
                level=InsightLevel.WARNING
            ))
            return insights

        reinforcement_rate = reinforcements / total_updates if total_updates > 0 else 0

        if reinforcement_rate > 0.7:
            insights.append(Insight(
                category="Learning",
                title="Strong Positive Learning",
                description=f"{reinforcement_rate:.1%} of decisions were reinforced (good performance). "
                           "The system is making mostly good strategy choices.",
                level=InsightLevel.SUCCESS,
                metric_value=reinforcement_rate,
                metric_name="Reinforcement Rate"
            ))
        elif reinforcement_rate < 0.3:
            insights.append(Insight(
                category="Learning",
                title="Frequent Penalization",
                description=f"Only {reinforcement_rate:.1%} of decisions were reinforced. "
                           "The system is learning from many poor decisions. "
                           "Consider running longer to allow weight convergence.",
                level=InsightLevel.WARNING,
                metric_value=reinforcement_rate,
                metric_name="Reinforcement Rate"
            ))
        else:
            insights.append(Insight(
                category="Learning",
                title="Active Learning",
                description=f"Learning system made {total_updates} updates "
                           f"({reinforcements} reinforcements, {penalizations} penalizations). "
                           "Strategy weights are actively adapting.",
                level=InsightLevel.INFO,
                metric_value=reinforcement_rate,
                metric_name="Reinforcement Rate"
            ))

        return insights

    def _analyze_bottlenecks(self) -> List[Insight]:
        """Identify system bottlenecks."""
        insights = []
        workshop = self.engine.workshop
        current_time = self.engine.clock.current_time

        if current_time <= 0:
            return insights

        # Analyze queue lengths over time
        machines_with_queues = [
            (m, len(m.queue), m.tasks_completed)
            for m in workshop.machines
        ]

        # Find machines with high queue and high utilization (bottlenecks)
        bottlenecks = []
        for machine, queue_len, completed in machines_with_queues:
            util = machine.total_processing_time / current_time if current_time > 0 else 0
            if util > 0.8 and queue_len > 2:
                bottlenecks.append((machine, util, queue_len))

        if bottlenecks:
            bottleneck_names = [m.name or str(m.id)[:8] for m, _, _ in bottlenecks]
            insights.append(Insight(
                category="Bottleneck",
                title="Production Bottlenecks Detected",
                description=f"Machines {', '.join(bottleneck_names)} are bottlenecks "
                           "(high utilization with queued work). Consider: "
                           "1) Adding parallel capacity, "
                           "2) Improving processing times, or "
                           "3) Balancing load with SQS strategy.",
                level=InsightLevel.CRITICAL,
                details={"bottlenecks": [(m.name, u, q) for m, u, q in bottlenecks]}
            ))

        # Check for capability gaps
        all_ops_needed = set()
        for jt in workshop.job_types:
            for tt in jt.task_templates:
                all_ops_needed.add(tt.operation_type)

        all_ops_available = set()
        for m in workshop.machines:
            all_ops_available.update(m.capabilities)

        missing_ops = all_ops_needed - all_ops_available
        if missing_ops:
            insights.append(Insight(
                category="Bottleneck",
                title="Missing Machine Capabilities",
                description=f"No machines can perform operation types: {missing_ops}. "
                           "Products requiring these operations cannot be completed.",
                level=InsightLevel.CRITICAL,
                details={"missing_operations": list(missing_ops)}
            ))

        return insights

    def get_summary(self) -> Dict:
        """Get a summary of all insights."""
        insights = self.analyze()

        by_level = {level: [] for level in InsightLevel}
        by_category = {}

        for insight in insights:
            by_level[insight.level].append(insight)
            if insight.category not in by_category:
                by_category[insight.category] = []
            by_category[insight.category].append(insight)

        return {
            "total_insights": len(insights),
            "by_level": {l.value: len(v) for l, v in by_level.items()},
            "by_category": {c: len(v) for c, v in by_category.items()},
            "critical_count": len(by_level[InsightLevel.CRITICAL]),
            "warning_count": len(by_level[InsightLevel.WARNING]),
            "insights": insights
        }
