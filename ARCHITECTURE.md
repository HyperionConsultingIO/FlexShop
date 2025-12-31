# FlexShop v2.0 - Modern Architecture Design

## Executive Summary

This document defines the production-grade architecture for FlexShop v2.0, a complete reimplementation of the heterarchical manufacturing control system with evolutionary learning. The design follows Clean Architecture principles, enables horizontal scaling, and integrates modern AI/LLM capabilities.

---

## 1. Technology Stack

### Backend (Python 3.12+)

| Layer | Technology | Rationale |
|-------|------------|-----------|
| **Framework** | FastAPI + Litestar | Async-first, OpenAPI auto-generation, dependency injection |
| **Task Queue** | Celery + Redis | Distributed task execution, simulation workers |
| **Message Broker** | Redis Streams | Real-time event streaming, pub/sub |
| **Database** | PostgreSQL 16 | JSONB for flexible schemas, time-series extensions |
| **Cache** | Redis | Session state, simulation snapshots |
| **ORM** | SQLAlchemy 2.0 + Alembic | Async support, type hints, migrations |
| **Validation** | Pydantic v2 | Fast validation, serialization |
| **Testing** | pytest + hypothesis | Property-based testing, >80% coverage |

### AI/ML Stack

| Component | Technology | Rationale |
|-----------|------------|-----------|
| **Deep RL** | Stable-Baselines3 + PyTorch | PPO, A2C, DQN implementations |
| **Metaheuristics** | DEAP + pymoo | Genetic algorithms, NSGA-II, MOEA/D |
| **LLM Integration** | LangChain + LangGraph | Agent orchestration, tool calling |
| **Embeddings** | sentence-transformers | Semantic similarity for strategy selection |
| **Experiment Tracking** | MLflow | Model versioning, metrics tracking |

### Frontend (TypeScript 5+)

| Layer | Technology | Rationale |
|-------|------------|-----------|
| **Framework** | React 18 + Vite | Fast builds, RSC-ready |
| **State** | Zustand + TanStack Query | Lightweight, server state sync |
| **UI Components** | shadcn/ui + Tailwind | Accessible, customizable |
| **Visualization** | D3.js + Visx | Gantt charts, real-time graphs |
| **WebSocket** | Socket.io-client | Reliable real-time updates |
| **Testing** | Vitest + Playwright | Unit + E2E testing |

### Infrastructure

| Component | Technology | Rationale |
|-----------|------------|-----------|
| **Containerization** | Docker + Docker Compose | Reproducible environments |
| **Orchestration** | Kubernetes (optional) | Production scaling |
| **CI/CD** | GitHub Actions | Automated testing, deployment |
| **Monitoring** | Prometheus + Grafana | Metrics, alerting |
| **Logging** | Structlog + Loki | Structured logging, aggregation |
| **API Gateway** | Traefik | Load balancing, TLS termination |

---

## 2. Clean Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           Presentation Layer                             │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────────┐ │
│  │  REST API   │  │  WebSocket  │  │  GraphQL    │  │  CLI Interface  │ │
│  │  Controllers│  │  Handlers   │  │  (optional) │  │  (Typer)        │ │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘  └────────┬────────┘ │
└─────────┼────────────────┼────────────────┼──────────────────┼──────────┘
          │                │                │                  │
          ▼                ▼                ▼                  ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                          Application Layer                               │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────────────┐  │
│  │   Use Cases     │  │   Commands/     │  │   Event Handlers        │  │
│  │   (Interactors) │  │   Queries       │  │   (Domain Events)       │  │
│  └────────┬────────┘  └────────┬────────┘  └────────────┬────────────┘  │
│           │                    │                        │               │
│  ┌────────▼────────────────────▼────────────────────────▼────────────┐  │
│  │                        Service Layer                               │  │
│  │  SimulationService │ LearningService │ StrategyService │ AIService │  │
│  └────────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────┘
          │                                                    │
          ▼                                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                            Domain Layer                                  │
│  ┌──────────────────────────────────────────────────────────────────┐   │
│  │                         Entities                                  │   │
│  │  Workshop │ Machine │ Product │ Job │ Task │ Strategy │ Agent    │   │
│  └──────────────────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────────────────┐   │
│  │                      Value Objects                                │   │
│  │  ProcessingTime │ QueuePosition │ StrategyWeight │ Chromosome     │   │
│  └──────────────────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────────────────┐   │
│  │                      Domain Services                              │   │
│  │  SchedulingDomainService │ LearningDomainService │ GeneticOps    │   │
│  └──────────────────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────────────────┐   │
│  │                      Domain Events                                │   │
│  │  TaskStarted │ TaskCompleted │ ProductArrived │ StrategySelected  │   │
│  └──────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────┘
          │                                                    │
          ▼                                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                        Infrastructure Layer                              │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────────┐ │
│  │  PostgreSQL │  │    Redis    │  │  Message    │  │  External APIs  │ │
│  │  Repository │  │    Cache    │  │  Queue      │  │  (LLM, ML)      │ │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────────┘ │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Project Structure

