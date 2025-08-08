#!/bin/bash

# Auriel AI MCP Services Startup Script
# This script starts all MCP services required for Cursor integration

echo "Starting Auriel AI MCP Services..."

# Get the directory of this script
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Kill any existing MCP processes
echo "Stopping any existing MCP processes..."
pkill -f "node mcp-http-bridge.js" 2>/dev/null
pkill -f "node.*server-unified" 2>/dev/null
sleep 1

# Start the HTTP bridge server for Cursor
echo "Starting MCP HTTP Bridge on port 8765..."
cd "$SCRIPT_DIR"
node mcp-http-bridge.js > http-bridge.log 2>&1 &
HTTP_BRIDGE_PID=$!

# Wait for HTTP bridge to start
sleep 2

# Check if HTTP bridge is running
if curl -s http://localhost:8765/health > /dev/null; then
    echo "✓ MCP HTTP Bridge started successfully (PID: $HTTP_BRIDGE_PID)"
else
    echo "✗ Failed to start MCP HTTP Bridge"
    exit 1
fi

# Test connection
echo "Testing MCP server connection..."
SESSION_RESPONSE=$(curl -s -X POST http://localhost:8765/session/start)
if echo "$SESSION_RESPONSE" | grep -q "initialized"; then
    echo "✓ MCP server is responding correctly"
    SESSION_ID=$(echo "$SESSION_RESPONSE" | grep -oE '"sessionId":"[0-9]+"' | cut -d'"' -f4)
    
    # List available tools
    TOOLS_COUNT=$(curl -s "http://localhost:8765/session/$SESSION_ID/tools" | jq '.tools | length')
    echo "✓ Found $TOOLS_COUNT tools available"
    
    # Clean up test session
    curl -s -X POST "http://localhost:8765/session/$SESSION_ID/end" > /dev/null
else
    echo "✗ MCP server is not responding correctly"
fi

echo ""
echo "MCP Services Status:"
echo "- HTTP Bridge: http://localhost:8765"
echo "- Log file: $SCRIPT_DIR/http-bridge.log"
echo ""
echo "To stop all services, run: pkill -f 'node mcp-http-bridge.js'"
echo ""
echo "Cursor Configuration:"
echo "- auriel-ai-mcp: HTTP bridge for Cursor (http://localhost:8765)"
echo "- MCP_DOCKER: Direct Docker container access"