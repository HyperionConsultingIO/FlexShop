# FlexShop Backend Architecture

This document describes the architectural design of the FlexShop job shop scheduling system.

## System Overview

FlexShop implements a **heterarchical manufacturing control system** for flexible job shop scheduling. Unlike traditional hierarchical systems, decision-making is distributed across autonomous agents (products and machines) that cooperate through self-organization.

```
┌─────────────────────────────────────────────────────────────────┐
│                        REST API Layer                           │
│  ┌──────────┐  ┌──────────────┐  ┌────────────┐  ┌───────────┐ │
│  │Simulation│  │Configuration │  │ Statistics │  │ WebSocket │ │
│  └────┬─────┘  └──────┬───────┘  └─────┬──────┘  └─────┬─────┘ │
└───────┼───────────────┼────────────────┼───────────────┼───────┘
        │               │                │               │
┌───────▼───────────────▼────────────────▼───────────────▼───────┐
│                    Simulation Engine                            │
│  ┌─────────┐  ┌─────────────┐  ┌────────────┐  ┌─────────────┐ │
│  │  Clock  │  │ Event Queue │  │ Statistics │  │   Metrics   │ │
│  └────┬────┘  └──────┬──────┘  └─────┬──────┘  └──────┬──────┘ │
└───────┼──────────────┼───────────────┼────────────────┼────────┘
        │              │               │                │
┌───────▼──────────────▼───────────────▼────────────────▼────────┐
│                      Domain Layer                               │
│  ┌──────────┐  ┌─────────┐  ┌─────────┐  ┌──────────────────┐  │
│  │ Workshop │  │ Machine │  │ Product │  │ Job/Task         │  │
│  └────┬─────┘  └────┬────┘  └────┬────┘  └────────┬─────────┘  │
└───────┼─────────────┼────────────┼────────────────┼────────────┘
        │             │            │                │
┌───────▼─────────────▼────────────▼────────────────▼────────────┐
│                   Learning System                               │
│  ┌───────────────────┐  ┌──────────────┐  ┌─────────────────┐  │
│  │ Reinforcement     │  │   Genetic    │  │ Decision Memory │  │
│  │ Learner           │  │  Operators   │  │                 │  │
│  └───────────────────┘  └──────────────┘  └─────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

## Core Design Principles

### 1. Heterarchical Control

Traditional job shop systems use centralized scheduling. FlexShop distributes decision-making:

- **Products** decide which machine to use (via product strategies)
- **Machines** decide which task to process next (via machine strategies)
- **No central scheduler** - emergent behavior through local decisions

### 2. Strategy Pattern

All scheduling decisions are made through interchangeable strategies:

```python
# Product strategies answer: "Which machine should I go to?"
class ProductStrategy(ABC):
    @abstractmethod
    def select_machine(self, task, available_machines, context) -> Machine

# Machine strategies answer: "Which task should I process next?"
class MachineStrategy(ABC):
    @abstractmethod
    def select_task(self, machine, queue, context) -> Task
```

### 3. Adaptive Learning

The system learns from experience through two mechanisms:

**Reinforcement Learning:**
- Each product maintains strategy weights
- Weights updated based on performance feedback
- Forgetting factor prevents overfitting to recent history

**Genetic Algorithms:**
- Products inherit strategy weights from predecessors
- Crossover and mutation create diversity
- Natural selection favors successful configurations

## Module Architecture

### Domain Layer (`app/models/`)

Core business entities with rich behavior:

```
Workshop
├── machines: Dict[int, Machine]
├── products: Dict[int, Product]
├── job_types: Dict[int, Job]
└── event_log: List[Event]

Machine
├── id, name, capabilities
├── status: IDLE | BUSY | DOWN
├── queue: Deque[Task]
├── current_task: Optional[Task]
└── statistics: MachineStatistics

Product
├── id, job: Job
├── entry_time, exit_time
├── current_task_index
├── strategy_weights: Dict[str, float]
└── decision_history: List[Decision]

Job
├── id, name
├── tasks: List[Task]
└── due_date_factor