```
flexshop/
├── .github/
│   └── workflows/
│       ├── ci.yml                 # Continuous Integration
│       ├── cd.yml                 # Continuous Deployment
│       └── release.yml            # Release automation
├── docker/
│   ├── Dockerfile.backend         # Backend container
│   ├── Dockerfile.frontend        # Frontend container
│   ├── Dockerfile.worker          # Celery worker container
│   └── docker-compose.yml         # Full stack compose
├── configs/
│   ├── demo.yaml                  # Demo configuration
│   ├── development.yaml           # Development settings
│   ├── production.yaml            # Production settings
│   └── test.yaml                  # Test configuration
├── backend/
│   ├── src/
│   │   └── flexshop/
│   │       ├── __init__.py
│   │       ├── main.py            # FastAPI application
│   │       ├── config.py          # Configuration management
│   │       │
│   │       ├── domain/            # Domain Layer (Pure Python)
│   │       │   ├── __init__.py
│   │       │   ├── entities/
│   │       │   │   ├── __init__.py
│   │       │   │   ├── workshop.py
│   │       │   │   ├── machine.py
│   │       │   │   ├── product.py
│   │       │   │   ├── job.py
│   │       │   │   ├── task.py
│   │       │   │   └── agent.py
│   │       │   ├── value_objects/
│   │       │   │   ├── __init__.py
│   │       │   │   ├── processing_time.py
│   │       │   │   ├── strategy_weight.py
│   │       │   │   └── chromosome.py
│   │       │   ├── events/
│   │       │   │   ├── __init__.py
│   │       │   │   ├── base.py
│   │       │   │   ├── simulation_events.py
│   │       │   │   ├── learning_events.py
│   │       │   │   └── strategy_events.py
│   │       │   ├── services/
│   │       │   │   ├── __init__.py
│   │       │   │   ├── scheduling_service.py
│   │       │   │   ├── learning_service.py
│   │       │   │   └── genetic_operations.py
│   │       │   └── repositories/
│   │       │       ├── __init__.py
│   │       │       └── interfaces.py    # Repository interfaces
│   │       │
│   │       ├── application/       # Application Layer
│   │       │   ├── __init__.py
│   │       │   ├── use_cases/
│   │       │   │   ├── __init__.py
│   │       │   │   ├── simulation/
│   │       │   │   │   ├── create_simulation.py
│   │       │   │   │   ├── run_simulation.py
│   │       │   │   │   ├── control_simulation.py
│   │       │   │   │   └── get_simulation_state.py
│   │       │   │   ├── learning/
│   │       │   │   │   ├── update_weights.py
│   │       │   │   │   ├── apply_genetic_ops.py
│   │       │   │   │   └── train_deep_rl.py
│   │       │   │   └── strategy/
│   │       │   │       ├── select_machine.py
│   │       │   │       └── select_task.py
│   │       │   ├── services/
│   │       │   │   ├── __init__.py
│   │       │   │   ├── simulation_service.py
│   │       │   │   ├── learning_service.py
│   │       │   │   ├── statistics_service.py
│   │       │   │   └── ai_agent_service.py
│   │       │   ├── dto/
│   │       │   │   ├── __init__.py
│   │       │   │   ├── simulation_dto.py
│   │       │   │   ├── statistics_dto.py
│   │       │   │   └── learning_dto.py
│   │       │   └── event_handlers/
│   │       │       ├── __init__.py
│   │       │       └── domain_event_handlers.py
│   │       │
│   │       ├── infrastructure/    # Infrastructure Layer
│   │       │   ├── __init__.py
│   │       │   ├── database/
│   │       │   │   ├── __init__.py
│   │       │   │   ├── connection.py
│   │       │   │   ├── models.py      # SQLAlchemy models
│   │       │   │   └── repositories/
│   │       │   │       ├── __init__.py
│   │       │   │       ├── simulation_repository.py
│   │       │   │       ├── statistics_repository.py
│   │       │   │       └── learning_repository.py
│   │       │   ├── cache/
│   │       │   │   ├── __init__.py
│   │       │   │   └── redis_cache.py
│   │       │   ├── messaging/
│   │       │   │   ├── __init__.py
│   │       │   │   ├── event_bus.py
│   │       │   │   └── redis_streams.py
│   │       │   ├── external/
│   │       │   │   ├── __init__.py
│   │       │   │   ├── llm_client.py
│   │       │   │   └── ml_models.py
│   │       │   └── workers/
│   │       │       ├── __init__.py
│   │       │       ├── celery_app.py
│   │       │       └── simulation_worker.py
│   │       │
│   │       ├── presentation/      # Presentation Layer
│   │       │   ├── __init__.py
│   │       │   ├── api/
│   │       │   │   ├── __init__.py
│   │       │   │   ├── v1/
│   │       │   │   │   ├── __init__.py
│   │       │   │   │   ├── simulation.py
│   │       │   │   │   ├── configuration.py
│   │       │   │   │   ├── statistics.py
│   │       │   │   │   └── learning.py
│   │       │   │   └── dependencies.py
│   │       │   ├── websocket/
│   │       │   │   ├── __init__.py
│   │       │   │   └── handlers.py
│   │       │   └── cli/
│   │       │       ├── __init__.py
│   │       │       └── commands.py
│   │       │
│   │       ├── simulation/        # Simulation Engine
│   │       │   ├── __init__.py
│   │       │   ├── engine.py
│   │       │   ├── clock.py
│   │       │   ├── event_queue.py
│   │       │   └── discrete_event.py
│   │       │
│   │       ├── strategies/        # Scheduling Strategies
│   │       │   ├── __init__.py
│   │       │   ├── base.py
│   │       │   ├── product/
│   │       │   │   ├── __init__.py
│   │       │   │   ├── spt.py
│   │       │   │   ├── lpt.py
│   │       │   │   ├── fifo.py
│   │       │   │   ├── sqs.py
│   │       │   │   ├── lqs.py
│   │       │   │   ├── swt.py
│   │       │   │   ├── lwt.py
│   │       │   │   ├── mct.py
│   │       │   │   └── random.py
│   │       │   └── machine/
│   │       │       ├── __init__.py
│   │       │       ├── fifo.py
│   │       │       ├── spt.py
│   │       │       ├── lpt.py
│   │       │       ├── edd.py
│   │       │       ├── priority.py
│   │       │       ├── slack.py
│   │       │       ├── critical_ratio.py
│   │       │       ├── least_work.py
│   │       │       └── random.py
│   │       │
│   │       ├── learning/          # Learning System
│   │       │   ├── __init__.py
│   │       │   ├── reinforcement/
│   │       │   │   ├── __init__.py
│   │       │   │   ├── q_learning.py
│   │       │   │   ├── weight_updater.py
│   │       │   │   └── performance_evaluator.py
│   │       │   ├── genetic/
│   │       │   │   ├── __init__.py
│   │       │   │   ├── chromosome.py
│   │       │   │   ├── operators.py
│   │       │   │   └── population.py
│   │       │   └── deep_rl/
│   │       │       ├── __init__.py
│   │       │       ├── environment.py
│   │       │       ├── agent.py
│   │       │       └── networks.py
│   │       │
│   │       └── ai/                # AI/LLM Integration
│   │           ├── __init__.py
│   │           ├── agents/
│   │           │   ├── __init__.py
│   │           │   ├── scheduler_agent.py
│   │           │   ├── analyzer_agent.py
│   │           │   └── optimizer_agent.py
│   │           ├── tools/
│   │           │   ├── __init__.py
│   │           │   ├── simulation_tools.py
│   │           │   ├── analysis_tools.py
│   │           │   └── strategy_tools.py
│   │           └── graphs/
│   │               ├── __init__.py
│   │               └── scheduling_graph.py
│   │
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── conftest.py
│   │   ├── unit/
│   │   │   ├── domain/
│   │   │   ├── application/
│   │   │   ├── strategies/
│   │   │   └── learning/
│   │   ├── integration/
│   │   │   ├── api/
│   │   │   └── database/
│   │   └── e2e/
│   │       └── simulation_flows.py
│   │
│   ├── alembic/
│   │   ├── versions/
│   │   └── env.py
│   │
│   ├── pyproject.toml
│   ├── poetry.lock
│   └── alembic.ini
│
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx
│   │   │   ├── page.tsx
│   │   │   ├── dashboard/
│   │   │   ├── simulation/
│   │   │   ├── configuration/
│   │   │   ├── statistics/
│   │   │   └── journal/
│   │   ├── components/
│   │   │   ├── ui/                # shadcn/ui components
│   │   │   ├── simulation/
│   │   │   │   ├── MachinePanel.tsx
│   │   │   │   ├── ProductTracker.tsx
│   │   │   │   ├── GanttChart.tsx
│   │   │   │   └── ControlPanel.tsx
│   │   │   ├── statistics/
│   │   │   │   ├── PerformanceMetrics.tsx
│   │   │   │   ├── LearningCurve.tsx
│   │   │   │   └── StrategyComparison.tsx
│   │   │   └── shared/
│   │   ├── hooks/
│   │   │   ├── useSimulation.ts
│   │   │   ├── useWebSocket.ts
│   │   │   └── useStatistics.ts
│   │   ├── services/
│   │   │   ├── api.ts
│   │   │   └── websocket.ts
│   │   ├── store/
│   │   │   ├── simulation.ts
│   │   │   └── statistics.ts
│   │   ├── types/
│   │   │   ├── simulation.ts
│   │   │   ├── strategy.ts
│   │   │   └── statistics.ts
│   │   └── lib/
│   │       └── utils.ts
│   ├── tests/
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   └── tailwind.config.js
│
├── docs/
│   ├── api/
│   │   └── openapi.yaml
│   ├── architecture/
│   │   └── adr/                   # Architecture Decision Records
│   ├── algorithms/
│   │   ├── reinforcement_learning.md
│   │   ├── genetic_algorithms.md
│   │   └── scheduling_strategies.md
│   └── user-guide/
│
├── scripts/
│   ├── demo.sh                    # One-command demo
│   ├── setup.sh                   # Development setup
│   └── seed_data.py               # Sample data generation
│
├── Makefile                       # Common commands
├── README.md
├── ARCHITECTURE.md
├── CONTRIBUTING.md
└── LICENSE
```

