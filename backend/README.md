# Backend - Job Shop Scheduling System

Python backend using FastAPI for the flexible job shop scheduling system.

## Setup

### Prerequisites

- Python 3.11 or higher
- pip

### Installation

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On Unix/macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Running the Server

```bash
# Development mode with auto-reload
uvicorn app.main:app --reload --port 8000

# Production mode
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

## Project Structure

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application
│   ├── config.py               # Configuration
│   │
│   ├── models/                 # Domain models
│   │   ├── __init__.py
│   │   ├── job.py              # Task, Job, OperationType
│   │   ├── machine.py          # Machine, MachineStatus
│   │   ├── product.py          # Product, ProductStatus
│   │   └── workshop.py         # Workshop container
│   │
│   ├── strategies/             # Scheduling strategies
│   │   ├── __init__.py
│   │   ├── base.py             # Strategy interfaces
│   │   ├── product_strategies.py  # SPT, LPT, SQS, etc.
│   │   └── machine_strategies.py  # FIFO, EDD, etc.
│   │
│   ├── learning/               # Learning system
│   │   ├── __init__.py
│   │   ├── reinforcement.py    # Reinforcement learner
│   │   ├── genetic.py          # Genetic operations
│   │   └── memory.py           # Decision memory
│   │
│   ├── simulation/             # Simulation engine
│   │   ├── __init__.py
│   │   ├── engine.py           # Main engine
│   │   ├── events.py           # Event system
│   │   ├── clock.py            # Simulation clock
│   │   └── statistics.py       # Metrics collection
│   │
│   └── api/                    # REST API
│       ├── __init__.py
│       ├── simulation.py       # Simulation endpoints
│       ├── configuration.py    # Config endpoints
│       ├── statistics.py       # Stats endpoints
│       └── websocket.py        # WebSocket handler
│
├── tests/                      # Test suite
│   ├── __init__.py
│   ├── conftest.py             # Pytest fixtures
│   ├── test_models.py
│   ├── test_strategies.py
│   ├── test_learning.py
│   ├── test_simulation.py
│   └── test_api.py
│
├── requirements.txt
└── README.md
```

## API Reference

### Health & Info

```
GET /health
Response: {"status": "healthy", "active_simulations": 0}

GET /api/info
Response: {"version": "1.0.0", "strategies": {...}}
```

### Simulation Control

```
POST /api/simulation/create
Body: {
  "name": "string",
  "mode": "fast|real_time|step",
  "num_machines": int,
  "jobs": [...],
  "learning": {...}
}

GET /api/simulation/{id}
POST /api/simulation/{id}/start
POST /api/simulation/{id}/pause
POST /api/simulation/{id}/resume
POST /api/simulation/{id}/stop
POST /api/simulation/{id}/step
POST /api/simulation/{id}/reset
DELETE /api/simulation/{id}
```

### Product Scheduling

```
POST /api/simulation/{id}/schedule
Body: {
  "job_ids": [1, 1, 2, 1],
  "entry_mode": "one_by_one|constant|batch|random",
  "interval": 10.0  # for constant mode
}
```

### Configuration

```
GET  /api/configuration/strategies              # Get all available strategies
POST /api/configuration/{id}/machines           # Configure machines
GET  /api/configuration/{id}/machines           # Get machine config
POST /api/configuration/{id}/jobs               # Configure jobs
GET  /api/configuration/{id}/jobs               # Get job config
POST /api/configuration/{id}/learning           # Update learning params
GET  /api/configuration/{id}/learning           # Get learning config
POST /api/configuration/{id}/product-strategy-weights   # Set product weights
POST /api/configuration/{id}/machine-strategy-weights   # Set machine weights
```

### Statistics

```
GET /api/statistics/{id}/summary                # Overall statistics
GET /api/statistics/{id}/machines               # Machine statistics
GET /api/statistics/{id}/products               # Product statistics
GET /api/statistics/{id}/strategies             # Strategy performance
GET /api/statistics/{id}/learning               # Learning progress
GET /api/statistics/{id}/learning-curve         # Learning curve data
GET /api/statistics/{id}/events?limit=50&offset=0  # Event log
GET /api/statistics/{id}/export                 # Export all data
GET /api/simulation/{id}/gantt                  # Gantt chart data
```

