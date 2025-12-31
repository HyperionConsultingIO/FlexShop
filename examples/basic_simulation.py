#!/usr/bin/env python3
"""
Basic FlexShop Simulation Example.

Demonstrates how to set up and run a simple job shop simulation
with learning enabled.
"""

import asyncio
import sys
from pathlib import Path

# Add src to path for development
sys.path.insert(0, str(Path(__file__).parent.parent / "backend" / "src"))

from flexshop import (
    SimulationEngine,
    SimulationMode,
    Workshop,
    Machine,
    JobType,
    TaskTemplate,
    WeightUpdater,
    LearningConfig,
    PRODUCT_STRATEGIES,
    MACHINE_STRATEGIES
)


def create_demo_workshop() -> Workshop:
    """Create a sample workshop with machines and job types."""
    workshop = Workshop(name="Demo Workshop")

    # Add 5 machines with different capabilities
    machines_config = [
        ("CNC Mill Alpha", [1, 2, 3]),
        ("CNC Mill Beta", [1, 2]),
        ("Lathe Primary", [2, 3, 4]),
        ("Drill Press", [3, 4, 5]),
        ("Assembly Station", [4, 5]),
    ]

    for name, capabilities in machines_config:
        machine = Machine(name=name, capabilities=capabilities)
        # Initialize uniform strategy weights
        for strategy in MACHINE_STRATEGIES:
            machine.strategy_weights[strategy] = 1.0 / len(MACHINE_STRATEGIES)
        workshop.add_machine(machine)

    # Add job types
    job_types = [
        {
            "name": "Simple Assembly",
            "tightness": 1.5,
            "tasks": [
                (1, {"M1": 10.0, "M2": 12.0}),
                (2, {"M1": 8.0, "M2": 9.0, "M3": 7.0}),
                (3, {"M3": 15.0, "M4": 12.0}),
            ]
        },
        {
            "name": "Complex Manufacturing",
            "tightness": 2.0,
            "tasks": [
                (1, {"M1": 20.0}),
                (2, {"M2": 15.0, "M3": 18.0}),
                (3, {"M3": 12.0, "M4": 10.0}),
                (4, {"M4": 8.0, "M5": 6.0}),
                (5, {"M5": 5.0}),
            ]
        },
        {
            "name": "Quick Process",
            "tightness": 1.2,
            "tasks": [
                (4, {"M4": 5.0, "M5": 4.0}),
                (5, {"M5": 3.0}),
            ]
        }
    ]

    # Map machine names to external IDs
    machine_map = {f"M{i+1}": m for i, m in enumerate(workshop.machines)}

    for jt_config in job_types:
        templates = []
        for idx, (op_type, times) in enumerate(jt_config["tasks"]):
            template = TaskTemplate(
                operation_type=op_type,
                operation_index=idx,
                compatible_machine_ids=list(times.keys()),
                processing_times=times
            )
            templates.append(template)

        job_type = JobType(
            name=jt_config["name"],
            task_templates=templates,
            tightness_factor=jt_config["tightness"]
        )
        job_type.external_id = f"J{len(workshop.job_types) + 1}"
        workshop.add_job_type(job_type)

    return workshop


async def run_simulation():
    """Run the simulation."""
    print("=" * 60)
    print("  FlexShop - Basic Simulation Example")
    print("=" * 60)
    print()

    # Create workshop
    workshop = create_demo_workshop()
    print(f"Created workshop with:")
    print(f"  - {len(workshop.machines)} machines")
    print(f"  - {len(workshop.job_types)} job types")
    print()

    # Configure learning
    learning_config = LearningConfig(
        forgetting_factor=0.9,
        performance_threshold=0.7,
        reinforcement_signal=0.1
    )
    weight_updater = WeightUpdater(config=learning_config)

    # Create simulation engine
    engine = SimulationEngine(
        name="Demo Simulation",
        workshop=workshop,
        mode=SimulationMode.FAST,
        max_simulation_time=500.0,
        learning_enabled=True,
        weight_updater=weight_updater
    )

    # Set seed for reproducibility
    engine.set_seed(42)

    print("Simulation configuration:")
    print(f"  - Mode: {engine.mode.value}")
    print(f"  - Max time: {engine.max_simulation_time}")
    print(f"  - Learning: {'enabled' if engine.learning_enabled else 'disabled'}")
    print()

    # Schedule initial products
    job_types = list(workshop.job_types)
    print("Scheduling products...")

    # Schedule 10 products at intervals
    for i in range(10):
        job_type = job_types[i % len(job_types)]
        arrival_time = i * 30.0
        engine.schedule_product(job_type, arrival_time)
        print(f"  - Product {i+1}: {job_type.name} at t={arrival_time}")

    print()
    print("Starting simulation...")
    print("-" * 40)

    # Run simulation
    await engine.run()

    # Display results
    print("-" * 40)
    print()
    print("Simulation completed!")
    print()

    stats = engine.get_statistics()
    print("Results:")
    print(f"  Simulation time: {stats['simulation_time']:.2f}")
    print(f"  Products completed: {stats['products_completed']}")
    print(f"  Events processed: {stats['events_processed']}")
    print(f"  Average flow time: {stats['average_flow_time']:.2f}")
    print(f"  Makespan: {stats['makespan']:.2f}")
    print(f"  Utilization: {stats['utilization']:.1%}")
    print(f"  Throughput: {stats['throughput']:.3f}/unit time")
    print()

    # Learning statistics
    learning_stats = engine.weight_updater.get_statistics()
    print("Learning statistics:")
    print(f"  Total updates: {learning_stats.get('total_updates', 0)}")
    print(f"  Reinforcements: {learning_stats.get('reinforcements', 0)}")
    print(f"  Penalizations: {learning_stats.get('penalizations', 0)}")
    print()

    # Machine utilization
    print("Machine utilization:")
    for machine in workshop.machines:
        print(f"  {machine.name}: {machine.utilization:.1%} ({machine.tasks_completed} tasks)")

    print()
    print("Final strategy weights (first machine):")
    first_machine = workshop.machines[0]
    for strategy, weight in sorted(first_machine.strategy_weights.items(), key=lambda x: -x[1])[:5]:
        print(f"  {strategy}: {weight:.3f}")


if __name__ == "__main__":
    asyncio.run(run_simulation())
