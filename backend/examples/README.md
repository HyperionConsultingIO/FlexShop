# FlexShop Examples

Example configurations and scripts for running FlexShop simulations.

## Configuration Files

### simple_simulation.json

A basic 3-machine job shop with 2 job types. Good for:
- Getting started with FlexShop
- Testing API functionality
- Quick experiments

### complex_simulation.json

A 5-machine manufacturing cell with 4 job types of varying complexity:
- Simple Part (1 operation)
- Standard Part (2 operations)
- Complex Part (3 operations)
- Premium Part (4 operations)

Good for:
- Testing learning algorithms
- Performance benchmarking
- Realistic scheduling scenarios

## Running Examples

### Prerequisites

1. Start the FlexShop backend:
   ```bash
   cd backend
   uvicorn app.main:app --reload --port 8000
   ```

2. Install httpx (for the example script):
   ```bash
   pip install httpx
   ```

### Using the Example Script

Run a simple simulation with 10 products:
```bash
python examples/run_simulation.py examples/simple_simulation.json
```

Run with more products:
```bash
python examples/run_simulation.py examples/complex_simulation.json --products 50
```

Specify maximum simulation time:
```bash
python examples/run_simulation.py examples/simple_simulation.json --max-time 500
```

### Using curl

Create a simulation:
```bash
curl -X POST http://localhost:8000/api/simulation/create \
  -H "Content-Type: application/json" \
  -d @examples/simple_simulation.json
```

Schedule products (replace `{sim_id}` with actual ID):
```bash
curl -X POST http://localhost:8000/api/simulation/{sim_id}/schedule \
  -H "Content-Type: application/json" \
  -d '{"job_ids": [1, 2, 1, 2, 1], "entry_mode": "constant", "interval": 5.0}'
```

Start simulation:
```bash
curl -X POST http://localhost:8000/api/simulation/{sim_id}/start \
  -H "Content-Type: application/json" \
  -d '{"max_time": 500}'
```

Get statistics:
```bash
curl http://localhost:8000/api/statistics/{sim_id}/summary
```

## Configuration Format

```json
{
  "name": "Simulation Name",
  "mode": "fast",           // fast, real_time, or step
  "num_machines": 3,
  "jobs": [
    {
      "id": 1,
      "name": "Job Type",
      "tasks": [
        {
          "operation_index": 0,
          "operation_type": 1,
          "compatible_machines": [1, 2],
          "processing_times": {"1": 10.0, "2": 12.0}
        }
      ]
    }
  ],
  "learning": {
    "enabled": true,
    "forgetting_factor": 0.95,
    "performance_threshold": 0.7,
    "reinforcement_signal": 0.1
  }
}
```

### Learning Parameters

| Parameter | Description | Typical Range |
|-----------|-------------|---------------|
| `forgetting_factor` | How much weight decays toward uniform | 0.9 - 0.99 |
| `performance_threshold` | Minimum performance for positive reward | 0.5 - 0.8 |
| `reinforcement_signal` | Strength of weight updates | 0.05 - 0.2 |
| `mutation_rate` | Genetic variation rate | 0.01 - 0.1 |
