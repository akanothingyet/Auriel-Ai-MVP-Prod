#!/bin/bash

# Deploy Directus Extensions for Phase 2
# This script packages and deploys the custom extensions

echo "=== Deploying Directus Extensions ==="
echo ""

# Set Directus extensions directory
DIRECTUS_EXTENSIONS_DIR="${DIRECTUS_EXTENSIONS_DIR:-/opt/directus/extensions}"
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Function to package and deploy extension
deploy_extension() {
    local ext_name=$1
    local ext_type=$2
    local ext_dir="$SCRIPT_DIR/phase2/$ext_name"
    
    echo "Deploying $ext_name ($ext_type)..."
    
    if [ ! -d "$ext_dir" ]; then
        echo "  ✗ Extension directory not found: $ext_dir"
        return 1
    fi
    
    # Create extension package
    cd "$ext_dir"
    
    # Install dependencies if package.json exists
    if [ -f "package.json" ]; then
        echo "  Installing dependencies..."
        npm install --production > /dev/null 2>&1
    fi
    
    # Create dist directory
    mkdir -p dist
    
    # Copy extension files
    cp index.js dist/
    if [ -f "package.json" ]; then
        cp package.json dist/
    fi
    
    # Create extension bundle
    cd dist
    tar -czf "../$ext_name.tar.gz" .
    cd ..
    
    echo "  ✓ Extension packaged: $ext_name.tar.gz"
    
    # Deploy to Directus (if directory is accessible)
    if [ -w "$DIRECTUS_EXTENSIONS_DIR" ]; then
        mkdir -p "$DIRECTUS_EXTENSIONS_DIR/$ext_type"
        cp "$ext_name.tar.gz" "$DIRECTUS_EXTENSIONS_DIR/$ext_type/"
        cd "$DIRECTUS_EXTENSIONS_DIR/$ext_type"
        tar -xzf "$ext_name.tar.gz"
        rm "$ext_name.tar.gz"
        echo "  ✓ Extension deployed to Directus"
    else
        echo "  ! Extension packaged but not deployed (no write access to $DIRECTUS_EXTENSIONS_DIR)"
        echo "  ! Manual deployment required: copy $ext_dir/$ext_name.tar.gz to Directus extensions directory"
    fi
    
    # Clean up
    rm -rf "$ext_dir/dist" "$ext_dir/$ext_name.tar.gz"
    
    return 0
}

# Deploy Video Preview Interface
deploy_extension "video-preview-interface" "interfaces"

echo ""

# Deploy AI Analysis Dashboard
deploy_extension "ai-analysis-dashboard" "modules"

echo ""

# Create deployment instructions
cat > "$SCRIPT_DIR/DEPLOYMENT_INSTRUCTIONS.md" << EOF
# Directus Extensions Deployment Instructions

## Extensions Created

1. **Video Preview Interface** (Interface Extension)
   - Location: \`phase2/video-preview-interface\`
   - Features: Frame-by-frame video navigation with analysis overlays
   - Type: Interface for video file fields

2. **AI Analysis Dashboard** (Module Extension)
   - Location: \`phase2/ai-analysis-dashboard\`
   - Features: Real-time dashboard for all 52 AI systems
   - Type: Dashboard module accessible from main menu

## Manual Deployment

If automatic deployment failed, follow these steps:

1. Package the extensions:
   \`\`\`bash
   cd phase2/video-preview-interface
   npm install --production
   tar -czf video-preview-interface.tar.gz index.js package.json node_modules/
   
   cd ../ai-analysis-dashboard
   npm install --production
   tar -czf ai-analysis-dashboard.tar.gz index.js package.json node_modules/
   \`\`\`

2. Copy to Directus extensions directory:
   \`\`\`bash
   # Video Preview Interface
   mkdir -p /path/to/directus/extensions/interfaces/video-preview-interface
   cd /path/to/directus/extensions/interfaces/video-preview-interface
   tar -xzf /path/to/video-preview-interface.tar.gz
   
   # AI Analysis Dashboard
   mkdir -p /path/to/directus/extensions/modules/ai-analysis-dashboard
   cd /path/to/directus/extensions/modules/ai-analysis-dashboard
   tar -xzf /path/to/ai-analysis-dashboard.tar.gz
   \`\`\`

3. Restart Directus:
   \`\`\`bash
   pm2 restart directus
   # or
   systemctl restart directus
   \`\`\`

## Usage

### Video Preview Interface
1. Go to any collection with video files
2. Edit the field settings
3. Change interface to "Auriel Video Preview"
4. Save and use the enhanced video preview

### AI Analysis Dashboard
1. Look for "AI Analysis Dashboard" in the main Directus menu
2. Click to access the real-time dashboard
3. Monitor all 52 AI systems and pattern performance

## Troubleshooting

- If extensions don't appear, check Directus logs
- Ensure Node.js version compatibility
- Clear Directus cache: \`npx directus cache clear\`
- Check file permissions in extensions directory
EOF

echo "=== Deployment Summary ==="
echo ""
echo "Extensions packaged successfully!"
echo "See DEPLOYMENT_INSTRUCTIONS.md for manual deployment steps."
echo ""
echo "Next steps:"
echo "1. Deploy extensions to your Directus instance"
echo "2. Restart Directus to load new extensions"
echo "3. Configure collections to use the new interfaces"