#!/bin/bash

echo "🚀 Setting up Auriel AI MCP Server for all integrations..."
echo "=================================================="

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Get the directory of this script
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Step 1: Install dependencies
echo -e "\n${YELLOW}Step 1: Installing dependencies...${NC}"
cd "$SCRIPT_DIR"
npm install

# Step 2: Configure Claude Desktop
echo -e "\n${YELLOW}Step 2: Configuring Claude Desktop...${NC}"
CLAUDE_CONFIG_DIR="$HOME/Library/Application Support/Claude"
if [ -d "$CLAUDE_CONFIG_DIR" ]; then
    cp "$SCRIPT_DIR/mcp-config.json" "$CLAUDE_CONFIG_DIR/claude_desktop_config.json"
    echo -e "${GREEN}✅ Claude Desktop configured${NC}"
else
    echo -e "${RED}❌ Claude Desktop config directory not found${NC}"
fi

# Step 3: Configure Claude Code
echo -e "\n${YELLOW}Step 3: Configuring Claude Code...${NC}"
# Claude Code uses the same MCP configuration
echo -e "${GREEN}✅ Claude Code will use the same MCP configuration${NC}"

# Step 4: Configure Cursor
echo -e "\n${YELLOW}Step 4: Configuring Cursor...${NC}"
CURSOR_CONFIG_DIR="$HOME/Library/Application Support/Cursor/User"
if [ -d "$CURSOR_CONFIG_DIR" ]; then
    # Create MCP settings for Cursor
    mkdir -p "$CURSOR_CONFIG_DIR/globalStorage/mcp"
    cp "$SCRIPT_DIR/cursor-mcp-config.json" "$CURSOR_CONFIG_DIR/globalStorage/mcp/config.json"
    echo -e "${GREEN}✅ Cursor configured${NC}"
    echo "   Note: You may need to install the MCP extension in Cursor"
else
    echo -e "${YELLOW}⚠️  Cursor config directory not found - please configure manually${NC}"
fi

# Step 5: Build Docker images
echo -e "\n${YELLOW}Step 5: Building Docker images...${NC}"
docker compose build
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Docker images built${NC}"
else
    echo -e "${RED}❌ Docker build failed${NC}"
fi

# Step 6: Start Docker services
echo -e "\n${YELLOW}Step 6: Starting Docker services...${NC}"
docker compose up -d
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Docker services started${NC}"
    echo "   - PostgreSQL: localhost:5432"
    echo "   - MCP HTTP Bridge: localhost:8765"
else
    echo -e "${RED}❌ Docker services failed to start${NC}"
fi

# Step 7: Test connections
echo -e "\n${YELLOW}Step 7: Testing connections...${NC}"

# Test local MCP server
echo "Testing local MCP server..."
node test-final-server.js > /dev/null 2>&1
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Local MCP server working${NC}"
else
    echo -e "${RED}❌ Local MCP server test failed${NC}"
fi

# Test HTTP bridge
echo "Testing HTTP bridge..."
sleep 3  # Give services time to start
curl -s http://localhost:8765/health > /dev/null 2>&1
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ HTTP bridge accessible${NC}"
else
    echo -e "${YELLOW}⚠️  HTTP bridge not accessible yet (may still be starting)${NC}"
fi

# Final instructions
echo -e "\n${GREEN}=================================================="
echo "✨ Setup Complete!"
echo "=================================================="
echo -e "${NC}"
echo "Next steps:"
echo "1. Restart Claude Desktop to load the new MCP configuration"
echo "2. In Claude Code, use 'claude mcp' to verify the connection"
echo "3. In Cursor:"
echo "   - Install the MCP extension if not already installed"
echo "   - Open Command Palette (Cmd+Shift+P) and run 'MCP: Connect to Server'"
echo "   - Select 'auriel-ai' from the list"
echo ""
echo "Available MCP servers:"
echo "- Local: node server-unified.js"
echo "- Docker: docker exec -i auriel-mcp-server node /app/server-unified.js"
echo "- HTTP Bridge: http://localhost:8765"
echo ""
echo "To stop Docker services: docker compose down"
echo "To view logs: docker compose logs -f"