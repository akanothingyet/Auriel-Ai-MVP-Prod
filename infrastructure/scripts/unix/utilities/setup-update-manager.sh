#!/bin/bash
# Auriel AI - Update Manager Setup Script
# Sets up internal update management for air-gapped deployments

set -euo pipefail

# Configuration
INSTALL_DIR="/opt/auriel-ai"
SERVICE_USER="auriel-update"
SERVICE_GROUP="auriel-update"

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
            python3 python3-pip python3-venv \
            sqlite3 \
            curl wget \
            tar gzip \
            rsync \
            systemd \
            cron
    elif command -v yum >/dev/null 2>&1; then
        yum install -y \
            python3 python3-pip \
            sqlite3 \
            curl wget \
            tar gzip \
            rsync \
            systemd \
            cronie
    elif command -v dnf >/dev/null 2>&1; then
        dnf install -y \
            python3 python3-pip \
            sqlite3 \
            curl wget \
            tar gzip \
            rsync \
            systemd \
            cronie
    else
        warn "Unknown package manager. Please install dependencies manually."
    fi
}

# Create system user for update manager
create_user() {
    log "Creating update manager service user..."
    
    if ! getent group ${SERVICE_GROUP} >/dev/null 2>&1; then
        groupadd -r ${SERVICE_GROUP}
    fi
    
    if ! getent passwd ${SERVICE_USER} >/dev/null 2>&1; then
        useradd -r -g ${SERVICE_GROUP} -d ${INSTALL_DIR} -s /bin/false \
                -c "Auriel AI Update Manager" ${SERVICE_USER}
    fi
}

# Create directory structure
create_directories() {
    log "Creating update manager directory structure..."
    
    directories=(
        "${INSTALL_DIR}/services/update-manager"
        "${INSTALL_DIR}/updates"
        "${INSTALL_DIR}/updates/incoming"
        "${INSTALL_DIR}/updates/processed"
        "${INSTALL_DIR}/updates/archive"
        "${INSTALL_DIR}/backups"
        "${INSTALL_DIR}/backups/system"
        "${INSTALL_DIR}/backups/components"
        "${INSTALL_DIR}/data"
        "${INSTALL_DIR}/keys"
        "/var/log/auriel-ai"
        "/tmp/auriel-update-sandbox"
    )
    
    for dir in "${directories[@]}"; do
        mkdir -p "${dir}"
        chown ${SERVICE_USER}:${SERVICE_GROUP} "${dir}"
        chmod 755 "${dir}"
    done
    
    # Set restrictive permissions for sensitive directories
    chmod 700 "${INSTALL_DIR}/keys"
    chmod 700 "${INSTALL_DIR}/backups"
    chmod 700 "/tmp/auriel-update-sandbox"
}

# Install Python dependencies
install_python_dependencies() {
    log "Installing Python dependencies for update manager..."
    
    # Create virtual environment
    python3 -m venv ${INSTALL_DIR}/venv-update
    source ${INSTALL_DIR}/venv-update/bin/activate
    
    # Install required packages
    pip install --upgrade pip
    pip install \
        pyyaml \
        cryptography \
        semver \
        requests \
        click \
        python-dotenv
    
    # Set ownership
    chown -R ${SERVICE_USER}:${SERVICE_GROUP} ${INSTALL_DIR}/venv-update
}

# Install update manager service
install_update_manager() {
    log "Installing update manager service..."
    
    SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
    PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
    
    # Copy service files
    mkdir -p "${INSTALL_DIR}/services/update-manager"
    cp "${PROJECT_ROOT}/services/update-manager/internal_update_manager.py" \
       "${INSTALL_DIR}/services/update-manager/"
    
    # Copy configuration
    cp "${PROJECT_ROOT}/config/update-manager.yml" \
       "${INSTALL_DIR}/config/"
    
    # Set permissions
    chown -R ${SERVICE_USER}:${SERVICE_GROUP} "${INSTALL_DIR}/services/update-manager"
    chown ${SERVICE_USER}:${SERVICE_GROUP} "${INSTALL_DIR}/config/update-manager.yml"
    chmod 755 "${INSTALL_DIR}/services/update-manager/internal_update_manager.py"
    chmod 644 "${INSTALL_DIR}/config/update-manager.yml"
}