---

## 4. Domain Model

### 4.1 Core Entities

```python
# domain/entities/machine.py
from dataclasses import dataclass, field
from typing import List, Optional
from uuid import UUID, uuid4
from enum import Enum

class MachineState(Enum):
    IDLE = "idle"
    PROCESSING = "processing"
    BREAKDOWN = "breakdown"
    MAINTENANCE = "maintenance"

@dataclass
class Machine:
    """
    EFT (Entité Fixe de Traitement) - Fixed Treatment Entity

    Represents a processing resource in the workshop that can
    execute tasks and learn optimal task selection strategies.
    """
    id: UUID = field(default_factory=uuid4)
    name: str = ""
    capabilities: List[int] = field(default_factory=list)  # Operation types
    state: MachineState = MachineState.IDLE

    # Queue management
    queue: List["Task"] = field(default_factory=list)
    current_task: Optional["Task"] = None

    # Strategy weights (learned)
    strategy_weights: dict[str, float] = field(default_factory=dict)

    # Statistics
    total_processing_time: float = 0.0
    total_idle_time: float = 0.0
    tasks_completed: int = 0

    def can_process(self, operation_type: int) -> bool:
        """Check if machine can process given operation type."""
        return operation_type in self.capabilities

    def utilization(self, total_time: float) -> float:
        """Calculate machine utilization percentage."""
        if total_time <= 0:
            return 0.0
        return self.total_processing_time / total_time
```

