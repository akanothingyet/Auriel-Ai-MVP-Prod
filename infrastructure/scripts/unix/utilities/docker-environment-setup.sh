#!/bin/bash
# Auriel AI Docker Environment Setup Script
# Fixes zsh environment errors and ensures proper container setup

set -e  # Exit on error

echo "🔧 Auriel AI Docker Environment Setup"
echo "===================================="

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to setup environment variables
setup_environment() {
    echo "📝 Setting up environment variables..."
    
    # Create .env file if it doesn't exist
    if [ ! -f .env ]; then
        cat > .env << 'EOF'
# PostgreSQL Configuration
POSTGRES_PASSWORD=auriel_secure_password_2024
POSTGRES_HOST=postgres

# Directus Configuration
DIRECTUS_KEY=auriel-directus-key-2024
DIRECTUS_SECRET=auriel-directus-secret-2024
DIRECTUS_PUBLIC_URL=http://localhost:8055
ADMIN_EMAIL=admin@aurielai.com
ADMIN_PASSWORD=AurielAdmin2024!

# Supabase Configuration
JWT_SECRET=your-super-secret-jwt-token-with-at-least-32-characters-long
SUPABASE_ANON_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZS1kZW1vIiwicm9sZSI6ImFub24ifQ.625_WdcF3KHqz5amU0x2X5WWHP-OEs_4qj0ssLNHzTs
SUPABASE_SERVICE_ROLE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZS1kZW1vIiwicm9sZSI6InNlcnZpY2Vfcm9sZSJ9.vI9obAHOGyVVKa3pD--kJlyxp-Z2zV9UUMAhKpNLAcU
SUPABASE_DB_PASSWORD=auriel_supabase_2024
SUPABASE_PUBLIC_URL=http://localhost:54321
SUPABASE_INTERNAL_URL=http://kong:8000

# Application Configuration
PUBLIC_URL=http://localhost:3000
NODE_ENV=development
EOF
        echo "✅ Created .env file with default values"
    else
        echo "✅ .env file already exists"
    fi
}

# Function to fix locale issues
fix_locale_issues() {
    echo "🌍 Fixing locale issues..."
    
    # Export locale settings
    export LANG=en_US.UTF-8
    export LC_ALL=en_US.UTF-8
    export LC_CTYPE=en_US.UTF-8
    
    # Add to shell profile if not already present
    if [ -f ~/.zshrc ]; then
        if ! grep -q "export LANG=en_US.UTF-8" ~/.zshrc; then
            echo "" >> ~/.zshrc
            echo "# Auriel AI locale settings" >> ~/.zshrc
            echo "export LANG=en_US.UTF-8" >> ~/.zshrc
            echo "export LC_ALL=en_US.UTF-8" >> ~/.zshrc
            echo "export LC_CTYPE=en_US.UTF-8" >> ~/.zshrc
            echo "✅ Added locale settings to ~/.zshrc"
        fi
    fi
}

# Function to ensure required commands are available
ensure_commands() {
    echo "🔍 Checking required commands..."
    
    # Check for Docker
    if ! command_exists docker; then
        echo "❌ Docker is not installed. Please install Docker Desktop."
        exit 1
    fi
    
    # Check for Docker Compose
    if ! command_exists docker-compose && ! docker compose version >/dev/null 2>&1; then
        echo "❌ Docker Compose is not available. Please ensure Docker Desktop is properly installed."
        exit 1
    fi
    
    # Install missing utilities in containers (handled by Dockerfile)
    echo "✅ All required commands are available"
}

# Function to create Docker network
create_docker_network() {
    echo "🌐 Creating Docker network..."
    
    if ! docker network ls | grep -q auriel-network; then
        docker network create auriel-network
        echo "✅ Created auriel-network"
    else
        echo "✅ auriel-network already exists"
    fi
}

