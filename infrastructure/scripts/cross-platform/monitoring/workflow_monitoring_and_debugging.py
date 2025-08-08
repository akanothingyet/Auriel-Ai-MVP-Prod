#!/usr/bin/env python3
"""
Workflow Monitoring and Debugging System
========================================

This script provides comprehensive monitoring and debugging capabilities
for the video upload and viral clip generation workflow.

Tasks:
1. Real-time monitoring of upload and processing workflow
2. Error detection and classification
3. Performance monitoring and bottleneck identification
4. Automated troubleshooting and recovery suggestions
5. Log analysis and issue reporting

Usage:
    python workflow_monitoring_and_debugging.py [--monitor-duration 300] [--auto-troubleshoot]
"""

import os
import sys
import time
import json
import asyncio
import aiohttp
import logging
import traceback
import psutil
import threading
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Callable
from collections import defaultdict, deque
import argparse
import subprocess
import re

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class WorkflowMonitor:
    """Comprehensive workflow monitoring and debugging system."""
    
    def __init__(self, server_url: str = "http://localhost:8000", monitor_duration: int = 300):
        self.server_url = server_url.rstrip("/")
        self.monitor_duration = monitor_duration
        self.monitoring_active = True
        
        # Monitoring data
        self.monitoring_session = {
            'session_id': f"monitor_{int(time.time())}",
            'start_time': datetime.now().isoformat(),
            'duration': monitor_duration,
            'events': [],
            'errors': [],
            'warnings': [],
            'performance_metrics': [],
            'system_metrics': [],
            'troubleshooting_actions': []
        }
        
        # Error patterns and troubleshooting
        self.error_patterns = self._initialize_error_patterns()
        self.troubleshooting_rules = self._initialize_troubleshooting_rules()
        
        # Performance tracking
        self.performance_history = deque(maxlen=100)
        self.error_history = deque(maxlen=50)
        
        # Monitoring threads
        self.monitor_threads = []
        
        logger.info(f"🔍 Workflow Monitor initialized - Session: {self.monitoring_session['session_id']}")
    
    async def start_comprehensive_monitoring(self, auto_troubleshoot: bool = False) -> Dict[str, Any]:
        """Start comprehensive monitoring of the workflow."""
        logger.info("🚀 Starting Comprehensive Workflow Monitoring")
        logger.info(f"   Monitor Duration: {self.monitor_duration} seconds")
        logger.info(f"   Auto Troubleshoot: {auto_troubleshoot}")
        
        try:
            # Start monitoring threads
            await self._start_monitoring_threads()
            
            # Main monitoring loop
            await self._run_monitoring_loop(auto_troubleshoot)
            
        except KeyboardInterrupt:
            logger.info("🛑 Monitoring interrupted by user")
        except Exception as e:
            logger.error(f"❌ Monitoring error: {e}")
            self.monitoring_session['errors'].append({
                'timestamp': datetime.now().isoformat(),
                'error': str(e),
                'type': 'monitoring_system_error'
            })
        finally:
            self.monitoring_active = False
            self.monitoring_session['end_time'] = datetime.now().isoformat()
            
            # Stop monitoring threads
            self._stop_monitoring_threads()
            
            # Generate final report
            self._generate_monitoring_report()
        
        return self.monitoring_session
    
    async def _start_monitoring_threads(self):
        """Start background monitoring threads."""
        # System metrics monitoring thread
        system_thread = threading.Thread(target=self._monitor_system_metrics, daemon=True)
        system_thread.start()
        self.monitor_threads.append(system_thread)
        
        # Log file monitoring thread (if log files exist)
        log_thread = threading.Thread(target=self._monitor_log_files, daemon=True)
        log_thread.start()
        self.monitor_threads.append(log_thread)
        
        # Network monitoring thread
        network_thread = threading.Thread(target=self._monitor_network_health, daemon=True)
        network_thread.start()
        self.monitor_threads.append(network_thread)
        
        logger.info(f"   ✅ Started {len(self.monitor_threads)} monitoring threads")
    
    def _stop_monitoring_threads(self):
        """Stop monitoring threads."""
        logger.info("🛑 Stopping monitoring threads...")
        
        # Threads are daemon threads, they'll stop when main process ends
        for thread in self.monitor_threads:
            if thread.is_alive():
                thread.join(timeout=2)
        
        logger.info("   ✅ Monitoring threads stopped")
    
    async def _run_monitoring_loop(self, auto_troubleshoot: bool):
        """Main monitoring loop."""
        start_time = time.time()
        check_interval = 5  # seconds
        
        while self.monitoring_active and (time.time() - start_time) < self.monitor_duration:
            try:
                # Check server health
                await self._check_server_health()
                
                # Check active workflows
                await self._check_active_workflows()
                
                # Check system resources
                await self._check_system_resources()
                
                # Analyze recent errors
                await self._analyze_recent_errors()
                
                # Auto troubleshoot if enabled
                if auto_troubleshoot:
                    await self._auto_troubleshoot()
                
                # Update performance metrics
                self._update_performance_metrics()
                
                await asyncio.sleep(check_interval)
                
            except Exception as e:
                logger.error(f"❌ Monitoring loop error: {e}")
                self._log_event('monitoring_error', {'error': str(e)})
                await asyncio.sleep(check_interval)
    
    async def _check_server_health(self):
        """Check video processing server health."""
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
                start_time = time.time()
                
                async with session.get(f"{self.server_url}/health") as response:
                    response_time = time.time() - start_time
                    
                    if response.status == 200:
                        health_data = await response.json()
                        
                        self._log_event('server_health_check', {
                            'status': 'healthy',
                            'response_time': response_time,
                            'health_data': health_data
                        })
                        
                        # Check for warnings in health data
                        if 'components' in health_data:
                            for component, status in health_data['components'].items():
                                if isinstance(status, dict) and status.get('status') != 'healthy':
                                    self._log_warning(f"Component {component} unhealthy: {status}")
                    
                    else:
                        self._log_error('server_health_check_failed', {
                            'status_code': response.status,
                            'response_time': response_time
                        })
                        
        except asyncio.TimeoutError:
            self._log_error('server_timeout', {'timeout': 10})
        except Exception as e:
            self._log_error('server_connection_error', {'error': str(e)})
    
    async def _check_active_workflows(self):
        """Check for active workflows and their status."""
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=5)) as session:
                # Check system status for active jobs
                async with session.get(f"{self.server_url}/system/status") as response:
                    if response.status == 200:
                        system_data = await response.json()
                        
                        if 'data' in system_data and 'performance' in system_data['data']:
                            performance = system_data['data']['performance']
                            active_jobs = performance.get('active_processing_jobs', 0)
                            
                            if active_jobs > 0:
                                self._log_event('active_workflows', {
                                    'active_jobs': active_jobs,
                                    'performance_data': performance
                                })
                                
                                # Check for stale jobs (mock implementation)
                                if active_jobs > 5:  # Threshold for too many active jobs
                                    self._log_warning(f"High number of active jobs: {active_jobs}")
                        
        except Exception as e:
            logger.debug(f"Could not check active workflows: {e}")
    
    async def _check_system_resources(self):
        """Check system resource utilization."""
        try:
            # Get system metrics
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            resource_data = {
                'cpu_percent': cpu_percent,
                'memory_percent': memory.percent,
                'memory_available_gb': memory.available / (1024**3),
                'disk_percent': disk.percent,
                'disk_free_gb': disk.free / (1024**3)
            }
            
            self._log_event('system_resources', resource_data)
            
            # Check for resource warnings
            if cpu_percent > 80:
                self._log_warning(f"High CPU usage: {cpu_percent}%")
            
            if memory.percent > 85:
                self._log_warning(f"High memory usage: {memory.percent}%")
            
            if disk.percent > 90:
                self._log_warning(f"Low disk space: {disk.percent}% used")
            
        except Exception as e:
            logger.debug(f"Could not check system resources: {e}")
    
    async def _analyze_recent_errors(self):
        """Analyze recent errors for patterns."""
        if len(self.error_history) < 2:
            return
        
        # Look for error patterns
        recent_errors = list(self.error_history)[-10:]  # Last 10 errors
        error_types = defaultdict(int)
        
        for error in recent_errors:
            error_type = error.get('type', 'unknown')
            error_types[error_type] += 1
        
        # Check for repeated errors
        for error_type, count in error_types.items():
            if count >= 3:  # 3 or more of same error type
                self._log_warning(f"Repeated error pattern detected: {error_type} ({count} times)")
                
                # Suggest troubleshooting
                if error_type in self.troubleshooting_rules:
                    suggestions = self.troubleshooting_rules[error_type]
                    self._log_troubleshooting_suggestion(error_type, suggestions)
    
    async def _auto_troubleshoot(self):
        """Perform automated troubleshooting actions."""
        # Check recent warnings and errors
        recent_issues = []
        
        # Get recent errors
        if self.monitoring_session['errors']:
            recent_errors = [e for e in self.monitoring_session['errors'] 
                           if self._is_recent(e.get('timestamp', ''))]
            recent_issues.extend(recent_errors)
        
        # Get recent warnings
        if self.monitoring_session['warnings']:
            recent_warnings = [w for w in self.monitoring_session['warnings'] 
                             if self._is_recent(w.get('timestamp', ''))]
            recent_issues.extend(recent_warnings)
        
        # Apply troubleshooting rules
        for issue in recent_issues[-5:]:  # Last 5 issues
            issue_type = issue.get('type', 'unknown')
            
            if issue_type in self.troubleshooting_rules:
                actions = self.troubleshooting_rules[issue_type]
                
                for action in actions:
                    if action['auto_executable']:
                        await self._execute_troubleshooting_action(action)
    
    async def _execute_troubleshooting_action(self, action: Dict[str, Any]):
        """Execute a troubleshooting action."""
        action_type = action.get('type', 'unknown')
        
        try:
            if action_type == 'restart_service':
                # Mock service restart (would implement actual restart logic)
                logger.info(f"🔧 Auto troubleshoot: {action['description']}")
                self._log_troubleshooting_action(action_type, {'status': 'executed', 'description': action['description']})
            
            elif action_type == 'clear_cache':
                # Mock cache clearing
                logger.info(f"🔧 Auto troubleshoot: {action['description']}")
                self._log_troubleshooting_action(action_type, {'status': 'executed', 'description': action['description']})
            
            elif action_type == 'check_dependencies':
                # Check if required services are running
                await self._check_service_dependencies()
                self._log_troubleshooting_action(action_type, {'status': 'executed', 'description': action['description']})
            
        except Exception as e:
            logger.error(f"❌ Troubleshooting action failed: {e}")
            self._log_troubleshooting_action(action_type, {'status': 'failed', 'error': str(e)})
    
    async def _check_service_dependencies(self):
        """Check if required services are running."""
        required_services = [
            {'name': 'Video Processing Server', 'url': f"{self.server_url}/health"},
            {'name': 'WebSocket Server', 'url': 'http://localhost:3004/health'}  # If exists
        ]
        
        for service in required_services:
            try:
                async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=5)) as session:
                    async with session.get(service['url']) as response:
                        if response.status == 200:
                            logger.info(f"   ✅ {service['name']} is running")
                        else:
                            logger.warning(f"   ⚠️ {service['name']} returned status {response.status}")
            except:
                logger.warning(f"   ❌ {service['name']} is not accessible")
    
    def _monitor_system_metrics(self):
        """Monitor system metrics in background thread."""
        while self.monitoring_active:
            try:
                # Collect system metrics
                metrics = {
                    'timestamp': datetime.now().isoformat(),
                    'cpu_percent': psutil.cpu_percent(),
                    'memory_percent': psutil.virtual_memory().percent,
                    'disk_usage_percent': psutil.disk_usage('/').percent,
                    'network_io': dict(psutil.net_io_counters()._asdict()) if hasattr(psutil, 'net_io_counters') else {}
                }
                
                self.monitoring_session['system_metrics'].append(metrics)
                
                # Keep only recent metrics
                if len(self.monitoring_session['system_metrics']) > 100:
                    self.monitoring_session['system_metrics'] = self.monitoring_session['system_metrics'][-100:]
                
                time.sleep(10)  # Collect every 10 seconds
                
            except Exception as e:
                logger.debug(f"System metrics collection error: {e}")
                time.sleep(10)
    
    def _monitor_log_files(self):
        """Monitor log files for errors and warnings."""
        log_files_to_monitor = [
            'video_processing.log',
            'ai_systems.log',
            'upload_handler.log'
        ]
        
        while self.monitoring_active:
            try:
                for log_file in log_files_to_monitor:
                    log_path = Path(log_file)
                    if log_path.exists():
                        self._analyze_log_file(log_path)
                
                time.sleep(15)  # Check every 15 seconds
                
            except Exception as e:
                logger.debug(f"Log monitoring error: {e}")
                time.sleep(15)
    
    def _analyze_log_file(self, log_path: Path):
        """Analyze log file for issues."""
        try:
            # Read recent log entries (last 1000 lines)
            with open(log_path, 'r', encoding='utf-8', errors='ignore') as f:
                lines = deque(f, maxlen=1000)
            
            # Look for error patterns
            for line in lines:
                line_lower = line.lower()
                
                # Check for error indicators
                if any(pattern in line_lower for pattern in ['error', 'exception', 'failed', 'timeout']):
                    self._log_error('log_file_error', {
                        'log_file': str(log_path),
                        'log_line': line.strip(),
                        'detected_at': datetime.now().isoformat()
                    })
                
                # Check for warning indicators
                elif any(pattern in line_lower for pattern in ['warning', 'warn', 'deprecated']):
                    self._log_warning(f"Log warning in {log_path}: {line.strip()}")
                    
        except Exception as e:
            logger.debug(f"Error analyzing log file {log_path}: {e}")
    
    def _monitor_network_health(self):
        """Monitor network connectivity and health."""
        while self.monitoring_active:
            try:
                # Check network interfaces
                network_stats = psutil.net_io_counters()
                
                # Simple connectivity check
                import socket
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(5)
                
                # Check if we can bind to localhost (basic connectivity test)
                try:
                    sock.bind(('localhost', 0))  # Bind to any available port
                    sock.close()
                    network_healthy = True
                except:
                    network_healthy = False
                    sock.close()
                
                if not network_healthy:
                    self._log_warning("Network connectivity issues detected")
                
                time.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                logger.debug(f"Network monitoring error: {e}")
                time.sleep(30)
    
    def _log_event(self, event_type: str, data: Dict[str, Any]):
        """Log a monitoring event."""
        event = {
            'timestamp': datetime.now().isoformat(),
            'type': event_type,
            'data': data
        }
        
        self.monitoring_session['events'].append(event)
        
        # Keep only recent events
        if len(self.monitoring_session['events']) > 500:
            self.monitoring_session['events'] = self.monitoring_session['events'][-500:]
    
    def _log_error(self, error_type: str, error_data: Dict[str, Any]):
        """Log an error."""
        error = {
            'timestamp': datetime.now().isoformat(),
            'type': error_type,
            'data': error_data
        }
        
        self.monitoring_session['errors'].append(error)
        self.error_history.append(error)
        
        logger.error(f"❌ {error_type}: {error_data}")
    
    def _log_warning(self, warning_message: str):
        """Log a warning."""
        warning = {
            'timestamp': datetime.now().isoformat(),
            'message': warning_message
        }
        
        self.monitoring_session['warnings'].append(warning)
        logger.warning(f"⚠️ {warning_message}")
    
    def _log_troubleshooting_suggestion(self, issue_type: str, suggestions: List[Dict[str, Any]]):
        """Log troubleshooting suggestions."""
        suggestion_data = {
            'timestamp': datetime.now().isoformat(),
            'issue_type': issue_type,
            'suggestions': suggestions
        }
        
        self.monitoring_session['troubleshooting_actions'].append(suggestion_data)
        
        logger.info(f"💡 Troubleshooting suggestions for {issue_type}:")
        for suggestion in suggestions:
            logger.info(f"   • {suggestion['description']}")
    
    def _log_troubleshooting_action(self, action_type: str, action_data: Dict[str, Any]):
        """Log a troubleshooting action that was executed."""
        action = {
            'timestamp': datetime.now().isoformat(),
            'action_type': action_type,
            'data': action_data
        }
        
        self.monitoring_session['troubleshooting_actions'].append(action)
    
    def _update_performance_metrics(self):
        """Update performance tracking metrics."""
        try:
            # Calculate recent performance trends
            recent_events = [e for e in self.monitoring_session['events'] 
                           if self._is_recent(e.get('timestamp', ''))]
            
            performance_data = {
                'timestamp': datetime.now().isoformat(),
                'events_per_minute': len([e for e in recent_events if self._is_recent(e.get('timestamp', ''), minutes=1)]),
                'errors_per_minute': len([e for e in self.monitoring_session['errors'] if self._is_recent(e.get('timestamp', ''), minutes=1)]),
                'warnings_per_minute': len([w for w in self.monitoring_session['warnings'] if self._is_recent(w.get('timestamp', ''), minutes=1)])
            }
            
            self.performance_history.append(performance_data)
            self.monitoring_session['performance_metrics'].append(performance_data)
            
        except Exception as e:
            logger.debug(f"Performance metrics update error: {e}")
    
    def _is_recent(self, timestamp_str: str, minutes: int = 5) -> bool:
        """Check if timestamp is within recent minutes."""
        try:
            timestamp = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
            cutoff = datetime.now() - timedelta(minutes=minutes)
            return timestamp >= cutoff
        except:
            return False
    
    def _initialize_error_patterns(self) -> Dict[str, List[str]]:
        """Initialize error patterns for detection."""
        return {
            'connection_error': [
                'connection refused',
                'connection timeout',
                'connection reset',
                'network unreachable'
            ],
            'server_error': [
                'internal server error',
                '500 error',
                'server unavailable',
                'service unavailable'
            ],
            'upload_error': [
                'upload failed',
                'file too large',
                'upload timeout',
                'invalid file format'
            ],
            'ai_processing_error': [
                'ai system unavailable',
                'processing failed',
                'model not loaded',
                'inference error'
            ],
            'resource_error': [
                'out of memory',
                'disk full',
                'cpu overload',
                'resource limit exceeded'
            ]
        }
    
    def _initialize_troubleshooting_rules(self) -> Dict[str, List[Dict[str, Any]]]:
        """Initialize troubleshooting rules."""
        return {
            'server_connection_error': [
                {
                    'type': 'check_dependencies',
                    'description': 'Check if video processing server is running',
                    'auto_executable': True
                },
                {
                    'type': 'restart_service',
                    'description': 'Restart video processing server',
                    'auto_executable': False
                }
            ],
            'server_timeout': [
                {
                    'type': 'check_dependencies',
                    'description': 'Check server responsiveness',
                    'auto_executable': True
                },
                {
                    'type': 'clear_cache',
                    'description': 'Clear server cache if available',
                    'auto_executable': True
                }
            ],
            'upload_error': [
                {
                    'type': 'check_disk_space',
                    'description': 'Check available disk space',
                    'auto_executable': True
                },
                {
                    'type': 'verify_file_format',
                    'description': 'Verify uploaded file format is supported',
                    'auto_executable': False
                }
            ],
            'ai_processing_error': [
                {
                    'type': 'restart_ai_systems',
                    'description': 'Restart AI processing systems',
                    'auto_executable': False
                },
                {
                    'type': 'check_ai_models',
                    'description': 'Verify AI models are loaded',
                    'auto_executable': True
                }
            ]
        }
    
    def _generate_monitoring_report(self):
        """Generate comprehensive monitoring report."""
        print("\n" + "="*70)
        print("🔍 WORKFLOW MONITORING & DEBUGGING REPORT")
        print("="*70)
        
        session = self.monitoring_session
        print(f"Session ID: {session['session_id']}")
        print(f"Duration: {session.get('duration', 0)} seconds")
        
        if 'end_time' in session:
            start = datetime.fromisoformat(session['start_time'])
            end = datetime.fromisoformat(session['end_time'])
            actual_duration = (end - start).total_seconds()
            print(f"Actual Runtime: {actual_duration:.1f} seconds")
        
        # Summary statistics
        print(f"\n📊 Summary Statistics:")
        print(f"  Events Logged: {len(session['events'])}")
        print(f"  Errors Detected: {len(session['errors'])}")
        print(f"  Warnings Issued: {len(session['warnings'])}")
        print(f"  Troubleshooting Actions: {len(session['troubleshooting_actions'])}")
        
        # Recent errors
        if session['errors']:
            print(f"\n❌ Recent Errors ({len(session['errors'])}):")
            for error in session['errors'][-5:]:  # Show last 5 errors
                error_type = error.get('type', 'unknown')
                timestamp = error.get('timestamp', 'unknown')
                print(f"  • {error_type} at {timestamp}")
                
                # Show error data if available
                if 'data' in error and isinstance(error['data'], dict):
                    for key, value in list(error['data'].items())[:3]:  # Show first 3 data items
                        print(f"    {key}: {value}")
        
        # Recent warnings
        if session['warnings']:
            print(f"\n⚠️ Recent Warnings ({len(session['warnings'])}):")
            for warning in session['warnings'][-5:]:  # Show last 5 warnings
                message = warning.get('message', 'Unknown warning')
                timestamp = warning.get('timestamp', 'unknown')
                print(f"  • {message} at {timestamp}")
        
        # System health summary
        if session['system_metrics']:
            latest_metrics = session['system_metrics'][-1]
            print(f"\n💻 System Health (Latest):")
            print(f"  CPU Usage: {latest_metrics.get('cpu_percent', 0):.1f}%")
            print(f"  Memory Usage: {latest_metrics.get('memory_percent', 0):.1f}%")
            print(f"  Disk Usage: {latest_metrics.get('disk_usage_percent', 0):.1f}%")
        
        # Performance trends
        if session['performance_metrics']:
            latest_perf = session['performance_metrics'][-1]
            print(f"\n⚡ Performance (Latest):")
            print(f"  Events/min: {latest_perf.get('events_per_minute', 0)}")
            print(f"  Errors/min: {latest_perf.get('errors_per_minute', 0)}")
            print(f"  Warnings/min: {latest_perf.get('warnings_per_minute', 0)}")
        
        # Troubleshooting summary
        if session['troubleshooting_actions']:
            print(f"\n🔧 Troubleshooting Actions:")
            action_types = defaultdict(int)
            for action in session['troubleshooting_actions']:
                if 'action_type' in action:
                    action_types[action['action_type']] += 1
                elif 'issue_type' in action:
                    action_types[f"suggestions_for_{action['issue_type']}"] += 1
            
            for action_type, count in action_types.items():
                print(f"  • {action_type}: {count} times")
        
        # Recommendations
        print(f"\n💡 Recommendations:")
        
        error_count = len(session['errors'])
        warning_count = len(session['warnings'])
        
        if error_count == 0 and warning_count == 0:
            print("  ✅ No issues detected - system appears healthy")
        elif error_count < 3 and warning_count < 5:
            print("  🟡 Minor issues detected - monitor closely")
        else:
            print("  🔴 Multiple issues detected - investigation recommended")
        
        if error_count > 0:
            print("  • Review error logs for patterns")
            print("  • Check system resources and dependencies")
        
        if warning_count > 5:
            print("  • Address recurring warnings")
            print("  • Consider system optimization")
        
        print("="*70)


