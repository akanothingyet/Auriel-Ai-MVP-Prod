#!/bin/bash
# Test package build in isolated environment

echo "Testing package build for executive-assistant..."

# Create temporary virtual environment
TEMP_VENV=$(mktemp -d)
python3 -m venv "$TEMP_VENV"
source "$TEMP_VENV/bin/activate"

# Install build tools
pip install --upgrade pip setuptools wheel build

# Try to build the package
echo "Building package..."
python -m build

# Check if build was successful
if [ -d "dist" ]; then
    echo "✅ Package built successfully!"
    ls -la dist/
else
    echo "❌ Build failed"
fi

# Cleanup
deactivate
rm -rf "$TEMP_VENV"

echo "Test complete."