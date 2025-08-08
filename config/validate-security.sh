#!/bin/bash
# =================================================================
# AURIEL AI CONFIGURATION SECURITY VALIDATOR
# =================================================================
# Validates configuration files for security best practices
# Usage: ./validate-security.sh [environment]
# Example: ./validate-security.sh production

set -e

ENVIRONMENT=${1:-development}
CONFIG_DIR=$(dirname "$0")
ENV_FILE="$CONFIG_DIR/.env.$ENVIRONMENT"

echo "🔐 Auriel AI Configuration Security Validator"
echo "=============================================="
echo "Environment: $ENVIRONMENT"
echo "Config File: $ENV_FILE"
echo ""

# Check if environment file exists
if [ ! -f "$ENV_FILE" ]; then
    echo "❌ Environment file not found: $ENV_FILE"
    exit 1
fi

ERRORS=0
WARNINGS=0

# Function to report error
report_error() {
    echo "❌ ERROR: $1"
    ((ERRORS++))
}

# Function to report warning
report_warning() {
    echo "⚠️  WARNING: $1"
    ((WARNINGS++))
}

# Function to report success
report_success() {
    echo "✅ $1"
}

echo "Checking security configuration..."
echo ""

# Check 1: No real API keys in example files
if [ "$ENVIRONMENT" = "example" ]; then
    if grep -q "sk-[a-zA-Z0-9]\{40,\}" "$ENV_FILE" 2>/dev/null; then
        report_error "Real OpenAI API key found in example file"
    else
        report_success "No real API keys in example file"
    fi
fi

