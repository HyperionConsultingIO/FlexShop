"""
FlexShop CLI.

Command-line interface for running the FlexShop simulation.
"""

import asyncio
import logging
import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn

from .config import load_config, FlexShopConfig
from .simulation.engine import SimulationEngine, SimulationMode, EngineState
from .simulation.clock import SimulationClock
from .simulation.event_queue import EventQueue
from .domain.entities import Workshop, Machine, JobType, TaskTemplate
from .learning.reinforcement import WeightUpdater, LearningConfig
from .strategies import PRODUCT_STRATEGIES, MACHINE_STRATEGIES
from .analysis import SimulationInsights, RecommendationEngine, InsightLevel

app = typer.Typer(
    name="flexshop",
    help="FlexShop - Intelligent Job Shop Scheduler",
    add_completion=False
)
console = Console()


def setup_logging(level: str = "INFO") -> None:
    """Configure logging."""
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)]
    )


def create_workshop_from_config(config: FlexShopConfig) -> Workshop:
    """Create workshop from configuration."""
    workshop = Workshop(name=config.simulation.get("name", "FlexShop"))

    # Add machines
    machines_config = config.workshop.get("machines", [])
    for m_cfg in machines_config:
        machine = Machine(
            name=m_cfg.get("name", m_cfg["id"]),
            capabilities=m_cfg.get("capabilities", []),
        )
        machine.external_id = m_cfg["id"]

        # Initialize strategy weights
        for strategy_name in MACHINE_STRATEGIES:
            machine.strategy_weights[strategy_name] = 1.0 / len(MACHINE_STRATEGIES)

        workshop.add_machine(machine)

    # Add job types
    jobs_config = config.jobs or []
    for j_cfg in jobs_config:
        tasks = []
        for i, t_cfg in enumerate(j_cfg.get("tasks", [])):
            task_template = TaskTemplate(
                operation_type=t_cfg.get("operation_type", i + 1),
                operation_index=i,
                compatible_machine_names=t_cfg.get("compatible_machines", []),
                processing_times_by_name=t_cfg.get("processing_times", {})
            )
            tasks.append(task_template)

        job_type = JobType(
            name=j_cfg.get("name", j_cfg["id"]),
            description=j_cfg.get("description", ""),
            task_templates=tasks,
            tightness_factor=j_cfg.get("tightness_factor", 1.5)
        )
        job_type.external_id = j_cfg["id"]
        workshop.add_job_type(job_type)

    return workshop


def create_engine_from_config(config: FlexShopConfig, workshop: Workshop) -> SimulationEngine:
    """Create simulation engine from configuration."""
    mode_str = config.simulation.get("mode", "fast")
    mode = SimulationMode(mode_str)

    speed_factor = config.simulation.get("realtime_speed", 1.0)
    max_time = config.simulation.get("max_simulation_time")
    is_real_time = (mode == SimulationMode.REAL_TIME)

    clock = SimulationClock(speed_factor=speed_factor, is_real_time=is_real_time)
    event_queue = EventQueue()

    # Learning config
    learning_config = LearningConfig()
    if config.learning:
        rl_config = config.learning.get("reinforcement", {})
        learning_config = LearningConfig(
            forgetting_factor=rl_config.get("forgetting_factor", 0.9),
            performance_threshold=rl_config.get("performance_threshold", 0.7),
            reinforcement_signal=rl_config.get("reinforcement_signal", 0.1)
        )

    engine = SimulationEngine(
        name=config.simulation.get("name", "FlexShop"),
        workshop=workshop,
        clock=clock,
        event_queue=event_queue,
        mode=mode,
        max_simulation_time=max_time,
        learning_enabled=config.learning.get("enabled", True) if config.learning else False,
        weight_updater=WeightUpdater(config=learning_config)
    )

    return engine


def schedule_initial_products(engine: SimulationEngine, config: FlexShopConfig) -> int:
    """Schedule initial products based on configuration."""
    products_config = config.products or {}
    initial_batch = products_config.get("initial_batch", 5)
    interval = products_config.get("interval", 30.0)
    job_distribution = products_config.get("job_distribution", {})

    scheduled = 0
    job_types = list(engine.workshop.job_types)

    if not job_types:
        console.print("[yellow]Warning: No job types defined[/yellow]")
        return 0

    # Calculate weights
    if job_distribution:
        weights = []
        for jt in job_types:
            ext_id = getattr(jt, 'external_id', jt.name)
            weights.append(job_distribution.get(ext_id, 1.0 / len(job_types)))
    else:
        weights = [1.0 / len(job_types)] * len(job_types)

    import random
    for i in range(initial_batch):
        job_type = random.choices(job_types, weights=weights, k=1)[0]
        arrival_time = i * interval
        engine.schedule_product(job_type, arrival_time)
        scheduled += 1

    return scheduled


