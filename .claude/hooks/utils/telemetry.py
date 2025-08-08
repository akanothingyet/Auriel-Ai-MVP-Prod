#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "psutil",
# ]
# ///
"""
Telemetry module for enhanced metrics collection
Provides utilities for collecting system and application metrics
"""

import json
import os
import time
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from collections import defaultdict
import hashlib

try:
    import psutil
except ImportError:
    psutil = None


class TelemetryCollector:
    """Collects telemetry data for hooks"""
    
    def __init__(self):
        self.metrics = defaultdict(list)
        self.counters = defaultdict(int)
        self.timers = {}
        
    def start_timer(self, name: str) -> float:
        """Start a timer for measuring duration"""
        start_time = time.time()
        self.timers[name] = start_time
        return start_time
        
    def stop_timer(self, name: str) -> Optional[float]:
        """Stop a timer and return duration in milliseconds"""
        if name in self.timers:
            duration = (time.time() - self.timers[name]) * 1000
            del self.timers[name]
            self.metrics[f"{name}_duration_ms"].append(duration)
            return duration
        return None
        
    def increment_counter(self, name: str, value: int = 1):
        """Increment a counter"""
        self.counters[name] += value
        
    def record_value(self, name: str, value: float):
        """Record a numeric value"""
        self.metrics[name].append(value)
        
    def get_system_metrics(self) -> Dict[str, Any]:
        """Get current system metrics"""
        metrics = {
            "timestamp": datetime.now().isoformat(),
            "process": {
                "pid": os.getpid(),
                "working_directory": os.getcwd()
            }
        }
        
        if psutil:
            try:
                process = psutil.Process()
                metrics["process"].update({
                    "cpu_percent": process.cpu_percent(),
                    "memory_mb": process.memory_info().rss / 1024 / 1024,
                    "num_threads": process.num_threads()
                })
                
                metrics["system"] = {
                    "cpu_percent": psutil.cpu_percent(interval=0.1),
                    "memory_percent": psutil.virtual_memory().percent,
                    "disk_usage_percent": psutil.disk_usage('/').percent
                }
            except Exception:
                pass  # Silently fail if psutil operations fail
                
        return metrics
        
    def get_summary(self) -> Dict[str, Any]:
        """Get summary of collected telemetry"""
        summary = {
            "counters": dict(self.counters),
            "metrics": {}
        }
        
        for name, values in self.metrics.items():
            if values:
                summary["metrics"][name] = {
                    "count": len(values),
                    "sum": sum(values),
                    "avg": sum(values) / len(values),
                    "min": min(values),
                    "max": max(values)
                }
                
        return summary


class HookTelemetry:
    """Enhanced telemetry for hooks with categorized metrics"""
    
    def __init__(self, hook_name: str):
        self.hook_name = hook_name
        self.collector = TelemetryCollector()
        self.events = []
        
    def track_event(self, event_type: str, data: Dict[str, Any]):
        """Track a custom event"""
        event = {
            "timestamp": datetime.now().isoformat(),
            "hook": self.hook_name,
            "type": event_type,
            "data": data
        }
        self.events.append(event)
        self.collector.increment_counter(f"events.{event_type}")
        
    def track_tool_usage(self, tool_name: str, input_size: int = 0, output_size: int = 0):
        """Track tool usage metrics"""
        self.collector.increment_counter(f"tools.{tool_name}.count")
        if input_size > 0:
            self.collector.record_value(f"tools.{tool_name}.input_size", input_size)
        if output_size > 0:
            self.collector.record_value(f"tools.{tool_name}.output_size", output_size)
            
    def track_security_check(self, check_type: str, passed: bool, details: Optional[Dict] = None):
        """Track security check results"""
        self.collector.increment_counter(f"security.{check_type}.{'passed' if passed else 'failed'}")
        if not passed and details:
            self.track_event(f"security_violation.{check_type}", details)
            
    def track_prompt_metrics(self, prompt: str, complexity_score: Optional[float] = None):
        """Track prompt-related metrics"""
        # Calculate basic metrics
        word_count = len(prompt.split())
        char_count = len(prompt)
        
        self.collector.record_value("prompt.word_count", word_count)
        self.collector.record_value("prompt.char_count", char_count)
        
        if complexity_score is not None:
            self.collector.record_value("prompt.complexity", complexity_score)
            
        # Track prompt categories
        categories = self.categorize_prompt(prompt)
        for category in categories:
            self.collector.increment_counter(f"prompt.category.{category}")
            
    def categorize_prompt(self, prompt: str) -> List[str]:
        """Categorize a prompt based on content"""
        categories = []
        prompt_lower = prompt.lower()
        
        # Check for common categories
        if any(word in prompt_lower for word in ['debug', 'fix', 'error', 'bug']):
            categories.append('debugging')
        if any(word in prompt_lower for word in ['create', 'build', 'implement', 'add']):
            categories.append('feature_development')
        if any(word in prompt_lower for word in ['refactor', 'optimize', 'improve']):
            categories.append('refactoring')
        if any(word in prompt_lower for word in ['test', 'testing', 'spec']):
            categories.append('testing')
        if any(word in prompt_lower for word in ['document', 'docs', 'readme']):
            categories.append('documentation')
        if any(word in prompt_lower for word in ['security', 'vulnerability', 'audit']):
            categories.append('security')
        if any(word in prompt_lower for word in ['analyze', 'review', 'explain']):
            categories.append('analysis')
            
        if not categories:
            categories.append('general')
            
        return categories
        
    def track_error(self, error_type: str, error_message: str, stack_trace: Optional[str] = None):
        """Track error occurrences"""
        self.collector.increment_counter(f"errors.{error_type}")
        self.track_event("error", {
            "type": error_type,
            "message": error_message,
            "stack_trace": stack_trace
        })
        
    def get_telemetry_data(self) -> Dict[str, Any]:
        """Get all collected telemetry data"""
        return {
            "hook": self.hook_name,
            "timestamp": datetime.now().isoformat(),
            "summary": self.collector.get_summary(),
            "system": self.collector.get_system_metrics(),
            "events": self.events
        }


