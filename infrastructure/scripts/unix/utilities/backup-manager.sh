#!/bin/bash

# Auriel AI Backup Manager
# Comprehensive backup and disaster recovery system

set -euo pipefail

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
BACKUP_DIR="$PROJECT_ROOT/backups"
LOG_FILE="$BACKUP_DIR/backup.log"
CONFIG_FILE="$PROJECT_ROOT/config/backup-manager.yml"
ENV_FILE="$PROJECT_ROOT/.env.production"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Load environment variables
if [ -f "$ENV_FILE" ]; then
    set -a
    source "$ENV_FILE"
    set +a
fi

# Logging functions
log() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1" | tee -a "$LOG_FILE"
}

error() {
    echo -e "${RED}[ERROR $(date +'%Y-%m-%d %H:%M:%S')]${NC} $1" | tee -a "$LOG_FILE"
    exit 1
}

warning() {
    echo -e "${YELLOW}[WARNING $(date +'%Y-%m-%d %H:%M:%S')]${NC} $1" | tee -a "$LOG_FILE"
}

info() {
    echo -e "${BLUE}[INFO $(date +'%Y-%m-%d %H:%M:%S')]${NC} $1" | tee -a "$LOG_FILE"
}

# Initialize backup environment
init_backup() {
    log "Initializing backup environment..."
    
    mkdir -p "$BACKUP_DIR"/{postgres,redis,directus,config,volumes,logs}
    mkdir -p "$BACKUP_DIR"/archive
    touch "$LOG_FILE"
    
    # Set proper permissions
    chmod 700 "$BACKUP_DIR"
    chmod 600 "$LOG_FILE"
    
    log "Backup environment initialized"
}

# Check system resources before backup
check_resources() {
    log "Checking system resources..."
    
    # Check available disk space (need at least 2GB free)
    available_space=$(df -BG "$BACKUP_DIR" | awk 'NR==2{print $4}' | sed 's/G//')
    if [ "$available_space" -lt 2 ]; then
        error "Insufficient disk space. Need at least 2GB available, found ${available_space}GB"
    fi
    
    # Check if containers are running
    if ! docker-compose -f "$PROJECT_ROOT/docker-compose.production.yml" ps | grep -q "Up"; then
        warning "Some containers may not be running. Backup may be incomplete."
    fi
    
    log "Resource check completed"
}

# Backup PostgreSQL database
backup_postgres() {
    log "Backing up PostgreSQL database..."
    
    local timestamp=$(date +%Y%m%d_%H%M%S)
    local backup_file="$BACKUP_DIR/postgres/postgres_backup_$timestamp.sql"
    local compressed_file="$backup_file.gz"
    
    # Create database dump
    docker-compose -f "$PROJECT_ROOT/docker-compose.production.yml" \
        exec -T postgres pg_dump -U postgres -d auriel_ai_db \
        --verbose --clean --if-exists --create > "$backup_file"
    
    if [ ! -s "$backup_file" ]; then
        error "PostgreSQL backup failed - empty backup file"
    fi
    
    # Compress backup
    gzip "$backup_file"
    
    # Calculate checksum
    sha256sum "$compressed_file" > "$compressed_file.sha256"
    
    log "PostgreSQL backup completed: $(basename "$compressed_file")"
    echo "$compressed_file"
}

