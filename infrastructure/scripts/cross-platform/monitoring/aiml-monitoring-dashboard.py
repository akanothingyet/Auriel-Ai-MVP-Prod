#!/usr/bin/env python3
"""
AI/ML Monitoring Dashboard - Terminal 7
Real-time monitoring of AI orchestration, video processing, and model optimization
"""

import asyncio
import json
import logging
import time
import sys
import os
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import subprocess

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/tmp/auriel-ai-status-aiml.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger('aiml-dashboard')

class AIMLMonitoringDashboard:
    """Real-time monitoring dashboard for AI/ML systems"""
    
    def __init__(self):
        self.dashboard_id = "aiml-dashboard-t7"
        self.status_files = {
            'aiml_agent': '/tmp/auriel-agent-status-aiml.json',
            'video_agent': '/tmp/auriel-agent-status-video.json', 
            'model_optimizer': '/tmp/auriel-agent-status-model-optimizer.json'
        }
        
        # Monitoring data
        self.system_metrics = {}
        self.alert_history = []
        self.performance_history = []
        
        # Dashboard state
        self.last_update = None
        self.active_alerts = []
        
        logger.info(f"AI/ML Monitoring Dashboard {self.dashboard_id} initialized")
    
    async def start_monitoring(self):
        """Start the monitoring dashboard"""
        logger.info("Starting AI/ML Monitoring Dashboard...")
        
        # Start monitoring tasks
        tasks = [
            asyncio.create_task(self._monitor_agents()),
            asyncio.create_task(self._monitor_system_resources()),
            asyncio.create_task(self._monitor_ai_orchestration()),
            asyncio.create_task(self._check_alerts()),
            asyncio.create_task(self._display_dashboard())
        ]
        
        try:
            await asyncio.gather(*tasks)
        except Exception as e:
            logger.error(f"Dashboard monitoring error: {e}")
    
    async def _monitor_agents(self):
        """Monitor agent status files"""
        while True:
            try:
                agent_statuses = {}
                
                for agent_name, status_file in self.status_files.items():
                    try:
                        if Path(status_file).exists():
                            with open(status_file, 'r') as f:
                                status_data = json.load(f)
                            agent_statuses[agent_name] = status_data
                        else:
                            agent_statuses[agent_name] = {
                                'status': 'unknown',
                                'error': f'Status file not found: {status_file}'
                            }
                    except Exception as e:
                        agent_statuses[agent_name] = {
                            'status': 'error',
                            'error': str(e)
                        }
                
                self.system_metrics['agents'] = agent_statuses
                self.last_update = datetime.now()
                
                await asyncio.sleep(10)  # Update every 10 seconds
                
            except Exception as e:
                logger.error(f"Agent monitoring error: {e}")
                await asyncio.sleep(10)
    
    async def _monitor_system_resources(self):
        """Monitor system resource usage"""
        while True:
            try:
                # CPU usage
                cpu_usage = self._get_cpu_usage()
                
                # Memory usage
                memory_usage = self._get_memory_usage()
                
                # GPU usage (if available)
                gpu_usage = self._get_gpu_usage()
                
                # Disk usage for temp directory
                disk_usage = self._get_disk_usage('/tmp')
                
                self.system_metrics['resources'] = {
                    'cpu_percent': cpu_usage,
                    'memory_percent': memory_usage,
                    'gpu_usage': gpu_usage,
                    'disk_usage_tmp': disk_usage,
                    'timestamp': datetime.now().isoformat()
                }
                
                # Check for resource alerts
                await self._check_resource_alerts(cpu_usage, memory_usage, disk_usage)
                
                await asyncio.sleep(30)  # Update every 30 seconds
                
            except Exception as e:
                logger.error(f"Resource monitoring error: {e}")
                await asyncio.sleep(30)
    
    def _get_cpu_usage(self) -> float:
        """Get CPU usage percentage"""
        try:
            # Use top command to get CPU usage
            result = subprocess.run(['top', '-l', '1'], capture_output=True, text=True)
            lines = result.stdout.split('\n')
            
            for line in lines:
                if 'CPU usage' in line:
                    # Extract CPU usage percentage
                    parts = line.split()
                    for i, part in enumerate(parts):
                        if 'user' in part:
                            return float(parts[i-1].replace('%', ''))
            
            return 0.0
        except Exception:
            return 0.0
    
    def _get_memory_usage(self) -> float:
        """Get memory usage percentage"""
        try:
            # Use vm_stat command for macOS
            result = subprocess.run(['vm_stat'], capture_output=True, text=True)
            lines = result.stdout.split('\n')
            
            free_pages = 0
            inactive_pages = 0
            active_pages = 0
            wired_pages = 0
            
            for line in lines:
                if 'Pages free:' in line:
                    free_pages = int(line.split()[-1].replace('.', ''))
                elif 'Pages inactive:' in line:
                    inactive_pages = int(line.split()[-1].replace('.', ''))
                elif 'Pages active:' in line:
                    active_pages = int(line.split()[-1].replace('.', ''))
                elif 'Pages wired down:' in line:
                    wired_pages = int(line.split()[-1].replace('.', ''))
            
            # Calculate memory usage (approximate)
            total_pages = free_pages + inactive_pages + active_pages + wired_pages
            used_pages = active_pages + wired_pages
            
            if total_pages > 0:
                return (used_pages / total_pages) * 100
            
            return 0.0
        except Exception:
            return 0.0
    
    def _get_gpu_usage(self) -> Dict[str, Any]:
        """Get GPU usage if available"""
        try:
            # Try NVIDIA GPU
            result = subprocess.run(['nvidia-smi', '--query-gpu=utilization.gpu,memory.used,memory.total', '--format=csv,noheader,nounits'], 
                                  capture_output=True, text=True)
            
            if result.returncode == 0:
                lines = result.stdout.strip().split('\n')
                gpus = []
                
                for i, line in enumerate(lines):
                    parts = line.split(', ')
                    if len(parts) >= 3:
                        gpus.append({
                            'gpu_id': i,
                            'utilization': float(parts[0]),
                            'memory_used': int(parts[1]),
                            'memory_total': int(parts[2]),
                            'memory_percent': (int(parts[1]) / int(parts[2])) * 100
                        })
                
                return {'available': True, 'gpus': gpus}
            else:
                return {'available': False, 'error': 'nvidia-smi not found'}
                
        except Exception as e:
            return {'available': False, 'error': str(e)}
    
    def _get_disk_usage(self, path: str) -> Dict[str, Any]:
        """Get disk usage for path"""
        try:
            result = subprocess.run(['df', '-h', path], capture_output=True, text=True)
            lines = result.stdout.strip().split('\n')
            
            if len(lines) >= 2:
                parts = lines[1].split()
                if len(parts) >= 5:
                    return {
                        'total': parts[1],
                        'used': parts[2], 
                        'available': parts[3],
                        'percent': float(parts[4].replace('%', ''))
                    }
            
            return {'error': 'Could not parse df output'}
            
        except Exception as e:
            return {'error': str(e)}
    
    async def _check_resource_alerts(self, cpu: float, memory: float, disk_usage: Dict):
        """Check for resource usage alerts"""
        current_time = datetime.now()
        
        # CPU alert
        if cpu > 90:
            await self._add_alert('high_cpu', f'High CPU usage: {cpu:.1f}%', 'critical')
        elif cpu > 80:
            await self._add_alert('high_cpu', f'Elevated CPU usage: {cpu:.1f}%', 'warning')
        
        # Memory alert
        if memory > 90:
            await self._add_alert('high_memory', f'High memory usage: {memory:.1f}%', 'critical')
        elif memory > 80:
            await self._add_alert('high_memory', f'Elevated memory usage: {memory:.1f}%', 'warning')
        
        # Disk alert
        if isinstance(disk_usage, dict) and 'percent' in disk_usage:
            disk_percent = disk_usage['percent']
            if disk_percent > 95:
                await self._add_alert('high_disk', f'High disk usage: {disk_percent:.1f}%', 'critical')
            elif disk_percent > 90:
                await self._add_alert('high_disk', f'Elevated disk usage: {disk_percent:.1f}%', 'warning')
    
    async def _monitor_ai_orchestration(self):
        """Monitor AI orchestration engine status"""
        while True:
            try:
                # Check if AI orchestration process is running
                orchestration_status = await self._check_process_status('ai-orchestration')
                
                # Check video processing status
                video_status = await self._check_process_status('video-monitor')
                
                # Check model optimizer status  
                optimizer_status = await self._check_process_status('model-optimizer')
                
                self.system_metrics['ai_services'] = {
                    'orchestration': orchestration_status,
                    'video_processing': video_status,
                    'model_optimizer': optimizer_status,
                    'timestamp': datetime.now().isoformat()
                }
                
                # Check for service alerts
                for service, status in [
                    ('AI Orchestration', orchestration_status),
                    ('Video Processing', video_status),
                    ('Model Optimizer', optimizer_status)
                ]:
                    if not status.get('running', False):
                        await self._add_alert('service_down', f'{service} service is not running', 'critical')
                
                await asyncio.sleep(60)  # Check every minute
                
            except Exception as e:
                logger.error(f"AI orchestration monitoring error: {e}")
                await asyncio.sleep(60)
    
    async def _check_process_status(self, process_name: str) -> Dict[str, Any]:
        """Check if a process is running"""
        try:
            pid_file = f'/tmp/{process_name}.pid'
            
            if Path(pid_file).exists():
                with open(pid_file, 'r') as f:
                    pid = int(f.read().strip())
                
                # Check if process is actually running
                try:
                    os.kill(pid, 0)  # Send signal 0 to check if process exists
                    return {
                        'running': True,
                        'pid': pid,
                        'status': 'active'
                    }
                except OSError:
                    return {
                        'running': False,
                        'pid': pid,
                        'status': 'dead',
                        'error': 'Process not found'
                    }
            else:
                return {
                    'running': False,
                    'status': 'not_started',
                    'error': 'PID file not found'
                }
                
        except Exception as e:
            return {
                'running': False,
                'status': 'unknown',
                'error': str(e)
            }
    
    async def _add_alert(self, alert_type: str, message: str, severity: str):
        """Add alert to alert history"""
        alert = {
            'type': alert_type,
            'message': message,
            'severity': severity,
            'timestamp': datetime.now().isoformat(),
            'resolved': False
        }
        
        # Check if this alert already exists in active alerts
        existing_alert = None
        for active_alert in self.active_alerts:
            if (active_alert['type'] == alert_type and 
                active_alert['severity'] == severity and
                not active_alert['resolved']):
                existing_alert = active_alert
                break
        
        if not existing_alert:
            self.active_alerts.append(alert)
            self.alert_history.append(alert)
            logger.warning(f"ALERT [{severity.upper()}] {message}")
    
    async def _check_alerts(self):
        """Check and manage alerts"""
        while True:
            try:
                current_time = datetime.now()
                
                # Auto-resolve old alerts (older than 5 minutes)
                for alert in self.active_alerts:
                    if not alert['resolved']:
                        alert_time = datetime.fromisoformat(alert['timestamp'])
                        if current_time - alert_time > timedelta(minutes=5):
                            alert['resolved'] = True
                            logger.info(f"Auto-resolved alert: {alert['message']}")
                
                # Clean up old resolved alerts
                self.active_alerts = [a for a in self.active_alerts if not a['resolved'] or 
                                    current_time - datetime.fromisoformat(a['timestamp']) < timedelta(hours=1)]
                
                await asyncio.sleep(60)  # Check every minute
                
            except Exception as e:
                logger.error(f"Alert checking error: {e}")
                await asyncio.sleep(60)
    
    async def _display_dashboard(self):
        """Display real-time dashboard"""
        while True:
            try:
                # Clear screen and display dashboard
                os.system('clear')
                
                print("=" * 100)
                print(f"🤖 AURIEL AI - TERMINAL 7: AI/ML SYSTEMS MONITORING DASHBOARD")
                print("=" * 100)
                print(f"Last Update: {self.last_update.strftime('%Y-%m-%d %H:%M:%S') if self.last_update else 'Never'}")
                print()
                
                # Display agent status
                self._display_agent_status()
                print()
                
                # Display system resources
                self._display_system_resources()
                print()
                
                # Display AI services
                self._display_ai_services()
                print()
                
                # Display active alerts
                self._display_active_alerts()
                print()
                
                # Display recent activity
                self._display_recent_activity()
                
                print("=" * 100)
                print("Press Ctrl+C to stop monitoring")
                
                await asyncio.sleep(5)  # Update display every 5 seconds
                
            except Exception as e:
                logger.error(f"Dashboard display error: {e}")
                await asyncio.sleep(5)
    
    def _display_agent_status(self):
        """Display agent status section"""
        print("🔧 AGENT STATUS:")
        print("-" * 50)
        
        agents_data = self.system_metrics.get('agents', {})
        
        for agent_name, status in agents_data.items():
            agent_status = status.get('status', 'unknown')
            
            if agent_status == 'ready':
                status_icon = "✅"
            elif agent_status == 'initializing':
                status_icon = "🔄"
            elif agent_status == 'error':
                status_icon = "❌"
            else:
                status_icon = "❓"
            
            print(f"  {status_icon} {agent_name.replace('_', ' ').title()}: {agent_status.upper()}")
            
            # Show additional metrics if available
            if 'tasks_completed' in status:
                print(f"      Tasks Completed: {status['tasks_completed']}")
            if 'errors_count' in status:
                print(f"      Errors: {status['errors_count']}")
            if 'performance_score' in status:
                print(f"      Performance: {status['performance_score']:.2f}")
    
    def _display_system_resources(self):
        """Display system resources section"""
        print("💻 SYSTEM RESOURCES:")
        print("-" * 50)
        
        resources = self.system_metrics.get('resources', {})
        
        if resources:
            cpu = resources.get('cpu_percent', 0)
            memory = resources.get('memory_percent', 0)
            
            print(f"  🔥 CPU Usage: {cpu:.1f}% {self._get_bar(cpu, 100)}")
            print(f"  🧠 Memory Usage: {memory:.1f}% {self._get_bar(memory, 100)}")
            
            # GPU info
            gpu_info = resources.get('gpu_usage', {})
            if gpu_info.get('available'):
                print(f"  🎮 GPU Status: Available")
                for gpu in gpu_info.get('gpus', []):
                    print(f"      GPU {gpu['gpu_id']}: {gpu['utilization']:.1f}% utilization, "
                          f"{gpu['memory_percent']:.1f}% memory")
            else:
                print(f"  🎮 GPU Status: Not Available")
            
            # Disk info
            disk_info = resources.get('disk_usage_tmp', {})
            if 'percent' in disk_info:
                disk_percent = disk_info['percent']
                print(f"  💾 Disk Usage (/tmp): {disk_percent:.1f}% {self._get_bar(disk_percent, 100)}")
        else:
            print("  ❓ Resource data not available")
    
    def _display_ai_services(self):
        """Display AI services status"""
        print("🤖 AI SERVICES:")
        print("-" * 50)
        
        services = self.system_metrics.get('ai_services', {})
        
        for service_name, service_status in services.items():
            if service_name == 'timestamp':
                continue
                
            if isinstance(service_status, dict):
                running = service_status.get('running', False)
                status_icon = "✅" if running else "❌"
                status_text = "RUNNING" if running else "STOPPED"
                
                print(f"  {status_icon} {service_name.replace('_', ' ').title()}: {status_text}")
                
                if 'pid' in service_status:
                    print(f"      PID: {service_status['pid']}")
                if 'error' in service_status and not running:
                    print(f"      Error: {service_status['error']}")
    
    def _display_active_alerts(self):
        """Display active alerts"""
        active_unresolved = [a for a in self.active_alerts if not a['resolved']]
        
        print(f"🚨 ACTIVE ALERTS ({len(active_unresolved)}):")
        print("-" * 50)
        
        if active_unresolved:
            for alert in active_unresolved[-5:]:  # Show last 5 alerts
                severity_icon = {
                    'critical': '🔴',
                    'warning': '🟡',
                    'info': '🔵'
                }.get(alert['severity'], '❓')
                
                timestamp = datetime.fromisoformat(alert['timestamp']).strftime('%H:%M:%S')
                print(f"  {severity_icon} [{timestamp}] {alert['message']}")
        else:
            print("  ✅ No active alerts")
    
    def _display_recent_activity(self):
        """Display recent activity"""
        print("📊 RECENT ACTIVITY:")
        print("-" * 50)
        
        # Show recent log entries
        log_file = Path('/tmp/auriel-ai-status-aiml.log')
        if log_file.exists():
            try:
                with open(log_file, 'r') as f:
                    lines = f.readlines()
                
                # Show last 3 log entries
                for line in lines[-3:]:
                    if line.strip():
                        # Extract timestamp and message
                        parts = line.strip().split(' - ', 2)
                        if len(parts) >= 3:
                            timestamp = parts[0]
                            level = parts[1]
                            message = parts[2]
                            
                            level_icon = {
                                'INFO': '💡',
                                'WARNING': '⚠️',
                                'ERROR': '❌',
                                'DEBUG': '🔍'
                            }.get(level, '📝')
                            
                            # Show only time part of timestamp
                            time_part = timestamp.split(' ')[-1] if ' ' in timestamp else timestamp
                            print(f"  {level_icon} [{time_part}] {message}")
            except Exception as e:
                print(f"  ❓ Could not read log file: {e}")
        else:
            print("  📝 No recent activity logged")
    
    def _get_bar(self, value: float, max_value: float, width: int = 20) -> str:
        """Generate a text progress bar"""
        if max_value == 0:
            return "[" + " " * width + "]"
        
        filled = int((value / max_value) * width)
        bar = "█" * filled + "░" * (width - filled)
        
        # Color coding based on percentage
        if value / max_value > 0.9:
            return f"[{bar}] 🔴"
        elif value / max_value > 0.7:
            return f"[{bar}] 🟡"
        else:
            return f"[{bar}] 🟢"
    
    def get_status_summary(self) -> Dict[str, Any]:
        """Get comprehensive status summary"""
        return {
            'dashboard_id': self.dashboard_id,
            'last_update': self.last_update.isoformat() if self.last_update else None,
            'system_metrics': self.system_metrics,
            'active_alerts_count': len([a for a in self.active_alerts if not a['resolved']]),
            'total_alerts_count': len(self.alert_history),
            'uptime': datetime.now().isoformat()
        }

async def main():
    """Main execution function"""
    logger.info("Starting AI/ML Monitoring Dashboard...")
    
    dashboard = AIMLMonitoringDashboard()
    
    try:
        await dashboard.start_monitoring()
    except KeyboardInterrupt:
        logger.info("Dashboard monitoring stopped by user")
    except Exception as e:
        logger.error(f"Dashboard monitoring failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())