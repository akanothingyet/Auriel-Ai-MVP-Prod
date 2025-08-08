#!/bin/bash

# Setup cron jobs for storage maintenance

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

echo "⏰ Setting up storage maintenance cron jobs..."

# Create cron job entries
CRON_JOBS="
# Auriel AI Storage Maintenance
0 2 * * * $SCRIPT_DIR/cleanup-temp-storage.sh >> /var/log/auriel-storage-cleanup.log 2>&1
0 * * * * $SCRIPT_DIR/check-storage-health.sh >> /var/log/auriel-storage-health.log 2>&1
"

# Add to crontab
(crontab -l 2>/dev/null | grep -v "Auriel AI Storage"; echo "$CRON_JOBS") | crontab -

echo "✅ Cron jobs installed:"
echo "   - Daily cleanup at 2 AM"
echo "   - Hourly health checks"
echo ""
echo "View logs at:"
echo "   - /var/log/auriel-storage-cleanup.log"
echo "   - /var/log/auriel-storage-health.log"
