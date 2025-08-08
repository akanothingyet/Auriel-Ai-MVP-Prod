#!/bin/bash
# Development environment setup script

set -e

echo "🚀 Setting up Auriel AI development environment..."

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check if we're on macOS
if [[ "$OSTYPE" != "darwin"* ]]; then
    echo -e "${RED}This script is designed for macOS. Please use the appropriate script for your OS.${NC}"
    exit 1
fi

# Check if Homebrew is installed
if ! command -v brew &> /dev/null; then
    echo -e "${YELLOW}Installing Homebrew...${NC}"
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
fi

# Check if pyenv is installed
if ! command -v pyenv &> /dev/null; then
    echo -e "${YELLOW}Installing pyenv...${NC}"
    brew install pyenv
    echo 'export PYENV_ROOT="$HOME/.pyenv"' >> ~/.zshrc
    echo 'command -v pyenv >/dev/null || export PATH="$PYENV_ROOT/bin:$PATH"' >> ~/.zshrc
    echo 'eval "$(pyenv init -)"' >> ~/.zshrc
fi

# Install Python 3.12.11
echo -e "${YELLOW}Installing Python 3.12.11...${NC}"
pyenv install -s 3.12.11
pyenv local 3.12.11

# Create virtual environment
echo -e "${YELLOW}Creating virtual environment...${NC}"
python -m venv venv

# Activate virtual environment
source venv/bin/activate

# Upgrade pip
echo -e "${YELLOW}Upgrading pip...${NC}"
pip install --upgrade pip

# Install dependencies
echo -e "${YELLOW}Installing Python dependencies...${NC}"
pip install -r requirements-dev.txt

# Install Redis
if ! command -v redis-server &> /dev/null; then
    echo -e "${YELLOW}Installing Redis...${NC}"
    brew install redis
    brew services start redis
else
    echo -e "${GREEN}Redis already installed${NC}"
fi

# Create necessary directories
echo -e "${YELLOW}Creating project directories...${NC}"
mkdir -p data data/logs data/processing/temp data/processing/output data/databases/sqlite/main data/databases/sqlite/security data/databases/sqlite/deployment

# Initialize pre-commit hooks
echo -e "${YELLOW}Setting up pre-commit hooks...${NC}"
pre-commit install

# Run initial tests
echo -e "${YELLOW}Running environment tests...${NC}"
python test_setup.py

echo -e "${GREEN}✅ Development environment setup complete!${NC}"
echo -e "${GREEN}Activate the virtual environment with: source venv/bin/activate${NC}"