# Backup Redis data
backup_redis() {
    log "Backing up Redis cluster data..."
    
    local timestamp=$(date +%Y%m%d_%H%M%S)
    local backup_dir="$BACKUP_DIR/redis/redis_backup_$timestamp"
    mkdir -p "$backup_dir"
    
    # Backup each Redis node
    for port in 7001 7002 7003; do
        local node_name="redis-node-$((port - 7000))"
        local backup_file="$backup_dir/${node_name}_$timestamp.rdb"
        
        log "Backing up Redis node on port $port..."
        
        # Force save and copy RDB file
        docker-compose -f "$PROJECT_ROOT/docker-compose.production.yml" \
            exec -T redis-node-1 redis-cli -p "$port" -a "$REDIS_PASSWORD" BGSAVE
        
        # Wait for background save to complete
        while [ "$(docker-compose -f "$PROJECT_ROOT/docker-compose.production.yml" exec -T redis-node-1 redis-cli -p "$port" -a "$REDIS_PASSWORD" LASTSAVE)" = "$(docker-compose -f "$PROJECT_ROOT/docker-compose.production.yml" exec -T redis-node-1 redis-cli -p "$port" -a "$REDIS_PASSWORD" LASTSAVE)" ]; do
            sleep 1
        done
        
        # Copy RDB file
        docker-compose -f "$PROJECT_ROOT/docker-compose.production.yml" \
            exec -T redis-node-1 cat /data/dump.rdb > "$backup_file"
        
        # Calculate checksum
        sha256sum "$backup_file" > "$backup_file.sha256"
    done
    
    # Create archive
    tar -czf "$backup_dir.tar.gz" -C "$BACKUP_DIR/redis" "$(basename "$backup_dir")"
    rm -rf "$backup_dir"
    
    log "Redis backup completed: $(basename "$backup_dir.tar.gz")"
    echo "$backup_dir.tar.gz"
}

# Backup Directus data and configuration
backup_directus() {
    log "Backing up Directus data..."
    
    local timestamp=$(date +%Y%m%d_%H%M%S)
    local backup_dir="$BACKUP_DIR/directus/directus_backup_$timestamp"
    mkdir -p "$backup_dir"
    
    # Export Directus schema and data
    docker-compose -f "$PROJECT_ROOT/docker-compose.production.yml" \
        exec -T directus npx directus schema snapshot "$backup_dir/schema.yaml"
    
    # Backup uploads and extensions
    if [ -d "$PROJECT_ROOT/volumes/uploads" ]; then
        cp -r "$PROJECT_ROOT/volumes/uploads" "$backup_dir/"
    fi
    
    if [ -d "$PROJECT_ROOT/volumes/extensions" ]; then
        cp -r "$PROJECT_ROOT/volumes/extensions" "$backup_dir/"
    fi
    
    # Create archive
    tar -czf "$backup_dir.tar.gz" -C "$BACKUP_DIR/directus" "$(basename "$backup_dir")"
    rm -rf "$backup_dir"
    
    # Calculate checksum
    sha256sum "$backup_dir.tar.gz" > "$backup_dir.tar.gz.sha256"
    
    log "Directus backup completed: $(basename "$backup_dir.tar.gz")"
    echo "$backup_dir.tar.gz"
}

# Backup configuration files
backup_config() {
    log "Backing up configuration files..."
    
    local timestamp=$(date +%Y%m%d_%H%M%S)
    local backup_file="$BACKUP_DIR/config/config_backup_$timestamp.tar.gz"
    
    # Create config backup
    tar -czf "$backup_file" -C "$PROJECT_ROOT" \
        config/ \
        docker-compose.production.yml \
        .env.production \
        scripts/ \
        --exclude="*.log" \
        --exclude="*.tmp" \
        --exclude="cache/*"
    
    # Calculate checksum
    sha256sum "$backup_file" > "$backup_file.sha256"
    
    log "Configuration backup completed: $(basename "$backup_file")"
    echo "$backup_file"
}

# Backup volumes and user data
backup_volumes() {
    log "Backing up volumes and user data..."
    
    local timestamp=$(date +%Y%m%d_%H%M%S)
    local backup_file="$BACKUP_DIR/volumes/volumes_backup_$timestamp.tar.gz"
    
    # Backup important volumes
    if [ -d "$PROJECT_ROOT/volumes" ]; then
        tar -czf "$backup_file" -C "$PROJECT_ROOT" \
            volumes/ \
            --exclude="volumes/logs/*" \
            --exclude="volumes/temp/*" \
            --exclude="volumes/cache/*"
        
        # Calculate checksum
        sha256sum "$backup_file" > "$backup_file.sha256"
        
        log "Volumes backup completed: $(basename "$backup_file")"
        echo "$backup_file"
    else
        warning "Volumes directory not found, skipping volumes backup"
    fi
}

