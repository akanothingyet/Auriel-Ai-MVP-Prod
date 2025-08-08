#!/bin/bash
# Credential Rotation Script for Auriel AI
# This script helps rotate all exposed credentials

set -euo pipefail

echo "==================================="
echo "Auriel AI Credential Rotation Script"
echo "==================================="
echo ""
echo "⚠️  CRITICAL SECURITY NOTICE:"
echo "Exposed credentials have been found in the codebase."
echo "This script will guide you through rotating them."
echo ""

# Function to generate secure passwords
generate_password() {
    openssl rand -base64 32 | tr -d "=+/" | cut -c1-25
}

# Check if .env exists
if [ -f .env ]; then
    echo "❌ WARNING: .env file exists. Backing up to .env.backup"
    cp .env .env.backup
fi

# Create new .env from template
echo "Creating new .env file from secure template..."
cp .env.secure.template .env

echo ""
echo "📋 CREDENTIAL ROTATION CHECKLIST:"
echo ""
echo "1. DATABASE CREDENTIALS:"
echo "   - [ ] Change PostgreSQL password for 'postgres' user"
echo "   - [ ] Update DATABASE_PASSWORD in .env"
echo ""
echo "2. SUPABASE CREDENTIALS:"
echo "   - [ ] Go to https://app.supabase.com/project/[your-project]/settings/api"
echo "   - [ ] Regenerate Service Role Key"
echo "   - [ ] Update SUPABASE_SERVICE_ROLE_KEY in .env"
echo "   - [ ] Regenerate JWT Secret"
echo "   - [ ] Update SUPABASE_JWT_SECRET in .env"
echo ""
echo "3. DIRECTUS ADMIN ACCOUNT:"
echo "   - [ ] Change password for ${ADMIN_EMAIL}"
echo "   - [ ] Change password for ${LEGACY_ADMIN_EMAIL}"
echo "   - [ ] Update DIRECTUS_ADMIN_PASSWORD in .env"
echo "   - [ ] Regenerate Directus access tokens"
echo ""
echo "4. MINIO CREDENTIALS:"
echo "   - [ ] Change MinIO root password"
echo "   - [ ] Regenerate service account keys"
echo "   - [ ] Update MINIO_* variables in .env"
echo ""
echo "5. APPLICATION SECRETS:"
echo "   - [ ] Generate new JWT_SECRET: $(generate_password)"
echo "   - [ ] Generate new APP_SECRET_KEY: $(generate_password)"
echo "   - [ ] Generate new SESSION_SECRET: $(generate_password)"
echo ""
echo "6. CLEAN GIT HISTORY:"
echo "   - [ ] Remove sensitive data from git history using BFG Repo-Cleaner"
echo "   - [ ] Force push cleaned history"
echo ""
echo "7. VERIFICATION:"
echo "   - [ ] Run security scan: npm run security:scan"
echo "   - [ ] Check no hardcoded credentials remain"
echo "   - [ ] Verify all services start with new credentials"
echo ""

echo "🔒 Security Best Practices:"
echo "- Use a password manager for all credentials"
echo "- Enable 2FA on all admin accounts"
echo "- Rotate credentials every 90 days"
echo "- Never commit .env files to git"
echo ""

echo "After completing all steps, run:"
echo "  ./scripts/security/verify-credentials.sh"
echo ""

# Add .env to .gitignore if not already there
if ! grep -q "^\.env$" .gitignore 2>/dev/null; then
    echo ".env" >> .gitignore
    echo "✅ Added .env to .gitignore"
fi