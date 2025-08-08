#\!/bin/bash

# Script to automatically replace hardcoded credentials with environment variables
# IMPORTANT: Review changes before committing\!

echo "🔄 Applying credential replacements..."
echo "======================================"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Counter for replacements
TOTAL_REPLACEMENTS=0

# Function to replace credentials in a file
replace_in_file() {
    local file=$1
    local pattern=$2
    local replacement=$3
    local description=$4
    
    if grep -q "$pattern" "$file" 2>/dev/null; then
        # Use different sed syntax for macOS vs Linux
        if [[ "$OSTYPE" == "darwin"* ]]; then
            sed -i '' "s|$pattern|$replacement|g" "$file"
        else
            sed -i "s|$pattern|$replacement|g" "$file"
        fi
        echo -e "${GREEN}✓${NC} Replaced $description in $file"
        ((TOTAL_REPLACEMENTS++))
    fi
}

# TypeScript/JavaScript files
echo -e "\n${YELLOW}Processing TypeScript/JavaScript files...${NC}"

# auriel-ai-platform files
for file in auriel-ai-platform/src/*.ts auriel-ai-platform/src/**/*.ts; do
    if [ -f "$file" ]; then
        # Replace admin credentials
        replace_in_file "$file" "${ADMIN_EMAIL}" "process.env.ADMIN_EMAIL\!" "admin email"
        replace_in_file "$file" "Admin@2024\!Secure#Pass" "process.env.ADMIN_PASSWORD\!" "admin password"
        
        # Replace fallback patterns
        replace_in_file "$file" "process\.env\.ADMIN_EMAIL || 'admin@auriel-ai\.com'" "process.env.ADMIN_EMAIL\!" "admin email with fallback"
        replace_in_file "$file" "process\.env\.ADMIN_PASSWORD || 'Admin@2024\!Secure#Pass'" "process.env.ADMIN_PASSWORD\!" "admin password with fallback"
        
        # Replace Supabase keys
        replace_in_file "$file" "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9\.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InJ5YXNsY2Jjbmx1ZnlycnN6dXNnIiwicm9sZSI6InNlcnZpY2Vfcm9sZSI[^\"']*" "process.env.SUPABASE_SERVICE_ROLE_KEY\!" "Supabase service key"
        replace_in_file "$file" "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9\.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InJ5YXNsY2Jjbmx1ZnlycnN6dXNnIiwicm9sZSI6ImFub24i[^\"']*" "process.env.SUPABASE_ANON_KEY\!" "Supabase anon key"
    fi
done

# Docker Compose files
echo -e "\n${YELLOW}Processing Docker Compose files...${NC}"

for file in deployment/docker/**/*.yml deployment/docker/**/*.yaml; do
    if [ -f "$file" ]; then
        # MinIO credentials
        replace_in_file "$file" "MINIO_ROOT_USER=${MINIO_ROOT_USER}" "MINIO_ROOT_USER=\${MINIO_ROOT_USER}" "MinIO root user"
        replace_in_file "$file" "MINIO_ROOT_PASSWORD=${MINIO_ROOT_PASSWORD}" "MINIO_ROOT_PASSWORD=\${MINIO_ROOT_PASSWORD}" "MinIO root password"
        replace_in_file "$file" "MINIO_ROOT_USER: ${MINIO_ROOT_USER}" "MINIO_ROOT_USER: \${MINIO_ROOT_USER}" "MinIO root user"
        replace_in_file "$file" "MINIO_ROOT_PASSWORD: ${MINIO_ROOT_PASSWORD}_123" "MINIO_ROOT_PASSWORD: \${MINIO_ROOT_PASSWORD}" "MinIO root password"
        
        # Database passwords
        replace_in_file "$file" "POSTGRES_PASSWORD=${APP_SECRET}" "POSTGRES_PASSWORD=\${POSTGRES_PASSWORD}" "PostgreSQL password"
        replace_in_file "$file" "postgres://postgres:${APP_SECRET}@" "postgres://\${POSTGRES_USER}:\${POSTGRES_PASSWORD}@" "PostgreSQL connection string"
    fi
done

# Python files
echo -e "\n${YELLOW}Processing Python files...${NC}"

for file in scripts/**/*.py src/**/*.py; do
    if [ -f "$file" ]; then
        # Replace credentials
        replace_in_file "$file" "${ADMIN_EMAIL}" "os.getenv('ADMIN_EMAIL')" "admin email"
        replace_in_file "$file" "Admin@2024\!Secure#Pass" "os.getenv('ADMIN_PASSWORD')" "admin password"
        replace_in_file "$file" "${LEGACY_ADMIN_EMAIL}" "os.getenv('USER_EMAIL')" "user email"
        replace_in_file "$file" "${LEGACY_ADMIN_PASSWORD}" "os.getenv('USER_PASSWORD')" "user password"
    fi