```python
# domain/entities/product.py
@dataclass
class Product:
    """
    EMP (Entité Mobile Produit) - Mobile Product Entity

    Represents a product moving through the workshop,
    making autonomous decisions about machine selection.
    """
    id: UUID = field(default_factory=uuid4)
    job_type: "JobType" = None

    # State tracking
    arrival_time: float = 0.0
    due_date: Optional[float] = None
    priority: int = 1

    # Progress
    current_task_index: int = 0
    completed_tasks: List["TaskExecution"] = field(default_factory=list)

    # Learning chromosome (genetic encoding)
    chromosome: "Chromosome" = None

    # Strategy weights (learned)
    strategy_weights: dict[str, float] = field(default_factory=dict)

    @property
    def is_complete(self) -> bool:
        """Check if all tasks are completed."""
        return self.current_task_index >= len(self.job_type.tasks)

    @property
    def remaining_processing_time(self) -> float:
        """Sum of remaining task processing times."""
        return sum(
            task.min_processing_time
            for task in self.job_type.tasks[self.current_task_index:]
        )
```

### 4.2 Value Objects

```python
# domain/value_objects/chromosome.py
from dataclasses import dataclass
from typing import List
import random

@dataclass(frozen=True)
class Chromosome:
    """
    Genetic encoding of strategy preferences.

    Each gene represents the weight/preference for a strategy.
    The chromosome enables evolutionary learning through
    crossover and mutation operations.
    """
    genes: tuple[float, ...]
    strategy_names: tuple[str, ...]

    @classmethod
    def random(cls, strategy_names: List[str]) -> "Chromosome":
        """Create chromosome with random weights."""
        genes = tuple(random.random() for _ in strategy_names)
        return cls(genes=genes, strategy_names=tuple(strategy_names))

    @classmethod
    def uniform(cls, strategy_names: List[str]) -> "Chromosome":
        """Create chromosome with equal weights."""
        n = len(strategy_names)
        genes = tuple(1.0 / n for _ in strategy_names)
        return cls(genes=genes, strategy_names=tuple(strategy_names))

    def get_weight(self, strategy: str) -> float:
        """Get weight for a specific strategy."""
        idx = self.strategy_names.index(strategy)
        return self.genes[idx]

    def to_dict(self) -> dict[str, float]:
        """Convert to strategy->weight mapping."""
        return dict(zip(self.strategy_names, self.genes))
```

### 4.3 Domain Events

```python
# domain/events/simulation_events.py
from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID, uuid4
from typing import Any

@dataclass
class DomainEvent:
    """Base class for all domain events."""
    event_id: UUID = field(default_factory=uuid4)
    timestamp: datetime = field(default_factory=datetime.utcnow)
    simulation_time: float = 0.0

@dataclass
class TaskStarted(DomainEvent):
    """Emitted when a machine starts processing a task."""
    machine_id: UUID = None
    product_id: UUID = None
    task_index: int = 0
    processing_time: float = 0.0

@dataclass
class TaskCompleted(DomainEvent):
    """Emitted when a machine completes a task."""
    machine_id: UUID = None
    product_id: UUID = None
    task_index: int = 0
    actual_duration: float = 0.0

@dataclass
class StrategySelected(DomainEvent):
    """Emitted when an entity selects a strategy."""
    entity_type: str = ""  # "product" or "machine"
    entity_id: UUID = None
    strategy_name: str = ""
    strategy_weights: dict[str, float] = field(default_factory=dict)
    selected_target_id: UUID = None  # Machine ID or Task ID

@dataclass
class LearningUpdate(DomainEvent):
    """Emitted when strategy weights are updated."""
    entity_type: str = ""
    entity_id: UUID = None
    old_weights: dict[str, float] = field(default_factory=dict)
    new_weights: dict[str, float] = field(default_factory=dict)
    performance_score: float = 0.0
```

---

## 5. Learning Algorithms

### 5.1 Reinforcement Learning (from Thesis)

The weight update formulas from the thesis:

