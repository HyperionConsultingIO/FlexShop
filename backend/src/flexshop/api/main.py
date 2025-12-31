"""
FlexShop FastAPI Application.

Main entry point for the REST API and WebSocket server.
"""

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Optional
from uuid import UUID

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from ..config import load_config, FlexShopConfig
from ..simulation.engine import SimulationEngine, SimulationMode, EngineState
from ..simulation.clock import SimulationClock
from ..simulation.event_queue import EventQueue
from ..domain.entities import Workshop, Machine, JobType
from ..learning.reinforcement import WeightUpdater, LearningConfig
from ..strategies import PRODUCT_STRATEGIES, MACHINE_STRATEGIES
from .agents import router as agents_router, set_agents_engine

logger = logging.getLogger(__name__)

# Global simulation instance
_engine: Optional[SimulationEngine] = None
_config: Optional[FlexShopConfig] = None

# WebSocket connection manager
class ConnectionManager:
    """Manage WebSocket connections."""

    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                pass


manager = ConnectionManager()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    logger.info("Starting FlexShop API")
    yield
    logger.info("Shutting down FlexShop API")
    if _engine and _engine.state == EngineState.RUNNING:
        _engine.stop()


app = FastAPI(
    title="FlexShop API",
    description="Intelligent Job Shop Scheduler with Reinforcement Learning",
    version="2.0.0",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(agents_router)


# Pydantic Models
class SimulationConfig(BaseModel):
    """Simulation configuration request."""
    name: str = "FlexShop Simulation"
    mode: str = "fast"
    max_simulation_time: Optional[float] = None
    learning_enabled: bool = True
    seed: Optional[int] = None


class ProductRequest(BaseModel):
    """Product creation request."""
    job_type_id: str
    arrival_time: Optional[float] = None
    priority: Optional[int] = None
    due_date: Optional[float] = None


class BatchProductRequest(BaseModel):
    """Batch product creation request."""
    job_type_id: str
    count: int = Field(gt=0, le=1000)
    start_time: Optional[float] = None
    interval: float = Field(ge=0, default=0.0)


class EngineCommand(BaseModel):
    """Engine control command."""
    action: str  # start, stop, pause, resume, reset


# Health Check
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "flexshop",
        "version": "2.0.0"
    }


# Simulation Endpoints
@app.post("/simulation/create")
async def create_simulation(config: SimulationConfig):
    """Create a new simulation."""
    global _engine

    workshop = Workshop(name=config.name)

    # Initialize with default machines if none exist
    if not workshop.machines:
        for i in range(5):
            machine = Machine(
                name=f"Machine {i+1}",
                capabilities=list(range(1, 6))
            )
            for strategy_name in MACHINE_STRATEGIES:
                machine.strategy_weights[strategy_name] = 1.0 / len(MACHINE_STRATEGIES)
            workshop.add_machine(machine)

    mode = SimulationMode(config.mode)
    clock = SimulationClock()
    event_queue = EventQueue()

    learning_config = LearningConfig()
    weight_updater = WeightUpdater(config=learning_config)

    _engine = SimulationEngine(
        name=config.name,
        workshop=workshop,
        clock=clock,
        event_queue=event_queue,
        mode=mode,
        max_simulation_time=config.max_simulation_time,
        learning_enabled=config.learning_enabled,
        weight_updater=weight_updater
    )

    if config.seed:
        _engine.set_seed(config.seed)

    # Initialize agents with the engine
    set_agents_engine(_engine)

    return {
        "id": str(_engine.id),
        "name": _engine.name,
        "state": _engine.state.value,
        "mode": _engine.mode.value,
        "learning_enabled": _engine.learning_enabled
    }


@app.get("/simulation/state")
async def get_simulation_state():
    """Get current simulation state."""
    if not _engine:
        raise HTTPException(status_code=404, detail="No simulation created")

    return _engine.get_state()


