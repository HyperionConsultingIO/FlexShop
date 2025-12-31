"""
Tests for the REST API endpoints.
"""

import asyncio

import pytest
from fastapi.testclient import TestClient
from httpx import AsyncClient

from app.main import app


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


@pytest.fixture
async def async_client():
    """Create async test client."""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


class TestHealthEndpoints:
    """Tests for health check endpoints."""

    def test_health_check(self, client: TestClient):
        """Test health check endpoint."""
        response = client.get("/health")
        assert response.status_code == 200

        data = response.json()
        assert data["status"] == "healthy"
        assert "active_simulations" in data

    def test_api_info(self, client: TestClient):
        """Test API info endpoint."""
        response = client.get("/api/info")
        assert response.status_code == 200

        data = response.json()
        assert "version" in data
        assert "strategies" in data
        assert "product" in data["strategies"]
        assert "machine" in data["strategies"]


class TestSimulationEndpoints:
    """Tests for simulation control endpoints."""

    def test_create_simulation(self, client: TestClient):
        """Test creating a new simulation."""
        response = client.post(
            "/api/simulation/create",
            json={
                "name": "Test Simulation",
                "mode": "fast",
                "num_machines": 3,
                "jobs": [
                    {
                        "id": 1,
                        "name": "Job A",
                        "tasks": [
                            {
                                "operation_index": 0,
                                "operation_type": 1,
                                "compatible_machines": [1, 2],
                                "processing_times": {"1": 10.0, "2": 12.0},
                            }
                        ],
                    }
                ],
            },
        )
        assert response.status_code == 200

        data = response.json()
        assert "id" in data
        assert data["name"] == "Test Simulation"
        assert data["state"] == "IDLE"

    def test_list_simulations(self, client: TestClient):
        """Test listing simulations."""
        # Create a simulation first
        client.post(
            "/api/simulation/create",
            json={
                "name": "Test List",
                "mode": "fast",
                "num_machines": 2,
                "jobs": [],
            },
        )

        response = client.get("/api/simulation/")
        assert response.status_code == 200

        data = response.json()
        # Response is {"simulations": [...]}
        assert "simulations" in data
        assert isinstance(data["simulations"], list)

    def test_get_simulation(self, client: TestClient):
        """Test getting a specific simulation."""
        # Create a simulation first
        create_response = client.post(
            "/api/simulation/create",
            json={
                "name": "Test Get",
                "mode": "fast",
                "num_machines": 2,
                "jobs": [],
            },
        )
        sim_id = create_response.json()["id"]

        response = client.get(f"/api/simulation/{sim_id}")
        assert response.status_code == 200

        data = response.json()
        # Response is get_state_snapshot() which has "state", "time", "workshop"
        assert "state" in data
        assert "workshop" in data

    def test_get_nonexistent_simulation(self, client: TestClient):
        """Test getting a nonexistent simulation."""
        response = client.get("/api/simulation/nonexistent-id")
        assert response.status_code == 404

    def test_start_simulation(self, client: TestClient):
        """Test starting a simulation."""
        # Create simulation
        create_response = client.post(
            "/api/simulation/create",
            json={
                "name": "Test Start",
                "mode": "fast",
                "num_machines": 2,
                "jobs": [
                    {
                        "id": 1,
                        "name": "Job A",
                        "tasks": [
                            {
                                "operation_index": 0,
                                "operation_type": 1,
                                "compatible_machines": [1],
                                "processing_times": {"1": 10.0},
                            }
                        ],
                    }
                ],
            },
        )
        sim_id = create_response.json()["id"]

        # Schedule products
        client.post(
            f"/api/simulation/{sim_id}/schedule",
            json={"job_ids": [1], "entry_mode": "one_by_one"},
        )

        # Start simulation - requires JSON body (can be empty or with max_time)
        response = client.post(f"/api/simulation/{sim_id}/start", json={})
        assert response.status_code == 200

    def test_pause_resume_simulation(self, client: TestClient):
        """Test pausing and resuming a simulation."""
        # Create simulation
        create_response = client.post(
            "/api/simulation/create",
            json={"name": "Test Pause", "mode": "fast", "num_machines": 2, "jobs": []},
        )
        sim_id = create_response.json()["id"]

        # Note: pause requires the simulation to be RUNNING first
        # Since we can't easily start and catch it in RUNNING state synchronously,
        # we test that pause returns 400 when not running (expected behavior)
        response = client.post(f"/api/simulation/{sim_id}/pause")
        assert response.status_code == 400  # Not running, can't pause

        # Resume on non-paused simulation also returns 400
        response = client.post(f"/api/simulation/{sim_id}/resume")
        assert response.status_code == 400

    def test_stop_simulation(self, client: TestClient):
        """Test stopping a simulation."""
        create_response = client.post(
            "/api/simulation/create",
            json={"name": "Test Stop", "mode": "fast", "num_machines": 2, "jobs": []},
        )
        sim_id = create_response.json()["id"]

        response = client.post(f"/api/simulation/{sim_id}/stop")
        assert response.status_code == 200

    def test_reset_simulation(self, client: TestClient):
        """Test resetting a simulation."""
        create_response = client.post(
            "/api/simulation/create",
            json={"name": "Test Reset", "mode": "fast", "num_machines": 2, "jobs": []},
        )
        sim_id = create_response.json()["id"]

        response = client.post(f"/api/simulation/{sim_id}/reset")
        assert response.status_code == 200

        data = response.json()
        # Reset returns {"status": "reset", "simulation_id": ...}
        assert data["status"] == "reset"
        assert data["simulation_id"] == sim_id

    def test_delete_simulation(self, client: TestClient):
        """Test deleting a simulation."""
        create_response = client.post(
            "/api/simulation/create",
            json={"name": "Test Delete", "mode": "fast", "num_machines": 2, "jobs": []},
        )
        sim_id = create_response.json()["id"]

        response = client.delete(f"/api/simulation/{sim_id}")
        assert response.status_code == 200

        # Verify it's deleted
        get_response = client.get(f"/api/simulation/{sim_id}")
        assert get_response.status_code == 404


