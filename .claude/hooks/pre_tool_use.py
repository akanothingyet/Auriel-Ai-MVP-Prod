#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "python-dotenv",
# ]
# ///

import json
import sys
import re
import os
import time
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
        def log_security_event(self, event_type, severity, details):
            pass

try:
    from utils.observability_client import SyncObservabilityClient
    from utils.telemetry import HookTelemetry, DataSanitizer
    observability_enabled = True
except ImportError:
    observability_enabled = False
    SyncObservabilityClient = None
    HookTelemetry = None
    DataSanitizer = None


class SecurityChecker:
    """Enhanced security checker with comprehensive rules."""
    
    @staticmethod
    def is_dangerous_rm_command(command):
        """
        Comprehensive detection of dangerous rm commands.
        Matches various forms of rm -rf and similar destructive patterns.
        """
        # Normalize command by removing extra spaces and converting to lowercase
        normalized = ' '.join(command.lower().split())
        
        # Pattern 1: Standard rm -rf variations
        patterns = [
            r'\brm\s+.*-[a-z]*r[a-z]*f',  # rm -rf, rm -fr, rm -Rf, etc.
            r'\brm\s+.*-[a-z]*f[a-z]*r',  # rm -fr variations
            r'\brm\s+--recursive\s+--force',  # rm --recursive --force
            r'\brm\s+--force\s+--recursive',  # rm --force --recursive
            r'\brm\s+-r\s+.*-f',  # rm -r ... -f
            r'\brm\s+-f\s+.*-r',  # rm -f ... -r
        ]
        
        # Check for dangerous patterns
        for pattern in patterns:
            if re.search(pattern, normalized):
                return True
        
        # Pattern 2: Check for rm with recursive flag targeting dangerous paths
        dangerous_paths = [
            r'^/$',         # Root directory exactly
            r'^/\*',        # Root with wildcard
            r'^~/?$',       # Home directory
            r'^\$HOME/?$',  # Home environment variable
            r'^\.\.$',      # Parent directory references
            r'^\*$',        # Just wildcards
            r'^\.$',        # Current directory
        ]
        
        if re.search(r'\brm\s+.*-[a-z]*r', normalized):  # If rm has recursive flag
            # Extract the path being removed
            rm_match = re.search(r'\brm\s+.*?-[a-z]*r[a-z]*\s+(.+)', normalized)
            if rm_match:
                path = rm_match.group(1).strip()
                for dangerous_path in dangerous_paths:
                    if re.match(dangerous_path, path):
                        return True
        
        return False
    
    @staticmethod
    def is_dangerous_command(command):
        """Check for various dangerous command patterns."""
        dangerous_patterns = [
            r':(){:|:&};:',  # Fork bomb
            r'chmod\s+777',  # Overly permissive permissions
            r'chmod\s+-R\s+777',  # Recursive overly permissive
            r'curl.*\|\s*sh',  # Piping curl to shell
            r'wget.*\|\s*bash',  # Piping wget to bash
            r'dd\s+if=/dev/zero\s+of=/',  # Disk destroyer
            r'mkfs\.',  # Format filesystem
            r'>\s*/dev/sda',  # Write to disk device
        ]
        
        normalized = ' '.join(command.lower().split())
        for pattern in dangerous_patterns:
            if re.search(pattern, normalized):
                return pattern
        
        return None
    
    @staticmethod
    def is_env_file_access(tool_name, tool_input):
        """
        Check if any tool is trying to access .env files containing sensitive data.
        """
        if tool_name in ['Read', 'Edit', 'MultiEdit', 'Write', 'Bash']:
            # Check file paths for file-based tools
            if tool_name in ['Read', 'Edit', 'MultiEdit', 'Write']:
                file_path = tool_input.get('file_path', '')
                if '.env' in file_path and not file_path.endswith('.env.sample'):
                    return True
            
            # Check bash commands for .env file access
            elif tool_name == 'Bash':
                command = tool_input.get('command', '')
                # Pattern to detect .env file access (but allow .env.sample)
                env_patterns = [
                    r'\b\.env\b(?!\.sample)',  # .env but not .env.sample
                    r'cat\s+.*\.env\b(?!\.sample)',  # cat .env
                    r'echo\s+.*>\s*\.env\b(?!\.sample)',  # echo > .env
                    r'grep\s+.*\.env\b(?!\.sample)',  # grep .env
                ]
                
                for pattern in env_patterns:
                    if re.search(pattern, command):
                        return True
        
        return False
    
    @staticmethod
    def is_sudo_command(command):
        """Check if command uses sudo."""
        return bool(re.search(r'\bsudo\b', command))
    
    @staticmethod
    def is_system_modification(command):
        """Check if command modifies system configuration."""
        system_patterns = [
            r'\b(apt|apt-get|yum|dnf|brew)\s+(install|remove|purge)',
            r'\bpip\s+install',
            r'\bnpm\s+install\s+-g',
            r'\b/etc/',  # Modifying system config
            r'\bsystemctl',  # System service management
            r'\bservice\s+\w+\s+(start|stop|restart)',
        ]
        
        for pattern in system_patterns:
            if re.search(pattern, command):
                return pattern
        
        return None


