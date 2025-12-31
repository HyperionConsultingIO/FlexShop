"""
Agent Tools for FlexShop.

LangChain tools that agents can use to interact with the simulation.
"""

from typing import Dict, List, Any, Optional
from langchain_core.tools import tool

from ..simulation.engine import SimulationEngine
from ..strategies import PRODUCT_STRATEGIES, MACHINE_STRATEGIES


# Reference to current simulation engine (set by agent)
_engine: Optional[SimulationEngine] = None


def set_engine(engine: SimulationEngine) -> None:
    """Set the simulation engine for tools to use."""
    global _engine
    _engine = engine


def get_engine() -> Optional[SimulationEngine]:
    """Get the current simulation engine."""
    return _engine


@tool
def get_workshop_state() -> Dict[str, Any]:
    """
    Get the current state of the workshop.

    Returns information about machines, products, and simulation progress.
    Use this to understand the overall system state before making decisions.
    """
    if not _engine:
        return {"error": "No simulation engine available"}

    state = _engine.get_state()
    stats = _engine.get_statistics()

    return {
        "simulation_time": state["clock"]["current_time"],
        "state": state["state"],
        "machines": {
            "total": len(_engine.workshop.machines),
            "idle": sum(1 for m in _engine.workshop.machines if m.state.value == "idle"),
            "busy": sum(1 for m in _engine.workshop.machines if m.state.value == "processing"),
        },
        "products": {
            "total": len(_engine.workshop.products),
            "completed": stats["products_completed"],
            "active": stats["products_active"],
        },
        "performance": {
            "makespan": stats["makespan"],
            "average_flow_time": stats["average_flow_time"],
            "utilization": stats["utilization"],
            "throughput": stats["throughput"]
        },
        "events_processed": stats["events_processed"]
    }