class PerformanceTracker:
    """Track performance metrics for operations"""
    
    def __init__(self):
        self.operations = {}
        
    def start_operation(self, name: str, metadata: Optional[Dict] = None):
        """Start tracking an operation"""
        self.operations[name] = {
            "start_time": time.time(),
            "metadata": metadata or {}
        }
        
    def end_operation(self, name: str, success: bool = True) -> Optional[Dict[str, Any]]:
        """End tracking an operation and return metrics"""
        if name not in self.operations:
            return None
            
        operation = self.operations[name]
        duration = (time.time() - operation["start_time"]) * 1000  # ms
        
        result = {
            "name": name,
            "duration_ms": duration,
            "success": success,
            "metadata": operation["metadata"],
            "timestamp": datetime.now().isoformat()
        }
        
        del self.operations[name]
        return result
        
    def get_active_operations(self) -> List[str]:
        """Get list of currently active operations"""
        return list(self.operations.keys())


class DataSanitizer:
    """Sanitize sensitive data before sending telemetry"""
    
    SENSITIVE_PATTERNS = [
        r'api[_-]?key',
        r'secret',
        r'password',
        r'token',
        r'credential',
        r'auth'
    ]
    
    @staticmethod
    def sanitize_dict(data: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitize sensitive data in a dictionary"""
        sanitized = {}
        
        for key, value in data.items():
            # Check if key contains sensitive pattern
            is_sensitive = any(
                pattern in key.lower() 
                for pattern in DataSanitizer.SENSITIVE_PATTERNS
            )
            
            if is_sensitive:
                # Hash the value for tracking without exposing it
                if isinstance(value, str):
                    sanitized[key] = f"[REDACTED-{hashlib.md5(value.encode()).hexdigest()[:8]}]"
                else:
                    sanitized[key] = "[REDACTED]"
            elif isinstance(value, dict):
                sanitized[key] = DataSanitizer.sanitize_dict(value)
            elif isinstance(value, list):
                sanitized[key] = [
                    DataSanitizer.sanitize_dict(item) if isinstance(item, dict) else item
                    for item in value
                ]
            else:
                sanitized[key] = value
                
        return sanitized
        
    @staticmethod
    def sanitize_string(text: str) -> str:
        """Sanitize sensitive data in a string"""
        # Simple redaction of common patterns
        import re
        
        # Redact API keys
        text = re.sub(r'sk-[a-zA-Z0-9]{48}', '[REDACTED-API-KEY]', text)
        text = re.sub(r'[a-zA-Z0-9]{32,}', '[REDACTED-TOKEN]', text)
        
        return text


# Global telemetry instance for easy access
global_telemetry = TelemetryCollector()
performance_tracker = PerformanceTracker()
sanitizer = DataSanitizer()