Task
├── id, job_id, operation_index
├── compatible_machines: List[int]
├── processing_times: Dict[int, float]
└── status: PENDING | IN_QUEUE | PROCESSING | COMPLETED
```

### Simulation Engine (`app/simulation/`)

Discrete event simulation with three execution modes:

| Mode | Description | Use Case |
|------|-------------|----------|
| `FAST` | Process events as fast as possible | Batch experiments |
| `REALTIME` | Match simulation time to wall clock | Visualization |
| `STEP` | Process one event per request | Debugging |

**Event Types:**
- `PRODUCT_ARRIVAL` - Product enters the system
- `PRODUCT_DEPARTURE` - Product exits the system
- `TASK_START` - Machine begins processing
- `TASK_COMPLETE` - Machine finishes processing
- `MACHINE_BREAKDOWN` - Machine fails
- `MACHINE_REPAIR` - Machine returns to service
- `LEARNING_UPDATE` - Trigger weight updates

### Strategy Layer (`app/strategies/`)

18 scheduling algorithms organized by decision type:

**Product Strategies (machine selection):**

| Code | Name | Logic |
|------|------|-------|
| SPT | Shortest Processing Time | Min processing time on machine |
| LPT | Longest Processing Time | Max processing time on machine |
| SQS | Shortest Queue Size | Fewest tasks waiting |
| LQS | Longest Queue Size | Most tasks waiting |
| SWT | Shortest Waiting Time | Lowest expected wait |
| LWT | Longest Waiting Time | Highest expected wait |
| MCT | Minimum Completion Time | Earliest expected completion |
| FIFO | First Available | First idle machine |
| RND | Random | Random selection |

**Machine Strategies (task selection):**

| Code | Name | Logic |
|------|------|-------|
| FIFO | First In First Out | Oldest arrival time |
| SPT | Shortest Processing Time | Quickest to complete |
| LPT | Longest Processing Time | Longest to complete |
| EDD | Earliest Due Date | Most urgent deadline |
| PRI | Priority Based | Highest priority value |
| SLK | Minimum Slack | Least time before late |
| CR | Critical Ratio | Due date / remaining work |
| LWT | Longest Waiting Task | Longest queue time |
| RND | Random | Random selection |

### Learning System (`app/learning/`)

**Reinforcement Learner:**
```python
# Weight update after decision
if performance >= threshold:
    weight = weight + σ * (1 - weight)  # Increase
else:
    weight = weight - σ * weight        # Decrease

# Forgetting (prevents lock-in)
weight = λ * weight + (1 - λ) * (1/n)  # Decay toward uniform
```

**Genetic Operators:**
```python
# Inheritance: Child gets weighted combination of parent strategies
child_weights = crossover(parent1_weights, parent2_weights)
child_weights = mutate(child_weights, mutation_rate)
```

### API Layer (`app/api/`)

RESTful endpoints organized by concern:

| Router | Prefix | Responsibility |
|--------|--------|----------------|
| simulation | `/api/simulation` | Lifecycle management |
| configuration | `/api/configuration` | System settings |
| statistics | `/api/statistics` | Performance data |
| websocket | `/ws` | Real-time updates |

## Data Flow

### Simulation Execution

```
1. Client creates simulation
   POST /api/simulation/create → SimulationEngine initialized

2. Client schedules products
   POST /api/simulation/{id}/schedule → PRODUCT_ARRIVAL events queued

3. Client starts simulation
   POST /api/simulation/{id}/start → Engine.run() in background

4. Event processing loop:
   while events exist:
     event = queue.pop()
     clock.advance_to(event.time)
     handle_event(event)  # May generate new events
     update_statistics()
     broadcast_via_websocket()

5. Simulation completes
   state → COMPLETED, statistics available
```

### Decision Making

```
Product arrives at decision point:
  │
  ▼
┌─────────────────────────────────────┐
│ Get compatible & available machines │
└─────────────────┬───────────────────┘
                  │
                  ▼
┌─────────────────────────────────────┐
│ Select strategy using weights      │
│ (roulette wheel selection)         │
└─────────────────┬───────────────────┘
                  │
                  ▼
┌─────────────────────────────────────┐
│ Strategy evaluates each machine    │
│ Returns: selected machine          │
└─────────────────┬───────────────────┘
                  │
                  ▼
┌─────────────────────────────────────┐
│ Record decision in memory          │
│ Queue task on selected machine     │
└─────────────────────────────────────┘
```

## Performance Considerations

### Scalability

- Event queue uses heap for O(log n) push/pop
- Machine queues use deque for O(1) operations
- Statistics use incremental updates, not recalculation

### Memory Management

- Decision memory has configurable max history
- Completed products can be archived
- Event log supports pagination for large simulations

### Concurrency

- Simulation runs in background task
- WebSocket broadcasts are non-blocking
- Multiple simulations can run concurrently (isolated state)

## Extension Points

### Adding New Strategies

1. Create class inheriting from `ProductStrategy` or `MachineStrategy`
2. Implement `select_machine()` or `select_task()`
3. Register in `PRODUCT_STRATEGIES` or `MACHINE_STRATEGIES` dict

### Adding New Event Types

1. Add to `EventType` enum
2. Create factory function in `events.py`
3. Add handler in `SimulationEngine._handle_event()`

### Adding New Metrics

1. Add field to `SimulationStatistics`
2. Update in relevant event handlers
3. Expose via statistics API endpoint

## Technology Stack

| Component | Technology | Purpose |
|-----------|------------|---------|
| Framework | FastAPI | Async REST API |
| Validation | Pydantic v2 | Request/response models |
| Realtime | WebSockets | Live updates |
| Testing | pytest | Test framework |
| Coverage | pytest-cov | Code coverage |

## References

- Trentesaux, D. (2009). Distributed control of production systems. Engineering Applications of AI.
- Zambrano Rey, G. et al. (2014). Reducing myopic behavior in FMS control. Engineering Applications of AI.
- Sallez, Y. et al. (2009). The lifecycle of active products. Computers in Industry.