### WebSocket

```
WS /ws/simulation/{id}

# Server -> Client messages:
{"type": "state_update", "data": {...}}
{"type": "event", "data": {...}}
{"type": "statistics", "data": {...}}

# Client -> Server messages:
{"command": "pause"}
{"command": "resume"}
```

## Domain Models

### Task

```python
@dataclass
class Task:
    id: int
    job_id: int
    operation_index: int
    operation_type: OperationType
    compatible_machines: List[int]
    processing_times: Dict[int, float]
    status: TaskStatus = PENDING
```

### Machine

```python
@dataclass
class Machine:
    id: int
    name: str
    capabilities: Set[OperationType]
    status: MachineStatus = IDLE
    queue: List[Task]
    current_task: Optional[Task]
```

### Product

```python
@dataclass
class Product:
    id: int
    job: Job
    entry_time: float
    current_task_index: int = 0
    status: ProductStatus = PENDING
    product_strategy_weights: Dict[str, float]
    machine_strategy_weights: Dict[str, float]
```

## Learning System

### Reinforcement Learning

The system updates strategy weights based on performance:

```python
# Good performance (>= threshold)
new_weight = old_weight + σ * (1 - old_weight)

# Poor performance (< threshold)
new_weight = old_weight - σ * old_weight

# Forgetting
weight = λ * weight + (1 - λ) * (1/n)
```

### Genetic Operations

```python
# Mutation
if random() < mutation_rate:
    gene = gene + random_gaussian()

# Crossover
child1[i] = parent1[i] if random() < 0.5 else parent2[i]
child2[i] = parent2[i] if random() < 0.5 else parent1[i]
```

## Testing

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_models.py -v

# Run with coverage
pytest tests/ --cov=app --cov-report=html

# Run with coverage report in terminal
pytest tests/ --cov=app --cov-report=term-missing
```

### Test Coverage

Current test coverage: **66%** (200 tests passing)

| Module | Coverage |
|--------|----------|
| `app/api/configuration.py` | 84% |
| `app/simulation/statistics.py` | 92% |
| `app/models/machine.py` | 81% |
| `app/simulation/engine.py` | 73% |
| `app/learning/genetic.py` | 71% |

### Test Structure

```
tests/
├── conftest.py           # Shared fixtures
├── test_models.py        # Domain model tests (37 tests)
├── test_strategies.py    # Strategy tests (19 tests)
├── test_simulation.py    # Engine tests (42 tests)
├── test_learning.py      # Learning system tests (29 tests)
├── test_api.py           # API endpoint tests (29 tests)
├── test_api_extended.py  # Extended API tests (23 tests)
└── test_core_extended.py # Core module tests (21 tests)
```

## Development

### Code Formatting

```bash
# Format code
black app/ tests/

# Sort imports
isort app/ tests/

# Type checking
mypy app/
```

### Adding a New Strategy

1. Create strategy class in `strategies/product_strategies.py` or `strategies/machine_strategies.py`
2. Inherit from `ProductStrategy` or `MachineStrategy`
3. Implement `select_machine()` or `select_task()` method
4. Register in the strategy registry

Example:
```python
class NewStrategy(ProductStrategy):
    code = "NEW"
    name = "New Strategy"
    description = "Description of the new strategy"

    def select_machine(
        self,
        task: Task,
        available_machines: List[Machine],
        context: SchedulingContext
    ) -> Machine:
        # Implementation
        pass
```

## Dependencies

Core:
- FastAPI 0.109.0
- Uvicorn 0.27.0
- Pydantic 2.5.3
- WebSockets 12.0

Utilities:
- NumPy 1.26.3
- python-dateutil 2.8.2

Testing:
- pytest 7.4.4
- pytest-asyncio 0.23.3
- httpx 0.26.0

Development:
- black 23.12.1
- mypy 1.8.0
