"""
WebSocket API for real-time simulation updates.

Provides WebSocket endpoints for streaming simulation state to frontend clients.
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import Optional
import asyncio
import json

from .simulation import _simulations
from ..simulation.engine import SimulationState

router = APIRouter()


class ConnectionManager:
    """Manages WebSocket connections for simulations."""

    def __init__(self):
        # simulation_id -> list of websocket connections
        self.active_connections: dict[str, list[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, simulation_id: str):
        """Accept and register a new WebSocket connection."""
        await websocket.accept()

        if simulation_id not in self.active_connections:
            self.active_connections[simulation_id] = []
        self.active_connections[simulation_id].append(websocket)

    def disconnect(self, websocket: WebSocket, simulation_id: str):
        """Remove a WebSocket connection."""
        if simulation_id in self.active_connections:
            if websocket in self.active_connections[simulation_id]:
                self.active_connections[simulation_id].remove(websocket)
            if not self.active_connections[simulation_id]:
                del self.active_connections[simulation_id]

    async def broadcast(self, simulation_id: str, message: dict):
        """Broadcast a message to all connections for a simulation."""
        if simulation_id not in self.active_connections:
            return

        disconnected = []
        for connection in self.active_connections[simulation_id]:
            try:
                await connection.send_json(message)
            except Exception:
                disconnected.append(connection)

        # Clean up disconnected
        for conn in disconnected:
            self.disconnect(conn, simulation_id)

    def get_connection_count(self, simulation_id: str) -> int:
        """Get number of active connections for a simulation."""
        return len(self.active_connections.get(simulation_id, []))


# Global connection manager
manager = ConnectionManager()


@router.websocket("/ws/simulation/{simulation_id}")
async def websocket_endpoint(websocket: WebSocket, simulation_id: str):
    """
    WebSocket endpoint for real-time simulation updates.

    Clients receive:
    - state_update: Full state snapshot
    - event: Individual event notifications
    - statistics: Statistics updates
    - error: Error messages

    Clients can send:
    - {"command": "pause"}
    - {"command": "resume"}
    - {"command": "step"}
    - {"command": "get_state"}
    """
    # Must accept connection first before we can close with custom code
    await websocket.accept()

    engine = _simulations.get(simulation_id)
    if engine is None:
        await websocket.send_json({
            "type": "error",
            "message": f"Simulation '{simulation_id}' not found"
        })
        await websocket.close(code=4004, reason="Simulation not found")
        return

    # Register connection with manager (already accepted)
    if simulation_id not in manager.active_connections:
        manager.active_connections[simulation_id] = []
    manager.active_connections[simulation_id].append(websocket)

    # Set up callbacks for real-time updates
    original_on_event = engine.on_event_processed
    original_on_state = engine.on_state_change

    async def broadcast_event(event):
        await manager.broadcast(simulation_id, {
            "type": "event",
            "data": event.to_dict()
        })
        if original_on_event:
            original_on_event(event)

    async def broadcast_state_change(state):
        await manager.broadcast(simulation_id, {
            "type": "state_change",
            "data": {"state": state.name}
        })
        if original_on_state:
            original_on_state(state)

    engine.on_event_processed = lambda e: asyncio.create_task(broadcast_event(e))
    engine.on_state_change = lambda s: asyncio.create_task(broadcast_state_change(s))

    # Send initial state
    await websocket.send_json({
        "type": "state_update",
        "data": engine.get_state_snapshot()
    })

    try:
        # Start periodic state updates
        update_task = asyncio.create_task(
            periodic_state_update(websocket, simulation_id)
        )

        # Handle incoming messages
        while True:
            try:
                data = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=1.0
                )
                message = json.loads(data)
                await handle_client_message(websocket, simulation_id, message)
            except asyncio.TimeoutError:
                # Check if simulation still exists
                if simulation_id not in _simulations:
                    break
                continue

    except WebSocketDisconnect:
        pass
    finally:
        # Restore original callbacks
        engine.on_event_processed = original_on_event
        engine.on_state_change = original_on_state

        manager.disconnect(websocket, simulation_id)
        update_task.cancel()


async def periodic_state_update(websocket: WebSocket, simulation_id: str):
    """Send periodic state updates to client."""
    while True:
        await asyncio.sleep(0.5)  # 2 updates per second

        engine = _simulations.get(simulation_id)
        if engine is None:
            break

        try:
            await websocket.send_json({
                "type": "state_update",
                "data": engine.get_state_snapshot()
            })
        except Exception:
            break


async def handle_client_message(
    websocket: WebSocket,
    simulation_id: str,
    message: dict
):
    """Handle commands from WebSocket client."""
    engine = _simulations.get(simulation_id)
    if engine is None:
        await websocket.send_json({
            "type": "error",
            "message": "Simulation not found"
        })
        return

    command = message.get("command")

    if command == "pause":
        engine.pause()
        await websocket.send_json({
            "type": "command_response",
            "command": "pause",
            "status": "success"
        })

    elif command == "resume":
        engine.resume()
        await websocket.send_json({
            "type": "command_response",
            "command": "resume",
            "status": "success"
        })

    elif command == "step":
        event = engine.step()
        await websocket.send_json({
            "type": "command_response",
            "command": "step",
            "status": "success",
            "event": event.to_dict() if event else None
        })

    elif command == "get_state":
        await websocket.send_json({
            "type": "state_update",
            "data": engine.get_state_snapshot()
        })

    elif command == "get_gantt":
        await websocket.send_json({
            "type": "gantt_update",
            "data": engine.get_gantt_data()
        })

    elif command == "get_statistics":
        await websocket.send_json({
            "type": "statistics_update",
            "data": engine.statistics.to_dict()
        })

    else:
        await websocket.send_json({
            "type": "error",
            "message": f"Unknown command: {command}"
        })


@router.get("/ws/connections/{simulation_id}")
async def get_connection_count(simulation_id: str):
    """Get number of active WebSocket connections for a simulation."""
    return {
        "simulation_id": simulation_id,
        "connections": manager.get_connection_count(simulation_id)
    }
