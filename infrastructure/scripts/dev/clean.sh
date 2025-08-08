#!/bin/bash
# Clean up development artifacts

echo "🧹 Cleaning up development artifacts..."

# Remove Python cache files
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find . -type f -name "*.pyc" -delete 2>/dev/null || true
find . -type f -name "*.pyo" -delete 2>/dev/null || true
find . -type f -name "*.pyd" -delete 2>/dev/null || true
find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true

# Remove test artifacts
rm -rf .pytest_cache/
rm -rf htmlcov/
rm -f .coverage
rm -f coverage.xml

# Remove build artifacts
rm -rf build/
rm -rf dist/
rm -rf .eggs/

# Remove mypy cache
rm -rf .mypy_cache/
rm -rf .dmypy.json
rm -f dmypy.json

# Clean logs (keep directory)
rm -f data/logs/*.log
rm -f data/logs/*.log.*

# Clean temp files (keep directory)
rm -rf data/processing/temp/*
rm -rf data/processing/output/*

echo "✅ Cleanup complete!"