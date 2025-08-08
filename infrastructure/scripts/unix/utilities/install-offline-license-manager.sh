#!/bin/bash
# Auriel AI - Offline License Manager Installation Script
# Installs and configures the offline license management system

set -euo pipefail

# Configuration
INSTALL_DIR="/opt/auriel-ai"
SERVICE_USER="auriel-license"
SERVICE_GROUP="auriel-license"
CONFIG_DIR="${INSTALL_DIR}/config"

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
    
    # Detect package manager
    if command -v apt-get >/dev/null 2>&1; then
        apt-get update
        apt-get install -y python3 python3-pip python3-venv openssl sqlite3
    elif command -v yum >/dev/null 2>&1; then
        yum install -y python3 python3-pip openssl sqlite3
    elif command -v dnf >/dev/null 2>&1; then
        dnf install -y python3 python3-pip openssl sqlite3
    else
        warn "Unknown package manager. Please install manually: python3, python3-pip, openssl, sqlite3"
    fi
}

# Create system user
create_user() {
    log "Creating system user and group..."
    
    if ! getent group ${SERVICE_GROUP} >/dev/null 2>&1; then
        groupadd -r ${SERVICE_GROUP}
    fi
    
    if ! getent passwd ${SERVICE_USER} >/dev/null 2>&1; then
        useradd -r -g ${SERVICE_GROUP} -d ${INSTALL_DIR} -s /bin/false \
                -c "Auriel AI License Manager" ${SERVICE_USER}
    fi
}

# Create directory structure
create_directories() {
    log "Creating directory structure..."
    
    directories=(
        "${INSTALL_DIR}"
        "${INSTALL_DIR}/services/license-manager"
        "${INSTALL_DIR}/config"
        "${INSTALL_DIR}/licenses"
        "${INSTALL_DIR}/licenses/backup"
        "${INSTALL_DIR}/keys"
        "${INSTALL_DIR}/keys/backup"
        "${INSTALL_DIR}/data"
        "${INSTALL_DIR}/logs"
        "/var/log/auriel-ai"
    )
    
    for dir in "${directories[@]}"; do
        mkdir -p "${dir}"
        chown ${SERVICE_USER}:${SERVICE_GROUP} "${dir}"
        chmod 755 "${dir}"
    done
    
    # Set restrictive permissions for sensitive directories
    chmod 700 "${INSTALL_DIR}/licenses" "${INSTALL_DIR}/keys"
}

# Install Python dependencies
install_python_dependencies() {
    log "Installing Python dependencies..."
    
    # Create virtual environment
    python3 -m venv ${INSTALL_DIR}/venv
    source ${INSTALL_DIR}/venv/bin/activate
    
    # Install required packages
    pip install --upgrade pip
    pip install cryptography psutil pyyaml
    
    # Set ownership
    chown -R ${SERVICE_USER}:${SERVICE_GROUP} ${INSTALL_DIR}/venv
}

