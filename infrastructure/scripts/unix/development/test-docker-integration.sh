#!/bin/bash

echo "🐳 Testing Auriel AI MCP Docker Integration"
echo "=========================================="

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

# Check if Docker is running
echo -e "\n${YELLOW}Checking Docker Desktop...${NC}"
if docker info > /dev/null 2>&1; then
    echo -e "${GREEN}✅ Docker Desktop is running${NC}"
else
    echo -e "${RED}❌ Docker Desktop is not running. Please start Docker Desktop.${NC}"
    exit 1
fi

# Check Docker Compose version
echo -e "\n${YELLOW}Docker Compose version:${NC}"
docker compose version

# Build images if needed
echo -e "\n${YELLOW}Building Docker images...${NC}"
docker compose build
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Images built successfully${NC}"
else
    echo -e "${RED}❌ Failed to build images${NC}"
    exit 1
fi

# Start services
echo -e "\n${YELLOW}Starting Docker services...${NC}"
docker compose up -d
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Services started${NC}"
else
    echo -e "${RED}❌ Failed to start services${NC}"
    exit 1
fi

# Wait for services to be ready
echo -e "\n${YELLOW}Waiting for services to be ready...${NC}"
sleep 5

# Check container status
echo -e "\n${YELLOW}Container Status:${NC}"
docker compose ps

# Test PostgreSQL
echo -e "\n${YELLOW}Testing PostgreSQL connection...${NC}"
docker exec auriel-postgres pg_isready -U hudsonmolthan
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ PostgreSQL is ready${NC}"
else
    echo -e "${RED}❌ PostgreSQL is not ready${NC}"
fi

# Test MCP Server
echo -e "\n${YELLOW}Testing MCP Server in Docker...${NC}"
docker exec -i auriel-mcp-server node -e "console.log('MCP Server Node.js check: OK')"
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ MCP Server container is working${NC}"
else
    echo -e "${RED}❌ MCP Server container has issues${NC}"
fi

# Test HTTP Bridge
echo -e "\n${YELLOW}Testing HTTP Bridge...${NC}"
HTTP_RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8765/health)
if [ "$HTTP_RESPONSE" = "200" ]; then
    echo -e "${GREEN}✅ HTTP Bridge is accessible${NC}"
    echo "   Health check response:"
    curl -s http://localhost:8765/health | jq .
else
    echo -e "${RED}❌ HTTP Bridge is not accessible (HTTP $HTTP_RESPONSE)${NC}"
fi

# Test MCP protocol through Docker
echo -e "\n${YELLOW}Testing MCP Protocol in Docker...${NC}"
TEST_REQUEST='{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}'
RESPONSE=$(echo "$TEST_REQUEST" | docker exec -i auriel-mcp-server node /app/server-unified.js 2>/dev/null | head -n 1)

if echo "$RESPONSE" | grep -q "result"; then
    echo -e "${GREEN}✅ MCP Protocol working in Docker${NC}"
else
    echo -e "${RED}❌ MCP Protocol test failed${NC}"
fi

# Display connection info
echo -e "\n${GREEN}=========================================="
echo "✨ Docker Integration Test Complete!"
echo "=========================================="
echo -e "${NC}"
echo "Service URLs:"
echo "- PostgreSQL: localhost:5432"
echo "- HTTP Bridge: http://localhost:8765"
echo ""
echo "Docker commands:"
echo "- View logs: docker compose logs -f"
echo "- Stop services: docker compose down"
echo "- Restart services: docker compose restart"
echo ""
echo "Test MCP manually:"
echo "- docker exec -it auriel-mcp-server sh"
echo "- node /app/server-unified.js"