#!/bin/bash
# Executive Assistant Launcher Script

cd "/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp/.claude/agents/executive-assistant"

# Check if we should launch with terminals
if [ "$1" = "--with-terminals" ]; then
    echo "🚀 Launching Executive Assistant with terminal workers..."
    /opt/homebrew/opt/python@3.13/bin/python3.13 launch.py --terminals --mode interactive
else
    echo "🚀 Launching Executive Assistant..."
    /opt/homebrew/opt/python@3.13/bin/python3.13 launch.py --mode interactive
fi
