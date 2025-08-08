#!/bin/bash

echo "Starting Auriel AI Monorepo (Unix/macOS)"
echo "======================================="

echo "Installing dependencies..."
npm install

echo "Starting services concurrently..."
echo "- Frontend: http://localhost:3000"
echo "- Backend: http://localhost:7777"
echo ""

# Start both services in the background
npm run dev:frontend &
FRONTEND_PID=$!

npm run dev:backend &
BACKEND_PID=$!

echo "Services started!"
echo "Frontend PID: $FRONTEND_PID"
echo "Backend PID: $BACKEND_PID"
echo "Press Ctrl+C to stop all services."

# Function to clean up background processes
cleanup() {
    echo ""
    echo "Stopping services..."
    kill $FRONTEND_PID 2>/dev/null
    kill $BACKEND_PID 2>/dev/null
    echo "Services stopped."
    exit 0
}

# Trap Ctrl+C and call cleanup
trap cleanup SIGINT

# Wait for both processes
wait