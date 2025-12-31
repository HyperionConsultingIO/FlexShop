"""
REST API and WebSocket endpoints for the Job Shop Scheduling System.

This module provides the HTTP and WebSocket interfaces for:
- Simulation control (start, pause, stop, step)
- Configuration (machines, products, strategies, learning)
- Statistics and results
- Real-time updates via WebSocket
"""

from .configuration import router as configuration_router
from .simulation import router as simulation_router
from .statistics import router as statistics_router
from .websocket import router as websocket_router

__all__ = [
    "simulation_router",
    "configuration_router",
    "statistics_router",
    "websocket_router",
]
