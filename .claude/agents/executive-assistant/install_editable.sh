#!/bin/bash
# Install Executive Assistant in editable mode

echo "Installing Executive Assistant in editable mode..."

cd "/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp/.claude/agents/executive-assistant"

# Create virtual environment if needed
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install in editable mode
pip install -e .

# Install additional dependencies from main requirements.txt
if [ -f "/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp/requirements.txt" ]; then
    echo "Installing main project requirements..."
    pip install -r "/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp/requirements.txt"
fi

echo "✅ Installation complete!"
echo ""
echo "To use the virtual environment:"
echo "  cd /Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp/.claude/agents/executive-assistant"
echo "  source venv/bin/activate"
echo "  python launch.py --mode interactive"
