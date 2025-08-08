#!/bin/bash
# Script to remove Claude attribution from git history
# WARNING: This rewrites git history! Use with caution.

echo "This script will remove Claude attribution from commit messages."
echo "WARNING: This will rewrite git history!"
echo ""
read -p "Are you sure you want to continue? (y/N) " -n 1 -r
echo ""

if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "Creating backup branch..."
    git branch backup-before-claude-removal
    
    echo "Removing Claude attribution from commit messages..."
    git filter-branch -f --msg-filter '
        grep -v "Generated with \[Claude Code\]" | \
        grep -v "Co-Authored-By: Claude" | \
        grep -v "🤖"
    ' -- --all
    
    echo "Done! Your original history is saved in the 'backup-before-claude-removal' branch."
    echo "To push the cleaned history to remote, use: git push --force-with-lease"
else
    echo "Operation cancelled."
fi