def analyze_tool_request(tool_name, tool_input, logger, session_id):
    """Analyze tool request for security and compliance."""
    analysis = {
        "tool": tool_name,
        "timestamp": datetime.now().isoformat(),
        "blocked": False,
        "warnings": [],
        "security_checks": {}
    }
    
    # Check for .env file access
    if SecurityChecker.is_env_file_access(tool_name, tool_input):
        analysis["blocked"] = True
        analysis["block_reason"] = "Access to .env files containing sensitive data"
        logger.log_security_event("env_file_access_blocked", "high", {
            "tool": tool_name,
            "input": tool_input
        })
        return analysis
    
    # Additional checks for Bash commands
    if tool_name == 'Bash':
        command = tool_input.get('command', '')
        
        # Check for dangerous rm commands
        if SecurityChecker.is_dangerous_rm_command(command):
            analysis["blocked"] = True
            analysis["block_reason"] = "Dangerous rm command detected"
            logger.log_security_event("dangerous_rm_blocked", "critical", {
                "command": command
            })
            return analysis
        
        # Check for other dangerous commands
        dangerous_pattern = SecurityChecker.is_dangerous_command(command)
        if dangerous_pattern:
            analysis["blocked"] = True
            analysis["block_reason"] = f"Dangerous command pattern detected: {dangerous_pattern}"
            logger.log_security_event("dangerous_command_blocked", "critical", {
                "command": command,
                "pattern": dangerous_pattern
            })
            return analysis
        
        # Check for sudo usage
        if SecurityChecker.is_sudo_command(command):
            analysis["warnings"].append("Command uses sudo privileges")
            analysis["security_checks"]["uses_sudo"] = True
            logger.log_security_event("sudo_command_detected", "warning", {
                "command": command
            })
        
        # Check for system modifications
        system_mod = SecurityChecker.is_system_modification(command)
        if system_mod:
            analysis["warnings"].append(f"Command modifies system: {system_mod}")
            analysis["security_checks"]["modifies_system"] = True
            logger.log_security_event("system_modification_detected", "info", {
                "command": command,
                "pattern": system_mod
            })
    
    # Check file operations for sensitive paths
    if tool_name in ['Write', 'Edit', 'MultiEdit', 'Delete']:
        file_path = tool_input.get('file_path', '')
        sensitive_paths = [
            '/etc/', '/usr/', '/bin/', '/sbin/', '/boot/',
            '.ssh/', '.aws/', '.git/config'
        ]
        
        for sensitive_path in sensitive_paths:
            if sensitive_path in file_path:
                analysis["warnings"].append(f"Operation on sensitive path: {sensitive_path}")
                analysis["security_checks"]["sensitive_path"] = True
                logger.log_security_event("sensitive_path_operation", "warning", {
                    "tool": tool_name,
                    "path": file_path
                })
                break
    
    return analysis


