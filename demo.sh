#!/bin/bash
# FlexShop Demo Script
# One-command demonstration of the intelligent job shop scheduler

set -e

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${BLUE}"
echo "================================================"
echo "  FlexShop - Intelligent Job Shop Scheduler"
echo "  Based on PhD thesis by Salah Ben Hedi Bousbia"
echo "================================================"
echo -e "${NC}"

# Check if Docker is available
if command -v docker &> /dev/null && command -v docker-compose &> /dev/null; then
    echo -e "${GREEN}✓${NC} Docker detected - using containerized demo"
    echo ""
    docker-compose -f docker-compose.demo.yml up --build
else
    # Fall back to local Python execution
    echo -e "${YELLOW}!${NC} Docker not found - using local Python"
    echo ""

    # Check Python version
    if ! command -v python3 &> /dev/null; then
        echo "Error: Python 3 is required"
        exit 1
    fi

    PYTHON_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
    echo -e "${GREEN}✓${NC} Python ${PYTHON_VERSION} detected"

    # Navigate to backend
    cd "$(dirname "$0")/backend"

    # Create virtual environment if not exists
    if [ ! -d "venv" ]; then
        echo "Creating virtual environment..."
        python3 -m venv venv
    fi

    # Activate virtual environment
    source venv/bin/activate

    # Install dependencies
    echo "Installing dependencies..."
    pip install -q -e .

    # Run demo
    echo ""
    echo -e "${GREEN}Starting FlexShop Demo...${NC}"
    echo ""

    cd ..
    python -m flexshop.cli demo --config configs/demo.yaml
fi