@tool
def get_machine_status(machine_name: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Get detailed status of machines in the workshop.

    Args:
        machine_name: Optional specific machine name to query. If None, returns all machines.

    Returns detailed information including queue length, utilization, and strategy weights.
    """
    if not _engine:
        return [{"error": "No simulation engine available"}]

    machines = _engine.workshop.machines
    if machine_name:
        machines = [m for m in machines if m.name == machine_name]

    return [
        {
            "id": str(m.id),
            "name": m.name,
            "state": m.state.value,
            "capabilities": m.capabilities,
            "queue_length": len(m.queue),
            "tasks_completed": m.tasks_completed,
            "total_busy_time": m.total_busy_time,
            "utilization": m.utilization,
            "current_strategy_weights": {
                k: round(v, 3) for k, v in m.strategy_weights.items()
            },
            "dominant_strategy": max(m.strategy_weights.items(), key=lambda x: x[1])[0]
            if m.strategy_weights else None
        }
        for m in machines
    ]


@tool
def get_product_queue() -> Dict[str, Any]:
    """
    Get information about products waiting in queues.

    Returns aggregated queue information and identifies potential bottlenecks.
    """
    if not _engine:
        return {"error": "No simulation engine available"}

    # Collect queue information
    machine_queues = {}
    total_waiting = 0

    for machine in _engine.workshop.machines:
        queue_info = []
        for task in machine.queue:
            product = _engine.workshop.get_product(task.product_id)
            if product:
                queue_info.append({
                    "product_id": str(product.id),
                    "job_type": product.job_type_name,
                    "waiting_since": task.queue_entry_time,
                    "waiting_time": _engine.clock.current_time - (task.queue_entry_time or 0)
                })

        machine_queues[machine.name] = {
            "queue_length": len(machine.queue),
            "tasks": queue_info
        }
        total_waiting += len(machine.queue)

    # Identify bottleneck
    bottleneck = max(machine_queues.items(), key=lambda x: x[1]["queue_length"])

    return {
        "total_waiting": total_waiting,
        "machine_queues": machine_queues,
        "bottleneck_machine": bottleneck[0] if bottleneck[1]["queue_length"] > 0 else None,
        "bottleneck_queue_length": bottleneck[1]["queue_length"]
    }


@tool
def analyze_performance() -> Dict[str, Any]:
    """
    Analyze current simulation performance and identify issues.

    Provides insights into throughput, tardiness, utilization imbalance, and learning effectiveness.
    """
    if not _engine:
        return {"error": "No simulation engine available"}

    stats = _engine.get_statistics()
    learning_stats = _engine.weight_updater.get_statistics()

    # Calculate utilization imbalance
    utilizations = [m.utilization for m in _engine.workshop.machines]
    avg_util = sum(utilizations) / len(utilizations) if utilizations else 0
    util_variance = sum((u - avg_util) ** 2 for u in utilizations) / len(utilizations) if utilizations else 0

    # Calculate tardiness metrics
    completed_products = [p for p in _engine.workshop.products if p.completion_time is not None]
    tardy_products = [p for p in completed_products if p.tardiness > 0]
    tardy_rate = len(tardy_products) / len(completed_products) if completed_products else 0

    avg_tardiness = (
        sum(p.tardiness for p in tardy_products) / len(tardy_products)
        if tardy_products else 0
    )

    # Analyze strategy effectiveness
    strategy_performance = {}
    for machine in _engine.workshop.machines:
        if machine.strategy_history:
            for entry in machine.strategy_history[-50:]:  # Last 50 decisions
                strategy = entry.get("strategy")
                if strategy:
                    if strategy not in strategy_performance:
                        strategy_performance[strategy] = {"count": 0, "avg_weight": 0}
                    strategy_performance[strategy]["count"] += 1

    return {
        "overall": {
            "throughput": stats["throughput"],
            "makespan": stats["makespan"],
            "average_flow_time": stats["average_flow_time"],
            "utilization": stats["utilization"]
        },
        "tardiness": {
            "tardy_rate": tardy_rate,
            "tardy_count": len(tardy_products),
            "average_tardiness": avg_tardiness
        },
        "utilization_balance": {
            "average": avg_util,
            "variance": util_variance,
            "imbalanced": util_variance > 0.1,
            "by_machine": {m.name: m.utilization for m in _engine.workshop.machines}
        },
        "learning": {
            "total_updates": learning_stats.get("total_updates", 0),
            "reinforcements": learning_stats.get("reinforcements", 0),
            "penalizations": learning_stats.get("penalizations", 0),
            "reinforcement_ratio": (
                learning_stats.get("reinforcements", 0) / learning_stats.get("total_updates", 1)
                if learning_stats.get("total_updates", 0) > 0 else 0
            )
        },
        "strategy_usage": strategy_performance,
        "issues": _identify_issues(stats, util_variance, tardy_rate)
    }


def _identify_issues(stats: Dict, util_variance: float, tardy_rate: float) -> List[str]:
    """Identify performance issues."""
    issues = []

    if stats["utilization"] < 0.5:
        issues.append("Low overall utilization - machines are underutilized")

    if util_variance > 0.15:
        issues.append("High utilization imbalance - workload not evenly distributed")

    if tardy_rate > 0.2:
        issues.append(f"High tardiness rate ({tardy_rate:.1%}) - many products missing due dates")

    if stats["average_flow_time"] > stats["makespan"] * 0.8:
        issues.append("High flow times relative to makespan - possible queuing issues")

    return issues if issues else ["No significant issues detected"]


@tool
def suggest_strategy(entity_type: str, context: str) -> Dict[str, Any]:
    """
    Suggest optimal strategy based on current context.

    Args:
        entity_type: Either "product" (for machine selection) or "machine" (for task selection)
        context: Description of the current situation (e.g., "high queue lengths", "tight deadlines")

    Returns strategy recommendations with explanations.
    """
    if entity_type not in ["product", "machine"]:
        return {"error": "entity_type must be 'product' or 'machine'"}

    recommendations = []

    if entity_type == "product":
        # Product strategy recommendations (machine selection)
        if "queue" in context.lower() or "wait" in context.lower():
            recommendations.append({
                "strategy": "SQS",
                "name": "Shortest Queue Strategy",
                "reason": "Minimizes waiting time by selecting machine with shortest queue",
                "confidence": 0.85
            })

        if "deadline" in context.lower() or "urgent" in context.lower() or "due" in context.lower():
            recommendations.append({
                "strategy": "MCT",
                "name": "Minimum Completion Time",
                "reason": "Optimizes for earliest completion to meet deadlines",
                "confidence": 0.9
            })

        if "process" in context.lower() or "fast" in context.lower():
            recommendations.append({
                "strategy": "SPT",
                "name": "Shortest Processing Time",
                "reason": "Selects fastest machine for the task",
                "confidence": 0.8
            })

        if not recommendations:
            recommendations.append({
                "strategy": "MCT",
                "name": "Minimum Completion Time",
                "reason": "Generally good default strategy balancing speed and queue",
                "confidence": 0.7
            })

    else:  # machine strategy
        if "urgent" in context.lower() or "deadline" in context.lower():
            recommendations.append({
                "strategy": "EDD",
                "name": "Earliest Due Date",
                "reason": "Prioritizes tasks with nearest deadlines",
                "confidence": 0.9
            })

        if "slack" in context.lower() or "buffer" in context.lower():
            recommendations.append({
                "strategy": "SLACK",
                "name": "Minimum Slack",
                "reason": "Prioritizes tasks with least time buffer before deadline",
                "confidence": 0.85
            })

        if "throughput" in context.lower() or "many" in context.lower():
            recommendations.append({
                "strategy": "SPT",
                "name": "Shortest Processing Time",
                "reason": "Maximizes throughput by processing quick tasks first",
                "confidence": 0.8
            })

        if not recommendations:
            recommendations.append({
                "strategy": "FIFO",
                "name": "First In First Out",
                "reason": "Fair ordering, good default when no specific priority",
                "confidence": 0.7
            })

    return {
        "entity_type": entity_type,
        "context": context,
        "recommendations": recommendations,
        "available_strategies": (
            list(PRODUCT_STRATEGIES.keys()) if entity_type == "product"
            else list(MACHINE_STRATEGIES.keys())
        )
    }


@tool
def optimize_weights(
    target: str,
    machine_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Suggest optimized strategy weights based on performance analysis.

    Args:
        target: Optimization target - "throughput", "tardiness", "utilization", or "balanced"
        machine_id: Optional specific machine ID to optimize. If None, suggests for all.

    Returns recommended weight adjustments.
    """
    if not _engine:
        return {"error": "No simulation engine available"}

    recommendations = []

    # Analyze current performance
    perf = analyze_performance.invoke({})

    if target == "throughput":
        # Favor faster processing strategies
        product_weights = {"SPT": 0.3, "MCT": 0.25, "SQS": 0.2, "FIFO": 0.1, "RND": 0.05}
        machine_weights = {"SPT": 0.35, "FIFO": 0.2, "LW": 0.2, "EDD": 0.15, "RND": 0.1}
        reason = "Optimized for maximum throughput"

    elif target == "tardiness":
        # Favor deadline-aware strategies
        product_weights = {"MCT": 0.35, "SWT": 0.25, "SPT": 0.2, "SQS": 0.1, "RND": 0.1}
        machine_weights = {"EDD": 0.35, "SLACK": 0.25, "CR": 0.2, "SPT": 0.1, "RND": 0.1}
        reason = "Optimized to minimize tardiness"

    elif target == "utilization":
        # Balance workload across machines
        product_weights = {"SQS": 0.35, "LQS": 0.25, "MCT": 0.2, "SPT": 0.1, "RND": 0.1}
        machine_weights = {"FIFO": 0.3, "LW": 0.25, "SPT": 0.2, "SLACK": 0.15, "RND": 0.1}
        reason = "Optimized for balanced utilization"

    else:  # balanced
        # Balanced weights
        product_weights = {"MCT": 0.25, "SPT": 0.2, "SQS": 0.2, "SWT": 0.15, "FIFO": 0.1, "RND": 0.1}
        machine_weights = {"EDD": 0.2, "SPT": 0.2, "FIFO": 0.2, "SLACK": 0.15, "LW": 0.15, "RND": 0.1}
        reason = "Balanced optimization across all objectives"

    # Normalize weights to include all strategies
    all_product_strategies = list(PRODUCT_STRATEGIES.keys())
    all_machine_strategies = list(MACHINE_STRATEGIES.keys())

    for strategy in all_product_strategies:
        if strategy not in product_weights:
            product_weights[strategy] = 0.05

    for strategy in all_machine_strategies:
        if strategy not in machine_weights:
            machine_weights[strategy] = 0.05

    # Normalize
    total_p = sum(product_weights.values())
    product_weights = {k: v / total_p for k, v in product_weights.items()}

    total_m = sum(machine_weights.values())
    machine_weights = {k: v / total_m for k, v in machine_weights.items()}

    return {
        "target": target,
        "reason": reason,
        "current_performance": {
            "throughput": perf.get("overall", {}).get("throughput", 0),
            "tardy_rate": perf.get("tardiness", {}).get("tardy_rate", 0),
            "utilization": perf.get("overall", {}).get("utilization", 0)
        },
        "recommended_product_weights": product_weights,
        "recommended_machine_weights": machine_weights,
        "apply_instruction": (
            "Use these weights to update strategy_weights on products and machines. "
            "The learning system will continue to adjust from these starting points."
        )
    }


# Create tool instances for export
get_workshop_state_tool = get_workshop_state
get_machine_status_tool = get_machine_status
get_product_queue_tool = get_product_queue
analyze_performance_tool = analyze_performance
suggest_strategy_tool = suggest_strategy
optimize_weights_tool = optimize_weights
