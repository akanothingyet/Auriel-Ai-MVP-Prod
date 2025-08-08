#!/bin/bash
# Partial Commit Helper for Auriel AI - Linux/Mac version

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}Auriel AI - Partial Commit Tool${NC}"
echo "=============================="

# Function to show changes
show_changes() {
    echo -e "\n${YELLOW}Current changes:${NC}"
    git status --short
}

# Function to commit component
commit_component() {
    local component=$1
    local files=()
    
    case $component in
        "ai")
            files=(
                "services/ai_orchestration/"
                "config/ai_orchestration.yaml"
                "scripts/deploy_ai_orchestration.py"
                "scripts/test_ai_*.py"
            )
            default_msg="update(ai): changes"
            ;;
        "video")
            files=(
                "services/video_processing/"
                "app/video_pipeline/"
                "scripts/deploy_video_processing_production.py"
                "scripts/test_video_*.py"
            )
            default_msg="update(video): changes"
            ;;
        "frontend")
            files=(
                "app/frontend/"
                "src/"
                "components/"
                "styles/"
                "public/"
                "next.config.*"
                "package.json"
                "pnpm-lock.yaml"
            )
            default_msg="update(frontend): changes"
            ;;
        "database")
            files=(
                "sql/"
                "migrations/"
                "scripts/deploy-database-schema.sh"
                "scripts/*database*.sql"
            )
            default_msg="update(db): changes"
            ;;
        *)
            echo -e "${RED}Unknown component: $component${NC}"
            return 1
            ;;
    esac
    
    echo -e "\n${YELLOW}Staging files for $component...${NC}"
    for file in "${files[@]}"; do
        if [[ -e $file ]] || git ls-files --error-unmatch "$file" >/dev/null 2>&1; then
            git add "$file" 2>/dev/null
        fi
    done
    
    git status
    
    echo -ne "\n${GREEN}Commit message [$default_msg]: ${NC}"
    read -r custom_msg
    commit_msg="${custom_msg:-$default_msg}"
    
    git commit -m "$commit_msg"
    
    echo -ne "\n${GREEN}Push to remote? (y/n): ${NC}"
    read -r push_choice
    if [[ $push_choice == "y" ]]; then
        current_branch=$(git branch --show-current)
        echo -e "${YELLOW}Pushing to origin/$current_branch${NC}"
        git push origin HEAD
        
        echo -e "\n${BLUE}=== Deployment Instructions ===${NC}"
        echo "Your friend can now:"
        echo "1. git fetch origin"
        echo "2. git checkout origin/$current_branch -- ${files[0]}"
        echo "3. Deploy with appropriate script"
    fi
}

# Main menu
while true; do
    echo -e "\n${BLUE}Choose an option:${NC}"
    echo "1. Show changes"
    echo "2. Commit AI Orchestration"
    echo "3. Commit Video Processing"
    echo "4. Commit Frontend"
    echo "5. Commit Database"
    echo "6. Custom selection (interactive)"
    echo "7. Create component branch"
    echo "0. Exit"
    
    read -p "Selection: " choice
    
    case $choice in
        1)
            show_changes
            ;;
        2)
            commit_component "ai"
            ;;
        3)
            commit_component "video"
            ;;
        4)
            commit_component "frontend"
            ;;
        5)
            commit_component "database"
            ;;
        6)
            echo -e "\n${YELLOW}Opening interactive staging...${NC}"
            git add -i
            read -p "Commit message: " msg
            git commit -m "$msg"
            ;;
        7)
            read -p "Component name: " comp
            branch="feature/$comp-$(date +%Y%m%d-%H%M%S)"
            git checkout -b "$branch"
            echo -e "${GREEN}Created branch: $branch${NC}"
            ;;
        0)
            echo -e "${GREEN}Goodbye!${NC}"
            exit 0
            ;;
        *)
            echo -e "${RED}Invalid choice${NC}"
            ;;
    esac
done
