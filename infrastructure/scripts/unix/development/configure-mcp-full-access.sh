#!/bin/bash
# MCP Server Full Access Configuration Script for Auriel AI
# This script configures both Cursor and Claude Desktop for maximum MCP functionality

echo "🚀 Configuring MCP Server for full access..."

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Get the current directory
MCP_SERVER_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(dirname "$MCP_SERVER_DIR")"

echo -e "${YELLOW}Project root: $PROJECT_ROOT${NC}"
echo -e "${YELLOW}MCP Server directory: $MCP_SERVER_DIR${NC}"

# Check if .env file exists
if [ ! -f "$MCP_SERVER_DIR/.env" ]; then
    echo -e "${YELLOW}⚠️  Warning: .env file not found in $MCP_SERVER_DIR${NC}"
    echo "Please create .env file with your Supabase credentials:"
    echo "SUPABASE_URL=https://ryaslcbcnlufyrrszusg.supabase.co"
    echo "SUPABASE_SERVICE_ROLE_KEY=your_key_here"
    exit 1
fi

# Load environment variables
source "$MCP_SERVER_DIR/.env"

# Create Cursor MCP configuration
CURSOR_CONFIG_DIR="$HOME/.cursor"
CURSOR_MCP_CONFIG="$CURSOR_CONFIG_DIR/mcp.json"

echo -e "\n${GREEN}1. Configuring Cursor MCP...${NC}"
mkdir -p "$CURSOR_CONFIG_DIR"

cat > "$CURSOR_MCP_CONFIG" << EOF
{
  "mcpServers": {
    "auriel-ai-mcp": {
      "command": "node",
      "args": [
        "$MCP_SERVER_DIR/server-final.js"
      ],
      "env": {
        "NODE_ENV": "production",
        "SUPABASE_URL": "$SUPABASE_URL",
        "SUPABASE_SERVICE_ROLE_KEY": "$SUPABASE_SERVICE_ROLE_KEY",
        "NODE_PATH": "$MCP_SERVER_DIR/node_modules"
      },
      "capabilities": {
        "tools": true,
        "resources": true,
        "prompts": true,
        "sampling": true
      },
      "metadata": {
        "name": "Auriel AI MCP Server",
        "version": "1.0.0",
        "description": "MCP server for Auriel AI training video management and pattern analysis"
      }
    }
  }
}
EOF

echo -e "${GREEN}✅ Cursor MCP configuration created at: $CURSOR_MCP_CONFIG${NC}"

# Create Claude Desktop configuration
CLAUDE_CONFIG_DIR="$HOME/Library/Application Support/Claude"
CLAUDE_MCP_CONFIG="$CLAUDE_CONFIG_DIR/claude_desktop_config.json"

echo -e "\n${GREEN}2. Configuring Claude Desktop MCP...${NC}"
mkdir -p "$CLAUDE_CONFIG_DIR"

cat > "$CLAUDE_MCP_CONFIG" << EOF
{
  "mcpServers": {
    "auriel-ai-mcp": {
      "command": "node",
      "args": ["$MCP_SERVER_DIR/server-final.js"],
      "env": {
        "NODE_ENV": "production",
        "SUPABASE_URL": "$SUPABASE_URL",
        "SUPABASE_SERVICE_ROLE_KEY": "$SUPABASE_SERVICE_ROLE_KEY",
        "NODE_PATH": "$MCP_SERVER_DIR/node_modules"
      }
    }
  }
}
EOF

echo -e "${GREEN}✅ Claude Desktop configuration created at: $CLAUDE_MCP_CONFIG${NC}"

# Install dependencies if needed
echo -e "\n${GREEN}3. Checking MCP server dependencies...${NC}"
cd "$MCP_SERVER_DIR"
if [ ! -d "node_modules" ]; then
    echo "Installing dependencies..."
    npm install
else
    echo "Dependencies already installed."
fi

# Test the MCP server
echo -e "\n${GREEN}4. Testing MCP server...${NC}"
echo "Starting test server (will run for 5 seconds)..."
timeout 5 node "$MCP_SERVER_DIR/server-final.js" 2>&1 | head -n 20

echo -e "\n${GREEN}✅ Configuration complete!${NC}"
echo -e "\n${YELLOW}Next steps:${NC}"
echo "1. Restart Cursor to load the new MCP configuration"
echo "2. Restart Claude Desktop to load the new MCP configuration"
echo "3. In Claude, you can now use commands like:"
echo "   - 'Use MCP to get training videos'"
echo "   - 'Use MCP to upload a new video'"
echo "   - 'List available MCP tools'"
echo ""
echo -e "${YELLOW}Available MCP tools:${NC}"
echo "  • upload_video_record - Create video records"
echo "  • get_training_videos - Retrieve training videos"
echo "  • save_analysis_results - Save AI analysis"
echo "  • update_video_status - Update processing status"
echo "  • get_training_video_details - Get detailed video info"
echo "  • get_learned_patterns - Get user patterns"
echo "  • store_extracted_patterns - Store extracted patterns"
echo "  • upload_training_video - Upload training videos"