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


def extract_transcript_content(tool_use_data):
    """Extract and convert JSONL transcript content to readable JSON format."""
    transcript_data = []
    
    # Check if this is a Read tool with a transcript file
    if (tool_use_data.get('tool_name') == 'Read' and 
        tool_use_data.get('result', {}).get('content', '').strip().startswith('{')):
        
        try:
            # Try to parse JSONL content
            content_lines = tool_use_data['result']['content'].strip().split('\n')
            for line in content_lines:
                if line.strip():
                    try:
                        json_obj = json.loads(line)
                        transcript_data.append(json_obj)
                    except json.JSONDecodeError:
                        pass
            
            if transcript_data:
                return {
                    "type": "transcript",
                    "entries": transcript_data,
                    "entry_count": len(transcript_data)
                }
        except Exception:
            pass
    
    return None


def analyze_tool_use(tool_use_data, logger):
    """Analyze tool use for patterns, security concerns, and insights."""
    analysis = {
        "tool": tool_use_data.get('tool_name', 'unknown'),
        "timestamp": datetime.now().isoformat(),
        "duration_ms": tool_use_data.get('duration_ms', 0),
        "status": tool_use_data.get('status', 'unknown')
    }
    
    # Security analysis for Bash commands
    if tool_use_data.get('tool_name') == 'Bash':
        command = tool_use_data.get('input', {}).get('command', '')
        analysis['security'] = {
            "command": command,
            "potentially_dangerous": any(pattern in command for pattern in ['rm -rf', 'sudo', 'chmod 777', ':(){:|:&};:']),
            "modifies_system": any(pattern in command for pattern in ['apt', 'brew', 'pip install', 'npm install'])
        }
        
        if analysis['security']['potentially_dangerous']:
            logger.log_security_event("dangerous_command_executed", "warning", {
                "command": command,
                "tool": "Bash"
            })
    
    # File operation tracking
    if tool_use_data.get('tool_name') in ['Write', 'Edit', 'MultiEdit']:
        file_path = tool_use_data.get('input', {}).get('file_path', '')
        analysis['file_operation'] = {
            "action": tool_use_data.get('tool_name'),
            "file_path": file_path,
            "is_config_file": any(pattern in file_path for pattern in ['.env', '.json', '.yaml', '.yml', '.config'])
        }
    
    # Transcript extraction
    transcript_content = extract_transcript_content(tool_use_data)
    if transcript_content:
        analysis['transcript'] = transcript_content
        
        # Save transcript to separate file
        transcript_dir = Path("logs/transcripts")
        transcript_dir.mkdir(parents=True, exist_ok=True)
        transcript_file = transcript_dir / f"transcript_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        with open(transcript_file, 'w') as f:
            json.dump(transcript_content, f, indent=2)
        
        analysis['transcript_file'] = str(transcript_file)
    
    return analysis


def main():
    try:
        # Initialize logger
        logger = HookLogger("post_tool_use")
        
        # Parse command line arguments
        parser = argparse.ArgumentParser()
        parser.add_argument('--analyze', action='store_true',
                          help='Perform detailed analysis of tool use')
        parser.add_argument('--extract-transcripts', action='store_true',
                          help='Extract and convert JSONL transcripts')
        args = parser.parse_args()
        
        # Read JSON input from stdin
        input_data = json.loads(sys.stdin.read())
        
        # Extract fields
        session_id = input_data.get('session_id', 'unknown')
        tool_use_data = input_data.get('tool_use', {})
        
        # Perform analysis if requested
        analysis = {}
        if args.analyze or args.extract_transcripts:
            analysis = analyze_tool_use(tool_use_data, logger)
        
        # Log the tool use event with analysis
        event_data = {
            "event_type": "post_tool_use",
            "tool_name": tool_use_data.get('tool_name', 'unknown'),
            "duration_ms": tool_use_data.get('duration_ms', 0),
            "status": tool_use_data.get('status', 'unknown'),
            "analysis": analysis,
            "input_data": input_data
        }
        
        logger.log_event(event_data, session_id)
        
        # Track tool usage statistics
        stats_file = Path("logs/tool_usage_stats.json")
        stats = {}
        if stats_file.exists():
            try:
                with open(stats_file, 'r') as f:
                    stats = json.load(f)
            except:
                stats = {}
        
        tool_name = tool_use_data.get('tool_name', 'unknown')
        if tool_name not in stats:
            stats[tool_name] = {
                "count": 0,
                "total_duration_ms": 0,
                "success_count": 0,
                "error_count": 0
            }
        
        stats[tool_name]["count"] += 1
        stats[tool_name]["total_duration_ms"] += tool_use_data.get('duration_ms', 0)
        
        if tool_use_data.get('status') == 'success':
            stats[tool_name]["success_count"] += 1
        else:
            stats[tool_name]["error_count"] += 1
        
        with open(stats_file, 'w') as f:
            json.dump(stats, f, indent=2)
        
        # If transcript was extracted, output info
        if analysis.get('transcript_file'):
            output = {
                "hookSpecificOutput": {
                    "hookEventName": "PostToolUse",
                    "message": f"Transcript extracted and saved to {analysis['transcript_file']}"
                }
            }
            print(json.dumps(output))
        
        sys.exit(0)
        
    except json.JSONDecodeError as e:
        # Handle JSON decode errors gracefully
        logger = HookLogger("post_tool_use")
        logger.log_error(f"JSON decode error: {str(e)}")
        sys.exit(0)
    except Exception as e:
        # Handle any other errors gracefully
        logger = HookLogger("post_tool_use")
        logger.log_error(f"Unexpected error: {str(e)}")
        sys.exit(0)


if __name__ == '__main__':
    main()