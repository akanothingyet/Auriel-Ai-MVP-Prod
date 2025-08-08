#!/bin/bash
# Make reorganization scripts executable

chmod +x reorganize-structure.sh
chmod +x update-imports.py
chmod +x verify-migration.sh
chmod +x .claude/partial-commit.sh
chmod +x .claude/github-helper.sh

echo "Scripts are now executable. You can run:"
echo "1. ./reorganize-structure.sh  - To reorganize the project structure"
echo "2. ./verify-migration.sh      - To verify the migration"
echo "3. ./update-imports.py        - To update import paths"
echo "4. ./.claude/partial-commit.sh - For partial commits (Linux/Mac)"
echo "5. ./.claude/github-helper.sh  - GitHub integration helper"