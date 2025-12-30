"""
Simulation control API endpoints.

Provides REST endpoints for creating, controlling, and monitoring simulations.
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum
import asyncio
import uuid

from ..config import SimulationMode, ProductEntryMode, SimulationConfig, LearningConfig
from ..models.workshop import Workshop, create_workshop
from ..models.job import create_job_from_dict
from ..simulation.engine import SimulationEngine, SimulationState, create_simulation

router = APIRouter(prefix="/simulation", tags=["simulation"])

# In-memory storage for active simulations
_simulations: dict[str, SimulationEngine] = {}
_simulation_tasks: dict[str, asyncio.Task] = {}


class SimulationModeEnum(str, Enum):
    """Simulation mode for API."""
    FAST = "fast"
    REAL_TIME = "real_time"
    STEP = "step"


class ProductEntryModeEnum(str, Enum):
    """Product entry mode for API."""
    ONE_BY_ONE = "one_by_one"
    BATCH = "batch"
    CONSTANT = "constant"
    RANDOM = "random"


class LearningConfigRequest(BaseModel):
    """Learning configuration request."""
    enabled: bool = True
    forgetting_factor: float = Field(default=0.9, ge=0.0, le=1.0)
    performance_threshold: float = Field(default=0.7, ge=0.0, le=1.0)
    reinforcement_signal: float = Field(default=0.1, ge=0.0, le=1.0)
    mutation_rate: float = Field(default=0.05, ge=0.0, le=1.0)


class CreateSimulationRequest(BaseModel):
    """Request to create a new simulation."""
    name: str = "Simulation"
    mode: SimulationModeEnum = SimulationModeEnum.FAST
    num_machines: int = Field(default=5, ge=1, le=100)
    machine_names: Optional[list[str]] = None
    jobs: Optional[list[dict]] = None
    learning: Optional[LearningConfigRequest] = None
    speed_factor: float = Field(default=1.0, ge=0.1, le=100.0)
    snapshot_interval: float = Field(default=10.0, ge=1.0)


class ScheduleProductsRequest(BaseModel):
    """Request to schedule products for simulation."""
    job_ids: list[int]
    entry_mode: ProductEntryModeEnum = ProductEntryModeEnum.ONE_BY_ONE
    interval: Optional[float] = Field(default=10.0, ge=0.1)
    batch_size: Optional[int] = Field(default=5, ge=1)
    lambda_param: Optional[float] = Field(default=0.1, ge=0.01)


class SimulationResponse(BaseModel):
    """Response with simulation info."""
    id: str
    name: str
    state: str
    current_time: float
    products_completed: int
    events_pending: int


class StartSimulationRequest(BaseModel):
    """Request to start simulation."""
    max_time: Optional[float] = None


@router.post("/create", response_model=SimulationResponse)
async def create_simulation_endpoint(request: CreateSimulationRequest):
    """
    Create a new simulation.

    This creates a workshop with machines and optionally job types,
    ready for scheduling products.
    """
    # Create workshop
    workshop = create_workshop(
        name=request.name,
        num_machines=request.num_machines,
        machine_names=request.machine_names
    )

    # Add job types if provided
    if request.jobs:
        for job_data in request.jobs:
            job = create_job_from_dict(job_data)
            workshop.add_job_type(job)

    # Create learning config
    learning_config = LearningConfig()
    if request.learning:
        learning_config = LearningConfig(
            enabled=request.learning.enabled,
            forgetting_factor=request.learning.forgetting_factor,
            performance_threshold=request.learning.performance_threshold,
            reinforcement_signal=request.learning.reinforcement_signal,
            mutation_rate=request.learning.mutation_rate
        )

    # Map mode
    mode_map = {
        SimulationModeEnum.FAST: SimulationMode.FAST,
        SimulationModeEnum.REAL_TIME: SimulationMode.REAL_TIME,
        SimulationModeEnum.STEP: SimulationMode.STEP
    }

    # Create simulation config
    config = SimulationConfig(
        mode=mode_map[request.mode],
        learning=learning_config,
        speed_factor=request.speed_factor,
        snapshot_interval=request.snapshot_interval
    )

    # Create simulation engine
    simulation_id = str(uuid.uuid4())
    engine = SimulationEngine(workshop, config)
    _simulations[simulation_id] = engine

    return SimulationResponse(
        id=simulation_id,
        name=request.name,
        state=engine.state.name,
        current_time=engine.clock.current_time,
        products_completed=0,
        events_pending=len(engine.event_queue)
    )


@router.get("/{simulation_id}", response_model=dict)
async def get_simulation(simulation_id: str):
    """Get current simulation state."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    return engine.get_state_snapshot()


