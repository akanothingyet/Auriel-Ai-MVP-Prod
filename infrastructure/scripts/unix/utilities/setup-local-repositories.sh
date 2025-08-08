#!/bin/bash
# Auriel AI - Local Repositories Setup Script
# Sets up local package repositories for air-gapped deployments

set -euo pipefail

# Configuration
INSTALL_DIR="/opt/auriel-ai"
REPO_DIR="${INSTALL_DIR}/repositories"
SERVICE_USER="auriel-repo"
SERVICE_GROUP="auriel-repo"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Logging function
log() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')] $1${NC}"
}

warn() {
    echo -e "${YELLOW}[$(date +'%Y-%m-%d %H:%M:%S')] WARNING: $1${NC}"
}

error() {
    echo -e "${RED}[$(date +'%Y-%m-%d %H:%M:%S')] ERROR: $1${NC}"
    exit 1
}

# Check if running as root
check_root() {
    if [[ $EUID -ne 0 ]]; then
        error "This script must be run as root"
    fi
}

# Install system dependencies
install_dependencies() {
    log "Installing system dependencies..."
    
    # Detect package manager and install dependencies
    if command -v apt-get >/dev/null 2>&1; then
        apt-get update
        apt-get install -y \
            docker.io docker-compose \
            python3 python3-pip python3-venv \
            nginx \
            wget curl \
            sqlite3 \
            gnupg2 \
            createrepo \
            dpkg-dev \
            reprepro
    elif command -v yum >/dev/null 2>&1; then
        yum install -y \
            docker docker-compose \
            python3 python3-pip \
            nginx \
            wget curl \
            sqlite3 \
            gnupg2 \
            createrepo \
            rpm-build \
            rpm-sign
    elif command -v dnf >/dev/null 2>&1; then
        dnf install -y \
            docker docker-compose \
            python3 python3-pip \
            nginx \
            wget curl \
            sqlite3 \
            gnupg2 \
            createrepo \
            rpm-build \
            rpm-sign
    else
        warn "Unknown package manager. Please install dependencies manually."
    fi
    
    # Start and enable Docker
    systemctl start docker
    systemctl enable docker
}

# Create system user for repositories
create_user() {
    log "Creating repository service user..."
    
    if ! getent group ${SERVICE_GROUP} >/dev/null 2>&1; then
        groupadd -r ${SERVICE_GROUP}
    fi
    
    if ! getent passwd ${SERVICE_USER} >/dev/null 2>&1; then
        useradd -r -g ${SERVICE_GROUP} -d ${REPO_DIR} -s /bin/false \
                -c "Auriel AI Repository Manager" ${SERVICE_USER}
    fi
    
    # Add user to docker group
    usermod -aG docker ${SERVICE_USER}
}

# Create directory structure
create_directories() {
    log "Creating repository directory structure..."
    
    directories=(
        "${REPO_DIR}"
        "${REPO_DIR}/python"
        "${REPO_DIR}/docker"
        "${REPO_DIR}/nodejs"
        "${REPO_DIR}/nodejs/config"
        "${REPO_DIR}/system"
        "${REPO_DIR}/system/debian"
        "${REPO_DIR}/system/redhat"
        "${INSTALL_DIR}/data/repository-manager"
        "${INSTALL_DIR}/logs"
        "/var/log/auriel-ai"
    )
    
    for dir in "${directories[@]}"; do
        mkdir -p "${dir}"
        chown ${SERVICE_USER}:${SERVICE_GROUP} "${dir}"
        chmod 755 "${dir}"
    done
}

# Install Python dependencies
install_python_dependencies() {
    log "Installing Python repository manager dependencies..."
    
    # Create virtual environment for repository manager
    python3 -m venv ${INSTALL_DIR}/venv-repo
    source ${INSTALL_DIR}/venv-repo/bin/activate
    
    # Install required packages
    pip install --upgrade pip
    pip install \
        pyyaml \
        requests \
        sqlite3 \
        docker \
        passlib
    
    # Set ownership
    chown -R ${SERVICE_USER}:${SERVICE_GROUP} ${INSTALL_DIR}/venv-repo
}

