"""
Statistics API endpoints.

Provides REST endpoints for accessing simulation results and analytics.
"""

from fastapi import APIRouter, HTTPException
from typing import Optional

from .simulation import _simulations

router = APIRouter(prefix="/statistics", tags=["statistics"])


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
            "avg_utilization": stats.avg_utilization
        }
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
        products.append({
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
            "statistics": product.statistics.to_dict()
        })

    # Completed products
    for product in engine.workshop.completed_products:
        if product.id not in [p["id"] for p in products]:
            products.append({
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
                "statistics": product.statistics.to_dict()
            })

    return {
        "simulation_id": simulation_id,
        "products": products,
        "total_count": len(products)
    }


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

        machines.append({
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
                "breakdown_count": machine.statistics.breakdown_count
            },
            "strategy_weights": machine.strategy_weights
        })

    return {
        "simulation_id": simulation_id,
        "machines": machines,
        "total_count": len(machines)
    }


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
        }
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
            "reinforcement_signal": engine.learning_params.reinforcement_signal
        }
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
        item for item in gantt_data
        if item["start"] <= end and (item["end"] or engine.clock.current_time) >= start
    ]

    return {
        "simulation_id": simulation_id,
        "time_range": {"start": start, "end": end},
        "current_time": engine.clock.current_time,
        "timeline": filtered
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
        "total_snapshots": len(engine.statistics.snapshots)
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

    events = engine.workshop.event_log[offset:offset + limit]

    return {
        "simulation_id": simulation_id,
        "events": events,
        "total_events": len(engine.workshop.event_log),
        "offset": offset,
        "limit": limit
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
                "reinforcement_signal": engine.config.learning.reinforcement_signal
            }
        },
        "workshop": {
            "num_machines": len(engine.workshop.machines),
            "num_job_types": len(engine.workshop.job_types)
        },
        "statistics": engine.statistics.to_dict(),
        "gantt_data": engine.get_gantt_data(),
        "event_log": engine.workshop.event_log
    }
