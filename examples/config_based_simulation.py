#!/usr/bin/env python3
"""
Configuration-Based FlexShop Simulation Example.

Demonstrates how to run simulations using YAML configuration files.
"""

import asyncio
import sys
from pathlib import Path

# Add src to path for development
sys.path.insert(0, str(Path(__file__).parent.parent / "backend" / "src"))

from flexshop import load_config
from flexshop.cli import (
    create_workshop_from_config,
    create_engine_from_config,
    schedule_initial_products
)


async def run_from_config(config_path: Path):
    """Run simulation from a configuration file."""
    print("=" * 60)
    print("  FlexShop - Config-Based Simulation")
    print("=" * 60)
    print()

    # Load configuration
    print(f"Loading configuration from: {config_path}")
    config = load_config(config_path)
    print(f"  Simulation name: {config.simulation.get('name', 'Unnamed')}")
    print(f"  Mode: {config.simulation.get('mode', 'fast')}")
    print()

    # Create workshop from config
    workshop = create_workshop_from_config(config)
    print(f"Created workshop:")
    print(f"  - {len(workshop.machines)} machines")
    for m in workshop.machines:
        print(f"    * {m.name}: capabilities {m.capabilities}")
    print(f"  - {len(workshop.job_types)} job types")
    for jt in workshop.job_types:
        print(f"    * {jt.name}: {len(jt.task_templates)} tasks")
    print()

    # Create engine from config
    engine = create_engine_from_config(config, workshop)
    engine.set_seed(42)  # For reproducibility

    print(f"Engine configuration:")
    print(f"  - Mode: {engine.mode.value}")
    print(f"  - Max time: {engine.max_simulation_time}")
    print(f"  - Learning: {'enabled' if engine.learning_enabled else 'disabled'}")
    print()

    # Schedule products
    scheduled = schedule_initial_products(engine, config)
    print(f"Scheduled {scheduled} initial products")
    print()

    # Run simulation
    print("Starting simulation...")
    print("-" * 40)

    await engine.run()

    print("-" * 40)
    print()

    # Results
    stats = engine.get_statistics()
    print("Results:")
    print(f"  Simulation time: {stats['simulation_time']:.2f}")
    print(f"  Products completed: {stats['products_completed']}")
    print(f"  Average flow time: {stats['average_flow_time']:.2f}")
    print(f"  Makespan: {stats['makespan']:.2f}")
    print(f"  Utilization: {stats['utilization']:.1%}")
    print()

    # Machine performance
    print("Machine performance:")
    for machine in workshop.machines:
        print(f"  {machine.name}:")
        print(f"    - Tasks completed: {machine.tasks_completed}")
        print(f"    - Utilization: {machine.utilization:.1%}")
        print(f"    - Top strategy: {max(machine.strategy_weights.items(), key=lambda x: x[1])[0]}")


async def main():
    """Main entry point."""
    # Get config file
    configs_dir = Path(__file__).parent.parent / "configs"

    # Check available configs
    available = list(configs_dir.glob("*.yaml"))
    print("Available configurations:")
    for cfg in available:
        print(f"  - {cfg.name}")
    print()

    # Use demo config by default
    config_file = configs_dir / "demo.yaml"
    if not config_file.exists():
        print(f"Error: {config_file} not found")
        return

    await run_from_config(config_file)


if __name__ == "__main__":
    asyncio.run(main())
