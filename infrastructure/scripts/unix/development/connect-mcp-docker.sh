#!/bin/bash
# MCP Server Docker Connection Script
# Connects to the MCP server running in Docker containers

set -e

echo "🔌 MCP Server Docker Connection"
echo "==============================="

# Function to check if container exists
container_exists() {
    docker ps -a --format '{{.Names}}' | grep -q "^$1$"
}

# Function to check if container is running
container_running() {
    docker ps --format '{{.Names}}' | grep -q "^$1$"
}

# Function to setup MCP container
setup_mcp_container() {
    echo "🐳 Setting up MCP Server container..."
    
    # Check if we need to build the image
    if ! docker images | grep -q "auriel-mcp-server"; then
        echo "Building MCP Server image..."
        
        # Create minimal Dockerfile if not exists
        if [ ! -f Dockerfile ]; then
            cat > Dockerfile << 'EOF'
FROM node:18-alpine

# Install required system packages
RUN apk add --no-cache \
    bash \
    coreutils \
    curl \
    postgresql-client

# Set working directory
WORKDIR /app

# Copy package files
COPY package*.json ./

# Install dependencies
RUN npm ci --only=production

# Copy server files
COPY . .

# Set environment variables
ENV NODE_ENV=production

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD node -e "process.exit(0)" || exit 1

# Use the entrypoint script
COPY docker-entrypoint.sh /usr/local/bin/
RUN chmod +x /usr/local/bin/docker-entrypoint.sh

ENTRYPOINT ["/usr/local/bin/docker-entrypoint.sh"]
EOF
        fi
        
        # Build the image
        docker build -t auriel-mcp-server .
    fi
    
    # Check if container exists
    if container_exists "auriel-mcp-server"; then
        if ! container_running "auriel-mcp-server"; then
            echo "Starting existing MCP container..."
            docker start auriel-mcp-server
        else
            echo "MCP container is already running"
        fi
    else
        echo "Creating new MCP container..."
        docker run -d \
            --name auriel-mcp-server \
            --network auriel-ai-platform_auriel-network \
            -v "$(pwd)":/app \
            -v /app/node_modules \
            --env-file ../.env \
            auriel-mcp-server
    fi
    
    echo "✅ MCP Server container is ready"
}

# Function to connect to MCP server
connect_mcp() {
    echo "🔗 Connecting to MCP Server..."
    
    # Ensure container is running
    if ! container_running "auriel-mcp-server"; then
        setup_mcp_container
    fi
    
    # Get connection method from argument
    METHOD=${1:-"interactive"}
    
    case $METHOD in
        "interactive"|"i")
            echo "Starting interactive MCP session..."
            docker exec -it auriel-mcp-server node /app/server-unified-directus.js
            ;;
        "stdio"|"s")
            echo "Starting stdio MCP session..."
            docker exec -i auriel-mcp-server node /app/server-unified-directus.js
            ;;
        "test"|"t")
            echo "Running MCP test..."
            docker exec -it auriel-mcp-server node /app/test-mcp-integration.js
            ;;
        "logs"|"l")
            echo "Showing MCP container logs..."
            docker logs -f auriel-mcp-server
            ;;
        "shell"|"sh")
            echo "Opening shell in MCP container..."
            docker exec -it auriel-mcp-server /bin/sh
            ;;
        *)
            echo "Usage: $0 [interactive|stdio|test|logs|shell]"
            echo "  interactive (i) - Interactive MCP session with TTY"
            echo "  stdio (s)       - Stdio MCP session for piped input"
            echo "  test (t)        - Run MCP integration tests"
            echo "  logs (l)        - Show container logs"
            echo "  shell (sh)      - Open shell in container"
            exit 1
            ;;
    esac
}

# Function to verify network connectivity
verify_network() {
    echo "🌐 Verifying network connectivity..."
    
    # Check if auriel-network exists
    if ! docker network ls | grep -q "auriel-ai-platform_auriel-network"; then
        echo "❌ Docker network 'auriel-ai-platform_auriel-network' not found"
        echo "Please run the Docker environment setup first:"
        echo "cd ../auriel-ai-platform && ./docker-environment-setup.sh"
        exit 1
    fi
    
    # Test connectivity to services from MCP container
    if container_running "auriel-mcp-server"; then
        echo "Testing connections from MCP container..."
        
        # Test PostgreSQL
        if docker exec auriel-mcp-server nc -zv postgres 5432 2>&1 | grep -q "succeeded"; then
            echo "✅ Can connect to PostgreSQL"
        else
            echo "⚠️  Cannot connect to PostgreSQL"
        fi
        
        # Test Directus
        if docker exec auriel-mcp-server wget -q --spider http://directus:8055/server/health 2>/dev/null; then
            echo "✅ Can connect to Directus"
        else
            echo "⚠️  Cannot connect to Directus"
        fi
    fi
}

# Function to display connection info
display_info() {
    echo ""
    echo "📌 MCP Server Connection Info:"
    echo "  Container: auriel-mcp-server"
    echo "  Network: auriel-ai-platform_auriel-network"
    echo "  Server: /app/server-unified-directus.js"
    echo ""
    echo "🔧 Quick Commands:"
    echo "  ./connect-mcp-docker.sh          # Interactive session"
    echo "  ./connect-mcp-docker.sh stdio    # For piped input"
    echo "  ./connect-mcp-docker.sh test     # Run tests"
    echo "  ./connect-mcp-docker.sh logs     # View logs"
    echo "  ./connect-mcp-docker.sh shell    # Container shell"
    echo ""
}

# Main execution
main() {
    cd "$(dirname "$0")"
    
    # Check Docker
    if ! command -v docker >/dev/null 2>&1; then
        echo "❌ Docker is not installed"
        exit 1
    fi
    
    # Setup and connect
    setup_mcp_container
    verify_network
    
    if [ $# -eq 0 ]; then
        display_info
    else
        connect_mcp "$1"
    fi
}

# Run main function
main "$@"