```python
# learning/reinforcement/weight_updater.py

class WeightUpdater:
    """
    Implements reinforcement learning weight updates from thesis.

    Parameters:
        lambda_: Forgetting factor (0.0-1.0), default 0.9
        theta: Performance threshold (0.0-1.0), default 0.7
        sigma: Reinforcement signal strength (0.0-1.0), default 0.1
    """

    def __init__(
        self,
        lambda_: float = 0.9,
        theta: float = 0.7,
        sigma: float = 0.1
    ):
        self.lambda_ = lambda_
        self.theta = theta
        self.sigma = sigma

    def update_weights(
        self,
        weights: dict[str, float],
        selected_strategy: str,
        performance: float
    ) -> dict[str, float]:
        """
        Update strategy weights based on performance.

        Formula from thesis:
        - If performance >= theta (good):
            S_i = S_i + sigma * (1 - S_i)  [reinforcement]
        - If performance < theta (poor):
            S_i = S_i - sigma * S_i         [penalization]

        Apply forgetting to non-selected strategies:
            S_j = lambda * S_j

        Normalize weights to sum to 1.0
        """
        new_weights = {}

        for strategy, weight in weights.items():
            if strategy == selected_strategy:
                # Apply reinforcement or penalization
                if performance >= self.theta:
                    # Reinforcement: increase weight
                    new_weight = weight + self.sigma * (1.0 - weight)
                else:
                    # Penalization: decrease weight
                    new_weight = weight - self.sigma * weight
            else:
                # Apply forgetting factor
                new_weight = self.lambda_ * weight

            new_weights[strategy] = max(0.001, new_weight)  # Minimum weight

        # Normalize
        total = sum(new_weights.values())
        return {k: v / total for k, v in new_weights.items()}
```

### 5.2 Genetic Operations (from Thesis)

```python
# learning/genetic/operators.py

class GeneticOperators:
    """
    Genetic algorithm operators for strategy chromosome evolution.

    Parameters:
        mutation_rate: Probability of gene mutation (default 0.05)
        crossover_rate: Probability of crossover (default 0.8)
        elitism_count: Number of best individuals to preserve
    """

    def crossover(
        self,
        parent1: Chromosome,
        parent2: Chromosome
    ) -> tuple[Chromosome, Chromosome]:
        """
        Single-point crossover between two chromosomes.

        Randomly select crossover point and swap genes.
        """
        if random.random() > self.crossover_rate:
            return parent1, parent2

        point = random.randint(1, len(parent1.genes) - 1)

        child1_genes = parent1.genes[:point] + parent2.genes[point:]
        child2_genes = parent2.genes[:point] + parent1.genes[point:]

        return (
            Chromosome(genes=child1_genes, strategy_names=parent1.strategy_names),
            Chromosome(genes=child2_genes, strategy_names=parent2.strategy_names)
        )

    def mutate(self, chromosome: Chromosome) -> Chromosome:
        """
        Mutate chromosome genes with probability mu.

        Each gene has mutation_rate chance of being modified
        by a random perturbation.
        """
        genes = list(chromosome.genes)

        for i in range(len(genes)):
            if random.random() < self.mutation_rate:
                # Gaussian perturbation
                genes[i] += random.gauss(0, 0.1)
                genes[i] = max(0.001, min(1.0, genes[i]))

        # Normalize
        total = sum(genes)
        genes = [g / total for g in genes]

        return Chromosome(
            genes=tuple(genes),
            strategy_names=chromosome.strategy_names
        )

    def select(
        self,
        population: List[tuple[Chromosome, float]],
        tournament_size: int = 3
    ) -> Chromosome:
        """
        Tournament selection.

        Select tournament_size individuals randomly,
        return the one with best fitness.
        """
        tournament = random.sample(population, tournament_size)
        return max(tournament, key=lambda x: x[1])[0]
```

### 5.3 Deep RL Integration (Modern Enhancement)

```python
# learning/deep_rl/environment.py
import gymnasium as gym
import numpy as np

class JobShopEnv(gym.Env):
    """
    Gymnasium environment for job shop scheduling.

    Observation space:
        - Machine states (idle/processing)
        - Queue lengths
        - Processing times
        - Product progress

    Action space:
        - Machine selection (for product strategies)
        - Task selection (for machine strategies)

    Reward:
        - Negative makespan
        - Bonus for utilization
        - Penalty for tardiness
    """

    def __init__(self, workshop_config: dict):
        super().__init__()
        self.config = workshop_config

        n_machines = workshop_config["num_machines"]
        n_strategies = len(workshop_config["strategies"])

        # Observation: machine states + queue info + current task info
        self.observation_space = gym.spaces.Box(
            low=0, high=1,
            shape=(n_machines * 4 + 10,),
            dtype=np.float32
        )

        # Action: select strategy
        self.action_space = gym.spaces.Discrete(n_strategies)

    def step(self, action: int):
        # Execute strategy, advance simulation
        strategy = self.strategies[action]
        # ... implementation

        reward = self._calculate_reward()
        done = self._is_done()
        info = {"makespan": self.makespan}

        return self._get_obs(), reward, done, False, info

    def _calculate_reward(self) -> float:
        """
        Multi-objective reward function.

        R = -makespan_penalty + utilization_bonus - tardiness_penalty
        """
        makespan_penalty = self.current_time / self.max_time
        utilization_bonus = np.mean([m.utilization for m in self.machines])
        tardiness_penalty = sum(p.tardiness for p in self.products) / len(self.products)

        return -makespan_penalty + 0.5 * utilization_bonus - 0.3 * tardiness_penalty
```

