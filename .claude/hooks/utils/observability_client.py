#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "aiohttp",
#     "python-dotenv",
# ]
# ///
"""
Observability Client for Claude Code Hooks
Sends telemetry data to the observability backend
"""

import asyncio
import json
import os
import time
from datetime import datetime
from typing import Any, Dict, Optional
import logging

try:
    import aiohttp
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # Fallback if dependencies aren't available
    aiohttp = None
    pass


class ObservabilityClient:
    """Client for sending telemetry to observability backend"""
    
    def __init__(self, enabled: bool = None):
        """Initialize observability client"""
        self.enabled = enabled if enabled is not None else os.getenv("OBSERVABILITY_ENABLED", "true").lower() == "true"
        self.backend_url = os.getenv("OBSERVABILITY_HOST", "http://localhost:8080")
        self.session = None
        self.start_times = {}
        
        # Configure logging
        self.logger = logging.getLogger(__name__)
        
        if not self.enabled:
            self.logger.info("Observability disabled")
            
    async def __aenter__(self):
        """Async context manager entry"""
        if self.enabled and aiohttp:
            self.session = aiohttp.ClientSession()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
            
    def start_timer(self, operation: str) -> float:
        """Start timing an operation"""
        start_time = time.time()
        self.start_times[operation] = start_time
        return start_time
        
    def end_timer(self, operation: str) -> Optional[float]:
        """End timing an operation and return duration in ms"""
        if operation in self.start_times:
            duration = (time.time() - self.start_times[operation]) * 1000
            del self.start_times[operation]
            return duration
        return None
        
    async def send_metric(self, metric_type: str, value: float, labels: Optional[Dict[str, str]] = None, session_id: Optional[str] = None):
        """Send a metric to the backend"""
        if not self.enabled or not self.session:
            return
            
        try:
            data = {
                "metric_type": metric_type,
                "value": value,
                "timestamp": datetime.now().isoformat(),
                "labels": labels or {},
                "session_id": session_id
            }
            
            async with self.session.post(
                f"{self.backend_url}/api/metrics",
                json=data,
                timeout=aiohttp.ClientTimeout(total=2)
            ) as response:
                if response.status != 200:
                    self.logger.warning(f"Failed to send metric: {response.status}")
                    
        except Exception as e:
            self.logger.debug(f"Error sending metric: {e}")
            
    async def send_event(self, event_type: str, hook_name: str, data: Dict[str, Any], session_id: Optional[str] = None):
        """Send an event to the backend"""
        if not self.enabled or not self.session:
            return
            
        try:
            event_data = {
                "event_type": event_type,
                "hook_name": hook_name,
                "timestamp": datetime.now().isoformat(),
                "session_id": session_id,
                "data": data
            }
            
            async with self.session.post(
                f"{self.backend_url}/api/events",
                json=event_data,
                timeout=aiohttp.ClientTimeout(total=2)
            ) as response:
                if response.status != 200:
                    self.logger.warning(f"Failed to send event: {response.status}")
                    
        except Exception as e:
            self.logger.debug(f"Error sending event: {e}")
            
    async def record_hook_execution(self, hook_name: str, session_id: str, success: bool = True, duration_ms: Optional[float] = None):
        """Record hook execution metrics"""
        if not self.enabled:
            return
            
        # Send execution count metric
        await self.send_metric(
            f"hook.executions.{hook_name}",
            1,
            {"hook": hook_name, "success": str(success)},
            session_id
        )
        
        # Send duration metric if available
        if duration_ms is not None:
            await self.send_metric(
                f"hook.latency.{hook_name}",
                duration_ms,
                {"hook": hook_name},
                session_id
            )
            
    async def record_tool_usage(self, tool_name: str, session_id: str, success: bool = True, duration_ms: Optional[float] = None):
        """Record tool usage metrics"""
        if not self.enabled:
            return
            
        # Send usage count metric
        await self.send_metric(
            f"tool.usage.{tool_name}",
            1,
            {"tool": tool_name, "success": str(success)},
            session_id
        )
        
        # Send duration metric if available
        if duration_ms is not None:
            await self.send_metric(
                f"tool.latency.{tool_name}",
                duration_ms,
                {"tool": tool_name},
                session_id
            )
            
    async def record_security_event(self, event_type: str, severity: str, details: Dict[str, Any], session_id: Optional[str] = None):
        """Record a security event"""
        if not self.enabled:
            return
            
        await self.send_event(
            "security",
            event_type,
            {
                "severity": severity,
                "details": details
            },
            session_id
        )
        
        await self.send_metric(
            f"security.{event_type}",
            1,
            {"severity": severity},
            session_id
        )
        
    async def record_error(self, error_type: str, error_message: str, context: Dict[str, Any], session_id: Optional[str] = None):
        """Record an error event"""
        if not self.enabled:
            return
            
        await self.send_event(
            "error",
            error_type,
            {
                "message": error_message,
                "context": context
            },
            session_id
        )
        
        await self.send_metric(
            f"errors.{error_type}",
            1,
            {"error_type": error_type},
            session_id
        )


