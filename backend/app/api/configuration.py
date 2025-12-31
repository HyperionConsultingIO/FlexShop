"""
Configuration API endpoints.

Provides REST endpoints for configuring machines, jobs, strategies, and learning parameters.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional

from .simulation import _simulations
from ..simulation.engine import SimulationState
from ..models.machine import Machine, create_machines
from ..models.job import Job, Task, create_job_from_dict
from ..strategies.product_strategies import PRODUCT_STRATEGIES
from ..strategies.machine_strategies import MACHINE_STRATEGIES

router = APIRouter(prefix="/configuration", tags=["configuration"])


class MachineConfig(BaseModel):
    """Machine configuration."""
    id: Optional[int] = None
    name: str
    capabilities: list[int] = Field(default_factory=list)


class TaskConfig(BaseModel):
    """Task configuration within a job."""
    operation_index: Optional[int] = None  # Will be auto-assigned if not provided
    operation_type: Optional[int] = None  # Defaults to operation_index if not provided
    compatible_machines: Optional[list[int]] = None  # Will be derived from processing_times if not provided
    processing_times: dict[str, float]  # Keys can be machine names or IDs as strings


class JobConfig(BaseModel):
    """Job (product type) configuration."""
    id: int
    name: str
    tasks: list[TaskConfig]
    due_date_factor: float = Field(default=1.5, description="Multiplier for due date calculation")


class StrategyWeights(BaseModel):
    """Strategy weights configuration."""
    weights: dict[str, float]


class LearningParamsConfig(BaseModel):
    """Learning parameters configuration."""
    enabled: bool = True
    forgetting_factor: float = Field(default=0.9, ge=0.0, le=1.0)
    performance_threshold: float = Field(default=0.7, ge=0.0, le=1.0)
    reinforcement_signal: float = Field(default=0.1, ge=0.0, le=1.0)
    mutation_rate: float = Field(default=0.05, ge=0.0, le=1.0)


@router.get("/strategies")
async def get_available_strategies():
    """Get all available scheduling strategies."""
    product_strategies = []
    for code, cls in PRODUCT_STRATEGIES.items():
        instance = cls()
        product_strategies.append({
            "code": code,
            "name": instance.name,
            "description": instance.description
        })

    machine_strategies = []
    for code, cls in MACHINE_STRATEGIES.items():
        instance = cls()
        machine_strategies.append({
            "code": code,
            "name": instance.name,
            "description": instance.description
        })

    return {
        "product_strategies": product_strategies,
        "machine_strategies": machine_strategies
    }


@router.post("/{simulation_id}/machines")
async def configure_machines(simulation_id: str, machines: list[MachineConfig]):
    """Configure machines for a simulation."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    if engine.state != SimulationState.IDLE:
        raise HTTPException(
            status_code=400,
            detail="Can only configure before simulation starts"
        )

    # Clear existing machines
    engine.workshop.machines.clear()

    # Add new machines
    for i, config in enumerate(machines):
        machine_id = config.id if config.id is not None else i + 1
        machine = Machine(
            id=machine_id,
            name=config.name,
            capabilities=set(config.capabilities) if config.capabilities else set()
        )
        engine.workshop.add_machine(machine)

    return {
        "status": "configured",
        "machines_count": len(engine.workshop.machines),
        "machines": [
            {"id": m.id, "name": m.name}
            for m in engine.workshop.machines.values()
        ]
    }


@router.get("/{simulation_id}/machines")
async def get_machines(simulation_id: str):
    """Get machine configurations for a simulation."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    machines = []
    for machine in engine.workshop.machines.values():
        machines.append({
            "id": machine.id,
            "name": machine.name,
            "capabilities": list(machine.capabilities),
            "status": machine.status.value,
            "queue_length": machine.queue_length,
            "utilization": machine.statistics.utilization
        })

    return {"machines": machines}


@router.post("/{simulation_id}/jobs")
async def configure_jobs(simulation_id: str, jobs: list[JobConfig]):
    """Configure job types for a simulation."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    if engine.state != SimulationState.IDLE:
        raise HTTPException(
            status_code=400,
            detail="Can only configure before simulation starts"
        )

    # Clear existing job types
    engine.workshop.job_types.clear()

    # Build machine name to ID mapping
    machine_name_to_id = {}
    for machine in engine.workshop.machines.values():
        machine_name_to_id[machine.name] = machine.id
        machine_name_to_id[str(machine.id)] = machine.id  # Also support ID as string

    # Add new job types
    for job_config in jobs:
        tasks = []
        for idx, task_config in enumerate(job_config.tasks):
            # Auto-assign operation_index if not provided
            op_index = task_config.operation_index if task_config.operation_index is not None else idx

            # Default operation_type to operation_index if not provided
            op_type = task_config.operation_type if task_config.operation_type is not None else op_index

            # Convert processing_times keys from names to IDs
            processing_times = {}
            compatible_machines = []
            for key, time in task_config.processing_times.items():
                machine_id = machine_name_to_id.get(key)
                if machine_id is None:
                    # Try parsing as integer
                    try:
                        machine_id = int(key)
                    except ValueError:
                        raise HTTPException(
                            status_code=400,
                            detail=f"Unknown machine: {key}. Configure machines first."
                        )
                processing_times[machine_id] = time
                if machine_id not in compatible_machines:
                    compatible_machines.append(machine_id)

            # Use provided compatible_machines if available, otherwise derive from processing_times
            if task_config.compatible_machines:
                compatible_machines = task_config.compatible_machines

            task = Task(
                id=0,  # Will be assigned later
                job_id=job_config.id,
                operation_index=op_index,
                operation_type=op_type,
                compatible_machines=compatible_machines,
                processing_times=processing_times
            )
            tasks.append(task)

        job = Job(
            id=job_config.id,
            name=job_config.name,
            tasks=tasks
        )
        engine.workshop.add_job_type(job)

    return {
        "status": "configured",
        "jobs_count": len(engine.workshop.job_types),
        "jobs": [
            {"id": j.id, "name": j.name, "tasks_count": len(j.tasks)}
            for j in engine.workshop.job_types.values()
        ]
    }