# Check 2: JWT Secret length
JWT_SECRET=$(grep "^JWT_SECRET=" "$ENV_FILE" | cut -d'=' -f2 | tr -d '"')
if [ ${#JWT_SECRET} -lt 32 ]; then
    report_error "JWT_SECRET must be at least 32 characters (current: ${#JWT_SECRET})"
else
    report_success "JWT_SECRET length is adequate (${#JWT_SECRET} characters)"
fi

# Check 3: Secret Key length
SECRET_KEY=$(grep "^SECRET_KEY=" "$ENV_FILE" | cut -d'=' -f2 | tr -d '"')
if [ ${#SECRET_KEY} -lt 32 ]; then
    report_error "SECRET_KEY must be at least 32 characters (current: ${#SECRET_KEY})"
else
    report_success "SECRET_KEY length is adequate (${#SECRET_KEY} characters)"
fi

# Check 4: Directus Key length
DIRECTUS_KEY=$(grep "^DIRECTUS_KEY=" "$ENV_FILE" | cut -d'=' -f2 | tr -d '"')
if [ ${#DIRECTUS_KEY} -lt 32 ]; then
    report_error "DIRECTUS_KEY must be at least 32 characters (current: ${#DIRECTUS_KEY})"
else
    report_success "DIRECTUS_KEY length is adequate (${#DIRECTUS_KEY} characters)"
fi

# Check 5: Password strength for production
if [ "$ENVIRONMENT" = "production" ]; then
    # Check for placeholder variables
    if grep -q '\${.*}' "$ENV_FILE"; then
        report_success "Production file uses environment variable placeholders"
    else
        report_warning "Production file should use environment variable placeholders"
    fi
    
    # Check debug mode is disabled
    if grep -q "DEBUG_MODE.*true" "$ENV_FILE"; then
        report_error "DEBUG_MODE should be false in production"
    else
        report_success "DEBUG_MODE is properly configured for production"
    fi
    
    # Check log level
    if grep -q "LOG_LEVEL.*debug" "$ENV_FILE"; then
        report_error "LOG_LEVEL should not be debug in production"
    else
        report_success "LOG_LEVEL is properly configured for production"
    fi
    
    # Check Node environment
    if ! grep -q "NODE_ENV.*production" "$ENV_FILE"; then
        report_error "NODE_ENV should be production"
    else
        report_success "NODE_ENV is set to production"
    fi
fi

# Check 6: Required environment variables
REQUIRED_VARS=(
    "POSTGRES_PASSWORD"
    "REDIS_PASSWORD"
    "JWT_SECRET"
    "SECRET_KEY"
    "DIRECTUS_KEY"
    "DIRECTUS_SECRET"
    "ADMIN_EMAIL"
    "ADMIN_PASSWORD"
)

for VAR in "${REQUIRED_VARS[@]}"; do
    if ! grep -q "^$VAR=" "$ENV_FILE"; then
        report_error "Required variable missing: $VAR"
    else
        VALUE=$(grep "^$VAR=" "$ENV_FILE" | cut -d'=' -f2 | tr -d '"')
        if [ -z "$VALUE" ]; then
            report_error "Required variable is empty: $VAR"
        else
            report_success "Required variable present: $VAR"
        fi
    fi
done

# Check 7: Email format validation
ADMIN_EMAIL=$(grep "^ADMIN_EMAIL=" "$ENV_FILE" | cut -d'=' -f2 | tr -d '"')
if [[ ! "$ADMIN_EMAIL" =~ ^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$ ]]; then
    report_error "Invalid email format for ADMIN_EMAIL: $ADMIN_EMAIL"
else
    report_success "ADMIN_EMAIL format is valid"
fi

# Check 8: URL validation
URLS=("SUPABASE_PUBLIC_URL" "DIRECTUS_PUBLIC_URL" "PUBLIC_URL")
for URL_VAR in "${URLS[@]}"; do
    if grep -q "^$URL_VAR=" "$ENV_FILE"; then
        URL_VALUE=$(grep "^$URL_VAR=" "$ENV_FILE" | cut -d'=' -f2 | tr -d '"')
        if [[ ! "$URL_VALUE" =~ ^https?:// ]] && [[ ! "$URL_VALUE" =~ ^\${.*}$ ]]; then
            report_warning "$URL_VAR should be a valid URL: $URL_VALUE"
        else
            report_success "$URL_VAR format is valid"
        fi
    fi
done

# Check 9: Port validation
PORTS=("POSTGRES_PORT" "WS_PORT" "SMTP_PORT")
for PORT_VAR in "${PORTS[@]}"; do
    if grep -q "^$PORT_VAR=" "$ENV_FILE"; then
        PORT_VALUE=$(grep "^$PORT_VAR=" "$ENV_FILE" | cut -d'=' -f2 | tr -d '"')
        if ! [[ "$PORT_VALUE" =~ ^[0-9]+$ ]] || [ "$PORT_VALUE" -lt 1 ] || [ "$PORT_VALUE" -gt 65535 ]; then
            report_error "Invalid port number for $PORT_VAR: $PORT_VALUE"
        else
            report_success "$PORT_VAR is valid: $PORT_VALUE"
        fi
    fi
done

# Check 10: Supabase JWT token format
SUPABASE_KEYS=("SUPABASE_ANON_KEY" "SUPABASE_SERVICE_ROLE_KEY")
for KEY_VAR in "${SUPABASE_KEYS[@]}"; do
    if grep -q "^$KEY_VAR=" "$ENV_FILE"; then
        KEY_VALUE=$(grep "^$KEY_VAR=" "$ENV_FILE" | cut -d'=' -f2 | tr -d '"')
        if [[ ! "$KEY_VALUE" =~ ^eyJ.*\. ]] && [[ ! "$KEY_VALUE" =~ ^\${.*}$ ]]; then
            report_error "Invalid JWT format for $KEY_VAR"
        else
            report_success "$KEY_VAR format is valid"
        fi
    fi
done

echo ""
echo "=============================================="
echo "Security Validation Summary"
echo "=============================================="

if [ $ERRORS -eq 0 ] && [ $WARNINGS -eq 0 ]; then
    echo "🎉 All security checks passed!"
    echo "Configuration is ready for deployment."
elif [ $ERRORS -eq 0 ]; then
    echo "✅ No critical errors found"
    echo "⚠️  $WARNINGS warning(s) - review recommended"
else
    echo "❌ $ERRORS error(s) found - must be fixed before deployment"
    echo "⚠️  $WARNINGS warning(s) found"
    exit 1
fi

echo ""
echo "Additional Security Recommendations:"
echo "======================================"
echo "• Use unique passwords for each environment"
echo "• Rotate secrets regularly (90 days recommended)"
echo "• Store production secrets in secure key management"
echo "• Enable 2FA for all admin accounts"
echo "• Regular security audits"
echo "• Monitor logs for suspicious activity"
echo "• Keep dependencies updated"
echo "• Use HTTPS in production"
echo "• Implement proper backup strategies"
echo ""