done

# Shell scripts
echo -e "\n${YELLOW}Processing shell scripts...${NC}"

for file in scripts/**/*.sh deployment/scripts/**/*.sh; do
    if [ -f "$file" ]; then
        # Replace credentials
        replace_in_file "$file" "${ADMIN_EMAIL}" "\${ADMIN_EMAIL}" "admin email"
        replace_in_file "$file" "Admin@2024\!Secure#Pass" "\${ADMIN_PASSWORD}" "admin password"
        replace_in_file "$file" "supabase / Supa@2024\!Secure#Db" "supabase / \${SUPABASE_DB_PASSWORD}" "Supabase DB password"
    fi
done

# Batch files
echo -e "\n${YELLOW}Processing batch files...${NC}"

if [ -f "deploy_functions.bat" ]; then
    replace_in_file "deploy_functions.bat" "set SUPABASE_ACCESS_TOKEN=eyJ[^\"]*" "REM Set SUPABASE_ACCESS_TOKEN in your environment before running this script" "Supabase access token"
fi

# Documentation files - Replace with placeholders
echo -e "\n${YELLOW}Processing documentation files...${NC}"

for file in docs/**/*.md *.md auriel-ai-platform/*.md; do
    if [ -f "$file" ]; then
        # Skip the report files
        if [[ "$file" == *"CREDENTIAL_REMOVAL_REPORT.md"* ]]; then
            continue
        fi
        
        # Replace with documentation-friendly placeholders
        replace_in_file "$file" "${ADMIN_EMAIL}" "\${ADMIN_EMAIL}" "admin email in docs"
        replace_in_file "$file" "Admin@2024\!Secure#Pass" "\${ADMIN_PASSWORD}" "admin password in docs"
        replace_in_file "$file" "${LEGACY_ADMIN_EMAIL}" "user@example.com" "user email in docs"
        replace_in_file "$file" "${LEGACY_ADMIN_PASSWORD}" "your-password-here" "user password in docs"
        replace_in_file "$file" "supabase / Supa@2024\!Secure#Db" "supabase / \${SUPABASE_DB_PASSWORD}" "Supabase DB password in docs"
        replace_in_file "$file" "postgres://postgres:${APP_SECRET}@" "postgres://\${DB_USER}:\${DB_PASSWORD}@" "PostgreSQL connection in docs"
        replace_in_file "$file" "${DB_PASSWORD}" "\${DB_PASSWORD}" "DB password in docs"
        replace_in_file "$file" "${JWT_SECRET}" "\${DIRECTUS_TOKEN}" "Directus token in docs"
    fi
done

echo -e "\n${GREEN}✅ Completed $TOTAL_REPLACEMENTS replacements${NC}"

# Create a summary report
echo -e "\n${YELLOW}Creating replacement summary...${NC}"
cat > CREDENTIAL_REPLACEMENT_SUMMARY.md << 'SUMMARY'
# Credential Replacement Summary

## Replacements Applied

### TypeScript/JavaScript
- `${ADMIN_EMAIL}` → `process.env.ADMIN_EMAIL\!`
- `Admin@2024\!Secure#Pass` → `process.env.ADMIN_PASSWORD\!`
- Supabase keys → `process.env.SUPABASE_SERVICE_ROLE_KEY\!` and `process.env.SUPABASE_ANON_KEY\!`

### Docker Compose
- MinIO credentials → `${MINIO_ROOT_USER}` and `${MINIO_ROOT_PASSWORD}`
- PostgreSQL passwords → `${POSTGRES_PASSWORD}`
- Connection strings → Use environment variable interpolation

### Python
- Credentials → `os.getenv('VARIABLE_NAME')`

### Shell Scripts
- Credentials → `${VARIABLE_NAME}`

### Documentation
- Real emails → `${ADMIN_EMAIL}` or `user@example.com`
- Real passwords → `${ADMIN_PASSWORD}` or `your-password-here`
- Real tokens → `${TOKEN_NAME}` or `your-token-here`

## Post-Replacement Checklist

- [ ] Review all changes using `git diff`
- [ ] Create `.env` file from `.env.template`
- [ ] Test all services with new environment variables
- [ ] Update deployment documentation
- [ ] Rotate all exposed credentials
- [ ] Update CI/CD pipelines with secure variable storage
- [ ] Train team on secure credential management
SUMMARY

echo -e "\n${GREEN}Replacement complete\!${NC}"
echo -e "\n${YELLOW}IMPORTANT NEXT STEPS:${NC}"
echo "1. Review all changes: git diff"
echo "2. Create your .env file from .env.template"
echo "3. Test all services"
echo "4. Commit changes (excluding .env files)"
echo "5. ${RED}ROTATE ALL EXPOSED CREDENTIALS IMMEDIATELY${NC}"