# Create full system backup
create_full_backup() {
    log "Creating full system backup..."
    
    local timestamp=$(date +%Y%m%d_%H%M%S)
    local backup_manifest="$BACKUP_DIR/full_backup_$timestamp.manifest"
    
    init_backup
    check_resources
    
    # Create individual backups
    local postgres_backup=$(backup_postgres)
    local redis_backup=$(backup_redis)
    local directus_backup=$(backup_directus)
    local config_backup=$(backup_config)
    local volumes_backup=$(backup_volumes)
    
    # Create backup manifest
    cat > "$backup_manifest" << EOF
# Auriel AI Full Backup Manifest
# Created: $(date)
# System: $(hostname)
# Version: $(docker-compose --version)

[BACKUP_INFO]
timestamp=$timestamp
backup_type=full
system_hostname=$(hostname)
system_uptime=$(uptime -p)
docker_version=$(docker --version)

[FILES]
postgres_backup=$(basename "$postgres_backup")
redis_backup=$(basename "$redis_backup")
directus_backup=$(basename "$directus_backup")
config_backup=$(basename "$config_backup")
volumes_backup=$(basename "$volumes_backup")

[CHECKSUMS]
postgres_checksum=$(cat "$postgres_backup.sha256" | awk '{print $1}')
redis_checksum=$(cat "$redis_backup.sha256" | awk '{print $1}')
directus_checksum=$(cat "$directus_backup.sha256" | awk '{print $1}')
config_checksum=$(cat "$config_backup.sha256" | awk '{print $1}')
volumes_checksum=$(cat "$volumes_backup.sha256" | awk '{print $1}')

[DOCKER_STATUS]
$(docker-compose -f "$PROJECT_ROOT/docker-compose.production.yml" ps)
EOF
    
    # Create consolidated backup archive
    local full_backup_file="$BACKUP_DIR/archive/auriel_ai_full_backup_$timestamp.tar.gz"
    tar -czf "$full_backup_file" -C "$BACKUP_DIR" \
        postgres/ redis/ directus/ config/ volumes/ \
        "$(basename "$backup_manifest")"
    
    # Calculate final checksum
    sha256sum "$full_backup_file" > "$full_backup_file.sha256"
    
    log "Full backup completed: $(basename "$full_backup_file")"
    log "Backup size: $(du -h "$full_backup_file" | cut -f1)"
    
    # Cleanup individual backup files (keep for 7 days)
    find "$BACKUP_DIR"/{postgres,redis,directus,config,volumes} -name "*.tar.gz" -mtime +7 -delete 2>/dev/null || true
    find "$BACKUP_DIR"/{postgres,redis,directus,config,volumes} -name "*.sha256" -mtime +7 -delete 2>/dev/null || true
    
    echo "$full_backup_file"
}