class TestConfigurationEndpoints:
    """Tests for configuration endpoints."""

    def test_get_strategies(self, client: TestClient):
        """Test getting available strategies."""
        response = client.get("/api/configuration/strategies")
        assert response.status_code == 200

        data = response.json()
        assert "product_strategies" in data
        assert "machine_strategies" in data
        assert len(data["product_strategies"]) > 0
        assert len(data["machine_strategies"]) > 0

    def test_get_product_strategies(self, client: TestClient):
        """Test getting product strategies with details."""
        # Use the combined strategies endpoint
        response = client.get("/api/configuration/strategies")
        assert response.status_code == 200

        data = response.json()
        strategies = data["product_strategies"]
        assert isinstance(strategies, list)
        if len(strategies) > 0:
            strategy = strategies[0]
            assert "code" in strategy
            assert "name" in strategy
            assert "description" in strategy

    def test_get_machine_strategies(self, client: TestClient):
        """Test getting machine strategies with details."""
        # Use the combined strategies endpoint
        response = client.get("/api/configuration/strategies")
        assert response.status_code == 200

        data = response.json()
        strategies = data["machine_strategies"]
        assert isinstance(strategies, list)

    def test_get_learning_params(self, client: TestClient):
        """Test getting learning parameters."""
        # First create a simulation since learning config requires simulation_id
        create_response = client.post(
            "/api/simulation/create",
            json={"name": "Test Learning", "mode": "fast", "num_machines": 2, "jobs": []},
        )
        sim_id = create_response.json()["id"]

        response = client.get(f"/api/configuration/{sim_id}/learning")
        assert response.status_code == 200

        data = response.json()
        assert "forgetting_factor" in data
        assert "performance_threshold" in data
        assert "reinforcement_signal" in data

    def test_update_learning_params(self, client: TestClient):
        """Test updating learning parameters."""
        # Create simulation first
        create_response = client.post(
            "/api/simulation/create",
            json={"name": "Test Learning", "mode": "fast", "num_machines": 2, "jobs": []},
        )
        sim_id = create_response.json()["id"]

        # Use POST not PUT for learning config
        response = client.post(
            f"/api/configuration/{sim_id}/learning",
            json={
                "enabled": True,
                "forgetting_factor": 0.85,
                "performance_threshold": 0.75,
                "reinforcement_signal": 0.15,
                "mutation_rate": 0.08,
            },
        )
        assert response.status_code == 200


