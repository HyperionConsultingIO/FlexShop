"""
Statistics API endpoints.

Provides REST endpoints for accessing simulation results and analytics.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional

from fastapi import APIRouter, HTTPException

from .simulation import _simulations

router = APIRouter(prefix="/statistics", tags=["statistics"])


class InsightLevel(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"
    SUCCESS = "success"


class RecommendationPriority(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@router.get("/{simulation_id}/summary")
async def get_summary(simulation_id: str):
    """Get overall simulation statistics summary."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    stats = engine.statistics

    return {
        "simulation_id": simulation_id,
        "state": engine.state.name,
        "current_time": engine.clock.current_time,
        "summary": {
            "total_products_entered": stats.total_products_entered,
            "total_products_completed": stats.total_products_completed,
            "total_tardy_products": stats.total_tardy_products,
            "tardiness_rate": stats.tardiness_rate,
            "makespan": stats.makespan,
            "avg_flow_time": stats.avg_flow_time,
            "std_flow_time": stats.std_flow_time,
            "avg_tardiness": stats.avg_tardiness,
            "avg_wait_time": stats.avg_wait_time,
            "throughput": stats.throughput,
            "avg_utilization": stats.avg_utilization,
        },
    }


@router.get("/{simulation_id}/products")
async def get_product_statistics(simulation_id: str):
    """Get per-product statistics."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    products = []

    # Active products
    for product in engine.workshop.products.values():
        products.append(
            {
                "id": product.id,
                "job_id": product.job.id,
                "status": product.status.value,
                "current_task_index": product.current_task_index,
                "entry_time": product.entry_time,
                "exit_time": product.exit_time,
                "flow_time": product.get_flow_time(),
                "tardiness": product.get_tardiness(),
                "due_date": product.due_date,
                "strategy_weights": product.strategy_weights,
                "statistics": product.statistics.to_dict(),
            }
        )

    # Completed products
    for product in engine.workshop.completed_products:
        if product.id not in [p["id"] for p in products]:
            products.append(
                {
                    "id": product.id,
                    "job_id": product.job.id,
                    "status": product.status.value,
                    "current_task_index": product.current_task_index,
                    "entry_time": product.entry_time,
                    "exit_time": product.exit_time,
                    "flow_time": product.get_flow_time(),
                    "tardiness": product.get_tardiness(),
                    "due_date": product.due_date,
                    "strategy_weights": product.strategy_weights,
                    "statistics": product.statistics.to_dict(),
                }
            )

    return {"simulation_id": simulation_id, "products": products, "total_count": len(products)}


@router.get("/{simulation_id}/machines")
async def get_machine_statistics(simulation_id: str):
    """Get per-machine statistics."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    machines = []
    for machine in engine.workshop.machines.values():
        queue_times = engine.statistics.machine_queue_times.get(machine.id, [])
        avg_queue_time = sum(queue_times) / len(queue_times) if queue_times else 0

        machines.append(
            {
                "id": machine.id,
                "name": machine.name,
                "status": machine.status.value,
                "current_task": machine.current_task.id if machine.current_task else None,
                "queue_length": machine.queue_length,
                "statistics": {
                    "utilization": machine.statistics.utilization,
                    "total_processing_time": machine.statistics.total_processing_time,
                    "total_idle_time": machine.statistics.total_idle_time,
                    "total_down_time": machine.statistics.total_down_time,
                    "completed_tasks": machine.statistics.completed_tasks,
                    "avg_queue_time": avg_queue_time,
                    "breakdown_count": machine.statistics.breakdown_count,
                },
                "strategy_weights": machine.strategy_weights,
            }
        )

    return {"simulation_id": simulation_id, "machines": machines, "total_count": len(machines)}


@router.get("/{simulation_id}/strategies")
async def get_strategy_statistics(simulation_id: str):
    """Get strategy performance statistics."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    return {
        "simulation_id": simulation_id,
        "product_strategies": {
            code: stats.to_dict()
            for code, stats in engine.statistics.product_strategy_stats.items()
        },
        "machine_strategies": {
            code: stats.to_dict()
            for code, stats in engine.statistics.machine_strategy_stats.items()
        },
    }


@router.get("/{simulation_id}/learning")
async def get_learning_statistics(simulation_id: str):
    """Get learning progress statistics."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    learner_stats = engine.learner.get_statistics()
    genetic_stats = engine.genetic_operator.get_statistics()

    return {
        "simulation_id": simulation_id,
        "enabled": engine.config.learning.enabled,
        "learning_updates": engine.statistics.learning_updates,
        "learner": learner_stats,
        "genetic": genetic_stats,
        "weight_history": engine.statistics.weight_history[-50:],  # Last 50
        "parameters": {
            "forgetting_factor": engine.learning_params.forgetting_factor,
            "performance_threshold": engine.learning_params.performance_threshold,
            "reinforcement_signal": engine.learning_params.reinforcement_signal,
        },
    }


