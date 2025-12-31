#!/usr/bin/env python3
"""
Example script to run a FlexShop simulation via the API.

Usage:
    python run_simulation.py simple_simulation.json
    python run_simulation.py complex_simulation.json --products 20

Requirements:
    - FlexShop backend running on localhost:8000
    - httpx installed (pip install httpx)
"""

import argparse
import json
import sys
import time
from pathlib import Path

try:
    import httpx
except ImportError:
    print("Please install httpx: pip install httpx")
    sys.exit(1)


BASE_URL = "http://localhost:8000"


def load_config(config_file: str) -> dict:
    """Load simulation configuration from JSON file."""
    path = Path(config_file)
    if not path.exists():
        # Try looking in examples directory
        path = Path(__file__).parent / config_file
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {config_file}")
    return json.loads(path.read_text())


def create_simulation(client: httpx.Client, config: dict) -> str:
    """Create a new simulation and return its ID."""
    response = client.post(f"{BASE_URL}/api/simulation/create", json=config)
    response.raise_for_status()
    return response.json()["id"]


def schedule_products(
    client: httpx.Client, sim_id: str, job_ids: list, entry_mode: str = "constant"
) -> int:
    """Schedule products for the simulation."""
    response = client.post(
        f"{BASE_URL}/api/simulation/{sim_id}/schedule",
        json={"job_ids": job_ids, "entry_mode": entry_mode, "interval": 5.0},
    )
    response.raise_for_status()
    return response.json()["products_scheduled"]


def run_simulation(client: httpx.Client, sim_id: str, max_time: float = 1000.0) -> dict:
    """Start and wait for simulation to complete."""
    # Start simulation
    response = client.post(
        f"{BASE_URL}/api/simulation/{sim_id}/start", json={"max_time": max_time}
    )
    response.raise_for_status()

    # Poll for completion
    while True:
        response = client.get(f"{BASE_URL}/api/simulation/{sim_id}")
        state = response.json()["state"]
        if state in ["COMPLETED", "STOPPED"]:
            break
        time.sleep(0.1)

    return response.json()


def get_statistics(client: httpx.Client, sim_id: str) -> dict:
    """Get simulation statistics."""
    response = client.get(f"{BASE_URL}/api/statistics/{sim_id}/summary")
    response.raise_for_status()
    return response.json()


def print_results(stats: dict) -> None:
    """Print simulation results in a formatted way."""
    print("\n" + "=" * 50)
    print("SIMULATION RESULTS")
    print("=" * 50)

    if "total_products" in stats:
        print(f"Total Products: {stats['total_products']}")
    if "completed_products" in stats:
        print(f"Completed: {stats['completed_products']}")
    if "average_flow_time" in stats:
        print(f"Avg Flow Time: {stats['average_flow_time']:.2f}")
    if "average_waiting_time" in stats:
        print(f"Avg Waiting Time: {stats['average_waiting_time']:.2f}")
    if "makespan" in stats:
        print(f"Makespan: {stats['makespan']:.2f}")
    if "machine_utilization" in stats:
        print(f"Machine Utilization: {stats['machine_utilization']:.1%}")

    print("=" * 50)


def main():
    parser = argparse.ArgumentParser(description="Run a FlexShop simulation")
    parser.add_argument("config", help="Path to simulation config JSON file")
    parser.add_argument(
        "--products", type=int, default=10, help="Number of products to schedule"
    )
    parser.add_argument(
        "--max-time", type=float, default=1000.0, help="Maximum simulation time"
    )
    parser.add_argument(
        "--url", default=BASE_URL, help="Base URL of FlexShop API"
    )
    args = parser.parse_args()

    global BASE_URL
    BASE_URL = args.url

    # Load configuration
    print(f"Loading config: {args.config}")
    config = load_config(args.config)
    print(f"Simulation: {config.get('name', 'Unnamed')}")

    # Get job IDs for scheduling
    job_ids = [job["id"] for job in config["jobs"]]

    # Create product schedule (cycle through job types)
    schedule = [job_ids[i % len(job_ids)] for i in range(args.products)]

    with httpx.Client(timeout=30.0) as client:
        # Check if server is running
        try:
            response = client.get(f"{BASE_URL}/health")
            response.raise_for_status()
        except httpx.ConnectError:
            print(f"Error: Cannot connect to FlexShop API at {BASE_URL}")
            print("Make sure the server is running: uvicorn app.main:app --reload")
            sys.exit(1)

        # Create simulation
        print("Creating simulation...")
        sim_id = create_simulation(client, config)
        print(f"Simulation ID: {sim_id}")

        # Schedule products
        print(f"Scheduling {args.products} products...")
        scheduled = schedule_products(client, sim_id, schedule)
        print(f"Scheduled: {scheduled} products")

        # Run simulation
        print("Running simulation...")
        start_time = time.time()
        result = run_simulation(client, sim_id, args.max_time)
        elapsed = time.time() - start_time
        print(f"Completed in {elapsed:.2f}s (simulation time: {result.get('current_time', 0):.2f})")

        # Get and print statistics
        stats = get_statistics(client, sim_id)
        print_results(stats)

        # Cleanup
        client.delete(f"{BASE_URL}/api/simulation/{sim_id}")
        print("\nSimulation deleted.")


if __name__ == "__main__":
    main()
