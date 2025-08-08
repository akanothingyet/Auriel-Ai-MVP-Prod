#!/bin/bash
# Check for hardcoded credentials in staged files

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Patterns to search for
PATTERNS=(
    "${ADMIN_EMAIL}"
    "${LEGACY_ADMIN_EMAIL}"
    "Admin@2024"
    "${LEGACY_ADMIN_PASSWORD}"
    "password\s*[:=]\s*[\"'][^\"']+[\"']"
    "SUPABASE_.*KEY\s*[:=]\s*[\"'][^\"']+[\"']"
    "DIRECTUS_.*TOKEN\s*[:=]\s*[\"'][^\"']+[\"']"
    "postgresql://${DB_USER}:${DB_PASSWORD}@${DB_HOST}:${DB_PORT}/${DB_NAME}/null; then
                if [ "$FOUND_CREDENTIALS" = false ]; then
                    echo -e "${RED}❌ SECURITY ALERT: Hardcoded credentials detected!${NC}"
                    echo ""
                    FOUND_CREDENTIALS=true
                fi
                echo -e "${YELLOW}File: $file${NC}"
                grep -nE "$pattern" "$file" | head -5
                echo ""
            fi
        fi
    done <<< "$STAGED_FILES"
done

if [ "$FOUND_CREDENTIALS" = true ]; then
    echo -e "${RED}⚠️  Commit blocked due to hardcoded credentials.${NC}"
    echo ""
    echo "To fix this:"
    echo "1. Replace hardcoded values with environment variables"
    echo "2. Use .env files for local development (never commit these)"
    echo "3. Use the secure template: .env.secure.template"
    echo ""
    echo "Example replacement:"
    echo "  Before: password=\"${ADMIN_PASSWORD}\""
    echo "  After:  password=os.getenv('ADMIN_PASSWORD')"
    echo ""
    exit 1
else
    echo -e "${GREEN}✅ No hardcoded credentials detected in staged files.${NC}"
    exit 0
fi