---

## 6. API Design

### 6.1 REST Endpoints

```yaml
# docs/api/openapi.yaml (excerpt)
openapi: 3.1.0
info:
  title: FlexShop API
  version: 2.0.0

paths:
  /api/v1/simulations:
    post:
      summary: Create new simulation
      requestBody:
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CreateSimulationRequest'
      responses:
        201:
          description: Simulation created
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/SimulationResponse'

    get:
      summary: List all simulations
      parameters:
        - name: status
          in: query
          schema:
            type: string
            enum: [pending, running, paused, completed]
        - name: limit
          in: query
          schema:
            type: integer
            default: 20
      responses:
        200:
          description: List of simulations

  /api/v1/simulations/{id}:
    get:
      summary: Get simulation state
    delete:
      summary: Delete simulation

  /api/v1/simulations/{id}/start:
    post:
      summary: Start simulation

  /api/v1/simulations/{id}/pause:
    post:
      summary: Pause simulation

  /api/v1/simulations/{id}/step:
    post:
      summary: Execute single step
      requestBody:
        content:
          application/json:
            schema:
              properties:
                steps:
                  type: integer
                  default: 1

  /api/v1/simulations/{id}/products:
    post:
      summary: Schedule new products
      requestBody:
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ScheduleProductsRequest'

  /api/v1/statistics/{simulation_id}:
    get:
      summary: Get comprehensive statistics

  /api/v1/statistics/{simulation_id}/learning-curve:
    get:
      summary: Get learning curve data
      parameters:
        - name: entity_type
          in: query
          schema:
            type: string
            enum: [product, machine]

  /api/v1/ai/analyze:
    post:
      summary: AI analysis of simulation
      requestBody:
        content:
          application/json:
            schema:
              properties:
                simulation_id:
                  type: string
                query:
                  type: string
                  example: "Why is machine 3 underutilized?"
```

### 6.2 WebSocket Protocol

```typescript
// WebSocket message types
interface WSMessage {
  type: "simulation_state" | "event" | "statistics" | "error";
  payload: any;
  timestamp: number;
}

interface SimulationStateMessage {
  type: "simulation_state";
  payload: {
    status: "running" | "paused" | "completed";
    current_time: number;
    machines: MachineState[];
    products: ProductState[];
    pending_events: number;
  };
}

interface EventMessage {
  type: "event";
  payload: {
    event_type: string;  // "task_started", "task_completed", etc.
    event_data: any;
    simulation_time: number;
  };
}
```

---

## 7. Configuration System

### 7.1 Configuration Schema

```yaml
# configs/demo.yaml
simulation:
  name: "Demo Simulation"
  mode: real_time
  realtime_speed: 5.0  # 5x real-time
  max_simulation_time: 3600  # 1 hour

workshop:
  machines:
    - id: M1
      name: "CNC Mill"
      capabilities: [1, 2, 3]
    - id: M2
      name: "Lathe"
      capabilities: [1, 2]
    - id: M3
      name: "Drill Press"
      capabilities: [2, 3, 4]

jobs:
  - id: J1
    name: "Assembly A"
    tasks:
      - operation_type: 1
        compatible_machines: [M1, M2]
        processing_times:
          M1: 10.0
          M2: 12.0
      - operation_type: 2
        compatible_machines: [M1, M2, M3]
        processing_times:
          M1: 8.0
          M2: 7.0
          M3: 9.0

learning:
  enabled: true
  algorithm: hybrid  # reinforcement + genetic

  reinforcement:
    forgetting_factor: 0.9      # lambda
    performance_threshold: 0.7   # theta
    reinforcement_signal: 0.1    # sigma

  genetic:
    mutation_rate: 0.05          # mu
    crossover_rate: 0.8
    population_size: 50
    elitism_count: 5

  deep_rl:
    enabled: false
    algorithm: PPO
    learning_rate: 0.0003

strategies:
  product:
    enabled: [SPT, MCT, SQS, RND]
    initial_weights: uniform
  machine:
    enabled: [FIFO, SPT, EDD, SLACK]
    initial_weights: uniform

products:
  entry_mode: constant
  interval: 30.0  # New product every 30 time units
  job_distribution:
    J1: 0.6
    J2: 0.4

logging:
  level: INFO
  format: json

metrics:
  collection_interval: 10.0
  export_format: prometheus
```

### 7.2 Environment-Specific Overrides

```yaml
# configs/production.yaml
extends: demo.yaml

simulation:
  mode: fast

learning:
  deep_rl:
    enabled: true
    checkpoint_interval: 1000

database:
  url: ${DATABASE_URL}
  pool_size: 20

redis:
  url: ${REDIS_URL}

celery:
  workers: 4

monitoring:
  prometheus:
    enabled: true
    port: 9090
  grafana:
    enabled: true
```

---

## 8. Docker Configuration

### 8.1 Backend Dockerfile

