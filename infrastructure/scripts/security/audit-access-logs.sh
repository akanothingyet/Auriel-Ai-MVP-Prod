#!/bin/bash
# Audit access logs for unauthorized access attempts

set -euo pipefail

echo "==================================="
echo "Auriel AI Access Log Audit"
echo "==================================="
echo ""

# Colors for output
RED='\033[0;31m'
YELLOW='\033[1;33m'
GREEN='\033[0;32m'
NC='\033[0m'

# Known compromised accounts
COMPROMISED_ACCOUNTS=(
    "${ADMIN_EMAIL}"
    "${LEGACY_ADMIN_EMAIL}"
)

# Suspicious patterns
SUSPICIOUS_PATTERNS=(
    "401 Unauthorized"
    "403 Forbidden"
    "Failed login"
    "Invalid credentials"
    "Authentication failed"
    "Access denied"
    "SQL injection"
    "XSS attempt"
    "../.."
    "/etc/passwd"
    "admin/config"
)

# Log files to check
LOG_DIR="logs"
DOCKER_LOGS_CMD="docker compose logs --tail=1000"

echo "Checking log files..."
echo ""

# Function to check log file
check_log_file() {
    local log_file=$1
    local found_issues=false
    
    if [[ -f "$log_file" ]]; then
        echo "Analyzing: $log_file"
        
        # Check for compromised accounts
        for account in "${COMPROMISED_ACCOUNTS[@]}"; do
            if grep -q "$account" "$log_file" 2>/dev/null; then
                echo -e "${RED}⚠️  Found activity for compromised account: $account${NC}"
                grep -n "$account" "$log_file" | tail -5
                found_issues=true
            fi
        done
        
        # Check for suspicious patterns
        for pattern in "${SUSPICIOUS_PATTERNS[@]}"; do
            if grep -qi "$pattern" "$log_file" 2>/dev/null; then
                echo -e "${YELLOW}⚠️  Found suspicious pattern: $pattern${NC}"
                grep -ni "$pattern" "$log_file" | tail -5
                found_issues=true
            fi
        done
        
        if [ "$found_issues" = false ]; then
            echo -e "${GREEN}✅ No suspicious activity found${NC}"
        fi
        echo ""
    fi
}

# Check application logs
if [[ -d "$LOG_DIR" ]]; then
    for log_file in "$LOG_DIR"/*.log; do
        check_log_file "$log_file"
    done
else
    echo -e "${YELLOW}No log directory found${NC}"
fi

# Check Docker logs if Docker is running
if command -v docker &> /dev/null && docker compose ps &> /dev/null; then
    echo "Checking Docker container logs..."
    echo ""
    
    # Save Docker logs to temporary file
    TEMP_LOG="/tmp/docker_audit_$$.log"
    $DOCKER_LOGS_CMD > "$TEMP_LOG" 2>&1 || true
    
    check_log_file "$TEMP_LOG"
    rm -f "$TEMP_LOG"
else
    echo -e "${YELLOW}Docker not running or not available${NC}"
fi

# Check system logs (if accessible)
if [[ -r /var/log/auth.log ]]; then
    echo "Checking system authentication logs..."
    check_log_file "/var/log/auth.log"
fi

# Generate audit report
AUDIT_REPORT="SECURITY_ACCESS_AUDIT_$(date +%Y%m%d_%H%M%S).md"
cat > "$AUDIT_REPORT" << EOF
# Security Access Audit Report
Generated: $(date)

## Summary
This audit checked for unauthorized access attempts using compromised credentials.

## Compromised Accounts Monitored:
$(printf '- %s\n' "${COMPROMISED_ACCOUNTS[@]}")

## Suspicious Patterns Checked:
$(printf '- %s\n' "${SUSPICIOUS_PATTERNS[@]}")

## Recommendations:
1. Immediately rotate all compromised credentials
2. Enable detailed access logging on all services
3. Implement intrusion detection system
4. Set up real-time alerts for failed authentication
5. Review and revoke all active sessions
6. Enable IP allowlisting for admin accounts

## Next Steps:
- [ ] Change all passwords mentioned in logs
- [ ] Review all admin access in the last 30 days
- [ ] Implement 2FA on all admin accounts
- [ ] Set up automated log monitoring
- [ ] Configure SIEM alerts
EOF

echo ""
echo "==================================="
echo "Audit complete. Report saved to: $AUDIT_REPORT"
echo ""
echo -e "${RED}CRITICAL: If any suspicious activity was found, take immediate action!${NC}"
echo ""