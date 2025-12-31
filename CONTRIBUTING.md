# Contributing to FlexShop

First off, thank you for considering contributing to FlexShop! It's people like you that make FlexShop such a great tool for the scheduling and optimization community.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [How Can I Contribute?](#how-can-i-contribute)
- [Development Process](#development-process)
- [Style Guidelines](#style-guidelines)
- [Commit Messages](#commit-messages)
- [Pull Request Process](#pull-request-process)

## Code of Conduct

This project and everyone participating in it is governed by our [Code of Conduct](CODE_OF_CONDUCT.md). By participating, you are expected to uphold this code. Please report unacceptable behavior to the maintainers.

## Getting Started

### Prerequisites

- Python 3.12+
- Node.js 20+
- Git
- Docker (optional, for containerized development)

### Setting Up Your Development Environment

1. **Fork the repository** on GitHub

2. **Clone your fork**
   ```bash
   git clone https://github.com/YOUR_USERNAME/FlexShop.git
   cd FlexShop
   ```

3. **Add upstream remote**
   ```bash
   git remote add upstream https://github.com/ORIGINAL_OWNER/FlexShop.git
   ```

4. **Install dependencies**
   ```bash
   make install-dev
   ```

5. **Set up pre-commit hooks**
   ```bash
   pip install pre-commit
   pre-commit install
   ```

6. **Run the tests** to make sure everything works
   ```bash
   make test
   ```

## How Can I Contribute?

### Reporting Bugs

Before creating bug reports, please check existing issues to avoid duplicates.

**When creating a bug report, include:**

- A clear, descriptive title
- Steps to reproduce the issue
- Expected behavior vs actual behavior
- Screenshots (if applicable)
- Environment details (OS, Python version, browser, etc.)
- Relevant logs or error messages

Use our [bug report template](.github/ISSUE_TEMPLATE/bug_report.md).

### Suggesting Enhancements

Enhancement suggestions are welcome! Please provide:

- A clear, descriptive title
- Detailed description of the proposed feature
- Use cases and benefits
- Possible implementation approach (if you have ideas)

Use our [feature request template](.github/ISSUE_TEMPLATE/feature_request.md).

### Your First Code Contribution

Looking for a good first issue? Check out issues labeled:

- `good first issue` - Simple issues for newcomers
- `help wanted` - Issues where we need community help
- `documentation` - Documentation improvements

### Pull Requests

1. **Create a branch** from `main`
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make your changes** following our style guidelines

3. **Write or update tests** for your changes

4. **Run the test suite**
   ```bash
   make test
   make lint
   make type-check
   ```

5. **Commit your changes** using conventional commits

6. **Push to your fork** and open a Pull Request

## Development Process

### Project Structure

```
FlexShop/
├── backend/           # Python FastAPI backend
│   ├── app/
│   │   ├── api/       # API endpoints
│   │   ├── models/    # Domain models
│   │   ├── strategies/# Scheduling strategies
│   │   ├── learning/  # ML algorithms
│   │   └── simulation/# Simulation engine
│   └── tests/         # Backend tests
├── frontend/          # React TypeScript frontend
│   └── src/
│       ├── components/
│       ├── pages/
│       ├── services/
│       └── store/
├── docs/              # Documentation
└── configs/           # Configuration files
```

### Running Tests

```bash
# All tests
make test

# Backend only
make test-backend

# With coverage
make test-cov

# Specific test file
cd backend && pytest tests/test_strategies.py -v
```

### Code Formatting

```bash
# Format all code
make format

# Check linting
make lint

# Type checking
make type-check
```

## Style Guidelines

### Python (Backend)

- Follow [PEP 8](https://pep8.org/)
- Use [Black](https://black.readthedocs.io/) for formatting
- Use [isort](https://pycqa.github.io/isort/) for import sorting
- Type hints are required for all public functions
- Docstrings required for modules, classes, and public functions

**Example:**
```python
def calculate_makespan(products: list[Product], machines: list[Machine]) -> float:
    """
    Calculate the makespan for a set of completed products.

    Args:
        products: List of completed products
        machines: List of machines used

    Returns:
        The makespan (total completion time)

    Raises:
        ValueError: If no products are provided
    """
    if not products:
        raise ValueError("At least one product required")
    return max(p.exit_time for p in products if p.exit_time)
```

### TypeScript (Frontend)

- Follow the existing ESLint configuration
- Use TypeScript strict mode
- Prefer functional components with hooks
- Use meaningful variable and function names

### Documentation

- Use Markdown for all documentation
- Include code examples where helpful
- Keep language clear and concise
- Update relevant docs when changing functionality

## Commit Messages

We follow [Conventional Commits](https://www.conventionalcommits.org/):

```
<type>(<scope>): <description>

[optional body]

[optional footer(s)]
```

**Types:**
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting, etc.)
- `refactor`: Code refactoring
- `perf`: Performance improvements
- `test`: Adding or updating tests
- `chore`: Maintenance tasks

**Examples:**
```
feat(learning): add adaptive mutation rate for genetic algorithm
fix(simulation): correct event ordering in parallel machine scenario
docs(readme): add troubleshooting section
test(strategies): add edge case tests for EDD strategy
```

## Pull Request Process

1. **Update documentation** if you're changing functionality

2. **Add tests** for new features or bug fixes

3. **Ensure CI passes** - all tests, linting, and type checks must pass

4. **Request review** from maintainers

5. **Address feedback** promptly and professionally

6. **Squash commits** if requested before merging

### PR Title Format

Follow the same format as commit messages:
```
feat(scope): Brief description of changes
```

### PR Description Template

Your PR description should include:
- What changes were made and why
- How to test the changes
- Screenshots (for UI changes)
- Related issue numbers

## Recognition

Contributors are recognized in our:
- README.md contributors section
- Release notes
- GitHub contributors page

Thank you for contributing to FlexShop!
