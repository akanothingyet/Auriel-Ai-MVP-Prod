#!/bin/bash

echo "========================================="
echo "Kong Configuration Validation"
echo "========================================="

KONG_CONFIG_FILE="./auriel-ai-platform/volumes/api/kong.yml"

# Check if Kong configuration file exists
if [ ! -f "$KONG_CONFIG_FILE" ]; then
    echo "❌ Kong configuration file not found: $KONG_CONFIG_FILE"
    exit 1
fi

echo "✅ Kong configuration file found: $KONG_CONFIG_FILE"

# Validate Kong configuration syntax using docker
echo ""
echo "Validating Kong configuration syntax..."
docker run --rm -v "$(realpath ./auriel-ai-platform/volumes/api/kong.yml):/kong.yml:ro" kong:2.8.1 kong config -c /kong.yml parse

if [ $? -eq 0 ]; then
    echo "✅ Kong configuration syntax is valid"
else
    echo "❌ Kong configuration syntax error detected"
    exit 1
fi

# Check for any remaining request-size-limiting plugin references
echo ""
echo "Checking for request-size-limiting plugin references..."
if grep -n "request-size-limiting" "$KONG_CONFIG_FILE" > /dev/null; then
    echo "❌ Found request-size-limiting plugin references in Kong config:"
    grep -n "request-size-limiting" "$KONG_CONFIG_FILE"
    exit 1
else
    echo "✅ No request-size-limiting plugin references found"
fi

# Display configured services
echo ""
echo "Configured Kong services:"
echo "-------------------------"
grep -A1 "name:" "$KONG_CONFIG_FILE" | grep "name:" | sed 's/.*name: /- /'

echo ""
echo "========================================="
echo "Kong Configuration Validation Complete"
echo "========================================="
echo ""
echo "Kong should now start successfully. To test:"
echo "docker-compose -f docker-compose.production.yml up kong"