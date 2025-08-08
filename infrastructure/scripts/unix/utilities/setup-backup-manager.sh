#!/bin/bash
# Auriel AI - Backup Manager Setup Script  
# Sets up disconnected backup management for air-gapped deployments

set -euo pipefail

# Configuration
INSTALL_DIR="/opt/auriel-ai"
SERVICE_USER="auriel-backup"
SERVICE_GROUP="auriel-backup"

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
            tar gzip bzip2 xz-utils \
            rsync \
            systemd \
            cron \
            psmisc \
            lsof \
            ntfs-3g \
            exfat-fuse \
            cryptsetup
    elif command -v yum >/dev/null 2>&1; then
        yum install -y \
            python3 python3-pip \
            sqlite3 \
            tar gzip bzip2 xz \
            rsync \
            systemd \
            cronie \
            psmisc \
            lsof \
            ntfs-3g \
            exfat-utils \
            cryptsetup
    elif command -v dnf >/dev/null 2>&1; then
        dnf install -y \
            python3 python3-pip \
            sqlite3 \
            tar gzip bzip2 xz \
            rsync \
            systemd \
            cronie \
            psmisc \
            lsof \
            ntfs-3g \
            exfat-utils \
            cryptsetup
    else
        warn "Unknown package manager. Please install dependencies manually."
    fi
}

# Create system user for backup manager
create_user() {
    log "Creating backup manager service user..."
    
    if ! getent group ${SERVICE_GROUP} >/dev/null 2>&1; then
        groupadd -r ${SERVICE_GROUP}
    fi
    
    if ! getent passwd ${SERVICE_USER} >/dev/null 2>&1; then
        useradd -r -g ${SERVICE_GROUP} -d ${INSTALL_DIR} -s /bin/false \
                -c "Auriel AI Backup Manager" ${SERVICE_USER}
    fi
    
    # Add user to backup-related groups
    usermod -aG disk ${SERVICE_USER}
}

# Create directory structure
create_directories() {
    log "Creating backup manager directory structure..."
    
    directories=(
        "${INSTALL_DIR}/services/backup-manager"
        "${INSTALL_DIR}/backups"
        "${INSTALL_DIR}/backups/full"
        "${INSTALL_DIR}/backups/incremental"
        "${INSTALL_DIR}/backups/differential"
        "${INSTALL_DIR}/backups/exports"
        "${INSTALL_DIR}/backups/temp"
        "${INSTALL_DIR}/keys"
        "${INSTALL_DIR}/data"
        "/var/log/auriel-ai"
        "/media/auriel-backup"
    )
    
    for dir in "${directories[@]}"; do
        mkdir -p "${dir}"
        chown ${SERVICE_USER}:${SERVICE_GROUP} "${dir}"
        chmod 755 "${dir}"
    done
    
    # Set restrictive permissions for sensitive directories
    chmod 700 "${INSTALL_DIR}/keys"
    chmod 750 "${INSTALL_DIR}/backups"
    chmod 700 "${INSTALL_DIR}/backups/temp"
}

# Install Python dependencies
install_python_dependencies() {
    log "Installing Python dependencies for backup manager..."
    
    # Create virtual environment
    python3 -m venv ${INSTALL_DIR}/venv-backup
    source ${INSTALL_DIR}/venv-backup/bin/activate
    
    # Install required packages
    pip install --upgrade pip
    pip install \
        pyyaml \
        cryptography \
        psutil \
        schedule \
        click \
        python-dotenv
    
    # Set ownership
    chown -R ${SERVICE_USER}:${SERVICE_GROUP} ${INSTALL_DIR}/venv-backup
}

