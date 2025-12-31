"""
Monitoring Agent.

Continuous monitoring agent that watches simulation performance
and triggers alerts or interventions.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any, Callable
from datetime import datetime
from enum import Enum

from ..simulation.engine import SimulationEngine, EngineState
from .tools import set_engine, analyze_performance, get_workshop_state, get_product_queue

logger = logging.getLogger(__name__)


class AlertLevel(Enum):
    """Alert severity levels."""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


@dataclass
class Alert:
    """Monitoring alert."""
    level: AlertLevel
    metric: str
    message: str
    value: Any
    threshold: Any
    timestamp: datetime = field(default_factory=datetime.now)
    acknowledged: bool = False

    def to_dict(self) -> dict:
        return {
            "level": self.level.value,
            "metric": self.metric,
            "message": self.message,
            "value": self.value,
            "threshold": self.threshold,
            "timestamp": self.timestamp.isoformat(),
            "acknowledged": self.acknowledged
        }


@dataclass
class MonitoringThresholds:
    """Configurable monitoring thresholds."""
    # Utilization thresholds
    min_utilization: float = 0.3
    max_utilization: float = 0.95

    # Queue thresholds
    max_queue_length: int = 10
    max_avg_wait_time: float = 100.0

    # Tardiness thresholds
    max_tardy_rate: float = 0.2
    max_avg_tardiness: float = 50.0

    # Throughput thresholds
    min_throughput: float = 0.01

    # Learning thresholds
    min_reinforcement_ratio: float = 0.3


@dataclass
class MonitorAgent:
    """
    Continuous monitoring agent for the simulation.

    Watches performance metrics and triggers alerts when thresholds
    are exceeded.
    """
    engine: Optional[SimulationEngine] = None
    thresholds: MonitoringThresholds = field(default_factory=MonitoringThresholds)
    check_interval: float = 10.0  # seconds
    enabled: bool = True

    # Alert history
    alerts: List[Alert] = field(default_factory=list)
    max_alerts: int = 100

    # Callbacks
    on_alert: Optional[Callable[[Alert], None]] = None
    on_intervention: Optional[Callable[[str, Dict], None]] = None

    # Internal state
    _running: bool = field(default=False, repr=False)
    _task: Optional[asyncio.Task] = field(default=None, repr=False)
    _last_check: Optional[datetime] = field(default=None, repr=False)
    _metrics_history: List[Dict] = field(default_factory=list, repr=False)

    def set_engine(self, engine: SimulationEngine) -> None:
        """Set the simulation engine to monitor."""
        self.engine = engine
        set_engine(engine)

    async def start(self) -> None:
        """Start the monitoring loop."""
        if self._running:
            logger.warning("Monitor already running")
            return

        if not self.engine:
            logger.error("No engine set for monitoring")
            return

        self._running = True
        self._task = asyncio.create_task(self._monitor_loop())
        logger.info("Monitor agent started")

    async def stop(self) -> None:
        """Stop the monitoring loop."""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("Monitor agent stopped")

    async def _monitor_loop(self) -> None:
        """Main monitoring loop."""
        while self._running and self.enabled:
            try:
                if self.engine and self.engine.state == EngineState.RUNNING:
                    await self._check_metrics()

                await asyncio.sleep(self.check_interval)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Monitor error: {e}")
                await asyncio.sleep(self.check_interval)

    async def _check_metrics(self) -> None:
        """Check all monitored metrics."""
        self._last_check = datetime.now()

        # Get current metrics
        try:
            workshop_state = get_workshop_state.invoke({})
            performance = analyze_performance.invoke({})
            queues = get_product_queue.invoke({})
        except Exception as e:
            logger.error(f"Failed to get metrics: {e}")
            return

        # Store in history
        metrics = {
            "timestamp": self._last_check,
            "workshop": workshop_state,
            "performance": performance,
            "queues": queues
        }
        self._metrics_history.append(metrics)
        if len(self._metrics_history) > 100:
            self._metrics_history.pop(0)

        # Check thresholds
        await self._check_utilization(workshop_state)
        await self._check_queues(queues)
        await self._check_tardiness(performance)
        await self._check_throughput(workshop_state)
        await self._check_learning(performance)

    async def _check_utilization(self, state: dict) -> None:
        """Check utilization metrics."""
        util = state.get("performance", {}).get("utilization", 0)

        if util < self.thresholds.min_utilization:
            await self._raise_alert(
                level=AlertLevel.WARNING,
                metric="utilization",
                message=f"Low utilization: {util:.1%} (min: {self.thresholds.min_utilization:.1%})",
                value=util,
                threshold=self.thresholds.min_utilization
            )

        if util > self.thresholds.max_utilization:
            await self._raise_alert(
                level=AlertLevel.WARNING,
                metric="utilization",
                message=f"Very high utilization: {util:.1%} (max: {self.thresholds.max_utilization:.1%})",
                value=util,
                threshold=self.thresholds.max_utilization
            )

    async def _check_queues(self, queues: dict) -> None:
        """Check queue metrics."""
        bottleneck_length = queues.get("bottleneck_queue_length", 0)
        bottleneck_machine = queues.get("bottleneck_machine")

        if bottleneck_length > self.thresholds.max_queue_length:
            await self._raise_alert(
                level=AlertLevel.WARNING,
                metric="queue_length",
                message=f"Long queue at {bottleneck_machine}: {bottleneck_length} tasks",
                value=bottleneck_length,
                threshold=self.thresholds.max_queue_length
            )

            # Consider intervention
            if bottleneck_length > self.thresholds.max_queue_length * 2:
                await self._trigger_intervention(
                    "rebalance_queues",
                    {"bottleneck": bottleneck_machine, "queue_length": bottleneck_length}
                )

    async def _check_tardiness(self, performance: dict) -> None:
        """Check tardiness metrics."""
        tardiness = performance.get("tardiness", {})
        tardy_rate = tardiness.get("tardy_rate", 0)
        avg_tardiness = tardiness.get("average_tardiness", 0)

        if tardy_rate > self.thresholds.max_tardy_rate:
            await self._raise_alert(
                level=AlertLevel.CRITICAL if tardy_rate > 0.5 else AlertLevel.WARNING,
                metric="tardy_rate",
                message=f"High tardiness rate: {tardy_rate:.1%}",
                value=tardy_rate,
                threshold=self.thresholds.max_tardy_rate
            )

        if avg_tardiness > self.thresholds.max_avg_tardiness:
            await self._raise_alert(
                level=AlertLevel.WARNING,
                metric="avg_tardiness",
                message=f"High average tardiness: {avg_tardiness:.1f}",
                value=avg_tardiness,
                threshold=self.thresholds.max_avg_tardiness
            )

    async def _check_throughput(self, state: dict) -> None:
        """Check throughput metrics."""
        throughput = state.get("performance", {}).get("throughput", 0)
        sim_time = state.get("simulation_time", 0)

        # Only check after some simulation time
        if sim_time > 100 and throughput < self.thresholds.min_throughput:
            await self._raise_alert(
                level=AlertLevel.WARNING,
                metric="throughput",
                message=f"Low throughput: {throughput:.3f}/unit time",
                value=throughput,
                threshold=self.thresholds.min_throughput
            )

    async def _check_learning(self, performance: dict) -> None:
        """Check learning effectiveness."""
        learning = performance.get("learning", {})
        total_updates = learning.get("total_updates", 0)
        reinforcements = learning.get("reinforcements", 0)

        if total_updates > 10:
            ratio = reinforcements / total_updates if total_updates > 0 else 0

            if ratio < self.thresholds.min_reinforcement_ratio:
                await self._raise_alert(
                    level=AlertLevel.INFO,
                    metric="learning_effectiveness",
                    message=f"Low reinforcement ratio: {ratio:.1%} (strategies often penalized)",
                    value=ratio,
                    threshold=self.thresholds.min_reinforcement_ratio
                )

    async def _raise_alert(
        self,
        level: AlertLevel,
        metric: str,
        message: str,
        value: Any,
        threshold: Any
    ) -> None:
        """Raise a new alert."""
        # Check for duplicate recent alerts
        recent_threshold = 60  # seconds
        for alert in self.alerts[-10:]:
            if (
                alert.metric == metric
                and alert.level == level
                and (datetime.now() - alert.timestamp).seconds < recent_threshold
            ):
                return  # Skip duplicate

        alert = Alert(
            level=level,
            metric=metric,
            message=message,
            value=value,
            threshold=threshold
        )

        self.alerts.append(alert)
        if len(self.alerts) > self.max_alerts:
            self.alerts.pop(0)

        logger.log(
            logging.WARNING if level == AlertLevel.WARNING else
            logging.ERROR if level == AlertLevel.CRITICAL else logging.INFO,
            f"Alert [{level.value}]: {message}"
        )

        if self.on_alert:
            try:
                self.on_alert(alert)
            except Exception as e:
                logger.error(f"Alert callback error: {e}")

    async def _trigger_intervention(self, intervention_type: str, context: dict) -> None:
        """Trigger an automated intervention."""
        logger.info(f"Triggering intervention: {intervention_type}")

        if self.on_intervention:
            try:
                self.on_intervention(intervention_type, context)
            except Exception as e:
                logger.error(f"Intervention callback error: {e}")

        # Log intervention
        await self._raise_alert(
            level=AlertLevel.INFO,
            metric="intervention",
            message=f"Triggered intervention: {intervention_type}",
            value=intervention_type,
            threshold=None
        )

    def get_alerts(
        self,
        level: Optional[AlertLevel] = None,
        acknowledged: Optional[bool] = None,
        limit: int = 50
    ) -> List[Alert]:
        """Get alerts with optional filtering."""
        alerts = self.alerts

        if level is not None:
            alerts = [a for a in alerts if a.level == level]

        if acknowledged is not None:
            alerts = [a for a in alerts if a.acknowledged == acknowledged]

        return alerts[-limit:]

    def acknowledge_alert(self, index: int) -> bool:
        """Acknowledge an alert by index."""
        if 0 <= index < len(self.alerts):
            self.alerts[index].acknowledged = True
            return True
        return False

    def get_metrics_summary(self) -> dict:
        """Get summary of recent metrics."""
        if not self._metrics_history:
            return {"error": "No metrics collected yet"}

        latest = self._metrics_history[-1]
        history_length = len(self._metrics_history)

        # Calculate trends
        if history_length >= 2:
            prev = self._metrics_history[-2]
            util_trend = (
                latest["workshop"]["performance"]["utilization"] -
                prev["workshop"]["performance"]["utilization"]
            )
        else:
            util_trend = 0

        return {
            "last_check": self._last_check.isoformat() if self._last_check else None,
            "check_count": history_length,
            "latest": {
                "utilization": latest["workshop"]["performance"]["utilization"],
                "throughput": latest["workshop"]["performance"]["throughput"],
                "active_products": latest["workshop"]["products"]["active"],
                "completed_products": latest["workshop"]["products"]["completed"]
            },
            "trends": {
                "utilization_change": util_trend
            },
            "alerts": {
                "total": len(self.alerts),
                "unacknowledged": sum(1 for a in self.alerts if not a.acknowledged),
                "critical": sum(1 for a in self.alerts if a.level == AlertLevel.CRITICAL),
                "warning": sum(1 for a in self.alerts if a.level == AlertLevel.WARNING)
            }
        }


def create_monitor_agent(
    engine: Optional[SimulationEngine] = None,
    thresholds: Optional[MonitoringThresholds] = None,
    check_interval: float = 10.0
) -> MonitorAgent:
    """
    Create a monitoring agent.

    Args:
        engine: Simulation engine to monitor
        thresholds: Custom monitoring thresholds
        check_interval: How often to check metrics (seconds)

    Returns:
        Configured MonitorAgent
    """
    return MonitorAgent(
        engine=engine,
        thresholds=thresholds or MonitoringThresholds(),
        check_interval=check_interval
    )