@router.get("/{simulation_id}/timeline")
async def get_timeline(simulation_id: str, start: float = 0, end: Optional[float] = None):
    """
    Get timeline data for Gantt chart visualization.

    Args:
        start: Start time to include
        end: End time to include (default: current time)
    """
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    if end is None:
        end = engine.clock.current_time

    gantt_data = engine.get_gantt_data()

    # Filter by time range
    filtered = [
        item
        for item in gantt_data
        if item["start"] <= end and (item["end"] or engine.clock.current_time) >= start
    ]

    return {
        "simulation_id": simulation_id,
        "time_range": {"start": start, "end": end},
        "current_time": engine.clock.current_time,
        "timeline": filtered,
    }


@router.get("/{simulation_id}/snapshots")
async def get_snapshots(simulation_id: str, limit: int = 100):
    """Get historical performance snapshots for charting."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    snapshots = engine.statistics.snapshots[-limit:]

    return {
        "simulation_id": simulation_id,
        "snapshots": [s.to_dict() for s in snapshots],
        "total_snapshots": len(engine.statistics.snapshots),
    }


@router.get("/{simulation_id}/learning-curve")
async def get_learning_curve(simulation_id: str):
    """Get data for plotting learning curves."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    return engine.metrics_collector.get_learning_curve_data()


@router.get("/{simulation_id}/strategy-comparison")
async def get_strategy_comparison(simulation_id: str):
    """Get strategy comparison data."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    return engine.metrics_collector.get_strategy_comparison()


@router.get("/{simulation_id}/events")
async def get_event_log(simulation_id: str, limit: int = 100, offset: int = 0):
    """Get event log for the simulation."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    events = engine.workshop.event_log[offset : offset + limit]

    return {
        "simulation_id": simulation_id,
        "events": events,
        "total_events": len(engine.workshop.event_log),
        "offset": offset,
        "limit": limit,
    }


@router.get("/{simulation_id}/export")
async def export_statistics(simulation_id: str):
    """Export complete statistics data for external analysis."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    return {
        "simulation_id": simulation_id,
        "config": {
            "mode": engine.config.mode.value,
            "learning_enabled": engine.config.learning.enabled,
            "learning_params": {
                "forgetting_factor": engine.config.learning.forgetting_factor,
                "performance_threshold": engine.config.learning.performance_threshold,
                "reinforcement_signal": engine.config.learning.reinforcement_signal,
            },
        },
        "workshop": {
            "num_machines": len(engine.workshop.machines),
            "num_job_types": len(engine.workshop.job_types),
        },
        "statistics": engine.statistics.to_dict(),
        "gantt_data": engine.get_gantt_data(),
        "event_log": engine.workshop.event_log,
    }


@router.get("/{simulation_id}/insights")
async def get_insights(simulation_id: str):
    """Get simulation insights and analysis."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    insights = []
    stats = engine.statistics
    current_time = engine.clock.current_time

    if current_time <= 0:
        return {"simulation_id": simulation_id, "insights": []}

    # Machine utilization analysis
    utilizations = []
    for machine in engine.workshop.machines.values():
        util = machine.statistics.utilization
        utilizations.append((machine.name, util))

    if utilizations:
        avg_util = sum(u for _, u in utilizations) / len(utilizations)

        if avg_util < 0.3:
            insights.append(
                {
                    "category": "Utilization",
                    "title": "Low Overall Utilization",
                    "description": f"Average machine utilization is only {avg_util:.1%}. "
                    "Consider reducing machine count or increasing product arrival rate.",
                    "level": InsightLevel.WARNING,
                    "metric_value": avg_util,
                }
            )
        elif avg_util > 0.85:
            insights.append(
                {
                    "category": "Utilization",
                    "title": "High Overall Utilization",
                    "description": f"Average utilization of {avg_util:.1%} indicates good resource use, "
                    "but may cause queuing delays.",
                    "level": InsightLevel.INFO,
                    "metric_value": avg_util,
                }
            )
        else:
            insights.append(
                {
                    "category": "Utilization",
                    "title": "Balanced Utilization",
                    "description": f"Average utilization of {avg_util:.1%} indicates healthy system balance.",
                    "level": InsightLevel.SUCCESS,
                    "metric_value": avg_util,
                }
            )

        # Underutilized machines
        underutilized = [(n, u) for n, u in utilizations if u < 0.2]
        if underutilized:
            names = [n for n, _ in underutilized[:3]]
            insights.append(
                {
                    "category": "Utilization",
                    "title": "Underutilized Machines",
                    "description": f"Machines {', '.join(names)} have utilization below 20%.",
                    "level": InsightLevel.WARNING,
                }
            )

    # Tardiness analysis
    if stats.total_products_completed > 0:
        tardiness_rate = stats.tardiness_rate
        if tardiness_rate > 0.3:
            insights.append(
                {
                    "category": "Flow",
                    "title": "High Late Deliveries",
                    "description": f"{tardiness_rate:.1%} of products were delivered late. "
                    "Consider using EDD or SLACK strategies.",
                    "level": InsightLevel.CRITICAL,
                    "metric_value": tardiness_rate,
                }
            )
        elif tardiness_rate > 0:
            insights.append(
                {
                    "category": "Flow",
                    "title": "Some Late Deliveries",
                    "description": f"{tardiness_rate:.1%} of products were delivered late.",
                    "level": InsightLevel.WARNING,
                    "metric_value": tardiness_rate,
                }
            )
        else:
            insights.append(
                {
                    "category": "Flow",
                    "title": "On-Time Delivery",
                    "description": "All completed products met their due dates.",
                    "level": InsightLevel.SUCCESS,
                    "metric_value": 1.0,
                }
            )

    # Learning progress
    if engine.config.learning.enabled:
        learner_stats = engine.learner.get_statistics()
        total = learner_stats.get("total_updates", 0)
        reinforcements = learner_stats.get("reinforcements", 0)

        if total > 0:
            rate = reinforcements / total
            if rate > 0.7:
                insights.append(
                    {
                        "category": "Learning",
                        "title": "Strong Positive Learning",
                        "description": f"{rate:.1%} of decisions were reinforced. "
                        "The system is making good strategy choices.",
                        "level": InsightLevel.SUCCESS,
                        "metric_value": rate,
                    }
                )
            elif rate < 0.3:
                insights.append(
                    {
                        "category": "Learning",
                        "title": "Frequent Penalization",
                        "description": f"Only {rate:.1%} of decisions were reinforced. "
                        "Consider running longer for convergence.",
                        "level": InsightLevel.WARNING,
                        "metric_value": rate,
                    }
                )

    return {"simulation_id": simulation_id, "insights": insights}


