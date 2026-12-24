"""
FastAPI application entry point.

This is the main entry point for the Job Shop Scheduling System backend.
It configures and launches the FastAPI server with all API routes.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .api import configuration_router, simulation_router, statistics_router, websocket_router
from .config import settings
from .origin_guard import OriginGuardMiddleware

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Starting Job Shop Scheduling System backend...")
    logger.info("Initializing simulation engine...")

    yield

    # Shutdown
    logger.info("Shutting down Job Shop Scheduling System backend...")
    # Clean up any active simulations
    from .api.simulation import _simulation_tasks, _simulations

    for sim_id, engine in list(_simulations.items()):
        engine.stop()
    for task_id, task in list(_simulation_tasks.items()):
        if not task.done():
            task.cancel()
    logger.info("Cleanup complete")


# Create FastAPI application
app = FastAPI(
    title="Job Shop Scheduling System",
    description="""
    A heterarchical manufacturing control system with reinforcement learning
    and genetic algorithms for flexible job shop scheduling.

    Based on the thesis by Salah Ben Hédi Bousbia (2006).

    ## Features

    - **Discrete Event Simulation**: Fast or real-time simulation modes
    - **Scheduling Strategies**: Multiple product and machine selection strategies
    - **Reinforcement Learning**: Adaptive strategy weight optimization
    - **Genetic Algorithms**: Evolutionary strategy improvement
    - **Real-time Monitoring**: WebSocket-based live updates
    - **Comprehensive Statistics**: Detailed performance metrics and analysis

    ## API Sections

    - **/simulation**: Create and control simulations
    - **/configuration**: Configure machines, jobs, and strategies
    - **/statistics**: Access simulation results and analytics
    - **/ws**: WebSocket endpoints for real-time updates
    """,
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Only the websites listed in CORS_ORIGINS may call the API from a browser.
# The API has no login and sets no cookies, so credentials stay off.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
# Added last, so it runs first.
app.add_middleware(OriginGuardMiddleware, allowed_origins=settings.allowed_origins)

# Include routers
app.include_router(simulation_router, prefix="/api")
app.include_router(configuration_router, prefix="/api")
app.include_router(statistics_router, prefix="/api")
app.include_router(websocket_router)


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": "Job Shop Scheduling System",
        "version": "1.0.0",
        "description": "Heterarchical manufacturing control with reinforcement learning",
        "documentation": {"swagger": "/docs", "redoc": "/redoc"},
        "endpoints": {
            "simulation": "/api/simulation",
            "configuration": "/api/configuration",
            "statistics": "/api/statistics",
            "websocket": "/ws/simulation/{simulation_id}",
        },
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    from .api.simulation import _simulations

    return {"status": "healthy", "active_simulations": len(_simulations)}


@app.get("/api/info")
async def api_info():
    """Get API information and available strategies."""
    from .strategies.machine_strategies import MACHINE_STRATEGIES
    from .strategies.product_strategies import PRODUCT_STRATEGIES

    return {
        "version": "1.0.0",
        "strategies": {
            "product": list(PRODUCT_STRATEGIES.keys()),
            "machine": list(MACHINE_STRATEGIES.keys()),
        },
        "simulation_modes": ["fast", "real_time", "step"],
        "product_entry_modes": ["one_by_one", "batch", "constant", "random"],
    }


# Error handlers
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Log the full error and return a response without internal details."""
    logger.error(f"Unhandled exception: {exc}", exc_info=exc)
    # This response is built outside CORSMiddleware, so an allowed website needs the header here.
    origin = request.headers.get("origin")
    allowed = settings.allowed_origins
    headers = {}
    if origin and ("*" in allowed or origin in allowed):
        headers = {"Access-Control-Allow-Origin": origin, "Vary": "Origin"}
    return JSONResponse({"error": "Internal server error"}, status_code=500, headers=headers)


def run_server(host: str = "0.0.0.0", port: int = 8000, reload: bool = False):
    """Run the server using uvicorn."""
    import uvicorn

    uvicorn.run("app.main:app", host=host, port=port, reload=reload, log_level="info")


if __name__ == "__main__":
    run_server(reload=True)