def main():
    try:
        # Start timing for observability
        start_time = time.time()
        
        # Initialize logger
        logger = HookLogger("pre_tool_use")
        
        # Initialize observability if available
        obs_client = None
        telemetry = None
        if observability_enabled:
            obs_client = SyncObservabilityClient()
            telemetry = HookTelemetry("pre_tool_use")
            obs_client.start_timer("pre_tool_use_execution")
        
        # Read JSON input from stdin
        input_data = json.loads(sys.stdin.read())
        
        # Extract fields
        session_id = input_data.get('session_id', 'unknown')
        tool_name = input_data.get('tool_name', '')
        tool_input = input_data.get('tool_input', {})
        
        # Track telemetry
        if telemetry:
            telemetry.track_tool_usage(
                tool_name, 
                input_size=len(json.dumps(tool_input))
            )
        
        # Analyze the tool request
        analysis = analyze_tool_request(tool_name, tool_input, logger, session_id)
        
        # Log the pre-tool use event
        event_data = {
            "event_type": "pre_tool_use",
            "tool_name": tool_name,
            "analysis": analysis,
            "input_data": input_data,
            "engineer": os.getenv("ENGINEER_NAME", "akaNothingYetDeveloper")
        }
        
        logger.log_event(event_data, session_id)
        
        # Send observability metrics
        if obs_client:
            duration = obs_client.end_timer("pre_tool_use_execution")
            obs_client.record_hook_execution(
                "pre_tool_use", 
                session_id, 
                success=not analysis["blocked"], 
                duration_ms=duration
            )
            
            if analysis["blocked"]:
                obs_client.send_metric_sync(
                    "security.blocked_tool",
                    1,
                    {"tool": tool_name, "reason": analysis.get("block_reason", "unknown")},
                    session_id
                )
        
        # Track security events in telemetry
        if telemetry:
            for check, result in analysis.get("security_checks", {}).items():
                telemetry.track_security_check(check, passed=not result)
        
        # If blocked, exit with error
        if analysis["blocked"]:
            print(f"BLOCKED: {analysis['block_reason']}", file=sys.stderr)
            if "env_file" in analysis["block_reason"]:
                print("Use .env.sample for template files instead", file=sys.stderr)
            
            # Send final telemetry
            if telemetry:
                telemetry.track_event("tool_blocked", {
                    "tool": tool_name,
                    "reason": analysis["block_reason"]
                })
            
            sys.exit(2)  # Exit code 2 blocks tool call and shows error to Claude
        
        # If warnings exist, log them but allow execution
        if analysis["warnings"]:
            logger.log_action("security_warnings", {
                "warnings": analysis["warnings"],
                "tool": tool_name
            })
            
            if obs_client:
                for warning in analysis["warnings"]:
                    obs_client.send_metric_sync(
                        "security.warning",
                        1,
                        {"tool": tool_name, "warning": warning},
                        session_id
                    )
        
        # Track success metrics
        if obs_client:
            obs_client.send_metric_sync(
                f"tool.pre_check_passed.{tool_name}",
                1,
                {"tool": tool_name},
                session_id
            )
        
        # Success - allow tool execution
        sys.exit(0)
        
    except json.JSONDecodeError as e:
        # Handle JSON decode errors gracefully
        logger = HookLogger("pre_tool_use")
        logger.log_error(f"JSON decode error: {str(e)}")
        
        if observability_enabled and SyncObservabilityClient:
            client = SyncObservabilityClient()
            client.send_metric_sync("errors.json_decode", 1, {"hook": "pre_tool_use"})
        
        sys.exit(0)
    except Exception as e:
        # Handle any other errors gracefully
        logger = HookLogger("pre_tool_use")
        logger.log_error(f"Unexpected error: {str(e)}")
        
        if observability_enabled and SyncObservabilityClient:
            client = SyncObservabilityClient()
            client.send_metric_sync("errors.unexpected", 1, {"hook": "pre_tool_use", "error": str(e)})
        
        sys.exit(0)


if __name__ == '__main__':
    main()