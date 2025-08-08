#!/bin/bash
# Run all tests with coverage

set -e

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${YELLOW}Running Auriel AI test suite...${NC}"

# Activate virtual environment
source venv/bin/activate

# Run linting
echo -e "${YELLOW}Running code quality checks...${NC}"
echo "- Black formatter check"
black --check src/python || (echo -e "${RED}Black check failed. Run 'black src/python' to fix.${NC}" && exit 1)

echo "- isort import check"
isort --check-only src/python || (echo -e "${RED}isort check failed. Run 'isort src/python' to fix.${NC}" && exit 1)

echo "- Flake8 linting"
flake8 src/python

echo "- MyPy type checking"
mypy src/python

# Run tests with coverage
echo -e "${YELLOW}Running tests with coverage...${NC}"
pytest -v --cov=src/python --cov-report=html --cov-report=term

echo -e "${GREEN}✅ All tests passed!${NC}"
echo -e "${GREEN}Coverage report available at: htmlcov/index.html${NC}"