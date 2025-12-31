# Contributing to FlexShop

Thank you for your interest in contributing to FlexShop! This document provides guidelines and instructions for contributing.

## Getting Started

### Prerequisites

- Python 3.11 or higher
- Git
- A GitHub account

### Development Setup

1. **Fork the repository** on GitHub

2. **Clone your fork:**
   ```bash
   git clone https://github.com/YOUR_USERNAME/FlexShop.git
   cd FlexShop/backend
   ```

3. **Create a virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

4. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   pip install -r requirements-dev.txt  # If available
   ```

5. **Run tests to verify setup:**
   ```bash
   pytest tests/ -v
   ```

## Development Workflow

### Branch Naming

Use descriptive branch names:
- `feature/add-new-strategy` - New features
- `fix/machine-queue-bug` - Bug fixes
- `docs/update-api-reference` - Documentation
- `refactor/optimize-event-queue` - Code improvements

### Making Changes

1. **Create a branch:**
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make your changes** following the code style guidelines

3. **Write or update tests** for your changes

4. **Run the test suite:**
   ```bash
   pytest tests/ -v --cov=app
   ```

5. **Commit your changes:**
   ```bash
   git commit -m "feat: add new scheduling strategy"
   ```

### Commit Message Format

Follow conventional commits:

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

**Types:**
- `feat` - New feature
- `fix` - Bug fix
- `docs` - Documentation only
- `style` - Formatting, missing semicolons, etc.
- `refactor` - Code change that neither fixes a bug nor adds a feature
- `test` - Adding missing tests
- `chore` - Maintenance tasks

**Examples:**
```
feat(strategies): add critical ratio machine strategy
fix(simulation): correct event queue ordering for same-time events
docs(api): update configuration endpoint documentation
test(learning): add reinforcement learner edge case tests
```

## Code Style Guidelines

### Python Style

- Follow PEP 8
- Use type hints for function signatures
- Maximum line length: 100 characters
- Use docstrings for public functions and classes

```python
def calculate_performance(
    actual_time: float,
    expected_time: float,
    threshold: float = 0.7
) -> float:
    """
    Calculate performance score based on time comparison.

    Args:
        actual_time: The actual completion time.
        expected_time: The expected/target time.
        threshold: Minimum acceptable performance (default 0.7).

    Returns:
        Performance score between 0.0 and 1.0.
    """
    if expected_time <= 0:
        return 0.0
    return min(1.0, expected_time / actual_time)
```

### Formatting Tools

```bash
# Format code
black app/ tests/

# Sort imports
isort app/ tests/

# Type checking
mypy app/
```

## Adding New Features

### Adding a New Strategy

1. **Choose the strategy type:**
   - Product strategy (machine selection) → `app/strategies/product_strategies.py`
   - Machine strategy (task selection) → `app/strategies/machine_strategies.py`

2. **Create the strategy class:**

   ```python
   class MyNewStrategy(ProductStrategy):
       """Description of what this strategy does."""

       code = "MNS"  # Unique 3-letter code
       name = "My New Strategy"
       description = "Detailed description of the strategy logic"

       def select_machine(
           self,
           task: Task,
           available_machines: List[Machine],
           context: SchedulingContext
       ) -> Machine:
           # Your implementation here
           scores = []
           for machine in available_machines:
               score = self.calculate_score(task, machine, context)
               scores.append((machine, score))

           # Return machine with best score
           return max(scores, key=lambda x: x[1])[0]

       def calculate_score(
           self,
           task: Task,
           machine: Machine,
           context: SchedulingContext
       ) -> float:
           # Your scoring logic here
           return 0.0
   ```

3. **Register the strategy:**

   ```python
   PRODUCT_STRATEGIES["MNS"] = MyNewStrategy
   ```

4. **Add tests:**

   ```python
   def test_my_new_strategy_selects_correctly(self):
       strategy = MyNewStrategy()
       # Test implementation
   ```

### Adding a New API Endpoint

1. **Choose the appropriate router:**
   - Simulation lifecycle → `app/api/simulation.py`
   - Configuration → `app/api/configuration.py`
   - Statistics/metrics → `app/api/statistics.py`

2. **Create the endpoint:**

   ```python
   @router.get("/{simulation_id}/my-endpoint")
   async def my_endpoint(simulation_id: str):
       """Endpoint description."""
       engine = _simulations.get(simulation_id)
       if engine is None:
           raise HTTPException(status_code=404, detail="Simulation not found")

       return {"data": "your data"}
   ```

3. **Add tests in `tests/test_api.py`**

## Testing Guidelines

### Test Structure

```python
class TestMyFeature:
    """Tests for my feature."""

    def test_basic_functionality(self):
        """Test the happy path."""
        # Arrange
        # Act
        # Assert

    def test_edge_case(self):
        """Test edge case handling."""
        pass

    def test_error_handling(self):
        """Test error conditions."""
        pass
```

### Running Tests

```bash
# All tests
pytest tests/ -v

# Specific test file
pytest tests/test_strategies.py -v

# Specific test class
pytest tests/test_strategies.py::TestProductStrategies -v

# With coverage
pytest tests/ --cov=app --cov-report=term-missing

# Stop on first failure
pytest tests/ -x
```

### Coverage Requirements

- New code should have tests
- Aim for 80%+ coverage on new features
- Critical paths (strategies, engine) should have thorough testing

## Pull Request Process

1. **Ensure all tests pass**

2. **Update documentation** if needed

3. **Create pull request** with:
   - Clear title describing the change
   - Description of what and why
   - Link to related issue (if any)

4. **PR Template:**

   ```markdown
   ## Summary
   Brief description of changes.

   ## Type of Change
   - [ ] Bug fix
   - [ ] New feature
   - [ ] Documentation update
   - [ ] Refactoring

   ## Testing
   - [ ] Tests pass locally
   - [ ] New tests added for changes
   - [ ] Coverage maintained or improved

   ## Checklist
   - [ ] Code follows style guidelines
   - [ ] Self-reviewed the code
   - [ ] Documentation updated
   ```

## Getting Help

- **Questions:** Open a GitHub Discussion
- **Bug Reports:** Open a GitHub Issue with reproduction steps
- **Feature Requests:** Open a GitHub Issue with use case description

## Code of Conduct

- Be respectful and inclusive
- Focus on constructive feedback
- Help others learn and grow

Thank you for contributing to FlexShop!
