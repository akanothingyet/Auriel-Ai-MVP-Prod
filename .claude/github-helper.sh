#!/bin/bash
# Claude GitHub Integration Helper
# This script helps manage code changes made during Claude sessions

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}Claude GitHub Integration Helper${NC}"
echo "================================"

# Function to show current status
show_status() {
    echo -e "\n${YELLOW}Current Git Status:${NC}"
    git status --short
}

# Function to create a Claude work branch
create_claude_branch() {
    BRANCH_NAME="claude-work-$(date +%Y%m%d-%H%M%S)"
    git checkout -b $BRANCH_NAME
    echo -e "${GREEN}Created branch: $BRANCH_NAME${NC}"
}

# Function to review changes
review_changes() {
    echo -e "\n${YELLOW}Files modified in .claude session:${NC}"
    if [ -f ".claude/changed_files.txt" ]; then
        cat .claude/changed_files.txt
    else
        echo "No change log found"
    fi
    
    echo -e "\n${YELLOW}Git diff summary:${NC}"
    git diff --stat
}

# Function to stage and commit Claude changes
commit_claude_changes() {
    if [ -f ".claude/workflow.md" ]; then
        COMMIT_MSG=$(grep -A1 "## Changes Made This Session" .claude/workflow.md | tail -1 | sed 's/- //')
    else
        COMMIT_MSG="Changes made with Claude assistance"
    fi
    
    echo -e "\n${YELLOW}Staging changes...${NC}"
    git add -A
    
    echo -e "\n${YELLOW}Committing with message: $COMMIT_MSG${NC}"
    git commit -m "$COMMIT_MSG"
}

# Main menu
PS3='Please select an action: '
options=(
    "Show current status"
    "Create Claude work branch" 
    "Review Claude changes"
    "Stage and commit changes"
    "Push to remote"
    "Pull latest changes"
    "Quit"
)

select opt in "${options[@]}"
do
    case $opt in
        "Show current status")
            show_status
            ;;
        "Create Claude work branch")
            create_claude_branch
            ;;
        "Review Claude changes")
            review_changes
            ;;
        "Stage and commit changes")
            commit_claude_changes
            ;;
        "Push to remote")
            git push origin HEAD
            ;;
        "Pull latest changes")
            git pull origin main
            ;;
        "Quit")
            break
            ;;
        *) echo "Invalid option";;
    esac
done