# Install backup manager service
install_backup_manager() {
    log "Installing backup manager service..."
    
    SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
    PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
    
    # Copy service files
    mkdir -p "${INSTALL_DIR}/services/backup-manager"
    cp "${PROJECT_ROOT}/services/backup-manager/disconnected_backup_manager.py" \
       "${INSTALL_DIR}/services/backup-manager/"
    
    # Copy configuration
    cp "${PROJECT_ROOT}/config/backup-manager.yml" \
       "${INSTALL_DIR}/config/"
    
    # Set permissions
    chown -R ${SERVICE_USER}:${SERVICE_GROUP} "${INSTALL_DIR}/services/backup-manager"
    chown ${SERVICE_USER}:${SERVICE_GROUP} "${INSTALL_DIR}/config/backup-manager.yml"
    chmod 755 "${INSTALL_DIR}/services/backup-manager/disconnected_backup_manager.py"
    chmod 644 "${INSTALL_DIR}/config/backup-manager.yml"
}

# Generate encryption keys
generate_keys() {
    log "Generating backup encryption keys..."
    
    KEY_DIR="${INSTALL_DIR}/keys"
    
    # Generate backup encryption key
    python3 -c "
from cryptography.fernet import Fernet
key = Fernet.generate_key()
with open('${KEY_DIR}/backup.key', 'wb') as f:
    f.write(key)
"
    
    # Set restrictive permissions
    chmod 600 "${KEY_DIR}/backup.key"
    chown ${SERVICE_USER}:${SERVICE_GROUP} "${KEY_DIR}/backup.key"
    
    log "Backup encryption key generated and saved to ${KEY_DIR}/backup.key"
    log "IMPORTANT: Back up this key securely!"
}

# Create systemd service
create_systemd_service() {
    log "Creating systemd services..."
    
    # Backup Manager service
    cat > "/etc/systemd/system/auriel-backup-manager.service" << EOF
[Unit]
Description=Auriel AI Backup Manager
Documentation=https://docs.auriel-ai.com/backup
After=network.target

[Service]
Type=simple
User=${SERVICE_USER}
Group=${SERVICE_GROUP}
WorkingDirectory=${INSTALL_DIR}/services/backup-manager
ExecStart=${INSTALL_DIR}/venv-backup/bin/python disconnected_backup_manager.py --daemon
ExecReload=/bin/kill -HUP \$MAINPID
Restart=always
RestartSec=10
StartLimitInterval=60
StartLimitBurst=3

Environment=PYTHONPATH=${INSTALL_DIR}/services/backup-manager
Environment=AURIEL_CONFIG_PATH=${INSTALL_DIR}/config/backup-manager.yml

# Security settings
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=${INSTALL_DIR}/backups ${INSTALL_DIR}/data /var/log/auriel-ai /media/auriel-backup
CapabilityBoundingSet=CAP_DAC_OVERRIDE CAP_FOWNER

# Resource limits
LimitNOFILE=65536
LimitNPROC=4096

[Install]
WantedBy=multi-user.target
EOF
    
    # Backup scheduler service (for cron-like scheduling)
    cat > "/etc/systemd/system/auriel-backup-scheduler.service" << EOF
[Unit]
Description=Auriel AI Backup Scheduler
Documentation=https://docs.auriel-ai.com/backup
After=auriel-backup-manager.service
Wants=auriel-backup-manager.service

[Service]
Type=simple
User=${SERVICE_USER}
Group=${SERVICE_GROUP}
WorkingDirectory=${INSTALL_DIR}/services/backup-manager
ExecStart=${INSTALL_DIR}/venv-backup/bin/python -c "
import time
import schedule
import subprocess
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('backup-scheduler')

# Load predefined jobs and schedules from config
# This would read the config and schedule backup jobs
# For now, just a placeholder that runs every hour

def run_scheduled_backups():
    logger.info('Checking for scheduled backups...')
    # Implementation would check database for due backups
    pass

schedule.every().hour.do(run_scheduled_backups)

logger.info('Backup scheduler started')
while True:
    schedule.run_pending()
    time.sleep(60)
"
Restart=always
RestartSec=30

[Install]
WantedBy=multi-user.target
EOF
    
    # Reload systemd and enable services
    systemctl daemon-reload
    systemctl enable auriel-backup-manager
    systemctl enable auriel-backup-scheduler
}

