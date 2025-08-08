#!/bin/bash
# Fix file permissions according to security standards

echo "🔒 Fixing file permissions..."

# Configuration files
echo "Setting configuration file permissions..."
find . -name ".env*" -not -name ".env.example" -exec chmod 600 {} \; 2>/dev/null
find config -name "*.json" -o -name "*.yaml" -exec chmod 640 {} \; 2>/dev/null

# Secret files
echo "Setting secret file permissions..."
find . -name "*.key" -o -name "*.pem" -exec chmod 600 {} \; 2>/dev/null
find . -name "*.crt" -exec chmod 644 {} \; 2>/dev/null
find . -name "*.p12" -exec chmod 600 {} \; 2>/dev/null

# Scripts
echo "Setting script permissions..."
find scripts -name "*.sh" -exec chmod 755 {} \; 2>/dev/null
find scripts -name "*.py" -exec chmod 755 {} \; 2>/dev/null

# Directories
echo "Setting directory permissions..."
[ -d "config" ] && chmod 750 config
[ -d "data" ] && chmod 750 data
[ -d "logs" ] && chmod 750 logs
[ -d "certs" ] && chmod 700 certs

# Source code (ensure not executable)
echo "Setting source code permissions..."
find src -name "*.py" -exec chmod 644 {} \; 2>/dev/null
find src -name "*.cpp" -o -name "*.h" -o -name "*.mm" -exec chmod 644 {} \; 2>/dev/null

# Git hooks
echo "Setting git hook permissions..."
find .githooks -type f -exec chmod 755 {} \; 2>/dev/null

echo "✅ Permissions fixed according to security standards"
echo ""
echo "Run './scripts/security/security_audit.py' to verify"