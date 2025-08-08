#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "python-dotenv",
# ]
# ///

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


class HookLogger:
    """Base logger for all Claude Code hooks with automatic JSON logging."""
    
    def __init__(self, hook_name: str):
        self.hook_name = hook_name
        self.log_dir = Path("logs")
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.log_file = self.log_dir / f"{hook_name}.json"
        
    def log_event(self, event_data: Dict[str, Any], session_id: Optional[str] = None) -> None:
        """Log an event with timestamp and metadata."""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "hook": self.hook_name,
            "session_id": session_id,
            "engineer": os.getenv("ENGINEER_NAME", "akaNothingYetDeveloper"),
            "event": event_data
        }
        
        # Read existing logs
        existing_logs = []
        if self.log_file.exists():
            try:
                with open(self.log_file, 'r') as f:
                    existing_logs = json.load(f)
            except (json.JSONDecodeError, ValueError):
                existing_logs = []
        
        # Append new log
        existing_logs.append(log_entry)
        
        # Write back with pretty formatting
        with open(self.log_file, 'w') as f:
            json.dump(existing_logs, f, indent=2, default=str)
    
    def log_error(self, error: str, context: Optional[Dict[str, Any]] = None) -> None:
        """Log an error event."""
        event_data = {
            "type": "error",
            "error": error,
            "context": context or {}
        }
        self.log_event(event_data)
    
    def log_action(self, action: str, details: Optional[Dict[str, Any]] = None) -> None:
        """Log an action taken by the hook."""
        event_data = {
            "type": "action",
            "action": action,
            "details": details or {}
        }
        self.log_event(event_data)
    
    def log_security_event(self, event_type: str, severity: str, details: Dict[str, Any]) -> None:
        """Log a security-related event."""
        event_data = {
            "type": "security",
            "security_event_type": event_type,
            "severity": severity,
            "details": details
        }
        self.log_event(event_data)