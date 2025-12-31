"""
Extended API tests for improved coverage.
Tests for statistics, configuration, and additional endpoints.
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def simulation_id(client: TestClient) -> str:
    """Create a simulation and return its ID."""
    response = client.post(
        "/api/simulation/create",
        json={
            "name": "Coverage Test",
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
                },
                {
                    "id": 2,
                    "name": "Job B",
                    "tasks": [
                        {
                            "operation_index": 0,
                            "operation_type": 1,
                            "compatible_machines": [2, 3],
                            "processing_times": {"2": 8.0, "3": 15.0},
                        }
                    ],
                },
            ],
        },
    )
    return response.json()["id"]


class TestStatisticsEndpointsExtended:
    """Extended tests for statistics endpoints."""

    def test_get_products_stats(self, client: TestClient, simulation_id: str):
        """Test getting product statistics."""
        response = client.get(f"/api/statistics/{simulation_id}/products")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, dict)

    def test_get_machines_stats(self, client: TestClient, simulation_id: str):
        """Test getting machine statistics."""
        response = client.get(f"/api/statistics/{simulation_id}/machines")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, dict)

    def test_get_strategies_stats(self, client: TestClient, simulation_id: str):
        """Test getting strategy statistics."""
        response = client.get(f"/api/statistics/{simulation_id}/strategies")
        assert response.status_code == 200
        data = response.json()
        assert "product_strategies" in data
        assert "machine_strategies" in data

    def test_get_learning_stats(self, client: TestClient, simulation_id: str):
        """Test getting learning statistics."""
        response = client.get(f"/api/statistics/{simulation_id}/learning")
        assert response.status_code == 200
        data = response.json()
        assert "simulation_id" in data

    def test_get_timeline(self, client: TestClient, simulation_id: str):
        """Test getting timeline data."""
        response = client.get(f"/api/statistics/{simulation_id}/timeline")
        assert response.status_code == 200

    def test_get_snapshots(self, client: TestClient, simulation_id: str):
        """Test getting snapshots."""
        response = client.get(f"/api/statistics/{simulation_id}/snapshots")
        assert response.status_code == 200

    def test_get_strategy_comparison(self, client: TestClient, simulation_id: str):
        """Test getting strategy comparison data."""
        response = client.get(f"/api/statistics/{simulation_id}/strategy-comparison")
        assert response.status_code == 200

    def test_get_events_with_params(self, client: TestClient, simulation_id: str):
        """Test getting events with various parameters."""
        # Test with limit
        response = client.get(f"/api/statistics/{simulation_id}/events", params={"limit": 5})
        assert response.status_code == 200

        # Test with offset
        response = client.get(
            f"/api/statistics/{simulation_id}/events", params={"offset": 0, "limit": 100}
        )
        assert response.status_code == 200

    def test_get_export(self, client: TestClient, simulation_id: str):
        """Test exporting simulation data."""
        response = client.get(f"/api/statistics/{simulation_id}/export")
        assert response.status_code == 200
        data = response.json()
        assert "simulation_id" in data

    def test_get_insights(self, client: TestClient, simulation_id: str):
        """Test getting insights."""
        response = client.get(f"/api/statistics/{simulation_id}/insights")
        assert response.status_code == 200

    def test_get_recommendations(self, client: TestClient, simulation_id: str):
        """Test getting recommendations."""
        response = client.get(f"/api/statistics/{simulation_id}/recommendations")
        assert response.status_code == 200

    def test_statistics_nonexistent_simulation(self, client: TestClient):
        """Test statistics endpoints with invalid simulation ID."""
        response = client.get("/api/statistics/nonexistent-id/summary")
        assert response.status_code == 404


class TestConfigurationEndpointsExtended:
    """Extended tests for configuration endpoints."""

    def test_configure_machines(self, client: TestClient, simulation_id: str):
        """Test configuring machines."""
        response = client.post(
            f"/api/configuration/{simulation_id}/machines",
            json=[
                {"name": "M1", "capabilities": [1, 2]},
                {"name": "M2", "capabilities": [1, 3]},
            ],
        )
        assert response.status_code == 200

    def test_get_machines_config(self, client: TestClient, simulation_id: str):
        """Test getting machine configuration."""
        response = client.get(f"/api/configuration/{simulation_id}/machines")
        assert response.status_code == 200
        data = response.json()
        assert "machines" in data

    def test_configure_jobs(self, client: TestClient, simulation_id: str):
        """Test configuring jobs."""
        response = client.post(
            f"/api/configuration/{simulation_id}/jobs",
            json=[
                {"id": 10, "name": "New Job", "tasks": [{"processing_times": {"1": 5.0, "2": 7.0}}]}
            ],
        )
        assert response.status_code == 200

    def test_get_jobs_config(self, client: TestClient, simulation_id: str):
        """Test getting job configuration."""
        response = client.get(f"/api/configuration/{simulation_id}/jobs")
        assert response.status_code == 200
        data = response.json()
        assert "jobs" in data

    def test_configure_product_strategy_weights(self, client: TestClient, simulation_id: str):
        """Test configuring product strategy weights."""
        response = client.post(
            f"/api/configuration/{simulation_id}/product-strategy-weights",
            json={"weights": {"SPT": 0.5, "LPT": 0.3, "FIFO": 0.2}},
        )
        assert response.status_code == 200

    def test_configure_machine_strategy_weights(self, client: TestClient, simulation_id: str):
        """Test configuring machine strategy weights."""
        response = client.post(
            f"/api/configuration/{simulation_id}/machine-strategy-weights",
            json={"weights": {"FIFO": 0.4, "SPT": 0.3, "EDD": 0.3}},
        )
        assert response.status_code == 200

    def test_configure_perturbation_breakdown(self, client: TestClient, simulation_id: str):
        """Test configuring perturbation (machine breakdown)."""
        # Uses query parameters, not JSON body
        response = client.post(
            f"/api/configuration/{simulation_id}/perturbations/breakdown",
            params={"machine_id": 1, "repair_time": 5.0},
        )
        # May return 200 or 400 depending on simulation state
        assert response.status_code in [200, 400]

    def test_configuration_nonexistent_simulation(self, client: TestClient):
        """Test configuration endpoints with invalid simulation ID."""
        response = client.get("/api/configuration/nonexistent-id/machines")
        assert response.status_code == 404


class TestSimulationWorkflow:
    """Tests for complete simulation workflows."""

    def test_complete_workflow(self, client: TestClient):
        """Test a complete simulation workflow."""
        # 1. Create simulation
        create_resp = client.post(
            "/api/simulation/create",
            json={
                "name": "Workflow Test",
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
        assert create_resp.status_code == 200
        sim_id = create_resp.json()["id"]

        # 2. Get simulation state
        state_resp = client.get(f"/api/simulation/{sim_id}")
        assert state_resp.status_code == 200
        assert state_resp.json()["state"] == "IDLE"

        # 3. Schedule products
        schedule_resp = client.post(
            f"/api/simulation/{sim_id}/schedule",
            json={"job_ids": [1, 1], "entry_mode": "one_by_one"},
        )
        assert schedule_resp.status_code == 200
        assert schedule_resp.json()["products_scheduled"] == 2

        # 4. Start simulation
        start_resp = client.post(f"/api/simulation/{sim_id}/start", json={"max_time": 100.0})
        assert start_resp.status_code == 200

        # 5. Check statistics
        stats_resp = client.get(f"/api/statistics/{sim_id}/summary")
        assert stats_resp.status_code == 200

        # 6. Stop simulation
        stop_resp = client.post(f"/api/simulation/{sim_id}/stop")
        assert stop_resp.status_code == 200

        # 7. Reset simulation
        reset_resp = client.post(f"/api/simulation/{sim_id}/reset")
        assert reset_resp.status_code == 200

        # 8. Delete simulation
        delete_resp = client.delete(f"/api/simulation/{sim_id}")
        assert delete_resp.status_code == 200

    def test_schedule_with_different_modes(self, client: TestClient):
        """Test scheduling with different entry modes."""
        # Create simulation
        create_resp = client.post(
            "/api/simulation/create",
            json={
                "name": "Entry Mode Test",
                "mode": "fast",
                "num_machines": 2,
                "jobs": [{"id": 1, "name": "Job", "tasks": []}],
            },
        )
        sim_id = create_resp.json()["id"]

        # Test constant interval mode
        resp = client.post(
            f"/api/simulation/{sim_id}/schedule",
            json={"job_ids": [1, 1], "entry_mode": "constant", "interval": 5.0},
        )
        assert resp.status_code == 200

        # Reset and test batch mode
        client.post(f"/api/simulation/{sim_id}/reset")
        resp = client.post(
            f"/api/simulation/{sim_id}/schedule",
            json={"job_ids": [1, 1, 1, 1], "entry_mode": "batch", "batch_size": 2},
        )
        assert resp.status_code == 200

        # Clean up
        client.delete(f"/api/simulation/{sim_id}")


class TestLearningMemory:
    """Tests for learning memory functionality through API."""

    def test_learning_configuration(self, client: TestClient, simulation_id: str):
        """Test learning configuration via API."""
        # Get current config
        get_resp = client.get(f"/api/configuration/{simulation_id}/learning")
        assert get_resp.status_code == 200
        initial = get_resp.json()
        assert "forgetting_factor" in initial

        # Update config
        update_resp = client.post(
            f"/api/configuration/{simulation_id}/learning",
            json={
                "enabled": True,
                "forgetting_factor": 0.8,
                "performance_threshold": 0.6,
                "reinforcement_signal": 0.2,
                "mutation_rate": 0.1,
            },
        )
        assert update_resp.status_code == 200

        # Verify update
        verify_resp = client.get(f"/api/configuration/{simulation_id}/learning")
        assert verify_resp.status_code == 200
        updated = verify_resp.json()
        assert updated["forgetting_factor"] == 0.8