@app.get("/simulation/statistics")
async def get_simulation_statistics():
    """Get simulation statistics."""
    if not _engine:
        raise HTTPException(status_code=404, detail="No simulation created")

    return _engine.get_statistics()


@app.post("/simulation/control")
async def control_simulation(command: EngineCommand):
    """Control the simulation."""
    if not _engine:
        raise HTTPException(status_code=404, detail="No simulation created")

    if command.action == "start":
        asyncio.create_task(_run_simulation())
        return {"status": "started"}
    elif command.action == "stop":
        _engine.stop()
        return {"status": "stopped"}
    elif command.action == "pause":
        _engine.pause()
        return {"status": "paused"}
    elif command.action == "resume":
        _engine.resume()
        return {"status": "resumed"}
    elif command.action == "reset":
        _engine.reset()
        return {"status": "reset"}
    else:
        raise HTTPException(status_code=400, detail=f"Unknown action: {command.action}")


async def _run_simulation():
    """Run simulation in background."""
    if _engine:
        try:
            await _engine.run()
        except Exception as e:
            logger.error(f"Simulation error: {e}")


# Workshop Endpoints
@app.get("/workshop/machines")
async def get_machines():
    """Get all machines."""
    if not _engine:
        raise HTTPException(status_code=404, detail="No simulation created")

    return [
        {
            "id": str(m.id),
            "name": m.name,
            "state": m.state.value,
            "capabilities": m.capabilities,
            "queue_length": len(m.queue),
            "tasks_completed": m.tasks_completed,
            "utilization": m.utilization,
            "strategy_weights": m.strategy_weights
        }
        for m in _engine.workshop.machines
    ]


@app.get("/workshop/machines/{machine_id}")
async def get_machine(machine_id: str):
    """Get a specific machine."""
    if not _engine:
        raise HTTPException(status_code=404, detail="No simulation created")

    machine = _engine.workshop.get_machine(UUID(machine_id))
    if not machine:
        raise HTTPException(status_code=404, detail="Machine not found")

    return {
        "id": str(machine.id),
        "name": machine.name,
        "state": machine.state.value,
        "capabilities": machine.capabilities,
        "queue": [str(t.id) for t in machine.queue],
        "statistics": machine.get_statistics(),
        "strategy_weights": machine.strategy_weights,
        "strategy_history": machine.strategy_history[-10:] if machine.strategy_history else []
    }


@app.get("/workshop/job-types")
async def get_job_types():
    """Get all job types."""
    if not _engine:
        raise HTTPException(status_code=404, detail="No simulation created")

    return [
        {
            "id": str(jt.id),
            "name": jt.name,
            "description": jt.description,
            "task_count": len(jt.task_templates),
            "tightness_factor": jt.tightness_factor
        }
        for jt in _engine.workshop.job_types
    ]


@app.get("/workshop/products")
async def get_products(
    state: Optional[str] = None,
    limit: int = 100,
    offset: int = 0
):
    """Get products."""
    if not _engine:
        raise HTTPException(status_code=404, detail="No simulation created")

    products = list(_engine.workshop.products)

    if state:
        products = [p for p in products if p.state.value == state]

    total = len(products)
    products = products[offset:offset + limit]

    return {
        "total": total,
        "products": [
            {
                "id": str(p.id),
                "job_type_name": p.job_type_name,
                "state": p.state.value,
                "arrival_time": p.arrival_time,
                "due_date": p.due_date,
                "completion_time": p.completion_time,
                "flow_time": p.flow_time,
                "tardiness": p.tardiness,
                "current_task_index": p.current_task_index,
                "total_tasks": len(p.tasks)
            }
            for p in products
        ]
    }