def display_statistics(engine: SimulationEngine) -> Table:
    """Create statistics table."""
    stats = engine.get_statistics()

    table = Table(title="Simulation Statistics")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="green")

    table.add_row("Simulation Time", f"{stats['simulation_time']:.2f}")
    table.add_row("Wall Time", f"{stats['wall_time']:.2f}s")
    table.add_row("Events Processed", str(stats['events_processed']))
    table.add_row("Products Completed", str(stats['products_completed']))
    table.add_row("Products Active", str(stats['products_active']))
    table.add_row("Average Flow Time", f"{stats['average_flow_time']:.2f}")
    table.add_row("Makespan", f"{stats['makespan']:.2f}")
    table.add_row("Utilization", f"{stats['utilization']:.1%}")
    table.add_row("Throughput", f"{stats['throughput']:.2f}/unit time")

    return table


def display_insights(engine: SimulationEngine) -> None:
    """Display simulation insights."""
    insights_analyzer = SimulationInsights(engine=engine)
    insights = insights_analyzer.analyze()

    if not insights:
        return

    # Group by level
    critical = [i for i in insights if i.level == InsightLevel.CRITICAL]
    warnings = [i for i in insights if i.level == InsightLevel.WARNING]
    successes = [i for i in insights if i.level == InsightLevel.SUCCESS]
    info = [i for i in insights if i.level == InsightLevel.INFO]

    console.print("\n[bold]Simulation Insights[/bold]")
    console.print("-" * 40)

    # Critical issues first
    for insight in critical:
        console.print(f"[red][!!] {insight.title}[/red]")
        console.print(f"    {insight.description}")

    # Warnings
    for insight in warnings:
        console.print(f"[yellow][!] {insight.title}[/yellow]")
        console.print(f"    {insight.description}")

    # Successes
    for insight in successes:
        console.print(f"[green][OK] {insight.title}[/green]")
        console.print(f"    {insight.description}")

    # Info (less prominent)
    for insight in info:
        console.print(f"[dim][i] {insight.title}[/dim]")
        console.print(f"[dim]    {insight.description}[/dim]")


def display_recommendations(engine: SimulationEngine) -> None:
    """Display actionable recommendations."""
    rec_engine = RecommendationEngine(engine=engine)
    recommendations = rec_engine.get_top_recommendations(n=5)

    if not recommendations:
        return

    console.print("\n[bold]Recommendations[/bold]")
    console.print("-" * 40)

    for i, rec in enumerate(recommendations, 1):
        # Priority indicator
        if rec.priority.value == "high":
            priority_str = "[red][HIGH][/red]"
        elif rec.priority.value == "medium":
            priority_str = "[yellow][MED][/yellow]"
        else:
            priority_str = "[dim][LOW][/dim]"

        console.print(f"\n{i}. {priority_str} [bold]{rec.title}[/bold]")
        console.print(f"   Category: {rec.category.value.title()}")
        console.print(f"   {rec.description}")
        console.print(f"   [cyan]Action:[/cyan] {rec.action}")
        console.print(f"   [green]Expected Impact:[/green] {rec.expected_impact}")

        if rec.implementation_notes:
            console.print(f"   [dim]Notes: {rec.implementation_notes[:100]}...[/dim]"
                         if len(rec.implementation_notes) > 100
                         else f"   [dim]Notes: {rec.implementation_notes}[/dim]")