# Restore from backup
restore_backup() {
    local backup_file="$1"
    
    if [ ! -f "$backup_file" ]; then
        error "Backup file not found: $backup_file"
    fi
    
    log "Starting restore from backup: $(basename "$backup_file")"
    
    # Verify checksum
    if [ -f "$backup_file.sha256" ]; then
        if ! sha256sum -c "$backup_file.sha256"; then
            error "Backup file checksum verification failed"
        fi
        log "Backup file checksum verified"
    else
        warning "No checksum file found, skipping verification"
    fi
    
    # Stop services
    log "Stopping services..."
    docker-compose -f "$PROJECT_ROOT/docker-compose.production.yml" down
    
    # Extract backup
    local restore_dir="$BACKUP_DIR/restore_$(date +%Y%m%d_%H%M%S)"
    mkdir -p "$restore_dir"
    tar -xzf "$backup_file" -C "$restore_dir"
    
    # Restore PostgreSQL
    if [ -f "$restore_dir"/postgres/*.sql.gz ]; then
        log "Restoring PostgreSQL database..."
        docker-compose -f "$PROJECT_ROOT/docker-compose.production.yml" up -d postgres
        sleep 10
        
        zcat "$restore_dir"/postgres/*.sql.gz | \
            docker-compose -f "$PROJECT_ROOT/docker-compose.production.yml" \
            exec -T postgres psql -U postgres
    fi
    
    # Restore Redis
    if [ -f "$restore_dir"/redis/*.tar.gz ]; then
        log "Restoring Redis data..."
        # Redis restore is more complex and may require specific procedures
        warning "Redis restore requires manual intervention"
    fi
    
    # Restore configuration
    if [ -f "$restore_dir"/config/*.tar.gz ]; then
        log "Restoring configuration..."
        tar -xzf "$restore_dir"/config/*.tar.gz -C "$PROJECT_ROOT" --overwrite
    fi
    
    # Restore volumes
    if [ -f "$restore_dir"/volumes/*.tar.gz ]; then
        log "Restoring volumes..."
        tar -xzf "$restore_dir"/volumes/*.tar.gz -C "$PROJECT_ROOT" --overwrite
    fi
    
    # Start services
    log "Starting services..."
    docker-compose -f "$PROJECT_ROOT/docker-compose.production.yml" up -d
    
    # Cleanup restore directory
    rm -rf "$restore_dir"
    
    log "Restore completed successfully"
}

# Cleanup old backups
cleanup_backups() {
    local retention_days="${1:-30}"
    
    log "Cleaning up backups older than $retention_days days..."
    
    # Remove old archive backups
    find "$BACKUP_DIR/archive" -name "*.tar.gz" -mtime +$retention_days -delete 2>/dev/null || true
    find "$BACKUP_DIR/archive" -name "*.sha256" -mtime +$retention_days -delete 2>/dev/null || true
    
    # Remove old logs
    find "$BACKUP_DIR/logs" -name "*.log" -mtime +$retention_days -delete 2>/dev/null || true
    
    log "Backup cleanup completed"
}

# Verify backup integrity
verify_backup() {
    local backup_file="$1"
    
    if [ ! -f "$backup_file" ]; then
        error "Backup file not found: $backup_file"
    fi
    
    log "Verifying backup integrity: $(basename "$backup_file")"
    
    # Check file size
    local file_size=$(stat -f%z "$backup_file" 2>/dev/null || stat -c%s "$backup_file" 2>/dev/null || echo "0")
    if [ "$file_size" -lt 1000000 ]; then  # Less than 1MB
        error "Backup file seems too small: ${file_size} bytes"
    fi
    
    # Verify checksum
    if [ -f "$backup_file.sha256" ]; then
        if sha256sum -c "$backup_file.sha256"; then
            log "Checksum verification passed"
        else
            error "Checksum verification failed"
        fi
    else
        warning "No checksum file found"
    fi
    
    # Test archive extraction
    if tar -tzf "$backup_file" > /dev/null 2>&1; then
        log "Archive structure verification passed"
    else
        error "Archive structure verification failed"
    fi
    
    log "Backup verification completed successfully"
}

# Display usage information
usage() {
    cat << EOF
Auriel AI Backup Manager

Usage: $0 [COMMAND] [OPTIONS]

Commands:
    full-backup     Create a full system backup
    restore FILE    Restore from backup file
    verify FILE     Verify backup integrity
    cleanup [DAYS]  Clean up old backups (default: 30 days)
    init            Initialize backup environment

Examples:
    $0 full-backup
    $0 restore /path/to/backup.tar.gz
    $0 verify /path/to/backup.tar.gz
    $0 cleanup 14
    $0 init

EOF
}

# Main function
main() {
    case "${1:-}" in
        "full-backup")
            create_full_backup
            ;;
        "restore")
            if [ -z "${2:-}" ]; then
                error "Backup file path required for restore"
            fi
            restore_backup "$2"
            ;;
        "verify")
            if [ -z "${2:-}" ]; then
                error "Backup file path required for verification"
            fi
            verify_backup "$2"
            ;;
        "cleanup")
            cleanup_backups "${2:-30}"
            ;;
        "init")
            init_backup
            ;;
        "help"|"-h"|"--help")
            usage
            ;;
        *)
            error "Unknown command: ${1:-}. Use 'help' for usage information."
            ;;
    esac
}

# Run main function
main "$@"