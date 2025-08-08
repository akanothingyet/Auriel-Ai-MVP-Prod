#!/bin/bash
# Set proper permissions for Auriel AI directories

echo "Setting directory permissions for Auriel AI..."

# Get the script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$SCRIPT_DIR/../.."

# Set restrictive permissions on sensitive directories
echo "Setting permissions on config directory..."
chmod -R 750 "$PROJECT_ROOT/config"

echo "Setting permissions on data directories..."
chmod 750 "$PROJECT_ROOT/data"
chmod 750 "$PROJECT_ROOT/data/uploads"
chmod 750 "$PROJECT_ROOT/data/processing"
chmod 750 "$PROJECT_ROOT/data/processed"
chmod 750 "$PROJECT_ROOT/data/cache"
chmod 750 "$PROJECT_ROOT/data/analytics"
chmod 750 "$PROJECT_ROOT/data/agents"

echo "Setting permissions on backups directory..."
chmod 700 "$PROJECT_ROOT/backups"

echo "Setting permissions on logs directory..."
chmod 755 "$PROJECT_ROOT/logs"

# Set permissions on database file if it exists
if [ -f "$PROJECT_ROOT/data/auriel_ai.db" ]; then
    echo "Setting permissions on database file..."
    chmod 600 "$PROJECT_ROOT/data/auriel_ai.db"
fi

# Set permissions on config files
find "$PROJECT_ROOT/config" -type f -name "*.yaml" -exec chmod 640 {} \;
find "$PROJECT_ROOT/config" -type f -name "*.yml" -exec chmod 640 {} \;
find "$PROJECT_ROOT/config" -type f -name "*.json" -exec chmod 640 {} \;

echo "Directory permissions set successfully!"
echo ""
echo "Permission Summary:"
echo "- Config files: 640 (owner read/write, group read)"
echo "- Data directories: 750 (owner all, group read/execute)"
echo "- Backups: 700 (owner only)"
echo "- Database: 600 (owner read/write only)"
echo "- Logs: 755 (owner all, others read/execute)"