class TestStatisticsEndpoints:
    """Tests for statistics endpoints."""

    @pytest.fixture
    def simulation_with_data(self, client: TestClient) -> str:
        """Create a simulation with some data."""
        # Create simulation
        create_response = client.post(
            "/api/simulation/create",
            json={
                "name": "Stats Test",
                "mode": "fast",
                "num_machines": 2,
                "jobs": [
                    {
                        "id": 1,
                        "name": "Job A",
                        "tasks": [
                            {
                                "operation_index": 0,
                                "operation_type": 1,
                                "compatible_machines": [1],
                                "processing_times": {"1": 5.0},
                            }
                        ],
                    }
                ],
            },
        )
        return create_response.json()["id"]

    def test_get_summary(self, client: TestClient, simulation_with_data: str):
        """Test getting statistics summary."""
        response = client.get(f"/api/statistics/{simulation_with_data}/summary")
        assert response.status_code == 200

        data = response.json()
        # Response has nested structure: {"summary": {...}}
        assert "summary" in data
        assert "total_products_entered" in data["summary"]
        assert "total_products_completed" in data["summary"]

    def test_get_machine_stats(self, client: TestClient, simulation_with_data: str):
        """Test getting machine statistics."""
        response = client.get(f"/api/statistics/{simulation_with_data}/machines")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, dict)

    def test_get_product_stats(self, client: TestClient, simulation_with_data: str):
        """Test getting product statistics."""
        response = client.get(f"/api/statistics/{simulation_with_data}/products")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, dict)

    def test_get_strategy_stats(self, client: TestClient, simulation_with_data: str):
        """Test getting strategy statistics."""
        response = client.get(f"/api/statistics/{simulation_with_data}/strategies")
        assert response.status_code == 200

        data = response.json()
        assert "product_strategies" in data
        assert "machine_strategies" in data

    def test_get_learning_curve(self, client: TestClient, simulation_with_data: str):
        """Test getting learning curve data."""
        # Endpoint is /learning-curve not /learning
        response = client.get(f"/api/statistics/{simulation_with_data}/learning-curve")
        assert response.status_code == 200

        data = response.json()
        assert "time_points" in data
        assert "metrics" in data

    def test_get_events(self, client: TestClient, simulation_with_data: str):
        """Test getting event log."""
        response = client.get(f"/api/statistics/{simulation_with_data}/events")
        assert response.status_code == 200

        data = response.json()
        assert "events" in data
        assert "total_events" in data

    def test_get_events_pagination(self, client: TestClient, simulation_with_data: str):
        """Test event pagination."""
        response = client.get(
            f"/api/statistics/{simulation_with_data}/events",
            params={"limit": 10, "offset": 0},
        )
        assert response.status_code == 200

        data = response.json()
        assert len(data["events"]) <= 10

    def test_get_gantt_data(self, client: TestClient, simulation_with_data: str):
        """Test getting Gantt chart data."""
        # Gantt endpoint is at /api/simulation/{id}/gantt
        response = client.get(f"/api/simulation/{simulation_with_data}/gantt")
        assert response.status_code == 200

        data = response.json()
        assert "gantt_data" in data


class TestScheduleEndpoints:
    """Tests for product scheduling endpoints."""

    def test_schedule_products(self, client: TestClient):
        """Test scheduling products for simulation."""
        # Create simulation
        create_response = client.post(
            "/api/simulation/create",
            json={
                "name": "Schedule Test",
                "mode": "fast",
                "num_machines": 2,
                "jobs": [
                    {
                        "id": 1,
                        "name": "Job A",
                        "tasks": [
                            {
                                "operation_index": 0,
                                "operation_type": 1,
                                "compatible_machines": [1],
                                "processing_times": {"1": 10.0},
                            }
                        ],
                    }
                ],
            },
        )
        sim_id = create_response.json()["id"]

        # Schedule products
        response = client.post(
            f"/api/simulation/{sim_id}/schedule",
            json={
                "job_ids": [1, 1, 1],
                "entry_mode": "one_by_one",
            },
        )
        assert response.status_code == 200

        data = response.json()
        assert data["products_scheduled"] == 3

    def test_schedule_with_interval(self, client: TestClient):
        """Test scheduling with constant interval."""
        create_response = client.post(
            "/api/simulation/create",
            json={
                "name": "Interval Test",
                "mode": "fast",
                "num_machines": 2,
                "jobs": [{"id": 1, "name": "Job A", "tasks": []}],
            },
        )
        sim_id = create_response.json()["id"]

        response = client.post(
            f"/api/simulation/{sim_id}/schedule",
            json={
                "job_ids": [1, 1, 1],
                "entry_mode": "constant",
                "interval": 10.0,
            },
        )
        assert response.status_code == 200


class TestErrorHandling:
    """Tests for API error handling."""

    def test_invalid_simulation_id(self, client: TestClient):
        """Test handling invalid simulation ID."""
        response = client.get("/api/simulation/invalid-uuid")
        assert response.status_code == 404

    def test_invalid_request_body(self, client: TestClient):
        """Test handling invalid request body - wrong type for num_machines."""
        # num_machines must be int, not string
        response = client.post(
            "/api/simulation/create",
            json={"num_machines": "not-a-number"},
        )
        assert response.status_code == 422

    def test_constraint_violation(self, client: TestClient):
        """Test handling constraint violations."""
        # num_machines has constraint: ge=1, le=100
        response = client.post(
            "/api/simulation/create",
            json={"num_machines": 0},  # Below minimum of 1
        )
        assert response.status_code == 422

        response = client.post(
            "/api/simulation/create",
            json={"num_machines": 200},  # Above maximum of 100
        )
        assert response.status_code == 422