# Function to prepare volumes
prepare_volumes() {
    echo "📁 Preparing volumes..."
    
    # Create necessary directories
    mkdir -p volumes/storage
    mkdir -p volumes/api
    mkdir -p uploads/videos
    mkdir -p logs
    
    # Create Kong configuration if not exists
    if [ ! -f volumes/api/kong.yml ]; then
        cat > volumes/api/kong.yml << 'EOF'
_format_version: "2.1"
_transform: true

services:
  - name: auth
    url: http://auth:9999
    routes:
      - name: auth-route
        strip_path: true
        paths:
          - /auth
    plugins:
      - name: cors
        config:
          origins: ["*"]
          credentials: true
          headers:
            - Accept
            - Accept-Version
            - Content-Length
            - Content-MD5
            - Content-Type
            - Date
            - X-Auth-Token
            - X-Client-Info
            - Authorization
            - apikey

  - name: rest
    url: http://rest:3000
    routes:
      - name: rest-route
        strip_path: true
        paths:
          - /rest
    plugins:
      - name: cors
        config:
          origins: ["*"]
          credentials: true
          headers:
            - Accept
            - Accept-Version
            - Content-Length
            - Content-MD5
            - Content-Type
            - Date
            - X-Auth-Token
            - Authorization
            - apikey

  - name: storage
    url: http://storage:5000
    routes:
      - name: storage-route
        strip_path: true
        paths:
          - /storage
    plugins:
      - name: cors
        config:
          origins: ["*"]
          credentials: true
          headers:
            - Accept
            - Accept-Version
            - Content-Length
            - Content-MD5
            - Content-Type
            - Date
            - X-Auth-Token
            - Authorization
            - apikey
EOF
        echo "✅ Created Kong configuration"
    fi
    
    echo "✅ Volumes prepared"
}

# Function to start Docker services
start_docker_services() {
    echo "🚀 Starting Docker services..."
    
    # Stop any existing services
    docker compose down 2>/dev/null || true
    
    # Start services
    docker compose up -d
    
    echo "⏳ Waiting for services to be healthy..."
    sleep 10
    
    # Check service status
    docker compose ps
}

# Function to verify services
verify_services() {
    echo "✅ Verifying services..."
    
    # Check PostgreSQL
    if docker compose exec -T postgres pg_isready -U postgres >/dev/null 2>&1; then
        echo "✅ PostgreSQL is ready"
    else
        echo "❌ PostgreSQL is not ready"
    fi
    
    # Check Directus
    if curl -sf http://localhost:8055/server/health >/dev/null 2>&1; then
        echo "✅ Directus is ready"
    else
        echo "❌ Directus is not ready"
    fi
    
    # Check Supabase Kong
    if curl -sf http://localhost:54321 >/dev/null 2>&1; then
        echo "✅ Supabase API Gateway is ready"
    else
        echo "❌ Supabase API Gateway is not ready"
    fi
}

# Function to display connection information
display_connection_info() {
    echo ""
    echo "🎉 Docker Environment Setup Complete!"
    echo "===================================="
    echo ""
    echo "📌 Service URLs:"
    echo "  - Directus Admin: http://localhost:8055"
    echo "  - Supabase API: http://localhost:54321"
    echo "  - Supabase Studio: http://localhost:54323"
    echo "  - PostgreSQL: localhost:5432"
    echo ""
    echo "🔑 Default Credentials:"
    echo "  - Directus: admin@aurielai.com / AurielAdmin2024!"
    echo "  - PostgreSQL: postgres / auriel_secure_password_2024"
    echo ""
    echo "🚀 Quick Commands:"
    echo "  - View logs: docker compose logs -f"
    echo "  - Stop services: docker compose down"
    echo "  - Restart services: docker compose restart"
    echo ""
}

# Main execution
main() {
    cd "$(dirname "$0")"
    
    fix_locale_issues
    ensure_commands
    setup_environment
    create_docker_network
    prepare_volumes
    start_docker_services
    verify_services
    display_connection_info
}

# Run main function
main "$@"