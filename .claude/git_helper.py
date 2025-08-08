import os
import json
import subprocess
from datetime import datetime
from pathlib import Path

class ClaudeGitHelper:
    def __init__(self):
        self.claude_dir = Path(".claude")
        self.claude_dir.mkdir(exist_ok=True)
        self.changes_file = self.claude_dir / "session_changes.json"
        self.load_session()
    
    def load_session(self):
        if self.changes_file.exists():
            with open(self.changes_file, 'r') as f:
                self.session = json.load(f)
        else:
            self.session = {
                "started": datetime.now().isoformat(),
                "changes": []
            }
    
    def save_session(self):
        with open(self.changes_file, 'w') as f:
            json.dump(self.session, f, indent=2)
    
    def track_change(self, file_path, description):
        """Track a file change made by Claude"""
        self.session["changes"].append({
            "file": file_path,
            "description": description,
            "timestamp": datetime.now().isoformat()
        })
        self.save_session()
        print(f"✓ Tracked change: {file_path}")
    
    def show_status(self):
        """Show current git status"""
        print("\n=== Git Status ===")
        subprocess.run(["git", "status", "--short"])
    
    def create_branch(self):
        """Create a new branch for Claude work"""
        branch_name = f"claude-work-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        subprocess.run(["git", "checkout", "-b", branch_name])
        print(f"\n✓ Created branch: {branch_name}")
        return branch_name
    
    def review_changes(self):
        """Review all changes made in this session"""
        print("\n=== Session Changes ===")
        print(f"Session started: {self.session['started']}")
        print(f"Total changes: {len(self.session['changes'])}")
        
        for change in self.session['changes']:
            print(f"\n• {change['file']}")
            print(f"  {change['description']}")
            print(f"  {change['timestamp']}")
        
        print("\n=== Git Diff Summary ===")
        subprocess.run(["git", "diff", "--stat"])
    
    def commit_changes(self, message=None):
        """Stage and commit all changes"""
        if not message and self.session['changes']:
            # Auto-generate commit message from changes
            descriptions = [c['description'] for c in self.session['changes']]
            message = f"feat: {'; '.join(descriptions[:3])}"
            if len(descriptions) > 3:
                message += f" and {len(descriptions)-3} more changes"
        
        print(f"\n=== Committing Changes ===")
        print(f"Message: {message}")
        
        subprocess.run(["git", "add", "-A"])
        subprocess.run(["git", "commit", "-m", message])
        print("\n✓ Changes committed")
    
    def push_changes(self):
        """Push changes to remote"""
        current_branch = subprocess.check_output(
            ["git", "branch", "--show-current"], 
            text=True
        ).strip()
        
        print(f"\n=== Pushing to origin/{current_branch} ===")
        subprocess.run(["git", "push", "origin", current_branch])
    
    def interactive_menu(self):
        """Interactive menu for Git operations"""
        while True:
            print("\n=== Claude Git Helper ===")
            print("1. Show status")
            print("2. Create work branch")
            print("3. Review session changes")
            print("4. Commit changes")
            print("5. Push to remote")
            print("6. Pull latest")
            print("0. Exit")
            
            choice = input("\nSelect option: ")
            
            if choice == "1":
                self.show_status()
            elif choice == "2":
                self.create_branch()
            elif choice == "3":
                self.review_changes()
            elif choice == "4":
                msg = input("Commit message (or Enter for auto): ")
                self.commit_changes(msg if msg else None)
            elif choice == "5":
                self.push_changes()
            elif choice == "6":
                subprocess.run(["git", "pull", "origin", "main"])
            elif choice == "0":
                break

if __name__ == "__main__":
    helper = ClaudeGitHelper()
    helper.interactive_menu()