# Generate signing keys for update packages
generate_keys() {
    log "Generating update signing keys..."
    
    KEY_DIR="${INSTALL_DIR}/keys"
    
    # Generate update signing keys
    openssl genrsa -out "${KEY_DIR}/update_private.pem" 4096
    openssl rsa -in "${KEY_DIR}/update_private.pem" -pubout -out "${KEY_DIR}/update_public.pem"
    
    # Set restrictive permissions
    chmod 600 "${KEY_DIR}"/*
    chown ${SERVICE_USER}:${SERVICE_GROUP} "${KEY_DIR}"/*
    
    log "Update signing keys generated and saved to ${KEY_DIR}"
    log "IMPORTANT: Back up the private key securely!"
}

# Create systemd service
create_systemd_service() {
    log "Creating systemd service..."
    
    # Update Manager service
    cat > "/etc/systemd/system/auriel-update-manager.service" << EOF
[Unit]
Description=Auriel AI Update Manager
Documentation=https://docs.auriel-ai.com/updates
After=network.target

[Service]
Type=simple
User=${SERVICE_USER}
Group=${SERVICE_GROUP}
WorkingDirectory=${INSTALL_DIR}/services/update-manager
ExecStart=${INSTALL_DIR}/venv-update/bin/python internal_update_manager.py --daemon
ExecReload=/bin/kill -HUP \$MAINPID
Restart=always
RestartSec=10
StartLimitInterval=60
StartLimitBurst=3

Environment=PYTHONPATH=${INSTALL_DIR}/services/update-manager
Environment=AURIEL_CONFIG_PATH=${INSTALL_DIR}/config/update-manager.yml

# Security settings
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=${INSTALL_DIR}/updates ${INSTALL_DIR}/backups ${INSTALL_DIR}/data /var/log/auriel-ai /tmp/auriel-update-sandbox
CapabilityBoundingSet=CAP_DAC_OVERRIDE

# Resource limits
LimitNOFILE=65536
LimitNPROC=4096

[Install]
WantedBy=multi-user.target
EOF
    
    # Reload systemd and enable service
    systemctl daemon-reload
    systemctl enable auriel-update-manager
}

# Create update management tools
create_management_tools() {
    log "Creating update management tools..."
    
    mkdir -p "${INSTALL_DIR}/bin"
    
    # Update status tool
    cat > "${INSTALL_DIR}/bin/update-status" << 'EOF'
#!/bin/bash
# Update status check tool

echo "Auriel AI Update Status"
echo "======================="

# Run update manager status check
/opt/auriel-ai/venv-update/bin/python /opt/auriel-ai/services/update-manager/internal_update_manager.py --status

echo -e "\nService Status:"
systemctl is-active auriel-update-manager && echo "✓ Update Manager Service" || echo "✗ Update Manager Service"

echo -e "\nUpdate Directory:"
ls -la /opt/auriel-ai/updates/

echo -e "\nBackup Directory:"
ls -la /opt/auriel-ai/backups/
EOF
    
    # Install update tool
    cat > "${INSTALL_DIR}/bin/install-update" << 'EOF'
#!/bin/bash
# Install update package tool

if [ $# -ne 1 ]; then
    echo "Usage: $0 <update_package_file>"
    exit 1
fi

UPDATE_FILE="$1"

if [ ! -f "$UPDATE_FILE" ]; then
    echo "Error: Update package not found: $UPDATE_FILE"
    exit 1
fi

echo "Installing update package: $UPDATE_FILE"

# Copy to incoming directory
cp "$UPDATE_FILE" /opt/auriel-ai/updates/incoming/

# Import the package
/opt/auriel-ai/venv-update/bin/python /opt/auriel-ai/services/update-manager/internal_update_manager.py \
    --import-package "/opt/auriel-ai/updates/incoming/$(basename "$UPDATE_FILE")"

if [ $? -eq 0 ]; then
    echo "Update package imported successfully"
    echo "Use 'list-updates' to see available updates"
    echo "Use 'apply-update <package_id>' to install"
else
    echo "Failed to import update package"
    exit 1
fi
EOF
    
    # List updates tool
    cat > "${INSTALL_DIR}/bin/list-updates" << 'EOF'
#!/bin/bash
# List available updates tool

echo "Available Updates:"
echo "=================="

/opt/auriel-ai/venv-update/bin/python /opt/auriel-ai/services/update-manager/internal_update_manager.py --list-updates
EOF
    
    # Apply update tool
    cat > "${INSTALL_DIR}/bin/apply-update" << 'EOF'
#!/bin/bash
# Apply update tool

if [ $# -ne 1 ]; then
    echo "Usage: $0 <package_id>"
    exit 1
fi

PACKAGE_ID="$1"

echo "Applying update: $PACKAGE_ID"
echo "WARNING: This may restart system services"
read -p "Continue? (y/N): " -r
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Update cancelled"
    exit 1
fi

/opt/auriel-ai/venv-update/bin/python /opt/auriel-ai/services/update-manager/internal_update_manager.py \
    --install-update "$PACKAGE_ID"

if [ $? -eq 0 ]; then
    echo "Update applied successfully"
    echo "Check system status to verify everything is working"
else
    echo "Update failed"
    echo "Check logs: tail -f /var/log/auriel-ai/update-manager.log"
    exit 1
fi
EOF
    
    # Create update package tool
    cat > "${INSTALL_DIR}/bin/create-update" << 'EOF'
#!/bin/bash
# Create update package tool

if [ $# -lt 5 ]; then
    echo "Usage: $0 <name> <version> <component> <files_dir> <description> [scripts_dir]"
    echo "Example: $0 'Core Update' '1.2.0' 'auriel-ai' '/tmp/update-files' 'Bug fixes and improvements' '/tmp/scripts'"
    exit 1
fi

NAME="$1"
VERSION="$2"  
COMPONENT="$3"
FILES_DIR="$4"
DESCRIPTION="$5"
SCRIPTS_DIR="${6:-}"

echo "Creating update package..."
echo "Name: $NAME"
echo "Version: $VERSION"
echo "Component: $COMPONENT"
echo "Files: $FILES_DIR"
echo "Description: $DESCRIPTION"

# This would integrate with the UpdatePackageBuilder class
# For now, show what would be done
echo "Update package creation requires Python integration"
echo "Use the UpdatePackageBuilder class in internal_update_manager.py"
EOF
    
    # Set permissions
    chmod +x "${INSTALL_DIR}/bin"/*
    chown ${SERVICE_USER}:${SERVICE_GROUP} "${INSTALL_DIR}/bin"/*
    
    # Add to PATH
    cat > "/etc/profile.d/auriel-updates.sh" << EOF
export PATH="\$PATH:${INSTALL_DIR}/bin"
EOF
}

# Create USB auto-mount configuration
setup_usb_auto_mount() {
    log "Setting up USB auto-mount for update packages..."
    
    # Create mount point
    mkdir -p /media/auriel-updates
    chown ${SERVICE_USER}:${SERVICE_GROUP} /media/auriel-updates
    
    # Create udev rule for USB auto-processing
    cat > "/etc/udev/rules.d/99-auriel-updates.rules" << EOF
# Auriel AI Update USB Auto-mount
ACTION=="add", KERNEL=="sd[a-z][0-9]", SUBSYSTEM=="block", ENV{ID_FS_TYPE}!="", RUN+="/opt/auriel-ai/bin/process-usb-updates %k"
EOF
    
    # Create USB processing script
    cat > "${INSTALL_DIR}/bin/process-usb-updates" << 'EOF'
#!/bin/bash
# Process updates from USB drive

DEVICE="/dev/$1"
MOUNT_POINT="/media/auriel-updates"

# Mount the device
mkdir -p "$MOUNT_POINT"
mount "$DEVICE" "$MOUNT_POINT" 2>/dev/null

if [ $? -eq 0 ]; then
    # Look for update packages
    find "$MOUNT_POINT" -name "*.aup" | while read -r update_file; do
        echo "Found update package: $update_file"
        
        # Copy to incoming directory
        cp "$update_file" /opt/auriel-ai/updates/incoming/
        
        # Import the package
        /opt/auriel-ai/venv-update/bin/python /opt/auriel-ai/services/update-manager/internal_update_manager.py \
            --import-package "/opt/auriel-ai/updates/incoming/$(basename "$update_file")"
        
        # Log the action
        echo "$(date): Imported update from USB: $(basename "$update_file")" >> /var/log/auriel-ai/usb-updates.log
    done
    
    # Unmount
    umount "$MOUNT_POINT"
    rmdir "$MOUNT_POINT" 2>/dev/null
fi
EOF
    
    chmod +x "${INSTALL_DIR}/bin/process-usb-updates"
    
    # Reload udev rules
    udevadm control --reload-rules
}

# Create version file
create_version_file() {
    log "Creating version file..."
    
    # Create version file for Auriel AI
    cat > "${INSTALL_DIR}/VERSION" << EOF
1.0.0
EOF
    
    chown ${SERVICE_USER}:${SERVICE_GROUP} "${INSTALL_DIR}/VERSION"
    chmod 644 "${INSTALL_DIR}/VERSION"
}

# Display installation summary
show_summary() {
    log "Update manager setup completed!"
    echo
    echo "=============================="
    echo "Installation Summary"
    echo "=============================="
    echo "Update Manager Directory: ${INSTALL_DIR}/services/update-manager"
    echo "Service User: ${SERVICE_USER}"
    echo "Configuration: ${INSTALL_DIR}/config/update-manager.yml"
    echo "Updates Directory: ${INSTALL_DIR}/updates"
    echo "Backups Directory: ${INSTALL_DIR}/backups"
    echo "Keys Directory: ${INSTALL_DIR}/keys"
    echo
    echo "Management Commands:"
    echo "  update-status      - Check update manager status"
    echo "  list-updates       - List available updates"
    echo "  install-update     - Import update package from file"
    echo "  apply-update       - Apply imported update"
    echo "  create-update      - Create update package"
    echo
    echo "Service Management:"
    echo "  systemctl start auriel-update-manager"
    echo "  systemctl stop auriel-update-manager"
    echo "  systemctl status auriel-update-manager"
    echo
    echo "Log Files:"
    echo "  Update Manager: /var/log/auriel-ai/update-manager.log"
    echo "  Update Audit: /var/log/auriel-ai/update-audit.log"
    echo "  USB Updates: /var/log/auriel-ai/usb-updates.log"
    echo
    echo "Next Steps:"
    echo "1. Start the service: systemctl start auriel-update-manager"
    echo "2. Create update packages using the UpdatePackageBuilder"
    echo "3. Test update installation with a sample package"
    echo "4. Configure USB auto-mounting for update distribution"
    echo
    warn "IMPORTANT: Backup the private key: ${INSTALL_DIR}/keys/update_private.pem"
}

# Main installation function
main() {
    log "Starting Auriel AI Update Manager setup..."
    
    check_root
    install_dependencies
    create_user
    create_directories
    install_python_dependencies
    install_update_manager
    generate_keys
    create_systemd_service
    create_management_tools
    setup_usb_auto_mount
    create_version_file
    
    show_summary
}

# Run main function
main "$@"