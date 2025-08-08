#!/bin/bash

# Security Test Runner for Auriel AI
# Runs comprehensive security tests and generates reports

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
TEST_DIR="$PROJECT_ROOT/tests/security"
REPORTS_DIR="$PROJECT_ROOT/security-reports"

echo -e "${BLUE}🔐 Auriel AI Security Testing Suite${NC}"
echo "===================================="

# Create reports directory
mkdir -p "$REPORTS_DIR"

# Set up Python path
export PYTHONPATH="$PROJECT_ROOT/src:$PYTHONPATH"

# Check if required dependencies are installed
echo -e "${YELLOW}📋 Checking dependencies...${NC}"

# Check Python
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 not found. Please install Python 3.${NC}"
    exit 1
fi

# Check required Python packages
REQUIRED_PACKAGES=(
    "cryptography"
    "redis"
    "requests"
    "pytest"
    "pyjwt"
    "bleach"
    "email-validator"
    "python-magic"
)

MISSING_PACKAGES=()

for package in "${REQUIRED_PACKAGES[@]}"; do
    if ! python3 -c "import ${package//-/_}" 2>/dev/null; then
        MISSING_PACKAGES+=("$package")
    fi
done

if [ ${#MISSING_PACKAGES[@]} -ne 0 ]; then
    echo -e "${YELLOW}⚠️  Installing missing packages: ${MISSING_PACKAGES[*]}${NC}"
    pip3 install "${MISSING_PACKAGES[@]}" || {
        echo -e "${RED}❌ Failed to install required packages${NC}"
        exit 1
    }
fi

echo -e "${GREEN}✅ All dependencies satisfied${NC}"

# Run security tests
echo -e "${BLUE}🧪 Running Security Tests...${NC}"
echo "----------------------------"

cd "$PROJECT_ROOT"

# Run the main security test suite
echo -e "${YELLOW}Running comprehensive security test suite...${NC}"
if python3 tests/security/security_test_suite.py; then
    echo -e "${GREEN}✅ Security tests completed successfully${NC}"
    TEST_EXIT_CODE=0
else
    echo -e "${RED}❌ Security tests found vulnerabilities${NC}"
    TEST_EXIT_CODE=1
fi

# Move reports to reports directory
if [ -f "security_test_report.json" ]; then
    TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
    mv "security_test_report.json" "$REPORTS_DIR/security_test_report_$TIMESTAMP.json"
    echo -e "${BLUE}📄 Security report saved: $REPORTS_DIR/security_test_report_$TIMESTAMP.json${NC}"
fi

# Run additional security checks
echo -e "${BLUE}🔍 Running Additional Security Checks...${NC}"
echo "----------------------------------------"

# Check for hardcoded secrets (if available)
if command -v git &> /dev/null; then
    echo -e "${YELLOW}Checking for potential secrets in git history...${NC}"
    
    # Simple secret patterns
    SECRET_PATTERNS=(
        "password\s*=\s*['\"][^'\"]+['\"]"
        "api[_-]?key\s*=\s*['\"][^'\"]+['\"]"
        "secret\s*=\s*['\"][^'\"]+['\"]"
        "token\s*=\s*['\"][^'\"]+['\"]"
        "-----BEGIN.*PRIVATE KEY-----"
    )
    
    SECRETS_FOUND=0
    for pattern in "${SECRET_PATTERNS[@]}"; do
        if git log --all -p | grep -iE "$pattern" >/dev/null 2>&1; then
            echo -e "${RED}⚠️  Potential secret pattern found: $pattern${NC}"
            SECRETS_FOUND=$((SECRETS_FOUND + 1))
        fi
    done
    
    if [ $SECRETS_FOUND -eq 0 ]; then
        echo -e "${GREEN}✅ No obvious secrets found in git history${NC}"
    else
        echo -e "${RED}❌ $SECRETS_FOUND potential secret patterns found${NC}"
    fi
fi

# Check file permissions
echo -e "${YELLOW}Checking critical file permissions...${NC}"

CRITICAL_FILES=(
    "src/core/security"
    "config/auth"
    "config/security"
    ".env*"
    "*.key"
    "*.pem"
)

PERMISSION_ISSUES=0
for pattern in "${CRITICAL_FILES[@]}"; do
    # Use find to check permissions
    while IFS= read -r -d '' file; do
        perms=$(stat -c "%a" "$file" 2>/dev/null || stat -f "%A" "$file" 2>/dev/null || echo "unknown")
        if [[ "$perms" =~ ^[0-9]+$ ]] && [ "$perms" -gt 644 ]; then
            if [[ "$file" == *".key" ]] || [[ "$file" == *".pem" ]] || [[ "$file" == *".env"* ]]; then
                if [ "$perms" -gt 600 ]; then
                    echo -e "${RED}⚠️  File $file has overly permissive permissions: $perms${NC}"
                    PERMISSION_ISSUES=$((PERMISSION_ISSUES + 1))
                fi
            fi
        fi
    done < <(find . -name "$pattern" -type f -print0 2>/dev/null)
done

if [ $PERMISSION_ISSUES -eq 0 ]; then
    echo -e "${GREEN}✅ File permissions look secure${NC}"
fi

# Check SSL/TLS configuration
echo -e "${YELLOW}Checking SSL/TLS configuration...${NC}"

SSL_CONFIG_FILES=(
    "config/nginx/ssl.conf"
    "auriel-ai-platform/config/nginx/nginx.conf"
    "config/auth/auth-config.yml"
)

SSL_ISSUES=0
for config_file in "${SSL_CONFIG_FILES[@]}"; do
    if [ -f "$config_file" ]; then
        # Check for strong SSL configurations
        if grep -q "TLSv1.3\|TLSv1.2" "$config_file"; then
            echo -e "${GREEN}✅ $config_file: Modern TLS versions configured${NC}"
        else
            echo -e "${YELLOW}⚠️  $config_file: Should specify TLS 1.2/1.3 only${NC}"
            SSL_ISSUES=$((SSL_ISSUES + 1))
        fi
    fi
done

# Check for security headers
echo -e "${YELLOW}Checking security headers configuration...${NC}"

REQUIRED_HEADERS=(
    "X-Frame-Options"
    "X-Content-Type-Options"
    "X-XSS-Protection"
    "Strict-Transport-Security"
    "Content-Security-Policy"
)

HEADER_ISSUES=0
for config_file in "${SSL_CONFIG_FILES[@]}"; do
    if [ -f "$config_file" ]; then
        for header in "${REQUIRED_HEADERS[@]}"; do
            if grep -q "$header" "$config_file"; then
                echo -e "${GREEN}✅ $header found in $config_file${NC}"
            else
                echo -e "${YELLOW}⚠️  $header missing in $config_file${NC}"
                HEADER_ISSUES=$((HEADER_ISSUES + 1))
            fi
        done
    fi
done

# Generate summary report
echo -e "${BLUE}📊 Security Test Summary${NC}"
echo "========================"

TOTAL_ISSUES=$((SECRETS_FOUND + PERMISSION_ISSUES + SSL_ISSUES + HEADER_ISSUES))

if [ $TEST_EXIT_CODE -eq 0 ] && [ $TOTAL_ISSUES -eq 0 ]; then
    echo -e "${GREEN}🎉 ALL SECURITY CHECKS PASSED!${NC}"
    echo -e "${GREEN}✅ No vulnerabilities detected${NC}"
    echo -e "${GREEN}✅ Configuration looks secure${NC}"
    echo -e "${GREEN}✅ File permissions are appropriate${NC}"
    FINAL_EXIT_CODE=0
else
    echo -e "${RED}⚠️  SECURITY ISSUES DETECTED!${NC}"
    
    if [ $TEST_EXIT_CODE -ne 0 ]; then
        echo -e "${RED}❌ Security tests failed${NC}"
    fi
    
    if [ $SECRETS_FOUND -gt 0 ]; then
        echo -e "${RED}❌ $SECRETS_FOUND potential secrets found${NC}"
    fi
    
    if [ $PERMISSION_ISSUES -gt 0 ]; then
        echo -e "${RED}❌ $PERMISSION_ISSUES file permission issues${NC}"
    fi
    
    if [ $SSL_ISSUES -gt 0 ]; then
        echo -e "${RED}❌ $SSL_ISSUES SSL/TLS configuration issues${NC}"
    fi
    
    if [ $HEADER_ISSUES -gt 0 ]; then
        echo -e "${RED}❌ $HEADER_ISSUES security header issues${NC}"
    fi
    
    FINAL_EXIT_CODE=1
fi

echo ""
echo -e "${BLUE}📋 Recommended Actions:${NC}"
echo "------------------------"

if [ $FINAL_EXIT_CODE -eq 0 ]; then
    echo "• Continue regular security monitoring"
    echo "• Keep dependencies updated"
    echo "• Run these tests regularly (weekly recommended)"
    echo "• Monitor for new security vulnerabilities"
else
    echo "• Review and fix identified security issues"
    echo "• Update security configurations"
    echo "• Re-run tests after fixes"
    echo "• Consider security audit by external experts"
fi

echo ""
echo -e "${BLUE}📁 Reports saved in: $REPORTS_DIR${NC}"

exit $FINAL_EXIT_CODE