@app.post("/workshop/products")
async def create_product(request: ProductRequest):
    """Create a new product."""
    if not _engine:
        raise HTTPException(status_code=404, detail="No simulation created")

    # Find job type
    job_type = None
    for jt in _engine.workshop.job_types:
        ext_id = getattr(jt, 'external_id', None)
        if str(jt.id) == request.job_type_id or ext_id == request.job_type_id:
            job_type = jt
            break

    if not job_type:
        raise HTTPException(status_code=404, detail="Job type not found")

    product = _engine.schedule_product(
        job_type=job_type,
        arrival_time=request.arrival_time,
        priority=request.priority,
        due_date=request.due_date
    )

    return {
        "id": str(product.id),
        "job_type_name": product.job_type_name,
        "arrival_time": product.arrival_time
    }


@app.post("/workshop/products/batch")
async def create_products_batch(request: BatchProductRequest):
    """Create a batch of products."""
    if not _engine:
        raise HTTPException(status_code=404, detail="No simulation created")

    # Find job type
    job_type = None
    for jt in _engine.workshop.job_types:
        ext_id = getattr(jt, 'external_id', None)
        if str(jt.id) == request.job_type_id or ext_id == request.job_type_id:
            job_type = jt
            break

    if not job_type:
        raise HTTPException(status_code=404, detail="Job type not found")

    products = _engine.schedule_products_batch(
        job_type=job_type,
        count=request.count,
        start_time=request.start_time,
        interval=request.interval
    )

    return {
        "count": len(products),
        "product_ids": [str(p.id) for p in products]
    }


# Strategy Endpoints
@app.get("/strategies/product")
async def get_product_strategies():
    """Get available product strategies."""
    return [
        {
            "code": code,
            "name": s.name,
            "description": s.description
        }
        for code, s in PRODUCT_STRATEGIES.items()
    ]


@app.get("/strategies/machine")
async def get_machine_strategies():
    """Get available machine strategies."""
    return [
        {
            "code": code,
            "name": s.name,
            "description": s.description
        }
        for code, s in MACHINE_STRATEGIES.items()
    ]


# Learning Endpoints
@app.get("/learning/statistics")
async def get_learning_statistics():
    """Get learning statistics."""
    if not _engine:
        raise HTTPException(status_code=404, detail="No simulation created")

    return _engine.weight_updater.get_statistics()


@app.get("/learning/weights/products")
async def get_product_weights():
    """Get current product strategy weights."""
    if not _engine:
        raise HTTPException(status_code=404, detail="No simulation created")

    return [
        {
            "product_id": str(p.id),
            "weights": p.strategy_weights
        }
        for p in _engine.workshop.products
    ]


@app.get("/learning/weights/machines")
async def get_machine_weights():
    """Get current machine strategy weights."""
    if not _engine:
        raise HTTPException(status_code=404, detail="No simulation created")

    return [
        {
            "machine_id": str(m.id),
            "machine_name": m.name,
            "weights": m.strategy_weights
        }
        for m in _engine.workshop.machines
    ]


# WebSocket for real-time updates
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time simulation updates."""
    await manager.connect(websocket)

    try:
        while True:
            # Receive commands
            data = await websocket.receive_json()

            if data.get("type") == "subscribe":
                # Client subscribes to updates
                pass
            elif data.get("type") == "command":
                # Handle command
                action = data.get("action")
                if action and _engine:
                    if action == "start":
                        asyncio.create_task(_run_simulation())
                    elif action == "stop":
                        _engine.stop()
                    elif action == "pause":
                        _engine.pause()
                    elif action == "resume":
                        _engine.resume()

            # Send current state
            if _engine:
                await websocket.send_json({
                    "type": "state",
                    "data": _engine.get_state()
                })

    except WebSocketDisconnect:
        manager.disconnect(websocket)


# Event broadcasting task
async def broadcast_events():
    """Background task to broadcast simulation events."""
    while True:
        if _engine and _engine.state == EngineState.RUNNING:
            await manager.broadcast({
                "type": "state",
                "data": _engine.get_state()
            })
        await asyncio.sleep(0.5)
