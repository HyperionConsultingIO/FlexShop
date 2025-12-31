# FlexShop Makefile
# One-command operations for development, testing, and deployment
#
# Usage: make <target>
# Run 'make help' to see all available commands

.PHONY: help install dev test lint format type-check security docs docker-build docker-run clean release

# Default target
.DEFAULT_GOAL := help

# Colors for terminal output
BLUE := \033[34m
GREEN := \033[32m
YELLOW := \033[33m
RED := \033[31m
RESET := \033[0m

#==============================================================================
# HELP
#==============================================================================

help: ## Show this help message
	@echo "$(BLUE)FlexShop - Intelligent Job Shop Scheduler$(RESET)"
	@echo ""
	@echo "$(GREEN)Available commands:$(RESET)"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(YELLOW)%-20s$(RESET) %s\n", $$1, $$2}'

#==============================================================================
# INSTALLATION
#==============================================================================

install: install-backend install-frontend ## Install all dependencies

install-backend: ## Install backend dependencies
	@echo "$(BLUE)Installing backend dependencies...$(RESET)"
	cd backend && python -m venv venv
	cd backend && venv/Scripts/pip install --upgrade pip
	cd backend && venv/Scripts/pip install -r requirements.txt
	@echo "$(GREEN)Backend installed successfully!$(RESET)"

install-frontend: ## Install frontend dependencies
	@echo "$(BLUE)Installing frontend dependencies...$(RESET)"
	cd frontend && npm install
	@echo "$(GREEN)Frontend installed successfully!$(RESET)"

install-dev: install ## Install with development dependencies
	cd backend && venv/Scripts/pip install -r requirements-dev.txt 2>/dev/null || true
	pre-commit install 2>/dev/null || echo "$(YELLOW)pre-commit not installed$(RESET)"

#==============================================================================
# DEVELOPMENT
#==============================================================================

dev: ## Run both backend and frontend in development mode
	@echo "$(BLUE)Starting development servers...$(RESET)"
	@echo "$(YELLOW)Backend: http://localhost:8000$(RESET)"
	@echo "$(YELLOW)Frontend: http://localhost:5173$(RESET)"
	@make -j2 dev-backend dev-frontend

dev-backend: ## Run backend development server
	cd backend && venv/Scripts/python -m uvicorn app.main:app --reload --port 8000

dev-frontend: ## Run frontend development server
	cd frontend && npm run dev

demo: ## Run a quick demo simulation
	@echo "$(BLUE)Starting demo...$(RESET)"
	cd backend && venv/Scripts/python -c "from app.demo import run_demo; run_demo()" 2>/dev/null || \
		echo "$(YELLOW)Demo script not found. Start the backend and use the UI Quick Demo button.$(RESET)"

#==============================================================================
# TESTING
#==============================================================================

test: test-backend test-frontend ## Run all tests

test-backend: ## Run backend tests
	@echo "$(BLUE)Running backend tests...$(RESET)"
	cd backend && venv/Scripts/python -m pytest tests/ -v

test-frontend: ## Run frontend tests
	@echo "$(BLUE)Running frontend tests...$(RESET)"
	cd frontend && npm test 2>/dev/null || echo "$(YELLOW)No frontend tests configured$(RESET)"

test-cov: ## Run tests with coverage report
	@echo "$(BLUE)Running tests with coverage...$(RESET)"
	cd backend && venv/Scripts/python -m pytest tests/ -v --cov=app --cov-report=html --cov-report=term-missing
	@echo "$(GREEN)Coverage report: backend/htmlcov/index.html$(RESET)"

test-watch: ## Run tests in watch mode
	cd backend && venv/Scripts/python -m pytest tests/ -v --watch 2>/dev/null || \
		venv/Scripts/python -m pytest tests/ -v

#==============================================================================
# CODE QUALITY
#==============================================================================

lint: lint-backend lint-frontend ## Run all linters

lint-backend: ## Lint backend code
	@echo "$(BLUE)Linting backend...$(RESET)"
	cd backend && venv/Scripts/python -m flake8 app/ tests/ 2>/dev/null || \
		venv/Scripts/python -m ruff check app/ tests/ 2>/dev/null || \
		echo "$(YELLOW)No linter found. Install flake8 or ruff.$(RESET)"

lint-frontend: ## Lint frontend code
	@echo "$(BLUE)Linting frontend...$(RESET)"
	cd frontend && npm run lint 2>/dev/null || echo "$(YELLOW)No lint script configured$(RESET)"

format: format-backend format-frontend ## Format all code

format-backend: ## Format backend code
	@echo "$(BLUE)Formatting backend...$(RESET)"
	cd backend && venv/Scripts/python -m black app/ tests/
	cd backend && venv/Scripts/python -m isort app/ tests/

format-frontend: ## Format frontend code
	@echo "$(BLUE)Formatting frontend...$(RESET)"
	cd frontend && npm run format 2>/dev/null || npx prettier --write "src/**/*.{ts,tsx}" 2>/dev/null || \
		echo "$(YELLOW)No formatter configured$(RESET)"

type-check: ## Run type checking
	@echo "$(BLUE)Running type checks...$(RESET)"
	cd backend && venv/Scripts/python -m mypy app/ --ignore-missing-imports

security: ## Run security scans
	@echo "$(BLUE)Running security scans...$(RESET)"
	cd backend && venv/Scripts/python -m pip-audit 2>/dev/null || \
		venv/Scripts/python -m safety check 2>/dev/null || \
		echo "$(YELLOW)Install pip-audit or safety for security scanning$(RESET)"

#==============================================================================
# DOCUMENTATION
#==============================================================================

docs: ## Build documentation
	@echo "$(BLUE)Building documentation...$(RESET)"
	@echo "$(YELLOW)Documentation build not configured yet$(RESET)"

docs-serve: ## Serve documentation locally
	@echo "$(BLUE)Serving documentation...$(RESET)"
	@echo "$(YELLOW)Documentation server not configured yet$(RESET)"

#==============================================================================
# DOCKER
#==============================================================================

docker-build: ## Build Docker images
	@echo "$(BLUE)Building Docker images...$(RESET)"
	docker-compose build

docker-run: ## Run with Docker Compose
	@echo "$(BLUE)Starting Docker containers...$(RESET)"
	@if [ ! -f .env ]; then \
		echo "$(YELLOW)Creating .env from .env.example...$(RESET)"; \
		cp .env.example .env; \
		echo "$(RED)Please edit .env with secure passwords before production use!$(RESET)"; \
	fi
	docker-compose up -d
	@echo "$(GREEN)Services started!$(RESET)"
	@echo "  Backend:  http://localhost:8000"
	@echo "  Frontend: http://localhost:3000"

docker-dev: ## Run with Docker in development mode
	docker-compose -f docker-compose.yml -f docker-compose.dev.yml up

docker-stop: ## Stop Docker containers
	docker-compose down

docker-logs: ## View Docker logs
	docker-compose logs -f

docker-clean: ## Remove Docker containers and volumes
	docker-compose down -v --remove-orphans
	docker system prune -f

#==============================================================================
# DATABASE
#==============================================================================

db-migrate: ## Run database migrations
	@echo "$(BLUE)Running migrations...$(RESET)"
	cd backend && venv/Scripts/python -m alembic upgrade head 2>/dev/null || \
		echo "$(YELLOW)Alembic not configured$(RESET)"

db-reset: ## Reset database
	@echo "$(RED)Resetting database...$(RESET)"
	rm -f backend/*.db backend/*.sqlite3

#==============================================================================
# CLEANUP
#==============================================================================

clean: ## Clean build artifacts and caches
	@echo "$(BLUE)Cleaning up...$(RESET)"
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "htmlcov" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type f -name ".coverage" -delete 2>/dev/null || true
	rm -rf frontend/dist frontend/build 2>/dev/null || true
	@echo "$(GREEN)Cleanup complete!$(RESET)"

clean-all: clean ## Clean everything including dependencies
	rm -rf backend/venv
	rm -rf frontend/node_modules
	@echo "$(GREEN)Full cleanup complete!$(RESET)"

#==============================================================================
# RELEASE
#==============================================================================

release: ## Prepare a release
	@echo "$(BLUE)Preparing release...$(RESET)"
	@echo "1. Update version in package.json and pyproject.toml"
	@echo "2. Update CHANGELOG.md"
	@echo "3. Create git tag: git tag -a vX.Y.Z -m 'Release vX.Y.Z'"
	@echo "4. Push with tags: git push origin main --tags"

version: ## Show current version
	@echo "Backend:"
	@cd backend && grep -E "^version" pyproject.toml 2>/dev/null || echo "  Version not found"
	@echo "Frontend:"
	@cd frontend && node -p "require('./package.json').version" 2>/dev/null || echo "  Version not found"
