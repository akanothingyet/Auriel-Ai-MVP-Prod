#!/bin/bash
# Docker Shell Environment Fix
# Fixes zsh environment errors and missing commands in containers

set -e

echo "🔧 Fixing Docker Shell Environment"
echo "================================="

# Function to create shell wrapper
create_shell_wrapper() {
    echo "Creating shell wrapper for Docker containers..."
    
    cat > docker-shell-wrapper.sh << 'EOF'
#!/bin/sh
# Shell wrapper for Docker containers
# Ensures bash is available and environment is properly set

# Set locale to prevent errors
export LANG=C.UTF-8
export LC_ALL=C.UTF-8

# Check if bash is available, otherwise use sh
if [ -x /bin/bash ]; then
    exec /bin/bash "$@"
elif [ -x /usr/bin/bash ]; then
    exec /usr/bin/bash "$@"
else
    # Fallback to sh with bash-like behavior
    export PS1='[\u@\h \W]\$ '
    exec /bin/sh "$@"
fi
EOF
    
    chmod +x docker-shell-wrapper.sh
    echo "✅ Created docker-shell-wrapper.sh"
}

# Function to create Docker exec helper
create_docker_exec_helper() {
    echo "Creating Docker exec helper..."
    
    cat > docker-exec.sh << 'EOF'
#!/bin/bash
# Docker exec helper with proper environment setup

# Usage: ./docker-exec.sh <container> [command...]
# If no command is provided, opens an interactive shell

CONTAINER=$1
shift

if [ -z "$CONTAINER" ]; then
    echo "Usage: $0 <container> [command...]"
    echo ""
    echo "Available containers:"
    docker compose ps --format "table {{.Name}}\t{{.Status}}"
    exit 1
fi

# Check if container exists
if ! docker ps --format '{{.Names}}' | grep -q "^${CONTAINER}"; then
    # Try with project prefix
    FULL_NAME=$(docker ps --format '{{.Names}}' | grep "${CONTAINER}" | head -1)
    if [ -n "$FULL_NAME" ]; then
        CONTAINER=$FULL_NAME
    else
        echo "❌ Container '$CONTAINER' not found or not running"
        exit 1
    fi
fi

# Set up environment
DOCKER_ENV="-e LANG=C.UTF-8 -e LC_ALL=C.UTF-8"

if [ $# -eq 0 ]; then
    # Interactive shell
    echo "🔗 Connecting to $CONTAINER..."
    
    # Check what shells are available in the container
    if docker exec $CONTAINER which bash >/dev/null 2>&1; then
        docker exec -it $DOCKER_ENV $CONTAINER bash
    elif docker exec $CONTAINER which sh >/dev/null 2>&1; then
        docker exec -it $DOCKER_ENV $CONTAINER sh
    else
        docker exec -it $DOCKER_ENV $CONTAINER /bin/sh
    fi
else
    # Execute command
    docker exec $DOCKER_ENV $CONTAINER "$@"
fi
EOF
    
    chmod +x docker-exec.sh
    echo "✅ Created docker-exec.sh"
}

# Function to create environment fix for all containers
create_container_env_fix() {
    echo "Creating container environment fixes..."
    
    # Create init script for containers
    cat > container-init.sh << 'EOF'
#!/bin/sh
# Container initialization script
# Fixes common environment issues

# Fix locale
export LANG=${LANG:-C.UTF-8}
export LC_ALL=${LC_ALL:-C.UTF-8}
export LC_CTYPE=${LC_CTYPE:-C.UTF-8}

# Add common aliases
alias ll='ls -la'
alias l='ls -l'
alias ..='cd ..'

# Ensure tr command is available (using busybox if needed)
if ! command -v tr >/dev/null 2>&1; then
    if command -v busybox >/dev/null 2>&1; then
        alias tr='busybox tr'
    fi
fi

# Set a reasonable prompt
if [ -z "$PS1" ]; then
    export PS1='[\u@\h \W]\$ '
fi

# Execute the original command
exec "$@"
EOF
    
    chmod +x container-init.sh
    echo "✅ Created container-init.sh"
}

# Function to update docker-compose with fixes
update_docker_compose() {
    echo "Creating docker-compose override with environment fixes..."
    
    cat > docker-compose.override.yml << 'EOF'
version: "3.8"

# Override file to fix shell environment issues
services:
  postgres:
    environment:
      - LANG=C.UTF-8
      - LC_ALL=C.UTF-8

  directus:
    environment:
      - LANG=C.UTF-8
      - LC_ALL=C.UTF-8
      - NODE_ENV=development

  kong:
    environment:
      - LANG=C.UTF-8
      - LC_ALL=C.UTF-8

  auth:
    environment:
      - LANG=C.UTF-8
      - LC_ALL=C.UTF-8

  rest:
    environment:
      - LANG=C.UTF-8
      - LC_ALL=C.UTF-8

  realtime:
    environment:
      - LANG=C.UTF-8
      - LC_ALL=C.UTF-8

  storage:
    environment:
      - LANG=C.UTF-8
      - LC_ALL=C.UTF-8

  meta:
    environment:
      - LANG=C.UTF-8
      - LC_ALL=C.UTF-8

  studio:
    environment:
      - LANG=C.UTF-8
      - LC_ALL=C.UTF-8
EOF
    
    echo "✅ Created docker-compose.override.yml"
}

# Function to create quick access scripts
create_quick_access_scripts() {
    echo "Creating quick access scripts..."
    
    # PostgreSQL access
    cat > psql.sh << 'EOF'
#!/bin/bash
# Quick PostgreSQL access
docker compose exec -e LANG=C.UTF-8 postgres psql -U postgres -d auriel_ai_db "$@"
EOF
    chmod +x psql.sh
    
    # Directus shell
    cat > directus-shell.sh << 'EOF'
#!/bin/bash
# Quick Directus shell access
./docker-exec.sh directus "$@"
EOF
    chmod +x directus-shell.sh
    
    # Node REPL with proper environment
    cat > node-repl.sh << 'EOF'
#!/bin/bash
# Node REPL with Auriel AI environment
docker compose exec -e LANG=C.UTF-8 directus node "$@"
EOF
    chmod +x node-repl.sh
    
    echo "✅ Created quick access scripts"
}

# Function to display usage instructions
display_usage() {
    echo ""
    echo "🎉 Shell Environment Fixes Applied!"
    echo "=================================="
    echo ""
    echo "📌 New Helper Scripts:"
    echo "  ./docker-exec.sh <container>     - Connect to any container"
    echo "  ./psql.sh                        - Quick PostgreSQL access"
    echo "  ./directus-shell.sh              - Directus container shell"
    echo "  ./node-repl.sh                   - Node REPL in Directus"
    echo ""
    echo "🔧 Environment Fixes:"
    echo "  - Locale issues resolved (LANG=C.UTF-8)"
    echo "  - Shell compatibility improved"
    echo "  - Missing commands handled gracefully"
    echo ""
    echo "💡 Tips:"
    echo "  - Use ./docker-exec.sh to avoid shell issues"
    echo "  - The override file is automatically loaded by docker compose"
    echo "  - Restart services to apply environment fixes:"
    echo "    docker compose down && docker compose up -d"
    echo ""
}

# Main execution
main() {
    cd "$(dirname "$0")"
    
    create_shell_wrapper
    create_docker_exec_helper
    create_container_env_fix
    update_docker_compose
    create_quick_access_scripts
    display_usage
    
    echo "✅ All fixes applied successfully!"
}

# Run main function
main "$@"