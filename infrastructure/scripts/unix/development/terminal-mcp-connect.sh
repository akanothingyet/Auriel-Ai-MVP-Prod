#!/bin/bash
# Symlink/wrapper for MCP server connection
# This fixes the .zshrc reference issue

# Source the actual connection script
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/connect-mcp-docker.sh" "$@"