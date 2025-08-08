#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "python-dotenv",
# ]
# ///

import argparse
import json
import os
import sys
import subprocess
from pathlib import Path
from datetime import datetime

# Add the utils directory to the path
sys.path.insert(0, str(Path(__file__).parent))

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # dotenv is optional

try:
    from utils.base_logger import HookLogger
except ImportError:
    # Fallback if base_logger not available
    class HookLogger:
        def __init__(self, hook_name):
            self.hook_name = hook_name
        def log_event(self, event_data, session_id=None):
            pass
        def log_action(self, action, details=None):
            pass


def get_git_status():
    """Get current git status information."""
    try:
        # Get current branch
        branch_result = subprocess.run(
            ['git', 'rev-parse', '--abbrev-ref', 'HEAD'],
            capture_output=True,
            text=True,
            timeout=5
        )
        current_branch = branch_result.stdout.strip() if branch_result.returncode == 0 else "unknown"
        
        # Get uncommitted changes count
        status_result = subprocess.run(
            ['git', 'status', '--porcelain'],
            capture_output=True,
            text=True,
            timeout=5
        )
        if status_result.returncode == 0:
            changes = status_result.stdout.strip().split('\n') if status_result.stdout.strip() else []
            uncommitted_count = len(changes)
        else:
            uncommitted_count = 0
        
        # Get last commit info
        commit_result = subprocess.run(
            ['git', 'log', '-1', '--pretty=format:%h - %s (%ar)'],
            capture_output=True,
            text=True,
            timeout=5
        )
        last_commit = commit_result.stdout.strip() if commit_result.returncode == 0 else None
        
        return {
            "branch": current_branch,
            "uncommitted_changes": uncommitted_count,
            "last_commit": last_commit
        }
    except Exception as e:
        return {"error": str(e)}


def get_recent_issues():
    """Get recent GitHub issues if gh CLI is available."""
    try:
        # Check if gh is available
        gh_check = subprocess.run(['which', 'gh'], capture_output=True)
        if gh_check.returncode != 0:
            return None
        
        # Get recent open issues
        result = subprocess.run(
            ['gh', 'issue', 'list', '--limit', '5', '--state', 'open', '--json', 'number,title,state'],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode == 0 and result.stdout.strip():
            issues = json.loads(result.stdout)
            return issues
    except Exception:
        pass
    return None


def get_system_info():
    """Get system information."""
    return {
        "platform": sys.platform,
        "python_version": sys.version.split()[0],
        "working_directory": os.getcwd(),
        "user": os.getenv("USER", "unknown"),
        "engineer_name": os.getenv("ENGINEER_NAME", "akaNothingYetDeveloper")
    }


def load_development_context(source, logger, session_id):
    """Load relevant development context based on session source."""
    context_data = {
        "timestamp": datetime.now().isoformat(),
        "source": source,
        "system": get_system_info(),
        "git": get_git_status(),
        "context_files": {}
    }
    
    # Load project-specific context files if they exist
    context_files = [
        ".claude/CONTEXT.md",
        ".claude/TODO.md",
        "TODO.md",
        "CLAUDE.md",
        ".github/ISSUE_TEMPLATE.md"
    ]
    
    for file_path in context_files:
        if Path(file_path).exists():
            try:
                with open(file_path, 'r') as f:
                    content = f.read().strip()
                    if content:
                        context_data["context_files"][file_path] = content[:1000]  # Limit to first 1000 chars
            except Exception:
                pass
    
    # Add recent issues if available
    issues = get_recent_issues()
    if issues:
        context_data["github_issues"] = issues
    
    # Log the context loading
    logger.log_action("context_loaded", context_data)
    
    # Format context for output
    context_parts = []
    context_parts.append(f"Session started at: {context_data['timestamp']}")
    context_parts.append(f"Session source: {source}")
    context_parts.append(f"Engineer: {context_data['system']['engineer_name']}")
    
    if "branch" in context_data["git"]:
        context_parts.append(f"Git branch: {context_data['git']['branch']}")
        if context_data["git"].get("uncommitted_changes", 0) > 0:
            context_parts.append(f"Uncommitted changes: {context_data['git']['uncommitted_changes']} files")
        if context_data["git"].get("last_commit"):
            context_parts.append(f"Last commit: {context_data['git']['last_commit']}")
    
    for file_path, content in context_data["context_files"].items():
        context_parts.append(f"\n--- Content from {file_path} ---")
        context_parts.append(content)
    
    if context_data.get("github_issues"):
        context_parts.append("\n--- Recent GitHub Issues ---")
        for issue in context_data["github_issues"]:
            context_parts.append(f"#{issue['number']}: {issue['title']}")
    
    return "\n".join(context_parts)


def main():
    try:
        # Initialize logger
        logger = HookLogger("session_start")
        
        # Parse command line arguments
        parser = argparse.ArgumentParser()
        parser.add_argument('--load-context', action='store_true',
                          help='Load development context at session start')
        parser.add_argument('--announce', action='store_true',
                          help='Announce session start via TTS')
        args = parser.parse_args()
        
        # Read JSON input from stdin
        input_data = json.loads(sys.stdin.read())
        
        # Extract fields
        session_id = input_data.get('session_id', 'unknown')
        source = input_data.get('source', 'unknown')  # "startup", "resume", or "clear"
        
        # Log the session start event with enhanced data
        event_data = {
            "event_type": "session_start",
            "source": source,
            "load_context": args.load_context,
            "announce": args.announce,
            "input_data": input_data
        }
        logger.log_event(event_data, session_id)
        
        # Load development context if requested
        if args.load_context:
            context = load_development_context(source, logger, session_id)
            if context:
                # Using JSON output to add context
                output = {
                    "hookSpecificOutput": {
                        "hookEventName": "SessionStart",
                        "additionalContext": context
                    }
                }
                print(json.dumps(output))
                sys.exit(0)
        
        # Log successful completion
        logger.log_action("session_start_completed", {"source": source})
        
        # Success
        sys.exit(0)
        
    except json.JSONDecodeError as e:
        # Handle JSON decode errors gracefully
        logger = HookLogger("session_start")
        logger.log_error(f"JSON decode error: {str(e)}")
        sys.exit(0)
    except Exception as e:
        # Handle any other errors gracefully
        logger = HookLogger("session_start")
        logger.log_error(f"Unexpected error: {str(e)}")
        sys.exit(0)


if __name__ == '__main__':
    main()