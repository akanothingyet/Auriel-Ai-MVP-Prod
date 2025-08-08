#!/bin/bash
# AI Orchestrator Startup Script with Automatic AI Systems Initialization
# This script ensures all 52 AI systems are initialized when the container starts

set -e

echo "[AI-ORCHESTRATOR] Starting AI Orchestrator with automatic initialization..."

# Function to initialize AI systems
initialize_ai_systems() {
    echo "[AI-ORCHESTRATOR] Initializing AI systems..."
    
    # Wait a moment for the service to be ready
    sleep 5
    
    # Run the initialization script
    python /app/initialize_enhanced_systems.py
    
    if [ $? -eq 0 ]; then
        echo "[AI-ORCHESTRATOR] ✓ AI systems initialized successfully!"
        return 0
    else
        echo "[AI-ORCHESTRATOR] ✗ AI systems initialization failed!"
        return 1
    fi
}

# Function to check if systems are already initialized
check_initialized() {
    if [ -f "/app/ai_systems_status.json" ]; then
        # Check if the file indicates successful initialization
        initialized=$(python -c "import json; data=json.load(open('/app/ai_systems_status.json')); print(data.get('initialized', False))")
        if [ "$initialized" = "True" ]; then
            echo "[AI-ORCHESTRATOR] AI systems already initialized from previous run"
            return 0
        fi
    fi
    return 1
}

# Start the main service in the background
echo "[AI-ORCHESTRATOR] Starting main service..."
python /app/main.py &
MAIN_PID=$!

# Check if systems need initialization
if ! check_initialized; then
    # Initialize AI systems
    initialize_ai_systems
    
    # Retry if first attempt fails
    if [ $? -ne 0 ]; then
        echo "[AI-ORCHESTRATOR] Retrying initialization in 10 seconds..."
        sleep 10
        initialize_ai_systems
    fi
else
    echo "[AI-ORCHESTRATOR] Skipping initialization - systems already initialized"
fi

# Keep the script running and forward signals to the main process
trap "kill -TERM $MAIN_PID" TERM INT

echo "[AI-ORCHESTRATOR] AI Orchestrator is ready with all systems initialized!"

# Wait for the main process
wait $MAIN_PID
EXIT_STATUS=$?

echo "[AI-ORCHESTRATOR] Main process exited with status $EXIT_STATUS"
exit $EXIT_STATUS