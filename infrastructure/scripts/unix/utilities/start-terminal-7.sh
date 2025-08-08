#!/bin/bash

# Terminal 7 Launcher - AI/ML Systems & Model Operations
# This script starts Terminal 7 with all AI/ML agents and monitoring systems

# Make scripts executable
chmod +x "/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp/scripts/terminal-7-aiml-setup.sh"
chmod +x "/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp/scripts/agents/ai-ml-engineer.py"
chmod +x "/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp/scripts/agents/video-processor.py"
chmod +x "/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp/scripts/agents/model-selection-optimizer.py"

echo "🚀 Starting Auriel AI Terminal 7 - AI/ML Systems & Model Operations"
echo "=============================================================================="

# Set up environment
export PYTHONPATH="/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp:$PYTHONPATH"
export TERMINAL_ID="terminal-7"
export LOG_FILE="/tmp/auriel-ai-status-aiml.log"

# Clear previous logs
> "$LOG_FILE"

# Start the main terminal setup
exec "/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp/scripts/terminal-7-aiml-setup.sh"