# Create backup management tools
create_management_tools() {
    log "Creating backup management tools..."
    
    mkdir -p "${INSTALL_DIR}/bin"
    
    # Backup status tool
    cat > "${INSTALL_DIR}/bin/backup-status" << 'EOF'
#!/bin/bash
# Backup status check tool

echo "Auriel AI Backup Status"
echo "======================"

# Run backup manager status check
/opt/auriel-ai/venv-backup/bin/python /opt/auriel-ai/services/backup-manager/disconnected_backup_manager.py --status

echo -e "\nService Status:"
systemctl is-active auriel-backup-manager && echo "✓ Backup Manager Service" || echo "✗ Backup Manager Service"
systemctl is-active auriel-backup-scheduler && echo "✓ Backup Scheduler Service" || echo "✗ Backup Scheduler Service"

echo -e "\nBackup Directory Usage:"
df -h /opt/auriel-ai/backups

echo -e "\nRecent Backups:"
ls -lah /opt/auriel-ai/backups/*/
EOF
    
    # Create backup job tool
    cat > "${INSTALL_DIR}/bin/create-backup-job" << 'EOF'
#!/bin/bash
# Create backup job tool

if [ $# -lt 2 ]; then
    echo "Usage: $0 <job_name> <source_path1> [source_path2 ...]"
    echo "Example: $0 'Config Backup' /opt/auriel-ai/config /etc/systemd/system"
    exit 1
fi

JOB_NAME="$1"
shift
SOURCE_PATHS=("$@")

echo "Creating backup job: $JOB_NAME"
echo "Source paths: ${SOURCE_PATHS[*]}"

# Call Python script to create job
/opt/auriel-ai/venv-backup/bin/python /opt/auriel-ai/services/backup-manager/disconnected_backup_manager.py \
    --create-job "$JOB_NAME" "${SOURCE_PATHS[@]}"

if [ $? -eq 0 ]; then
    echo "Backup job created successfully"
else
    echo "Failed to create backup job"
    exit 1
fi
EOF
    
    # Run backup tool
    cat > "${INSTALL_DIR}/bin/run-backup" << 'EOF'
#!/bin/bash
# Run backup job tool

if [ $# -ne 1 ]; then
    echo "Usage: $0 <job_id>"
    echo "Use 'list-backup-jobs' to see available jobs"
    exit 1
fi

JOB_ID="$1"

echo "Running backup job: $JOB_ID"

/opt/auriel-ai/venv-backup/bin/python /opt/auriel-ai/services/backup-manager/disconnected_backup_manager.py \
    --run-backup "$JOB_ID"

if [ $? -eq 0 ]; then
    echo "Backup completed successfully"
else
    echo "Backup failed"
    echo "Check logs: tail -f /var/log/auriel-ai/backup-manager.log"
    exit 1
fi
EOF
    
    # List backup jobs tool
    cat > "${INSTALL_DIR}/bin/list-backup-jobs" << 'EOF'
#!/bin/bash
# List backup jobs tool

echo "Backup Jobs:"
echo "============"

/opt/auriel-ai/venv-backup/bin/python /opt/auriel-ai/services/backup-manager/disconnected_backup_manager.py --list-jobs
EOF
    
    # List backups tool
    cat > "${INSTALL_DIR}/bin/list-backups" << 'EOF'
#!/bin/bash
# List backups tool

if [ $# -eq 0 ]; then
    echo "Usage: $0 <job_id>"
    echo "Use 'list-backup-jobs' to see available job IDs"
    exit 1
fi

JOB_ID="$1"

echo "Backups for job: $JOB_ID"
echo "========================"

/opt/auriel-ai/venv-backup/bin/python /opt/auriel-ai/services/backup-manager/disconnected_backup_manager.py --list-backups "$JOB_ID"
EOF
    
    # Restore backup tool
    cat > "${INSTALL_DIR}/bin/restore-backup" << 'EOF'
#!/bin/bash
# Restore backup tool

if [ $# -lt 1 ] || [ $# -gt 2 ]; then
    echo "Usage: $0 <backup_id> [restore_path]"
    echo "If restore_path is not specified, will restore to /tmp/auriel-restore"
    exit 1
fi

BACKUP_ID="$1"
RESTORE_PATH="${2:-/tmp/auriel-restore}"

echo "Restoring backup: $BACKUP_ID"
echo "Restore path: $RESTORE_PATH"
echo "WARNING: This will extract files to the specified path"
read -p "Continue? (y/N): " -r
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Restore cancelled"
    exit 1
fi

/opt/auriel-ai/venv-backup/bin/python /opt/auriel-ai/services/backup-manager/disconnected_backup_manager.py \
    --restore "$BACKUP_ID" "$RESTORE_PATH"

if [ $? -eq 0 ]; then
    echo "Restore completed successfully"
    echo "Files restored to: $RESTORE_PATH"
else
    echo "Restore failed"
    exit 1
fi
EOF
    
    # Export backup tool
    cat > "${INSTALL_DIR}/bin/export-backup" << 'EOF'
#!/bin/bash
# Export backup to external media tool

if [ $# -ne 2 ]; then
    echo "Usage: $0 <backup_id> <export_path>"
    echo "Example: $0 abc123 /media/usb-drive"
    exit 1
fi

BACKUP_ID="$1"
EXPORT_PATH="$2"

if [ ! -d "$EXPORT_PATH" ]; then
    echo "Error: Export path does not exist: $EXPORT_PATH"
    exit 1
fi

echo "Exporting backup: $BACKUP_ID"
echo "Export path: $EXPORT_PATH"

/opt/auriel-ai/venv-backup/bin/python /opt/auriel-ai/services/backup-manager/disconnected_backup_manager.py \
    --export "$BACKUP_ID" "$EXPORT_PATH"

if [ $? -eq 0 ]; then
    echo "Export completed successfully"
    echo "Backup exported to: $EXPORT_PATH"
else
    echo "Export failed"
    exit 1
fi
EOF
    
    # Set permissions
    chmod +x "${INSTALL_DIR}/bin"/*
    chown ${SERVICE_USER}:${SERVICE_GROUP} "${INSTALL_DIR}/bin"/*
    
    # Add to PATH
    cat > "/etc/profile.d/auriel-backup.sh" << EOF
export PATH="\$PATH:${INSTALL_DIR}/bin"
EOF
}

# Setup USB auto-mount for backups
setup_usb_backup() {
    log "Setting up USB auto-mount for backup exports..."
    
    # Create udev rule for USB auto-mount
    cat > "/etc/udev/rules.d/99-auriel-backup-usb.rules" << EOF
# Auriel AI Backup USB Auto-mount
ACTION=="add", KERNEL=="sd[a-z][0-9]", SUBSYSTEM=="block", ENV{ID_FS_TYPE}!="", RUN+="/opt/auriel-ai/bin/mount-backup-usb %k"
ACTION=="remove", KERNEL=="sd[a-z][0-9]", SUBSYSTEM=="block", RUN+="/opt/auriel-ai/bin/unmount-backup-usb %k"
EOF
    
    # Create USB mount script
    cat > "${INSTALL_DIR}/bin/mount-backup-usb" << 'EOF'
#!/bin/bash
# Mount USB drive for backup export

DEVICE="/dev/$1"
MOUNT_POINT="/media/auriel-backup"

# Create mount point
mkdir -p "$MOUNT_POINT"

# Mount the device
mount "$DEVICE" "$MOUNT_POINT" 2>/dev/null

if [ $? -eq 0 ]; then
    echo "$(date): USB backup device mounted: $DEVICE -> $MOUNT_POINT" >> /var/log/auriel-ai/usb-backup.log
    chown auriel-backup:auriel-backup "$MOUNT_POINT"
    chmod 755 "$MOUNT_POINT"
else
    echo "$(date): Failed to mount USB backup device: $DEVICE" >> /var/log/auriel-ai/usb-backup.log
fi
EOF
    
    # Create USB unmount script
    cat > "${INSTALL_DIR}/bin/unmount-backup-usb" << 'EOF'
#!/bin/bash
# Unmount USB drive

MOUNT_POINT="/media/auriel-backup"

# Unmount if mounted
if mountpoint -q "$MOUNT_POINT"; then
    umount "$MOUNT_POINT" 2>/dev/null
    if [ $? -eq 0 ]; then
        echo "$(date): USB backup device unmounted: $MOUNT_POINT" >> /var/log/auriel-ai/usb-backup.log
        rmdir "$MOUNT_POINT" 2>/dev/null
    fi
fi
EOF
    
    chmod +x "${INSTALL_DIR}/bin/mount-backup-usb"
    chmod +x "${INSTALL_DIR}/bin/unmount-backup-usb"
    
    # Reload udev rules
    udevadm control --reload-rules
}

# Create pre-defined backup jobs
create_predefined_jobs() {
    log "Creating pre-defined backup jobs..."
    
    # This would create the jobs defined in the config file
    # For now, create a script that will set them up
    cat > "${INSTALL_DIR}/bin/setup-default-backups" << 'EOF'
#!/bin/bash
# Setup default backup jobs

echo "Setting up default backup jobs..."

# System configuration backup
create-backup-job "System Configuration" \
    "/opt/auriel-ai/config" \
    "/etc/systemd/system/auriel*.service" \
    "/etc/nginx/sites-available"

# Database backup
create-backup-job "Database Backup" \
    "/opt/auriel-ai/data" \
    "/var/lib/postgresql/data" \
    "/var/lib/redis"

# Application backup
create-backup-job "Application Backup" \
    "/opt/auriel-ai/services" \
    "/opt/auriel-ai/directus" \
    "/opt/auriel-ai/supabase"

echo "Default backup jobs created"
echo "Use 'list-backup-jobs' to see all jobs"
EOF
    
    chmod +x "${INSTALL_DIR}/bin/setup-default-backups"
}

# Display installation summary
show_summary() {
    log "Backup manager setup completed!"
    echo
    echo "=============================="
    echo "Installation Summary"
    echo "=============================="
    echo "Backup Manager Directory: ${INSTALL_DIR}/services/backup-manager"
    echo "Service User: ${SERVICE_USER}"
    echo "Configuration: ${INSTALL_DIR}/config/backup-manager.yml"
    echo "Backups Directory: ${INSTALL_DIR}/backups"
    echo "Keys Directory: ${INSTALL_DIR}/keys"
    echo
    echo "Management Commands:"
    echo "  backup-status         - Check backup system status"
    echo "  create-backup-job     - Create new backup job"
    echo "  list-backup-jobs      - List all backup jobs"
    echo "  run-backup           - Execute backup job"
    echo "  list-backups         - List backups for a job"
    echo "  restore-backup       - Restore from backup"
    echo "  export-backup        - Export backup to external media"
    echo "  setup-default-backups - Create default backup jobs"
    echo
    echo "Service Management:"
    echo "  systemctl start auriel-backup-manager"
    echo "  systemctl start auriel-backup-scheduler"
    echo "  systemctl stop auriel-backup-manager"
    echo "  systemctl status auriel-backup-manager"
    echo
    echo "Log Files:"
    echo "  Backup Manager: /var/log/auriel-ai/backup-manager.log"
    echo "  Backup Audit: /var/log/auriel-ai/backup-audit.log"
    echo "  USB Backups: /var/log/auriel-ai/usb-backup.log"
    echo
    echo "Next Steps:"
    echo "1. Start services: systemctl start auriel-backup-manager auriel-backup-scheduler"
    echo "2. Create default backup jobs: setup-default-backups"
    echo "3. Test backup creation: run-backup <job_id>"
    echo "4. Test backup export to USB drive"
    echo
    warn "IMPORTANT: Backup the encryption key: ${INSTALL_DIR}/keys/backup.key"
}

# Main installation function
main() {
    log "Starting Auriel AI Backup Manager setup..."
    
    check_root
    install_dependencies
    create_user
    create_directories
    install_python_dependencies
    install_backup_manager
    generate_keys
    create_systemd_service
    create_management_tools
    setup_usb_backup
    create_predefined_jobs
    
    show_summary
}

# Run main function
main "$@"