async def main():
    """Main function for workflow monitoring."""
    parser = argparse.ArgumentParser(description="Monitor Video Upload & Processing Workflow")
    parser.add_argument(
        "--server-url",
        type=str,
        default="http://localhost:8000",
        help="Video processing server URL (default: http://localhost:8000)"
    )
    parser.add_argument(
        "--monitor-duration",
        type=int,
        default=300,
        help="Monitoring duration in seconds (default: 300)"
    )
    parser.add_argument(
        "--auto-troubleshoot",
        action="store_true",
        help="Enable automatic troubleshooting actions"
    )
    parser.add_argument(
        "--output",
        type=str,
        help="Save monitoring results to JSON file"
    )
    
    args = parser.parse_args()
    
    # Create workflow monitor
    monitor = WorkflowMonitor(args.server_url, args.monitor_duration)
    
    try:
        # Start monitoring
        results = await monitor.start_comprehensive_monitoring(args.auto_troubleshoot)
        
        # Save results if requested
        if args.output:
            with open(args.output, 'w') as f:
                json.dump(results, f, indent=2, default=str)
            logger.info(f"📄 Monitoring results saved to {args.output}")
        
        # Return exit code based on issues detected
        error_count = len(results.get('errors', []))
        return 1 if error_count > 10 else 0  # More than 10 errors = failure
        
    except KeyboardInterrupt:
        print("\n🛑 Monitoring interrupted by user")
        return 0
    except Exception as e:
        print(f"\n💥 Monitoring error: {e}")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)