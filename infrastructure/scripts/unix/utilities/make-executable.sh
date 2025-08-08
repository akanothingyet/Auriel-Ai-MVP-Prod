#!/bin/bash

# Make all deployment scripts executable
chmod +x LAUNCH_AURIEL_CONTROL_PLANE.sh
chmod +x deploy-directus-control-plane.sh
chmod +x deploy-database-schema.sh
chmod +x test-mcp-server-tools.js

echo "✅ All deployment scripts are now executable"
echo ""
echo "🚀 Ready to deploy! Execute:"
echo "./LAUNCH_AURIEL_CONTROL_PLANE.sh"