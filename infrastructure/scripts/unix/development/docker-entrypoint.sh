#!/bin/sh
# Docker entrypoint for MCP server
# This keeps the container running and ready for exec commands

echo "MCP Server container started and ready for connections"
echo "Use 'docker exec -i auriel-mcp-server node /app/server-unified-directus.js' to run the MCP server"

# Keep container running
tail -f /dev/null