# Setup Docker registry configuration
setup_docker_registry() {
    log "Setting up Docker registry..."
    
    # Create registry configuration directory
    mkdir -p /etc/docker/registry
    
    # Copy registry configuration
    SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
    PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
    
    cp "${PROJECT_ROOT}/config/repositories/registry.yml" /etc/docker/registry/config.yml
    chown root:root /etc/docker/registry/config.yml
    chmod 644 /etc/docker/registry/config.yml
    
    # Configure Docker daemon for insecure registries
    DOCKER_CONFIG="/etc/docker/daemon.json"
    if [ ! -f "$DOCKER_CONFIG" ]; then
        echo '{}' > "$DOCKER_CONFIG"
    fi
    
    # Add insecure registry configuration
    python3 -c "
import json
import sys

config_file = '${DOCKER_CONFIG}'
with open(config_file, 'r') as f:
    config = json.load(f)

if 'insecure-registries' not in config:
    config['insecure-registries'] = []

if 'localhost:5000' not in config['insecure-registries']:
    config['insecure-registries'].append('localhost:5000')

with open(config_file, 'w') as f:
    json.dump(config, f, indent=2)
"
    
    # Restart Docker to apply configuration
    systemctl restart docker
}

# Setup PyPI server configuration  
setup_pypi_server() {
    log "Setting up PyPI server..."
    
    # Install pypiserver
    source ${INSTALL_DIR}/venv-repo/bin/activate
    pip install pypiserver[passlib]
    
    # Create PyPI server configuration
    cat > "${INSTALL_DIR}/config/pypi-server.conf" << EOF
# PyPI Server Configuration for Auriel AI
[server:main]
use = egg:Paste#http
host = 0.0.0.0
port = 8080

[composite:main]
use = egg:Paste#urlmap
/ = pypiserver

[app:pypiserver]
use = egg:pypiserver#main
root = ${REPO_DIR}/python
fallback_url = 
hash_algo = sha256
welcome_msg = Welcome to Auriel AI PyPI Repository
EOF
    
    chown ${SERVICE_USER}:${SERVICE_GROUP} "${INSTALL_DIR}/config/pypi-server.conf"
}

# Setup NPM registry (Verdaccio)
setup_npm_registry() {
    log "Setting up NPM registry (Verdaccio)..."
    
    # Install Node.js if not present
    if ! command -v node >/dev/null 2>&1; then
        if command -v apt-get >/dev/null 2>&1; then
            curl -fsSL https://deb.nodesource.com/setup_18.x | bash -
            apt-get install -y nodejs
        elif command -v yum >/dev/null 2>&1; then
            curl -fsSL https://rpm.nodesource.com/setup_18.x | bash -
            yum install -y nodejs
        fi
    fi
    
    # Install Verdaccio globally
    npm install -g verdaccio pm2
    
    # Copy Verdaccio configuration
    SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
    PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
    
    cp "${PROJECT_ROOT}/config/repositories/verdaccio.yml" "${REPO_DIR}/nodejs/config/config.yaml"
    chown ${SERVICE_USER}:${SERVICE_GROUP} "${REPO_DIR}/nodejs/config/config.yaml"
    
    # Create htpasswd file for authentication
    touch "${REPO_DIR}/nodejs/config/htpasswd"
    chown ${SERVICE_USER}:${SERVICE_GROUP} "${REPO_DIR}/nodejs/config/htpasswd"
    chmod 600 "${REPO_DIR}/nodejs/config/htpasswd"
}

# Setup APT repository
setup_apt_repository() {
    log "Setting up APT repository..."
    
    # Install reprepro if not present
    if command -v apt-get >/dev/null 2>&1; then
        APT_REPO_DIR="${REPO_DIR}/system/debian"
        
        # Create repository structure
        mkdir -p "${APT_REPO_DIR}/conf"
        mkdir -p "${APT_REPO_DIR}/dists"
        mkdir -p "${APT_REPO_DIR}/pool"
        
        # Create distributions configuration
        cat > "${APT_REPO_DIR}/conf/distributions" << EOF
Origin: Auriel AI
Label: Auriel AI Repository
Codename: jammy
Architectures: amd64
Components: main universe multiverse
Description: Auriel AI APT Repository for Ubuntu 22.04
SignWith: yes
EOF
        
        # Create options configuration
        cat > "${APT_REPO_DIR}/conf/options" << EOF
verbose
ask-passphrase
basedir ${APT_REPO_DIR}
EOF
        
        chown -R ${SERVICE_USER}:${SERVICE_GROUP} "${APT_REPO_DIR}"
    fi
}