@router.get("/{simulation_id}/recommendations")
async def get_recommendations(simulation_id: str):
    """Get actionable recommendations based on simulation analysis."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    recommendations = []
    stats = engine.statistics
    current_time = engine.clock.current_time

    if current_time <= 0:
        return {"simulation_id": simulation_id, "recommendations": []}

    # Utilization recommendations
    utilizations = [m.statistics.utilization for m in engine.workshop.machines.values()]
    if utilizations:
        avg_util = sum(utilizations) / len(utilizations)

        if avg_util < 0.3:
            recommendations.append(
                {
                    "title": "Improve Resource Utilization",
                    "description": f"Average utilization is only {avg_util:.1%}.",
                    "action": "Increase product arrival rate or reduce machine count",
                    "priority": RecommendationPriority.MEDIUM,
                    "category": "Capacity",
                    "expected_impact": "Better return on machine investment",
                }
            )

        underutilized = [
            m for m in engine.workshop.machines.values() if m.statistics.utilization < 0.2
        ]
        if underutilized:
            recommendations.append(
                {
                    "title": "Reassign Underutilized Machines",
                    "description": f"{len(underutilized)} machines have utilization below 20%.",
                    "action": "Expand capabilities or reduce capacity",
                    "priority": RecommendationPriority.MEDIUM,
                    "category": "Capacity",
                    "expected_impact": "Reduce idle time, improve efficiency",
                }
            )

    # Tardiness recommendations
    if stats.total_products_completed > 0 and stats.tardiness_rate > 0.1:
        recommendations.append(
            {
                "title": "Reduce Late Deliveries",
                "description": f"{stats.tardiness_rate:.1%} of products are late.",
                "action": "Increase weight of EDD and SLACK strategies",
                "priority": (
                    RecommendationPriority.HIGH
                    if stats.tardiness_rate > 0.3
                    else RecommendationPriority.MEDIUM
                ),
                "category": "Strategy",
                "expected_impact": "Improve on-time delivery rate",
            }
        )

    # Learning recommendations
    if engine.config.learning.enabled:
        learner_stats = engine.learner.get_statistics()
        total = learner_stats.get("total_updates", 0)
        reinforcements = learner_stats.get("reinforcements", 0)

        if total > 100 and reinforcements / total > 0.8:
            recommendations.append(
                {
                    "title": "Consider Reducing Exploration",
                    "description": "High reinforcement rate suggests good strategy weights.",
                    "action": "Reduce mutation rate to lock in good performance",
                    "priority": RecommendationPriority.LOW,
                    "category": "Learning",
                    "expected_impact": "Lock in good performance, reduce variability",
                }
            )

    # Throughput recommendation
    if stats.throughput > 0 and stats.total_products_completed > 5:
        recommendations.append(
            {
                "title": "Monitor Throughput Trends",
                "description": f"Current throughput: {stats.throughput:.3f} products/time unit",
                "action": "Track throughput over multiple runs to identify trends",
                "priority": RecommendationPriority.LOW,
                "category": "Configuration",
                "expected_impact": "Data-driven capacity planning",
            }
        )

    # Sort by priority
    priority_order = {
        RecommendationPriority.HIGH: 0,
        RecommendationPriority.MEDIUM: 1,
        RecommendationPriority.LOW: 2,
    }
    recommendations.sort(key=lambda r: priority_order[r["priority"]])

    return {"simulation_id": simulation_id, "recommendations": recommendations}
