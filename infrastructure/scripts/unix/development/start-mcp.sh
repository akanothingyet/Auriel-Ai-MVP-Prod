#!/bin/bash

# MCP Server Startup Script for Auriel AI

# Navigate to the script's directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
cd "$SCRIPT_DIR"

# Check if .env file exists
if [ ! -f .env ]; then
    echo "Error: .env file not found in mcp-server directory"
    echo "Please create a .env file with your Supabase credentials:"
    echo "  cp .env.example .env"
    echo "  Then edit .env and add your SUPABASE_SERVICE_ROLE_KEY"
    exit 1
fi

# Check if node_modules exists
if [ ! -d node_modules ]; then
    echo "Installing dependencies..."
    npm install
fi

# Start the MCP server
echo "Starting Auriel AI MCP Server..."
node server.js