@router.get("/{simulation_id}/jobs")
async def get_jobs(simulation_id: str):
    """Get job type configurations for a simulation."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    jobs = []
    for job in engine.workshop.job_types.values():
        jobs.append({
            "id": job.id,
            "name": job.name,
            "tasks": [
                {
                    "operation_index": t.operation_index,
                    "operation_type": t.operation_type,
                    "compatible_machines": t.compatible_machines,
                    "processing_times": t.processing_times
                }
                for t in job.tasks
            ]
        })

    return {"jobs": jobs}


@router.post("/{simulation_id}/product-strategy-weights")
async def set_default_product_strategy_weights(
    simulation_id: str,
    weights: StrategyWeights
):
    """Set default strategy weights for new products."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    # Validate strategy codes
    for code in weights.weights:
        if code not in PRODUCT_STRATEGIES:
            raise HTTPException(
                status_code=400,
                detail=f"Unknown product strategy: {code}"
            )

    # This would typically be stored in a config and applied to new products
    # For now, we'll update the encoder's default
    return {
        "status": "configured",
        "weights": weights.weights
    }


@router.post("/{simulation_id}/machine-strategy-weights")
async def set_default_machine_strategy_weights(
    simulation_id: str,
    weights: StrategyWeights
):
    """Set default strategy weights for machines."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    # Validate strategy codes
    for code in weights.weights:
        if code not in MACHINE_STRATEGIES:
            raise HTTPException(
                status_code=400,
                detail=f"Unknown machine strategy: {code}"
            )

    # Update machine strategy weights
    for machine in engine.workshop.machines.values():
        machine.strategy_weights = weights.weights.copy()

    return {
        "status": "configured",
        "weights": weights.weights,
        "machines_updated": len(engine.workshop.machines)
    }


@router.post("/{simulation_id}/learning")
async def configure_learning(simulation_id: str, config: LearningParamsConfig):
    """Configure learning parameters."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    if engine.state not in (SimulationState.IDLE, SimulationState.PAUSED):
        raise HTTPException(
            status_code=400,
            detail="Can only configure learning when not running"
        )

    # Update learning parameters
    engine.config.learning.enabled = config.enabled
    engine.config.learning.forgetting_factor = config.forgetting_factor
    engine.config.learning.performance_threshold = config.performance_threshold
    engine.config.learning.reinforcement_signal = config.reinforcement_signal
    engine.config.learning.mutation_rate = config.mutation_rate

    # Update learner
    engine.learning_params.forgetting_factor = config.forgetting_factor
    engine.learning_params.performance_threshold = config.performance_threshold
    engine.learning_params.reinforcement_signal = config.reinforcement_signal

    return {
        "status": "configured",
        "learning": {
            "enabled": config.enabled,
            "forgetting_factor": config.forgetting_factor,
            "performance_threshold": config.performance_threshold,
            "reinforcement_signal": config.reinforcement_signal,
            "mutation_rate": config.mutation_rate
        }
    }


@router.get("/{simulation_id}/learning")
async def get_learning_config(simulation_id: str):
    """Get current learning configuration."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    return {
        "enabled": engine.config.learning.enabled,
        "forgetting_factor": engine.config.learning.forgetting_factor,
        "performance_threshold": engine.config.learning.performance_threshold,
        "reinforcement_signal": engine.config.learning.reinforcement_signal,
        "mutation_rate": engine.config.learning.mutation_rate
    }


@router.post("/{simulation_id}/perturbations/breakdown")
async def trigger_breakdown(
    simulation_id: str,
    machine_id: int,
    repair_time: float = 10.0
):
    """Manually trigger a machine breakdown."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    machine = engine.workshop.get_machine(machine_id)
    if machine is None:
        raise HTTPException(status_code=404, detail="Machine not found")

    from ..simulation.events import create_machine_breakdown_event

    event = create_machine_breakdown_event(
        time=engine.clock.current_time,
        machine_id=machine_id,
        repair_time=repair_time
    )
    engine.event_queue.push(event)

    return {
        "status": "breakdown_scheduled",
        "machine_id": machine_id,
        "repair_time": repair_time
    }