@router.post("/{simulation_id}/schedule")
async def schedule_products(simulation_id: str, request: ScheduleProductsRequest):
    """Schedule products to enter the simulation."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    if engine.state not in (SimulationState.IDLE, SimulationState.PAUSED):
        raise HTTPException(
            status_code=400,
            detail="Cannot schedule while simulation is running"
        )

    # Map entry mode
    mode_map = {
        ProductEntryModeEnum.ONE_BY_ONE: ProductEntryMode.ONE_BY_ONE,
        ProductEntryModeEnum.BATCH: ProductEntryMode.BATCH,
        ProductEntryModeEnum.CONSTANT: ProductEntryMode.CONSTANT,
        ProductEntryModeEnum.RANDOM: ProductEntryMode.RANDOM
    }

    engine.schedule_products(
        job_ids=request.job_ids,
        entry_mode=mode_map[request.entry_mode],
        interval=request.interval,
        batch_size=request.batch_size,
        lambda_param=request.lambda_param
    )

    return {
        "status": "scheduled",
        "products_scheduled": len(request.job_ids),
        "events_pending": len(engine.event_queue)
    }


@router.post("/{simulation_id}/start")
async def start_simulation(
    simulation_id: str,
    request: StartSimulationRequest,
    background_tasks: BackgroundTasks
):
    """Start the simulation."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    if engine.state == SimulationState.RUNNING:
        raise HTTPException(status_code=400, detail="Simulation already running")

    # Run simulation in background
    async def run_simulation():
        await engine.run(max_time=request.max_time)

    task = asyncio.create_task(run_simulation())
    _simulation_tasks[simulation_id] = task

    return {
        "status": "started",
        "simulation_id": simulation_id
    }


@router.post("/{simulation_id}/pause")
async def pause_simulation(simulation_id: str):
    """Pause the simulation."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    if engine.state != SimulationState.RUNNING:
        raise HTTPException(status_code=400, detail="Simulation not running")

    engine.pause()

    return {"status": "pausing", "simulation_id": simulation_id}


@router.post("/{simulation_id}/resume")
async def resume_simulation(simulation_id: str):
    """Resume a paused simulation."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    if engine.state != SimulationState.PAUSED:
        raise HTTPException(status_code=400, detail="Simulation not paused")

    engine.resume()

    return {"status": "resuming", "simulation_id": simulation_id}


@router.post("/{simulation_id}/stop")
async def stop_simulation(simulation_id: str):
    """Stop the simulation."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    engine.stop()

    # Cancel background task if exists
    task = _simulation_tasks.get(simulation_id)
    if task and not task.done():
        task.cancel()

    return {"status": "stopped", "simulation_id": simulation_id}


@router.post("/{simulation_id}/step")
async def step_simulation(simulation_id: str):
    """Execute a single simulation step."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    if engine.state == SimulationState.RUNNING:
        raise HTTPException(
            status_code=400,
            detail="Cannot step while running. Pause first."
        )

    event = engine.step()

    return {
        "status": "stepped",
        "event": event.to_dict() if event else None,
        "current_time": engine.clock.current_time,
        "events_remaining": len(engine.event_queue)
    }


@router.post("/{simulation_id}/reset")
async def reset_simulation(simulation_id: str):
    """Reset the simulation to initial state."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    # Stop if running
    if engine.state == SimulationState.RUNNING:
        engine.stop()
        task = _simulation_tasks.get(simulation_id)
        if task and not task.done():
            task.cancel()

    engine.reset()

    return {
        "status": "reset",
        "simulation_id": simulation_id
    }


@router.delete("/{simulation_id}")
async def delete_simulation(simulation_id: str):
    """Delete a simulation."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    # Stop if running
    if engine.state == SimulationState.RUNNING:
        engine.stop()
        task = _simulation_tasks.get(simulation_id)
        if task and not task.done():
            task.cancel()

    del _simulations[simulation_id]
    _simulation_tasks.pop(simulation_id, None)

    return {"status": "deleted", "simulation_id": simulation_id}


@router.get("/{simulation_id}/gantt")
async def get_gantt_data(simulation_id: str):
    """Get Gantt chart data for visualization."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    return {"gantt_data": engine.get_gantt_data()}


@router.get("/")
async def list_simulations():
    """List all active simulations."""
    result = []
    for sim_id, engine in _simulations.items():
        result.append({
            "id": sim_id,
            "name": engine.workshop.name,
            "state": engine.state.name,
            "current_time": engine.clock.current_time,
            "products_completed": engine.statistics.total_products_completed
        })
    return {"simulations": result}
