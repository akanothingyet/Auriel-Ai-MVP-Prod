#\!/bin/bash

# Setup development environment for mcp-server

# Emergency pgrep fix - add our shim to PATH immediately
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PATH="$PROJECT_ROOT/bin:$PATH"

echo "Applied pgrep fix - using shim at $PROJECT_ROOT/bin/pgrep"

# Verify pgrep is working
if command -v pgrep >/dev/null 2>&1; then
    echo "✅ pgrep available at: $(which pgrep)"
else
    echo "❌ pgrep not found in PATH"
fi
EOF < /dev/null