@app.command()
def run(
    config_path: Optional[Path] = typer.Option(
        None, "--config", "-c",
        help="Path to configuration file"
    ),
    mode: str = typer.Option(
        "demo", "--mode", "-m",
        help="Configuration mode: demo, development, production"
    ),
    max_time: Optional[float] = typer.Option(
        None, "--max-time", "-t",
        help="Maximum simulation time"
    ),
    seed: Optional[int] = typer.Option(
        None, "--seed", "-s",
        help="Random seed for reproducibility"
    ),
    verbose: bool = typer.Option(
        False, "--verbose", "-v",
        help="Enable verbose output"
    )
):
    """Run the FlexShop simulation."""
    # Setup logging
    log_level = "DEBUG" if verbose else "INFO"
    setup_logging(log_level)

    console.print(Panel.fit(
        "[bold blue]FlexShop[/bold blue] - Intelligent Job Shop Scheduler\n"
        "[dim]Based on PhD thesis by Salah Ben Hedi Bousbia[/dim]",
        border_style="blue"
    ))

    # Load configuration
    if config_path:
        config = load_config(config_path)
    else:
        # Try default configs
        configs_dir = Path(__file__).parent.parent.parent.parent / "configs"
        config_file = configs_dir / f"{mode}.yaml"
        if config_file.exists():
            config = load_config(config_file)
        else:
            console.print(f"[red]Config file not found: {config_file}[/red]")
            raise typer.Exit(1)

    console.print(f"[green]OK[/green] Loaded configuration: {mode}")

    # Create workshop
    workshop = create_workshop_from_config(config)
    console.print(f"[green]OK[/green] Created workshop with {len(workshop.machines)} machines, {len(workshop.job_types)} job types")

    # Create engine
    engine = create_engine_from_config(config, workshop)
    if max_time:
        engine.max_simulation_time = max_time
    if seed:
        engine.set_seed(seed)

    console.print(f"[green]OK[/green] Initialized simulation engine (mode={engine.mode.value})")

    # Schedule initial products
    scheduled = schedule_initial_products(engine, config)
    console.print(f"[green]OK[/green] Scheduled {scheduled} initial products")

    # Run simulation
    console.print("\n[bold]Starting simulation...[/bold]\n")

    async def run_with_progress():
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
            transient=True
        ) as progress:
            task = progress.add_task("Simulating...", total=None)

            try:
                await engine.run()
            except KeyboardInterrupt:
                engine.stop()
                console.print("\n[yellow]Simulation interrupted[/yellow]")

            progress.update(task, completed=True)

    asyncio.run(run_with_progress())

    # Display results
    console.print("\n")
    console.print(display_statistics(engine))

    # Learning statistics if enabled
    if engine.learning_enabled:
        learning_stats = engine.weight_updater.get_statistics()
        console.print(f"\n[cyan]Learning Updates:[/cyan] {learning_stats.get('total_updates', 0)}")
        console.print(f"[cyan]Reinforcements:[/cyan] {learning_stats.get('reinforcements', 0)}")
        console.print(f"[cyan]Penalizations:[/cyan] {learning_stats.get('penalizations', 0)}")

    # Display insights and recommendations
    display_insights(engine)
    display_recommendations(engine)


@app.command()
def demo():
    """Run a quick demo simulation."""
    # Pass all parameters explicitly since Typer Options aren't resolved when calling directly
    run(config_path=None, mode="demo", max_time=300.0, seed=None, verbose=False)


@app.command()
def info():
    """Display system information."""
    console.print(Panel.fit(
        "[bold blue]FlexShop v2.0[/bold blue]\n\n"
        "[cyan]Features:[/cyan]\n"
        "  - Heterarchical multi-agent architecture\n"
        "  - 9 product scheduling strategies\n"
        "  - 9 machine scheduling strategies\n"
        "  - Reinforcement learning with forgetting\n"
        "  - Genetic algorithm optimization\n"
        "  - Real-time and fast simulation modes\n\n"
        "[cyan]Product Strategies:[/cyan]\n"
        f"  {', '.join(PRODUCT_STRATEGIES.keys())}\n\n"
        "[cyan]Machine Strategies:[/cyan]\n"
        f"  {', '.join(MACHINE_STRATEGIES.keys())}",
        title="System Information",
        border_style="blue"
    ))


@app.command()
def strategies():
    """List all available scheduling strategies."""
    table = Table(title="Product Scheduling Strategies (Machine Selection)")
    table.add_column("Code", style="cyan")
    table.add_column("Name", style="green")
    table.add_column("Description")

    for code, strategy in PRODUCT_STRATEGIES.items():
        table.add_row(code, strategy.name, strategy.description)

    console.print(table)
    console.print()

    table2 = Table(title="Machine Scheduling Strategies (Task Selection)")
    table2.add_column("Code", style="cyan")
    table2.add_column("Name", style="green")
    table2.add_column("Description")

    for code, strategy in MACHINE_STRATEGIES.items():
        table2.add_row(code, strategy.name, strategy.description)

    console.print(table2)


def main():
    """CLI entry point."""
    app()


if __name__ == "__main__":
    main()
