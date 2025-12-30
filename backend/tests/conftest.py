"""
Pytest fixtures for the scheduling system tests.
"""

import pytest
from typing import Dict, List

from app.models.job import Task, Job, OperationType
from app.models.machine import Machine
from app.models.product import Product
from app.models.workshop import Workshop
from app.strategies.product_strategies import (
    ShortestProcessingTime as ProductSPT,
    ShortestQueueSize,
    ShortestWaitingTime,
)
from app.strategies.machine_strategies import (
    FirstComeFirstServe,
    ShortestProcessingTime as MachineSPT,
    EarliestDueDate,
)
from app.learning.reinforcement import ReinforcementLearner, LearningParameters
from app.learning.genetic import GeneticOperator, GeneticParameters
from app.simulation.engine import SimulationEngine
from app.simulation.clock import SimulationClock


@pytest.fixture
def simple_task() -> Task:
    """Create a simple task for testing."""
    return Task(
        id=1,
        job_id=1,
        operation_index=0,
        operation_type=OperationType.PROCESSING,
        compatible_machines=[1, 2, 3],
        processing_times={1: 10.0, 2: 12.0, 3: 8.0},
    )


@pytest.fixture
def simple_job() -> Job:
    """Create a simple job with multiple tasks."""
    tasks = [
        Task(
            id=1,
            job_id=1,
            operation_index=0,
            operation_type=OperationType.PROCESSING,
            compatible_machines=[1, 2],
            processing_times={1: 10.0, 2: 12.0},
        ),
        Task(
            id=2,
            job_id=1,
            operation_index=1,
            operation_type=OperationType.PROCESSING,
            compatible_machines=[3, 4],
            processing_times={3: 8.0, 4: 10.0},
        ),
        Task(
            id=3,
            job_id=1,
            operation_index=2,
            operation_type=OperationType.PROCESSING,
            compatible_machines=[5],
            processing_times={5: 5.0},
        ),
    ]
    return Job(id=1, name="Test Job", tasks=tasks)


@pytest.fixture
def multiple_jobs() -> List[Job]:
    """Create multiple jobs for testing."""
    job1 = Job(
        id=1,
        name="Job A",
        tasks=[
            Task(
                id=1, job_id=1, operation_index=0,
                operation_type=OperationType.PROCESSING,
                compatible_machines=[1, 2],
                processing_times={1: 10.0, 2: 15.0},
            ),
            Task(
                id=2, job_id=1, operation_index=1,
                operation_type=OperationType.PROCESSING,
                compatible_machines=[3],
                processing_times={3: 8.0},
            ),
        ],
    )
    job2 = Job(
        id=2,
        name="Job B",
        tasks=[
            Task(
                id=3, job_id=2, operation_index=0,
                operation_type=OperationType.PROCESSING,
                compatible_machines=[1, 3],
                processing_times={1: 5.0, 3: 7.0},
            ),
            Task(
                id=4, job_id=2, operation_index=1,
                operation_type=OperationType.PROCESSING,
                compatible_machines=[2],
                processing_times={2: 12.0},
            ),
        ],
    )
    return [job1, job2]


@pytest.fixture
def simple_machine() -> Machine:
    """Create a simple machine for testing."""
    return Machine(
        id=1,
        name="Machine 1",
        capabilities={OperationType.PROCESSING},
    )


@pytest.fixture
def multiple_machines() -> List[Machine]:
    """Create multiple machines for testing."""
    return [
        Machine(id=1, name="M1", capabilities={OperationType.PROCESSING}),
        Machine(id=2, name="M2", capabilities={OperationType.PROCESSING}),
        Machine(id=3, name="M3", capabilities={OperationType.PROCESSING}),
        Machine(id=4, name="M4", capabilities={OperationType.PROCESSING}),
        Machine(id=5, name="M5", capabilities={OperationType.PROCESSING}),
    ]


@pytest.fixture
def simple_product(simple_job: Job) -> Product:
    """Create a simple product for testing."""
    return Product(
        id=1,
        job=simple_job,
        entry_time=0.0,
    )


@pytest.fixture
def simple_workshop(multiple_machines: List[Machine]) -> Workshop:
    """Create a simple workshop for testing."""
    workshop = Workshop()
    for machine in multiple_machines:
        workshop.add_machine(machine)
    return workshop


@pytest.fixture
def workshop_with_products(
    simple_workshop: Workshop,
    multiple_jobs: List[Job],
) -> Workshop:
    """Create a workshop with products ready for simulation."""
    for i, job in enumerate(multiple_jobs):
        product = Product(id=i + 1, job=job, entry_time=0.0)
        simple_workshop.add_product(product)
    return simple_workshop


@pytest.fixture
def learning_params() -> LearningParameters:
    """Create learning parameters for testing."""
    return LearningParameters(
        forgetting_factor=0.9,
        performance_threshold=0.7,
        reinforcement_signal=0.1,
    )


@pytest.fixture
def reinforcement_learner(learning_params: LearningParameters) -> ReinforcementLearner:
    """Create a reinforcement learner for testing."""
    return ReinforcementLearner(learning_params)


@pytest.fixture
def genetic_params() -> GeneticParameters:
    """Create genetic algorithm parameters for testing."""
    return GeneticParameters(
        mutation_rate=0.1,
        crossover_rate=0.7,
        tournament_size=3,
        elitism_count=2,
    )


@pytest.fixture
def genetic_operator(genetic_params: GeneticParameters) -> GeneticOperator:
    """Create a genetic operator for testing."""
    return GeneticOperator(genetic_params)


@pytest.fixture
def product_strategies() -> List[str]:
    """List of product strategy codes."""
    return ["SPT", "LPT", "FIFO", "SQS", "LQS", "SWT", "LWT", "RND", "MCT"]


@pytest.fixture
def machine_strategies() -> List[str]:
    """List of machine strategy codes."""
    return ["FIFO", "SPT", "LPT", "EDD", "PRIORITY", "SLACK", "CR", "RND", "LW"]


@pytest.fixture
def initial_weights(product_strategies: List[str]) -> Dict[str, float]:
    """Create initial strategy weights."""
    return {code: 1.0 / len(product_strategies) for code in product_strategies}


@pytest.fixture
def simulation_clock() -> SimulationClock:
    """Create a simulation clock for testing."""
    return SimulationClock()