```dockerfile
# docker/Dockerfile.backend
FROM python:3.12-slim as builder

WORKDIR /app

# Install poetry
RUN pip install poetry==1.7.1

# Copy dependency files
COPY backend/pyproject.toml backend/poetry.lock ./

# Install dependencies
RUN poetry config virtualenvs.create false \
    && poetry install --no-dev --no-interaction --no-ansi

# Production stage
FROM python:3.12-slim

WORKDIR /app

# Copy installed packages
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy application
COPY backend/src ./src
COPY configs ./configs

# Create non-root user
RUN useradd -m -u 1000 appuser
USER appuser

EXPOSE 8000

CMD ["uvicorn", "flexshop.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### 8.2 Docker Compose

```yaml
# docker/docker-compose.yml
version: '3.9'

services:
  backend:
    build:
      context: ..
      dockerfile: docker/Dockerfile.backend
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://flexshop:flexshop@postgres:5432/flexshop
      - REDIS_URL=redis://redis:6379/0
      - CONFIG_FILE=/app/configs/development.yaml
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_started
    volumes:
      - ../configs:/app/configs:ro
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 10s
      timeout: 5s
      retries: 3

  worker:
    build:
      context: ..
      dockerfile: docker/Dockerfile.worker
    environment:
      - DATABASE_URL=postgresql://flexshop:flexshop@postgres:5432/flexshop
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - redis
      - postgres
    command: celery -A flexshop.infrastructure.workers.celery_app worker -l info

  frontend:
    build:
      context: ..
      dockerfile: docker/Dockerfile.frontend
    ports:
      - "3000:3000"
    depends_on:
      - backend

  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: flexshop
      POSTGRES_PASSWORD: flexshop
      POSTGRES_DB: flexshop
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U flexshop"]
      interval: 5s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data

  prometheus:
    image: prom/prometheus:latest
    ports:
      - "9090:9090"
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus

  grafana:
    image: grafana/grafana:latest
    ports:
      - "3001:3000"
    volumes:
      - grafana_data:/var/lib/grafana
      - ./grafana/dashboards:/etc/grafana/provisioning/dashboards
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin

volumes:
  postgres_data:
  redis_data:
  prometheus_data:
  grafana_data:
```

### 8.3 One-Command Demo

```bash
#!/bin/bash
# scripts/demo.sh

set -e

echo "Starting FlexShop Demo..."

# Check prerequisites
command -v docker >/dev/null 2>&1 || { echo "Docker required"; exit 1; }
command -v docker-compose >/dev/null 2>&1 || { echo "Docker Compose required"; exit 1; }

# Build and start
cd "$(dirname "$0")/.."
docker-compose -f docker/docker-compose.yml up -d --build

# Wait for services
echo "Waiting for services to start..."
sleep 10

# Seed demo data
docker-compose -f docker/docker-compose.yml exec backend python -m flexshop.cli seed-demo

echo ""
echo "==================================="
echo "FlexShop Demo is running!"
echo "==================================="
echo ""
echo "Frontend:    http://localhost:3000"
echo "API Docs:    http://localhost:8000/docs"
echo "Grafana:     http://localhost:3001 (admin/admin)"
echo "Prometheus:  http://localhost:9090"
echo ""
echo "To stop: docker-compose -f docker/docker-compose.yml down"
```

---

## 9. CI/CD Pipeline

```yaml
# .github/workflows/ci.yml
name: CI

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  backend-test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:16
        env:
          POSTGRES_PASSWORD: test
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
      redis:
        image: redis:7
        options: >-
          --health-cmd "redis-cli ping"
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'

      - name: Install Poetry
        run: pip install poetry

      - name: Install dependencies
        working-directory: backend
        run: poetry install

      - name: Run linting
        working-directory: backend
        run: |
          poetry run ruff check .
          poetry run mypy src

      - name: Run tests
        working-directory: backend
        run: |
          poetry run pytest tests/ -v --cov=src --cov-report=xml

      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          files: backend/coverage.xml

  frontend-test:
    runs-on: ubuntu-latest

    steps:
      - uses: actions/checkout@v4

      - name: Set up Node
        uses: actions/setup-node@v4
        with:
          node-version: '20'
          cache: 'npm'
          cache-dependency-path: frontend/package-lock.json

      - name: Install dependencies
        working-directory: frontend
        run: npm ci

      - name: Run linting
        working-directory: frontend
        run: npm run lint

      - name: Run tests
        working-directory: frontend
        run: npm test -- --coverage

      - name: Build
        working-directory: frontend
        run: npm run build

  e2e-test:
    needs: [backend-test, frontend-test]
    runs-on: ubuntu-latest

    steps:
      - uses: actions/checkout@v4

      - name: Start services
        run: docker-compose -f docker/docker-compose.yml up -d

      - name: Wait for services
        run: sleep 30

      - name: Run E2E tests
        working-directory: frontend
        run: npm run test:e2e

      - name: Stop services
        if: always()
        run: docker-compose -f docker/docker-compose.yml down
```

---

## 10. AI/LLM Integration Architecture

### 10.1 Agent Design

```python
# ai/agents/scheduler_agent.py
from langchain.agents import AgentExecutor
from langchain_core.tools import tool
from langgraph.graph import StateGraph

