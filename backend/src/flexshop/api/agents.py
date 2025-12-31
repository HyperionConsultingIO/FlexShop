"""
Agent API Endpoints.

REST API for interacting with FlexShop AI agents.
"""

from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ..agents.scheduler_agent import SchedulerAgent, quick_analyze
from ..agents.monitor_agent import MonitorAgent, MonitoringThresholds, AlertLevel, create_monitor_agent
from ..agents.tools import set_engine

router = APIRouter(prefix="/agents", tags=["agents"])

# Global agent instances
_scheduler_agent: Optional[SchedulerAgent] = None
_monitor_agent: Optional[MonitorAgent] = None


class AnalysisRequest(BaseModel):
    """Analysis request."""
    query: Optional[str] = None


class OptimizationRequest(BaseModel):
    """Optimization request."""
    target: str = "balanced"  # throughput, tardiness, utilization, balanced


class StrategyRequest(BaseModel):
    """Strategy suggestion request."""
    entity_type: str  # product or machine
    context: str


class MonitorConfig(BaseModel):
    """Monitor configuration."""
    check_interval: float = 10.0
    min_utilization: float = 0.3
    max_queue_length: int = 10
    max_tardy_rate: float = 0.2


def set_agents_engine(engine):
    """Set the simulation engine for agents."""
    global _scheduler_agent, _monitor_agent

    set_engine(engine)

    if _scheduler_agent:
        _scheduler_agent.set_engine(engine)
    else:
        _scheduler_agent = SchedulerAgent(engine=engine)

    if _monitor_agent:
        _monitor_agent.set_engine(engine)
    else:
        _monitor_agent = create_monitor_agent(engine=engine)


@router.post("/analyze")
async def analyze_simulation(request: AnalysisRequest):
    """
    Analyze the current simulation state.

    Uses AI to provide insights and recommendations.
    """
    global _scheduler_agent

    if not _scheduler_agent or not _scheduler_agent.engine:
        raise HTTPException(status_code=400, detail="No simulation available for analysis")

    result = await _scheduler_agent.analyze(request.query)
    return result


@router.get("/quick-analysis")
async def quick_analysis():
    """
    Get quick analysis without LLM.

    Returns structured analysis using rule-based logic.
    """
    global _scheduler_agent

    if not _scheduler_agent or not _scheduler_agent.engine:
        raise HTTPException(status_code=400, detail="No simulation available for analysis")

    return quick_analyze(_scheduler_agent.engine)


@router.post("/optimize")
async def get_optimization(request: OptimizationRequest):
    """
    Get optimization recommendations for a specific target.

    Targets: throughput, tardiness, utilization, balanced
    """
    global _scheduler_agent

    if not _scheduler_agent or not _scheduler_agent.engine:
        raise HTTPException(status_code=400, detail="No simulation available for analysis")

    if request.target not in ["throughput", "tardiness", "utilization", "balanced"]:
        raise HTTPException(status_code=400, detail="Invalid target")

    result = await _scheduler_agent.optimize(request.target)
    return result


@router.post("/suggest-strategy")
async def suggest_strategy(request: StrategyRequest):
    """
    Suggest optimal strategy for given context.
    """
    from ..agents.tools import suggest_strategy

    result = suggest_strategy.invoke({
        "entity_type": request.entity_type,
        "context": request.context
    })

    return result


# Monitor endpoints

@router.post("/monitor/start")
async def start_monitor(config: Optional[MonitorConfig] = None):
    """
    Start the monitoring agent.
    """
    global _monitor_agent

    if not _monitor_agent:
        raise HTTPException(status_code=400, detail="No simulation available to monitor")

    if config:
        _monitor_agent.check_interval = config.check_interval
        _monitor_agent.thresholds = MonitoringThresholds(
            min_utilization=config.min_utilization,
            max_queue_length=config.max_queue_length,
            max_tardy_rate=config.max_tardy_rate
        )

    await _monitor_agent.start()
    return {"status": "started", "check_interval": _monitor_agent.check_interval}


@router.post("/monitor/stop")
async def stop_monitor():
    """
    Stop the monitoring agent.
    """
    global _monitor_agent

    if not _monitor_agent:
        raise HTTPException(status_code=400, detail="Monitor not initialized")

    await _monitor_agent.stop()
    return {"status": "stopped"}


@router.get("/monitor/status")
async def get_monitor_status():
    """
    Get monitoring agent status and summary.
    """
    global _monitor_agent

    if not _monitor_agent:
        raise HTTPException(status_code=400, detail="Monitor not initialized")

    return {
        "running": _monitor_agent._running,
        "enabled": _monitor_agent.enabled,
        "check_interval": _monitor_agent.check_interval,
        "summary": _monitor_agent.get_metrics_summary()
    }


@router.get("/monitor/alerts")
async def get_alerts(
    level: Optional[str] = None,
    acknowledged: Optional[bool] = None,
    limit: int = 50
):
    """
    Get monitoring alerts.
    """
    global _monitor_agent

    if not _monitor_agent:
        raise HTTPException(status_code=400, detail="Monitor not initialized")

    alert_level = AlertLevel(level) if level else None

    alerts = _monitor_agent.get_alerts(
        level=alert_level,
        acknowledged=acknowledged,
        limit=limit
    )

    return {
        "total": len(alerts),
        "alerts": [a.to_dict() for a in alerts]
    }


@router.post("/monitor/alerts/{index}/acknowledge")
async def acknowledge_alert(index: int):
    """
    Acknowledge an alert.
    """
    global _monitor_agent

    if not _monitor_agent:
        raise HTTPException(status_code=400, detail="Monitor not initialized")

    if _monitor_agent.acknowledge_alert(index):
        return {"status": "acknowledged"}
    else:
        raise HTTPException(status_code=404, detail="Alert not found")