# Setup YUM repository
setup_yum_repository() {
    log "Setting up YUM repository..."
    
    if command -v createrepo >/dev/null 2>&1; then
        YUM_REPO_DIR="${REPO_DIR}/system/redhat"
        
        # Create repository structure
        mkdir -p "${YUM_REPO_DIR}/Packages"
        mkdir -p "${YUM_REPO_DIR}/repodata"
        
        # Initialize repository metadata
        createrepo "${YUM_REPO_DIR}"
        
        chown -R ${SERVICE_USER}:${SERVICE_GROUP} "${YUM_REPO_DIR}"
    fi
}

# Install repository manager service
install_repository_manager() {
    log "Installing repository manager service..."
    
    SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
    PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
    
    # Copy service files
    cp -r "${PROJECT_ROOT}/services/repository-manager" "${INSTALL_DIR}/services/"
    chown -R ${SERVICE_USER}:${SERVICE_GROUP} "${INSTALL_DIR}/services/repository-manager"
    chmod +x "${INSTALL_DIR}/services/repository-manager"/*.py
    
    # Copy configuration
    mkdir -p "${INSTALL_DIR}/config/repositories"
    cp "${PROJECT_ROOT}/config/repositories"/*.yml "${INSTALL_DIR}/config/repositories/"
    cp "${PROJECT_ROOT}/config/repositories"/*.conf "${INSTALL_DIR}/config/repositories/"
    chown -R ${SERVICE_USER}:${SERVICE_GROUP} "${INSTALL_DIR}/config/repositories"
}

# Create systemd services
create_systemd_services() {
    log "Creating systemd services..."
    
    # Repository Manager service
    cat > "/etc/systemd/system/auriel-repository-manager.service" << EOF
[Unit]
Description=Auriel AI Repository Manager
Documentation=https://docs.auriel-ai.com/repositories
After=network.target docker.service
Wants=docker.service

[Service]
Type=simple
User=${SERVICE_USER}
Group=${SERVICE_GROUP}
WorkingDirectory=${INSTALL_DIR}/services/repository-manager
ExecStart=${INSTALL_DIR}/venv-repo/bin/python local_repository_manager.py --daemon
ExecReload=/bin/kill -HUP \$MAINPID
Restart=always
RestartSec=10
StartLimitInterval=60
StartLimitBurst=3

Environment=PYTHONPATH=${INSTALL_DIR}/services/repository-manager
Environment=AURIEL_CONFIG_PATH=${INSTALL_DIR}/config/repositories/local-package-repository.yml

NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ReadWritePaths=${REPO_DIR} ${INSTALL_DIR}/data /var/log/auriel-ai

[Install]
WantedBy=multi-user.target
EOF
    
    # Reload systemd and enable services
    systemctl daemon-reload
    systemctl enable auriel-repository-manager
}

# Start repository services using Docker Compose
start_repository_services() {
    log "Starting repository services..."
    
    SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
    PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
    
    cd "${PROJECT_ROOT}"
    
    # Create .env file for Docker Compose
    cat > .env.repositories << EOF
INSTALL_DIR=${INSTALL_DIR}
REPO_DIR=${REPO_DIR}
SERVICE_USER=${SERVICE_USER}
SERVICE_GROUP=${SERVICE_GROUP}
EOF
    
    # Start services
    docker-compose -f docker-compose.local-repositories.yml up -d
    
    # Wait for services to start
    log "Waiting for services to start..."
    sleep 30
    
    # Check service health
    check_service_health
}

# Check service health
check_service_health() {
    log "Checking service health..."
    
    services=(
        "http://localhost:5000/v2/"
        "http://localhost:8080/"
        "http://localhost:4873/"
        "http://localhost:8081/health"
        "http://localhost:8082/health"
    )
    
    for service in "${services[@]}"; do
        if curl -s -f "$service" > /dev/null; then
            log "✓ Service healthy: $service"
        else
            warn "✗ Service unhealthy: $service"
        fi
    done
}

# Create management tools
create_management_tools() {
    log "Creating repository management tools..."
    
    mkdir -p "${INSTALL_DIR}/bin"
    
    # Repository status tool
    cat > "${INSTALL_DIR}/bin/repo-status" << 'EOF'
#!/bin/bash
# Repository status check tool

echo "Auriel AI Repository Status"
echo "============================"

# Check Docker Compose services
echo "Docker Services:"
docker-compose -f /opt/auriel-ai/docker-compose.local-repositories.yml ps

echo -e "\nService Health:"
curl -s http://localhost:5000/v2/ > /dev/null && echo "✓ Docker Registry" || echo "✗ Docker Registry"
curl -s http://localhost:8080/ > /dev/null && echo "✓ PyPI Server" || echo "✗ PyPI Server"
curl -s http://localhost:4873/ > /dev/null && echo "✓ NPM Registry" || echo "✗ NPM Registry"
curl -s http://localhost:8081/health > /dev/null && echo "✓ APT Server" || echo "✗ APT Server"
curl -s http://localhost:8082/health > /dev/null && echo "✓ YUM Server" || echo "✗ YUM Server"

echo -e "\nStorage Usage:"
df -h /opt/auriel-ai/repositories
EOF
    
    # Repository bootstrap tool
    cat > "${INSTALL_DIR}/bin/repo-bootstrap" << 'EOF'
#!/bin/bash
# Bootstrap repositories with essential packages

echo "Bootstrapping Auriel AI Repositories..."

# Run repository manager bootstrap
/opt/auriel-ai/venv-repo/bin/python /opt/auriel-ai/services/repository-manager/local_repository_manager.py --bootstrap

echo "Bootstrap completed!"
EOF
    
    # Package installation helper
    cat > "${INSTALL_DIR}/bin/install-package" << 'EOF'
#!/bin/bash
# Install package into local repository

if [ $# -lt 2 ]; then
    echo "Usage: $0 <type> <package_name> [version]"
    echo "Types: python, docker, npm"
    exit 1
fi

TYPE="$1"
PACKAGE="$2"
VERSION="${3:-latest}"

case "$TYPE" in
    python)
        /opt/auriel-ai/venv-repo/bin/python -c "
from services.repository_manager.local_repository_manager import LocalRepositoryManager
manager = LocalRepositoryManager()
if manager.python_manager:
    success = manager.python_manager.download_package('$PACKAGE', '$VERSION' if '$VERSION' != 'latest' else None)
    print('SUCCESS' if success else 'FAILED')
"
        ;;
    docker)
        docker pull "$PACKAGE:$VERSION"
        docker tag "$PACKAGE:$VERSION" "localhost:5000/$PACKAGE:$VERSION"
        docker push "localhost:5000/$PACKAGE:$VERSION"
        ;;
    npm)
        echo "NPM package installation not yet implemented"
        ;;
    *)
        echo "Unknown package type: $TYPE"
        exit 1
        ;;
esac
EOF
    
    # Set permissions
    chmod +x "${INSTALL_DIR}/bin"/*
    chown ${SERVICE_USER}:${SERVICE_GROUP} "${INSTALL_DIR}/bin"/*
    
    # Add to PATH
    cat > "/etc/profile.d/auriel-repositories.sh" << EOF
export PATH="\$PATH:${INSTALL_DIR}/bin"
EOF
}

# Display installation summary
show_summary() {
    log "Local repositories setup completed!"
    echo
    echo "=============================="
    echo "Installation Summary"
    echo "=============================="
    echo "Repository Directory: ${REPO_DIR}"
    echo "Service User: ${SERVICE_USER}"
    echo "Configuration: ${INSTALL_DIR}/config/repositories/"
    echo
    echo "Repository URLs:"
    echo "  Docker Registry: http://localhost:5000"
    echo "  PyPI Server: http://localhost:8080"
    echo "  NPM Registry: http://localhost:4873"
    echo "  APT Server: http://localhost:8081"
    echo "  YUM Server: http://localhost:8082"
    echo "  Management UI: http://localhost:8090"
    echo
    echo "Management Commands:"
    echo "  repo-status         - Check repository status"
    echo "  repo-bootstrap      - Bootstrap with essential packages"
    echo "  install-package     - Install package into repository"
    echo
    echo "Service Management:"
    echo "  docker-compose -f ${PROJECT_ROOT}/docker-compose.local-repositories.yml [start|stop|restart]"
    echo "  systemctl [start|stop|restart] auriel-repository-manager"
    echo
    echo "Next Steps:"
    echo "1. Run bootstrap: repo-bootstrap"
    echo "2. Configure client systems to use local repositories"
    echo "3. Monitor repository status: repo-status"
}

# Main installation function
main() {
    log "Starting Auriel AI Local Repositories setup..."
    
    check_root
    install_dependencies
    create_user
    create_directories
    install_python_dependencies
    setup_docker_registry
    setup_pypi_server
    setup_npm_registry
    setup_apt_repository
    setup_yum_repository
    install_repository_manager
    create_systemd_services
    start_repository_services
    create_management_tools
    
    show_summary
}

# Run main function
main "$@"