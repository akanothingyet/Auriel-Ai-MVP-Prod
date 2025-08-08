#\!/bin/bash

# Script to help remove hardcoded credentials from Auriel AI MVP
# This script will help identify and replace hardcoded credentials with environment variables

echo "🔒 Auriel AI Credential Removal Script"
echo "======================================"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Create backup directory
BACKUP_DIR="credential-removal-backup-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BACKUP_DIR"

echo -e "\n${YELLOW}Creating backup in $BACKUP_DIR${NC}"

# List of credentials to search for
declare -a CREDENTIALS=(
    "${ADMIN_EMAIL}"
    "Admin@2024\!Secure#Pass"
    "${LEGACY_ADMIN_EMAIL}"
    "${LEGACY_ADMIN_PASSWORD}"
    "${DB_PASSWORD}"
    "${APP_SECRET}"
    "Supa@2024\!Secure#Db"
    "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9"
    "${JWT_SECRET}"
    "${MINIO_ROOT_USER}"
    "${MINIO_ROOT_PASSWORD}"
    "${MINIO_DEFAULT_USER}"
)

# Function to check if file contains credentials
check_file() {
    local file=$1
    local found=0
    
    for cred in "${CREDENTIALS[@]}"; do
        if grep -q "$cred" "$file" 2>/dev/null; then
            found=1
            break
        fi
    done
    
    return $found
}

# Find all relevant files
echo -e "\n${YELLOW}Scanning for files with hardcoded credentials...${NC}"

FILES_WITH_CREDS=()

# Search for files (excluding node_modules, .git, etc.)
find . -type f \( -name "*.ts" -o -name "*.js" -o -name "*.json" -o -name "*.yml" -o -name "*.yaml" -o -name "*.md" -o -name "*.sh" -o -name "*.bat" -o -name "*.py" \) -not -path "*/node_modules/*" -not -path "*/.git/*" -not -path "*/build/*" -not -path "*/dist/*" -print0 | while IFS= read -r -d '' file; do
    if check_file "$file"; then
        FILES_WITH_CREDS+=("$file")
        # Create backup
        mkdir -p "$BACKUP_DIR/$(dirname "$file")"
        cp "$file" "$BACKUP_DIR/$file"
    fi
done

echo -e "\n${RED}Found ${#FILES_WITH_CREDS[@]} files with hardcoded credentials:${NC}"

for file in "${FILES_WITH_CREDS[@]}"; do
    echo "  - $file"
done

# Create environment variable template if it doesn't exist
if [ \! -f ".env.template" ]; then
    echo -e "\n${GREEN}Creating .env.template file...${NC}"
    cat > .env.template << 'ENVTEMPLATE'
# Auriel AI Environment Variables Template
# Copy this to .env and fill in your actual values

# Admin Credentials
ADMIN_EMAIL=your-email@example.com
ADMIN_PASSWORD=your-secure-password-here
DIRECTUS_ADMIN_EMAIL=${ADMIN_EMAIL}
DIRECTUS_ADMIN_PASSWORD=${ADMIN_PASSWORD}

# Database Configuration
DB_HOST=localhost
DB_PORT=5432
DB_NAME=auriel_ai_db
DB_USER=postgres
DB_PASSWORD=your-database-password-here
DATABASE_URL=postgres://${DB_USER}:${DB_PASSWORD}@${DB_HOST}:${DB_PORT}/${DB_NAME}

# PostgreSQL Specific
POSTGRES_HOST=${DB_HOST}
POSTGRES_PORT=${DB_PORT}
POSTGRES_DB=${DB_NAME}
POSTGRES_USER=${DB_USER}
POSTGRES_PASSWORD=${DB_PASSWORD}

# Supabase Configuration
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key-here
SUPABASE_ANON_KEY=your-anon-key-here

# MinIO Configuration
MINIO_ROOT_USER=your-minio-user
MINIO_ROOT_PASSWORD=your-minio-password

# Directus Configuration
DIRECTUS_URL=http://localhost:8055
DIRECTUS_TOKEN=your-directus-token-here

# JWT Configuration
JWT_SECRET=your-jwt-secret-here
JWT_SECRET_KEY=${JWT_SECRET}

# AI System Configuration
AI_SYSTEM_VERSION=1.0
PROCESSING_TIMEOUT=300
MAX_CONCURRENT_JOBS=5

# Security Configuration
SECURITY_LEVEL=standard
ENABLE_FILE_VALIDATION=true
MAX_FILE_SIZE_MB=1000
ENVTEMPLATE
fi

# Update .gitignore
echo -e "\n${GREEN}Updating .gitignore...${NC}"
if \! grep -q "^\.env$" .gitignore 2>/dev/null; then
    echo -e "\n# Environment files with secrets" >> .gitignore
    echo ".env" >> .gitignore
    echo ".env.*" >> .gitignore
    echo "\!.env.template" >> .gitignore
    echo "\!.env.example" >> .gitignore
    echo "development/config/.env*" >> .gitignore
    echo "\!development/config/.env.example" >> .gitignore
fi

echo -e "\n${GREEN}Credential removal preparation complete\!${NC}"
echo -e "\n${YELLOW}Next steps:${NC}"
echo "1. Review the files listed above"
echo "2. Run the automated replacement (if you want to proceed):"
echo "   ./scripts/security/apply-credential-replacements.sh"
echo "3. Create your .env file from .env.template"
echo "4. Test all services after replacement"
echo "5. Commit the changes (excluding .env files)"
echo -e "\n${RED}IMPORTANT: Rotate all exposed credentials immediately\!${NC}"
