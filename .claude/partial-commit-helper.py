#!/usr/bin/env python3
"""
Partial Commit Helper for Auriel AI
Helps commit specific components for partial deployment
"""

import subprocess
import json
import os
from pathlib import Path
from datetime import datetime

class PartialCommitHelper:
    def __init__(self):
        self.components = {
            "ai-orchestration": [
                "services/ai_orchestration/",
                "config/ai_orchestration.yaml",
                "scripts/deploy_ai_orchestration.py"
            ],
            "video-processing": [
                "services/video_processing/",
                "app/video_pipeline/",
                "scripts/deploy_video_processing_production.py"
            ],
            "frontend": [
                "app/frontend/",
                "src/",
                "components/",
                "styles/",
                "public/",
                "next.config.js",
                "package.json"
            ],
            "database": [
                "sql/",
                "migrations/",
                "scripts/deploy-database-schema.sh",
                "config/database.yaml"
            ],
            "monitoring": [
                "monitoring/",
                "docker-compose.monitoring.yml",
                "scripts/deploy-monitoring.sh"
            ],
            "directus": [
                "directus/",
                "scripts/setup-directus-production.sh"
            ],
            "terminal-2": [
                "services/terminal_2/",
                "terminal_2_*.py",
                "scripts/deploy_terminal_2.py"
            ],
            "terminal-3": [
                "services/terminal_3/",
                "terminal_3_*.py",
                "infrastructure/terminal-3/"
            ],
            "docker": [
                "docker/",
                "docker-compose.yml",
                "docker-compose.production.yml",
                "Dockerfile*"
            ],
            "edge-functions": [
                "supabase/functions/",
                "edge_functions_deploy/",
                "scripts/deploy-edge-functions.sh"
            ]
        }
        
    def show_changes(self):
        """Show current git status"""
        print("\n=== Current Changes ===")
        result = subprocess.run(["git", "status", "--short"], 
                              capture_output=True, text=True)
        
        if result.stdout:
            print(result.stdout)
        else:
            print("No changes detected")
            
        return result.stdout
    
    def detect_changed_components(self):
        """Detect which components have changes"""
        changes = subprocess.run(["git", "status", "--porcelain"], 
                               capture_output=True, text=True).stdout
        
        changed_components = set()
        changed_files = []
        
        for line in changes.split('\n'):
            if line:
                file_path = line[3:]  # Remove status prefix
                changed_files.append(file_path)
                
                # Check which component this file belongs to
                for comp_name, patterns in self.components.items():
                    for pattern in patterns:
                        if pattern.endswith('/'):
                            if file_path.startswith(pattern):
                                changed_components.add(comp_name)
                        elif '*' in pattern:
                            import fnmatch
                            if fnmatch.fnmatch(file_path, pattern):
                                changed_components.add(comp_name)
                        else:
                            if file_path == pattern:
                                changed_components.add(comp_name)
        
        return list(changed_components), changed_files
    
    def commit_component(self, component_name):
        """Commit only files belonging to a specific component"""
        if component_name not in self.components:
            print(f"Unknown component: {component_name}")
            return False
        
        patterns = self.components[component_name]
        files_to_add = []
        
        # Get list of changed files
        changes = subprocess.run(["git", "status", "--porcelain"], 
                               capture_output=True, text=True).stdout
        
        for line in changes.split('\n'):
            if line:
                file_path = line[3:]
                
                for pattern in patterns:
                    if pattern.endswith('/'):
                        if file_path.startswith(pattern):
                            files_to_add.append(file_path)
                    elif '*' in pattern:
                        import fnmatch
                        if fnmatch.fnmatch(file_path, pattern):
                            files_to_add.append(file_path)
                    else:
                        if file_path == pattern:
                            files_to_add.append(file_path)
        
        if not files_to_add:
            print(f"No changes found for component: {component_name}")
            return False
        
        print(f"\n=== Staging {len(files_to_add)} files for {component_name} ===")
        for f in files_to_add:
            print(f"  + {f}")
        
        # Stage the files
        subprocess.run(["git", "add"] + files_to_add)
        
        # Create commit message
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        default_msg = f"update({component_name}): partial deployment {timestamp}"
        
        custom_msg = input(f"\nCommit message [{default_msg}]: ").strip()
        commit_msg = custom_msg if custom_msg else default_msg
        
        # Commit
        subprocess.run(["git", "commit", "-m", commit_msg])
        print(f"\n✓ Committed {component_name} changes")
        
        return True
    
    def create_deployment_branch(self, component_name):
        """Create a branch for specific component deployment"""
        branch_name = f"deploy/{component_name}-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        subprocess.run(["git", "checkout", "-b", branch_name])
        print(f"✓ Created branch: {branch_name}")
        return branch_name
    
    def generate_deployment_instructions(self, component_name):
        """Generate instructions for your friend to deploy this component"""
        instructions = f"""
# Deployment Instructions for {component_name}

## 1. Fetch and checkout this branch:
```bash
git fetch origin
git checkout origin/deploy/{component_name}-*
```

## 2. Deploy only this component:
"""
        
        # Add component-specific deployment commands
        deploy_commands = {
            "ai-orchestration": """```bash
cd services/ai_orchestration
docker-compose -f docker-compose.yml up -d ai-orchestrator
python scripts/deploy_ai_orchestration.py
```""",
            "video-processing": """```bash
python scripts/deploy_video_processing_production.py
docker-compose restart video-processor
```""",
            "frontend": """```bash
npm install  # or pnpm install
npm run build
docker-compose up -d frontend
```""",
            "database": """```bash
./scripts/deploy-database-schema.sh
docker-compose exec postgres psql -U postgres -d auriel_ai < sql/latest_migration.sql
```""",
            "docker": """```bash
docker-compose -f docker-compose.production.yml build
docker-compose -f docker-compose.production.yml up -d
```"""
        }
        
        instructions += deploy_commands.get(component_name, 
            "```bash\n# Check component-specific deployment script\n```")
        
        instructions += f"""

## 3. Verify deployment:
```bash
# Check service health
docker-compose ps
# Check logs
docker-compose logs -f {component_name}
```

## 4. Only these files were updated:
Check `git log -1 --name-status` to see exact changes.
"""
        
        # Save instructions
        with open(f".claude/deploy-{component_name}-instructions.md", "w") as f:
            f.write(instructions)
        
        print(f"\n✓ Deployment instructions saved to: .claude/deploy-{component_name}-instructions.md")
        
        return instructions
    
    def interactive_menu(self):
        """Interactive menu for partial commits"""
        while True:
            print("\n=== Auriel AI Partial Commit Helper ===")
            
            # Detect changed components
            changed_comps, changed_files = self.detect_changed_components()
            
            if changed_comps:
                print(f"\nDetected changes in: {', '.join(changed_comps)}")
            
            print("\n1. Show all changes")
            print("2. Commit specific component")
            print("3. Stage specific files manually")
            print("4. Create component deployment branch")
            print("5. Generate deployment instructions")
            print("0. Exit")
            
            choice = input("\nSelect option: ")
            
            if choice == "1":
                self.show_changes()
                
            elif choice == "2":
                print("\nAvailable components:")
                for i, comp in enumerate(self.components.keys(), 1):
                    status = "✓" if comp in changed_comps else " "
                    print(f"{i}. [{status}] {comp}")
                
                comp_choice = input("\nSelect component number: ")
                try:
                    comp_idx = int(comp_choice) - 1
                    comp_name = list(self.components.keys())[comp_idx]
                    self.commit_component(comp_name)
                except:
                    print("Invalid selection")
                    
            elif choice == "3":
                print("\nManual file staging:")
                subprocess.run(["git", "add", "-i"])
                
            elif choice == "4":
                comp_name = input("Component name: ")
                if comp_name in self.components:
                    self.create_deployment_branch(comp_name)
                else:
                    print("Unknown component")
                    
            elif choice == "5":
                comp_name = input("Component name: ")
                if comp_name in self.components:
                    self.generate_deployment_instructions(comp_name)
                else:
                    print("Unknown component")
                    
            elif choice == "0":
                break

if __name__ == "__main__":
    helper = PartialCommitHelper()
    helper.interactive_menu()
