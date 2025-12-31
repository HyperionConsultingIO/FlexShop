# FlexShop - Getting Started Guide

A complete guide to setting up and running the FlexShop Job Shop Scheduling System.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Installation](#installation)
3. [Running the Application](#running-the-application)
4. [Creating Your First Simulation](#creating-your-first-simulation)
5. [Understanding the Interface](#understanding-the-interface)
6. [Configuration Options](#configuration-options)
7. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### Required Software

| Software | Version | Purpose |
|----------|---------|---------|
| Python | 3.11+ | Backend runtime |
| Node.js | 18+ | Frontend runtime |
| npm | 9+ | Package management |

### Verify Installation

```bash
# Check Python version
python --version  # Should show 3.11 or higher

# Check Node.js version
node --version    # Should show 18 or higher

# Check npm version
npm --version     # Should show 9 or higher
```

---

## Installation

### Step 1: Clone or Download the Project

```bash
cd C:\Users\mcher\Claude\PFE
```

### Step 2: Set Up the Backend

Open a terminal in the project directory:

```bash
# Navigate to backend folder
cd backend

# Create Python virtual environment
python -m venv venv

# Activate virtual environment (Windows)
venv\Scripts\activate

# Activate virtual environment (Linux/Mac)
# source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Step 3: Set Up the Frontend

Open another terminal:

```bash
# Navigate to frontend folder
cd frontend

# Install Node.js dependencies
npm install
```

---

## Running the Application

### Start the Backend Server

Terminal 1 (Backend):
```bash
cd backend
venv\Scripts\activate
uvicorn app.main:app --reload --port 8000
```

You should see:
```
INFO:     Uvicorn running on http://127.0.0.1:8000
INFO:     Application startup complete.
```

### Start the Frontend Server

Terminal 2 (Frontend):
```bash
cd frontend
npm run dev
```

You should see:
```
VITE ready in XXX ms
  ➜  Local:   http://localhost:3000/
```

### Access the Application

| Service | URL | Description |
|---------|-----|-------------|
| Frontend | http://localhost:3000 | Main application UI |
| API Docs | http://localhost:8000/docs | Interactive API documentation |
| API Info | http://localhost:8000/api/info | API version and strategies |

---

## Creating Your First Simulation

### Step 1: Open the Configuration Page

1. Open http://localhost:3000 in your browser
2. Click on **Configuration** in the navigation

### Step 2: Create a New Simulation

Fill in the basic settings:

- **Name**: `My First Simulation`
- **Mode**: `Fast` (runs as quickly as possible)
- **Number of Machines**: `3`

### Step 3: Define Job Types

Add a job with multiple tasks:

```
Job: Assembly Job
├── Task 1: Compatible with Machine 1, 2 (Times: 5.0, 7.0)
├── Task 2: Compatible with Machine 2, 3 (Times: 4.0, 6.0)
└── Task 3: Compatible with Machine 1, 3 (Times: 8.0, 5.0)
```

### Step 4: Configure Learning (Optional)

Enable adaptive learning with these parameters:

| Parameter | Symbol | Default | Description |
|-----------|--------|---------|-------------|
| Forgetting Factor | λ | 0.9 | How quickly old decisions decay |
| Performance Threshold | θ | 0.7 | When to reinforce a strategy |
| Reinforcement Signal | σ | 0.1 | Strength of learning updates |
| Mutation Rate | μ | 0.05 | Genetic variation probability |

### Step 5: Create and Run

1. Click **Create Simulation**
2. Go to **Simulation** page
3. Click **Schedule Products** to add products
4. Click **Start** to begin simulation

---

## Understanding the Interface

### Dashboard (`/`)

Overview of the system showing:
- System status and health
- Active simulations list
- Available scheduling strategies

### Configuration (`/configuration`)

Set up simulations:
- Basic parameters (name, mode, machines)
- Job type definitions
- Learning parameters
- Product scheduling options

### Simulation (`/simulation`)

Live simulation control:
- **Controls**: Start, Pause, Resume, Stop, Step
- **Machine Panel**: Real-time machine status
- **Product Tracker**: Product progress
- **Gantt Chart**: Visual timeline

### Statistics (`/statistics`)

Performance analytics:
- Summary metrics (makespan, throughput, utilization)
- Learning curves (strategy weight evolution)
- Strategy comparison charts
- Machine utilization breakdown

### Journal (`/journal`)

Event history:
- Live event stream
- Filterable event log
- Event details and timestamps

---

## Configuration Options

### Simulation Modes

| Mode | Description | Use Case |
|------|-------------|----------|
| **Fast** | Runs at maximum speed | Testing, batch processing |
| **Real-time** | Runs with visual delays | Demonstration, education |
| **Step** | Manual step-by-step | Debugging, analysis |

### Product Entry Modes

| Mode | Description |
|------|-------------|
| One-by-One | Manual single product entry |
| Batch | Enter N products at once |
| Constant | Continuous arrival with fixed interval |
| Random | Poisson arrival process |

### Scheduling Strategies

**Product Strategies** (How products choose machines):

| Code | Name | Description |
|------|------|-------------|
| SPT | Shortest Processing Time | Minimize processing time |
| LPT | Longest Processing Time | Maximize processing time |
| FIFO | First In First Out | First available machine |
| SQS | Shortest Queue Size | Minimize waiting |
| LQS | Longest Queue Size | Load balancing |
| SWT | Shortest Waiting Time | Minimize expected wait |
| LWT | Longest Waiting Time | Distribute load |
| MCT | Minimum Completion Time | Earliest finish |
| RND | Random | Random selection |

**Machine Strategies** (How machines choose tasks):

| Code | Name | Description |
|------|------|-------------|
| FIFO | First Come First Serve | Process in order |
| SPT | Shortest Processing Time | Shortest task first |
| LPT | Longest Processing Time | Longest task first |
| EDD | Earliest Due Date | Urgent tasks first |
| PRIORITY | Priority Based | By priority level |
| SLACK | Minimum Slack | Least slack time first |
| CR | Critical Ratio | By critical ratio |
| LW | Least Work | Least remaining work |
| RND | Random | Random selection |

---

## API Quick Reference

### Simulation Control

```bash
# Create simulation
curl -X POST http://localhost:8000/api/simulation/create \
  -H "Content-Type: application/json" \
  -d '{"name": "Test", "num_machines": 3}'

# Start simulation
curl -X POST http://localhost:8000/api/simulation/{id}/start

# Get current state
curl http://localhost:8000/api/simulation/{id}

# Pause/Resume/Stop
curl -X POST http://localhost:8000/api/simulation/{id}/pause
curl -X POST http://localhost:8000/api/simulation/{id}/resume
curl -X POST http://localhost:8000/api/simulation/{id}/stop
```

### Statistics

```bash
# Get summary
curl http://localhost:8000/api/statistics/{id}/summary

# Get machine stats
curl http://localhost:8000/api/statistics/{id}/machines

# Get learning curve
curl http://localhost:8000/api/statistics/{id}/learning-curve
```

---

## Troubleshooting

### Backend Won't Start

**Error**: `ModuleNotFoundError`
```bash
# Solution: Ensure virtual environment is activated
venv\Scripts\activate
pip install -r requirements.txt
```

**Error**: `Address already in use`
```bash
# Solution: Use a different port
uvicorn app.main:app --reload --port 8001
```

### Frontend Won't Start

**Error**: `npm install fails`
```bash
# Solution: Clear cache and reinstall
rm -rf node_modules package-lock.json
npm install
```

**Error**: `Cannot connect to backend`
- Ensure backend is running on port 8000
- Check vite.config.ts proxy settings

### Simulation Errors

**Error**: `Simulation not found`
- The simulation may have been deleted or expired
- Create a new simulation

**Error**: `Cannot schedule while running`
- Pause the simulation first
- Then schedule new products

### Common Issues

| Issue | Solution |
|-------|----------|
| Frontend shows blank page | Clear browser cache, check console for errors |
| API returns 500 error | Check backend terminal for stack trace |
| WebSocket disconnects | Ensure backend is running, refresh page |
| Gantt chart empty | Run simulation first, wait for tasks to complete |

---

## Performance Metrics

The system tracks these key indicators:

| Metric | Description | Formula |
|--------|-------------|---------|
| **Makespan** | Total completion time | Last task end - First task start |
| **Flow Time** | Time in system | Exit time - Entry time |
| **Tardiness** | Delay beyond due date | max(0, Completion - DueDate) |
| **Throughput** | Products per time unit | Completed / Time |
| **Utilization** | Machine busy percentage | Busy time / Total time |

---

## Learning System

The adaptive learning system improves scheduling over time:

1. **Strategy Selection**: Products choose strategies based on learned weights
2. **Performance Evaluation**: Each decision is scored against expected performance
3. **Weight Update**: Good decisions reinforce strategy weights
4. **Forgetting**: Old decisions gradually decay
5. **Genetic Operations**: Mutation and crossover introduce variation

### Observing Learning

1. Run a simulation with learning enabled
2. Watch the Statistics page
3. Observe strategy weights changing over time
4. Compare early vs. late performance metrics

---

## Next Steps

1. **Experiment with strategies**: Try different combinations
2. **Adjust learning parameters**: See how they affect adaptation
3. **Add perturbations**: Trigger machine breakdowns
4. **Analyze results**: Export statistics for deeper analysis

For more details, see the full [README.md](README.md) or the [API Documentation](http://localhost:8000/docs).