# Copy service files
install_service_files() {
    log "Installing service files..."
    
    # Get script directory
    SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
    PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
    
    # Copy license manager service
    cp "${PROJECT_ROOT}/services/license-manager/offline_license_manager.py" \
       "${INSTALL_DIR}/services/license-manager/"
    cp "${PROJECT_ROOT}/services/license-manager/license_generator.py" \
       "${INSTALL_DIR}/services/license-manager/"
    
    # Copy configuration
    cp "${PROJECT_ROOT}/config/auth/offline-license-manager.yml" \
       "${CONFIG_DIR}/"
    
    # Copy systemd service
    cp "${PROJECT_ROOT}/config/systemd/auriel-license-manager.service" \
       "/etc/systemd/system/"
    
    # Set permissions
    chown -R ${SERVICE_USER}:${SERVICE_GROUP} ${INSTALL_DIR}/services
    chmod 755 ${INSTALL_DIR}/services/license-manager/*.py
}

# Generate encryption keys
generate_keys() {
    log "Generating encryption keys..."
    
    KEY_DIR="${INSTALL_DIR}/keys"
    
    # Generate license signing keys
    openssl genrsa -out "${KEY_DIR}/license_private.pem" 4096
    openssl rsa -in "${KEY_DIR}/license_private.pem" -pubout -out "${KEY_DIR}/license_public.pem"
    
    # Generate license encryption key
    openssl rand -base64 32 > "${KEY_DIR}/license.key"
    
    # Set restrictive permissions
    chmod 600 "${KEY_DIR}"/*
    chown ${SERVICE_USER}:${SERVICE_GROUP} "${KEY_DIR}"/*
    
    # Create backup copies
    cp "${KEY_DIR}/license_private.pem" "${KEY_DIR}/backup/"
    cp "${KEY_DIR}/license_public.pem" "${KEY_DIR}/backup/"
    cp "${KEY_DIR}/license.key" "${KEY_DIR}/backup/"
    
    log "Keys generated and saved to ${KEY_DIR}"
    log "IMPORTANT: Back up the private key securely!"
}

# Configure systemd service
configure_service() {
    log "Configuring systemd service..."
    
    # Reload systemd
    systemctl daemon-reload
    
    # Enable service
    systemctl enable auriel-license-manager
    
    log "Service configured. Use 'systemctl start auriel-license-manager' to start"
}

# Create configuration file
create_config() {
    log "Creating configuration file..."
    
    # Update configuration with correct paths
    sed -i "s|/opt/auriel-ai/|${INSTALL_DIR}/|g" "${CONFIG_DIR}/offline-license-manager.yml"
    
    # Set ownership
    chown ${SERVICE_USER}:${SERVICE_GROUP} "${CONFIG_DIR}/offline-license-manager.yml"
    chmod 644 "${CONFIG_DIR}/offline-license-manager.yml"
}

# Create license management tools
create_tools() {
    log "Creating license management tools..."
    
    # Create license installation script
    cat > "${INSTALL_DIR}/bin/install-license" << 'EOF'
#!/bin/bash
# License installation helper script

if [ $# -ne 1 ]; then
    echo "Usage: $0 <license_file>"
    exit 1
fi

LICENSE_FILE="$1"

if [ ! -f "$LICENSE_FILE" ]; then
    echo "Error: License file not found: $LICENSE_FILE"
    exit 1
fi

# Install license using the license manager
python3 /opt/auriel-ai/services/license-manager/offline_license_manager.py \
    --config /opt/auriel-ai/config/offline-license-manager.yml \
    --install "$LICENSE_FILE"

if [ $? -eq 0 ]; then
    echo "License installed successfully"
    systemctl restart auriel-license-manager
else
    echo "License installation failed"
    exit 1
fi
EOF

    # Create license status check script
    cat > "${INSTALL_DIR}/bin/check-license" << 'EOF'
#!/bin/bash
# License status check script

python3 /opt/auriel-ai/services/license-manager/offline_license_manager.py \
    --config /opt/auriel-ai/config/offline-license-manager.yml \
    --status
EOF

    # Create hardware fingerprint generator
    python3 "${INSTALL_DIR}/services/license-manager/license_generator.py" \
        --create-fingerprint-tool "${INSTALL_DIR}/bin/generate-fingerprint"
    
    # Set permissions
    mkdir -p "${INSTALL_DIR}/bin"
    chmod 755 "${INSTALL_DIR}/bin"/*
    chown ${SERVICE_USER}:${SERVICE_GROUP} "${INSTALL_DIR}/bin"/*
    
    # Add to PATH
    cat > "/etc/profile.d/auriel-ai.sh" << EOF
export PATH="\$PATH:${INSTALL_DIR}/bin"
EOF
    
    log "License management tools installed to ${INSTALL_DIR}/bin"
}

# Display installation summary
show_summary() {
    log "Installation completed successfully!"
    echo
    echo "=============================="
    echo "Installation Summary"
    echo "=============================="
    echo "Install Directory: ${INSTALL_DIR}"
    echo "Service User: ${SERVICE_USER}"
    echo "Configuration: ${CONFIG_DIR}/offline-license-manager.yml"
    echo "License Directory: ${INSTALL_DIR}/licenses"
    echo "Keys Directory: ${INSTALL_DIR}/keys"
    echo
    echo "Available Commands:"
    echo "  install-license <file>  - Install a license file"
    echo "  check-license          - Check current license status"
    echo "  generate-fingerprint   - Generate hardware fingerprint"
    echo
    echo "Service Management:"
    echo "  systemctl start auriel-license-manager"
    echo "  systemctl stop auriel-license-manager"
    echo "  systemctl status auriel-license-manager"
    echo
    echo "Next Steps:"
    echo "1. Generate hardware fingerprint: generate-fingerprint"
    echo "2. Request license from Auriel AI with the fingerprint"
    echo "3. Install received license: install-license <license_file>"
    echo "4. Start the service: systemctl start auriel-license-manager"
    echo
    warn "IMPORTANT: Backup the private key: ${INSTALL_DIR}/keys/license_private.pem"
}

# Main installation function
main() {
    log "Starting Auriel AI Offline License Manager installation..."
    
    check_root
    install_dependencies
    create_user
    create_directories
    install_python_dependencies
    install_service_files
    create_config
    generate_keys
    create_tools
    configure_service
    
    show_summary
}

# Run main function
main "$@"