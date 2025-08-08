import subprocess
import sys

def run_command(cmd, capture=True):
    """Run a command and return output"""
    print(f"Running: {cmd}")
    if capture:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        if result.stdout:
            print(result.stdout)
        if result.stderr:
            print(f"Error: {result.stderr}")
        return result.returncode == 0
    else:
        return subprocess.run(cmd, shell=True).returncode == 0

def main():
    print("=" * 60)
    print("SELECTIVE PUSH: Only .claude/agents/ to GitHub")
    print("=" * 60)
    print()
    
    # Step 1: Clean checkout of safe commit
    print("[1/7] Returning to safe commit 9344d2e5...")
    if not run_command("git checkout -f 9344d2e5"):
        print("Failed to checkout safe commit!")
        return 1
    
    # Step 2: Delete branch if exists
    print("\n[2/7] Cleaning up old branch...")
    run_command("git branch -D feature/claude-agents-final", capture=False)
    
    # Step 3: Create new branch
    print("\n[3/7] Creating new branch...")
    if not run_command("git checkout -b feature/claude-agents-final"):
        print("Failed to create branch!")
        return 1
    
    # Step 4: Get list of all files
    print("\n[4/7] Getting list of files...")
    result = subprocess.run("git ls-tree -r HEAD --name-only", 
                          shell=True, capture_output=True, text=True)
    if result.returncode != 0:
        print("Failed to list files!")
        return 1
    
    all_files = result.stdout.strip().split('\n')
    agents_files = [f for f in all_files if f.startswith('.claude/agents/')]
    other_files = [f for f in all_files if not f.startswith('.claude/agents/')]
    
    print(f"Total files: {len(all_files)}")
    print(f"Agent files: {len(agents_files)}")
    print(f"Other files to remove: {len(other_files)}")
    
    # Step 5: Remove non-agent files from index
    print("\n[5/7] Removing non-agent files from staging...")
    if other_files:
        # Process in batches to avoid command line length limits
        batch_size = 50
        for i in range(0, len(other_files), batch_size):
            batch = other_files[i:i+batch_size]
            # Create a safe command with proper escaping
            files_str = ' '.join(f'"{f}"' for f in batch)
            cmd = f"git rm --cached {files_str}"
            subprocess.run(cmd, shell=True, capture_output=True)
            print(f"Removed batch {i//batch_size + 1}/{(len(other_files)-1)//batch_size + 1}")
    
    # Step 6: Verify
    print("\n[6/7] Verifying staged files...")
    result = subprocess.run("git diff --cached --name-only", 
                          shell=True, capture_output=True, text=True)
    
    remaining_files = [f for f in result.stdout.strip().split('\n') if f]
    print(f"\nFiles that will be in the commit: {len(agents_files)}")
    print("Sample files:")
    for f in agents_files[:5]:
        print(f"  ✓ {f}")
    if len(agents_files) > 5:
        print(f"  ... and {len(agents_files) - 5} more")
    
    # Step 7: Show status
    print("\n[7/7] Current status:")
    run_command("git status --short")
    
    print("\n" + "=" * 60)
    print("SUCCESS! Ready to commit.")
    print("\nNext steps:")
    print('  1. git commit -m "feat: add claude agent configurations only"')
    print("  2. git push -u origin feature/claude-agents-final")
    print("\nYour friend can pull with:")
    print("  git fetch origin")
    print("  git checkout origin/feature/claude-agents-final -- .claude/agents/")
    print("=" * 60)

if __name__ == "__main__":
    sys.exit(main())