class SyncObservabilityClient:
    """Synchronous wrapper for observability client"""
    
    def __init__(self, enabled: bool = None):
        """Initialize sync observability client"""
        self.enabled = enabled if enabled is not None else os.getenv("OBSERVABILITY_ENABLED", "true").lower() == "true"
        self.backend_url = os.getenv("OBSERVABILITY_HOST", "http://localhost:8080")
        self.start_times = {}
        
    def start_timer(self, operation: str) -> float:
        """Start timing an operation"""
        start_time = time.time()
        self.start_times[operation] = start_time
        return start_time
        
    def end_timer(self, operation: str) -> Optional[float]:
        """End timing an operation and return duration in ms"""
        if operation in self.start_times:
            duration = (time.time() - self.start_times[operation]) * 1000
            del self.start_times[operation]
            return duration
        return None
        
    def send_metric_sync(self, metric_type: str, value: float, labels: Optional[Dict[str, str]] = None, session_id: Optional[str] = None):
        """Send a metric synchronously (best effort)"""
        if not self.enabled:
            return
            
        # In sync mode, we'll just log the metric
        # Real implementation would use a background thread or queue
        data = {
            "metric_type": metric_type,
            "value": value,
            "timestamp": datetime.now().isoformat(),
            "labels": labels or {},
            "session_id": session_id
        }
        
        # Log to a file for later processing
        try:
            log_file = os.path.join(os.path.dirname(__file__), "..", "..", "..", "logs", "observability_queue.jsonl")
            os.makedirs(os.path.dirname(log_file), exist_ok=True)
            with open(log_file, "a") as f:
                f.write(json.dumps(data) + "\n")
        except Exception:
            pass  # Silently fail to not disrupt hook execution
            
    def record_hook_execution(self, hook_name: str, session_id: str, success: bool = True, duration_ms: Optional[float] = None):
        """Record hook execution metrics synchronously"""
        if not self.enabled:
            return
            
        self.send_metric_sync(
            f"hook.executions.{hook_name}",
            1,
            {"hook": hook_name, "success": str(success)},
            session_id
        )
        
        if duration_ms is not None:
            self.send_metric_sync(
                f"hook.latency.{hook_name}",
                duration_ms,
                {"hook": hook_name},
                session_id
            )


# Global client instance for easy import
sync_client = SyncObservabilityClient()


def with_observability(hook_name: str):
    """Decorator for adding observability to hooks"""
    def decorator(func):
        async def async_wrapper(*args, **kwargs):
            client = ObservabilityClient()
            session_id = kwargs.get('session_id')
            
            async with client:
                start_time = client.start_timer(hook_name)
                try:
                    result = await func(*args, **kwargs)
                    duration = client.end_timer(hook_name)
                    await client.record_hook_execution(hook_name, session_id, True, duration)
                    return result
                except Exception as e:
                    duration = client.end_timer(hook_name)
                    await client.record_hook_execution(hook_name, session_id, False, duration)
                    await client.record_error(f"hook_error.{hook_name}", str(e), {}, session_id)
                    raise
                    
        def sync_wrapper(*args, **kwargs):
            session_id = kwargs.get('session_id')
            start_time = sync_client.start_timer(hook_name)
            
            try:
                result = func(*args, **kwargs)
                duration = sync_client.end_timer(hook_name)
                sync_client.record_hook_execution(hook_name, session_id, True, duration)
                return result
            except Exception as e:
                duration = sync_client.end_timer(hook_name)
                sync_client.record_hook_execution(hook_name, session_id, False, duration)
                raise
                
        # Return appropriate wrapper based on function type
        import inspect
        if inspect.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
            
    return decorator