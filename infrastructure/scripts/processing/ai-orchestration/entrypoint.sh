#!/bin/bash
# AI Orchestration Service Entrypoint Script
# Initializes AI systems before starting the main service

set -e

echo "🚀 Starting AI Orchestration Service Entrypoint"
echo "================================================"

# Function to handle shutdown
cleanup() {
    echo "🛑 Shutting down AI Orchestration Service..."
    kill -TERM "$SERVICE_PID" 2>/dev/null || true
    wait "$SERVICE_PID" 2>/dev/null || true
    exit 0
}

# Set up signal handlers
trap cleanup SIGTERM SIGINT

# Start the AI orchestration service in the background
echo "📡 Starting AI Orchestration Service..."
python ai_orchestration_service.py &
SERVICE_PID=$!

# Wait for service to be ready
echo "⏳ Waiting for service to be ready..."
for i in {1..30}; do
    if curl -f http://localhost:8001/health >/dev/null 2>&1; then
        echo "✅ Service is ready"
        break
    fi
    echo "   Waiting... ($i/30)"
    sleep 2
done

# Initialize AI systems
echo "🧠 Initializing 52 AI Intelligence Systems..."
python init_ai_systems.py

if [ $? -eq 0 ]; then
    echo "✅ AI systems initialized successfully"
else
    echo "⚠️  AI systems initialization had issues, but service will continue"
fi

echo "================================================"
echo "🎯 AI Orchestration Service is ready!"
echo "📍 Available endpoints:"
echo "   - POST /ai/orchestration/process-video"
echo "   - GET  /ai/orchestration/status"
echo "   - GET  /ai/orchestration/systems"
echo "   - GET  /health"
echo "================================================"

# Keep the service running
wait "$SERVICE_PID"