class SchedulerAgent:
    """
    LLM-powered scheduling assistant.

    Capabilities:
    - Analyze simulation performance
    - Recommend strategy adjustments
    - Explain scheduling decisions
    - Predict bottlenecks
    """

    def __init__(self, llm, simulation_service):
        self.llm = llm
        self.simulation_service = simulation_service
        self.tools = self._create_tools()
        self.graph = self._create_graph()

    def _create_tools(self):
        @tool
        def get_machine_status(simulation_id: str) -> dict:
            """Get current status of all machines."""
            return self.simulation_service.get_machine_status(simulation_id)

        @tool
        def get_performance_metrics(simulation_id: str) -> dict:
            """Get current performance metrics."""
            return self.simulation_service.get_statistics(simulation_id)

        @tool
        def adjust_strategy_weights(
            simulation_id: str,
            entity_type: str,
            adjustments: dict
        ) -> dict:
            """Adjust strategy weights for product or machine."""
            return self.simulation_service.update_weights(
                simulation_id, entity_type, adjustments
            )

        return [get_machine_status, get_performance_metrics, adjust_strategy_weights]

    def _create_graph(self) -> StateGraph:
        """Create LangGraph workflow for analysis."""
        # Define states and transitions
        workflow = StateGraph(AgentState)

        workflow.add_node("analyze", self._analyze_state)
        workflow.add_node("recommend", self._generate_recommendations)
        workflow.add_node("execute", self._execute_recommendations)

        workflow.add_edge("analyze", "recommend")
        workflow.add_conditional_edges(
            "recommend",
            self._should_execute,
            {"yes": "execute", "no": "__end__"}
        )

        return workflow.compile()
```

### 10.2 Integration Flow

```
┌─────────────────────────────────────────────────────────────────────┐
│                         User Query                                   │
│     "Why is makespan increasing? How can I improve throughput?"     │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      LangGraph Workflow                              │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────────────────┐  │
│  │   Analyze   │───▶│  Recommend  │───▶│  Execute (if approved)  │  │
│  │   State     │    │  Actions    │    │  Adjustments            │  │
│  └─────────────┘    └─────────────┘    └─────────────────────────┘  │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
        ┌──────────────────────┼──────────────────────┐
        │                      │                      │
        ▼                      ▼                      ▼
┌───────────────┐    ┌───────────────┐    ┌───────────────────────────┐
│  Simulation   │    │  Statistics   │    │  Strategy                 │
│  Tools        │    │  Tools        │    │  Adjustment Tools         │
└───────────────┘    └───────────────┘    └───────────────────────────┘
```

---

## 11. Testing Strategy

### Coverage Requirements

| Layer | Minimum Coverage | Testing Approach |
|-------|-----------------|------------------|
| Domain | 95% | Unit tests, property-based tests |
| Application | 90% | Unit tests, integration tests |
| Infrastructure | 80% | Integration tests |
| Presentation | 80% | API tests, E2E tests |
| Overall | >80% | Combined metrics |

### Test Categories

```python
# tests/unit/domain/test_chromosome.py
import pytest
from hypothesis import given, strategies as st

from flexshop.domain.value_objects.chromosome import Chromosome

class TestChromosome:

    def test_random_chromosome_normalized(self):
        """Random chromosome weights should sum to ~1.0."""
        strategies = ["SPT", "LPT", "FIFO", "MCT"]
        chromosome = Chromosome.random(strategies)

        assert abs(sum(chromosome.genes) - 1.0) < 0.01

    @given(st.lists(st.floats(min_value=0.1, max_value=1.0), min_size=2, max_size=10))
    def test_chromosome_immutable(self, genes):
        """Chromosome should be immutable."""
        strategies = [f"S{i}" for i in range(len(genes))]
        chromosome = Chromosome(
            genes=tuple(genes),
            strategy_names=tuple(strategies)
        )

        with pytest.raises(AttributeError):
            chromosome.genes = (1.0,)
```

---

## 12. Migration Path

### From Existing Codebase

1. **Phase 1**: Set up new project structure alongside existing
2. **Phase 2**: Migrate domain models (entities, value objects)
3. **Phase 3**: Implement new simulation engine with same interface
4. **Phase 4**: Add learning algorithms (RL + GA + Deep RL)
5. **Phase 5**: Build new API layer with backward compatibility
6. **Phase 6**: Migrate frontend incrementally
7. **Phase 7**: Add AI integration
8. **Phase 8**: Performance testing and optimization

### Data Migration

```python
# scripts/migrate_data.py
"""
Migrate data from v1 to v2 schema.
"""
from flexshop.infrastructure.database import SessionLocal
from flexshop.domain.entities import Machine, Product

def migrate_simulations():
    # Read from old format
    # Transform to new domain models
    # Persist to new database
    pass
```

---

## Next Steps

1. **Create project skeleton** with Clean Architecture structure
2. **Implement domain entities** (Machine, Product, Task, etc.)
3. **Build simulation engine** with discrete event simulation
4. **Implement all scheduling strategies** from thesis
5. **Add reinforcement learning** weight updates
6. **Add genetic algorithm** operators
7. **Integrate Deep RL** environment and agents
8. **Build REST API** and WebSocket handlers
9. **Create React frontend** with real-time visualization
10. **Add LangChain/LangGraph** AI integration
11. **Set up Docker** and CI/CD
12. **Write comprehensive tests**
13. **Document everything**

---

*Architecture designed for FlexShop v2.0 - A Modern Heterarchical Manufacturing Control System*
