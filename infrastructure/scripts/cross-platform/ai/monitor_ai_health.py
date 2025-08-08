#!/usr/bin/env python3
"""
Auriel AI Systems Health Monitor
===============================

Real-time monitoring and health checking for all 52 AI systems.

Usage:
    python monitor_ai_health.py [--interval 30] [--dashboard] [--alert-threshold 0.8]
"""

import os
import sys
import logging
import asyncio
import time
import json
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import argparse
from pathlib import Path
import psutil

# Add the src directory to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

try:
    from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AIOrchestrationEngine
    from backend.agents.ai_ml.production_ai_pipeline import ProductionAIProcessor
    from backend.core.gpu.manager import GPUManager
except ImportError as e:
    print(f"Failed to import required modules: {e}")
    sys.exit(1)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class AISystemHealthMonitor:
    """Real-time health monitor for all AI systems."""
    
    def __init__(self, alert_threshold: float = 0.8, check_interval: int = 30):
        self.alert_threshold = alert_threshold
        self.check_interval = check_interval
        self.orchestration_engine = None
        self.production_processor = None
        self.gpu_manager = None
        self.monitoring_active = False
        self.health_history = []
        self.alerts = []
        
        # Performance tracking
        self.performance_metrics = {
            'checks_performed': 0,
            'alerts_triggered': 0,
            'uptime_start': datetime.now(),
            'last_check': None,
            'avg_response_time': 0.0
        }
        
        logger.info(f"AI Health Monitor initialized (threshold: {alert_threshold}, interval: {check_interval}s)")
    
    async def initialize_connections(self):
        """Initialize connections to AI systems."""
        logger.info("Initializing connections to AI systems...")
        
        try:
            # Initialize orchestration engine
            self.orchestration_engine = AIOrchestrationEngine()
            await asyncio.sleep(1)  # Allow initialization
            
            # Initialize production processor
            self.production_processor = ProductionAIProcessor()
            
            # Initialize GPU manager
            self.gpu_manager = GPUManager()
            
            logger.info("✅ Successfully connected to all AI systems")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize AI system connections: {e}")
            return False
    
    async def check_system_health(self) -> Dict[str, Any]:
        """Perform comprehensive health check of all AI systems."""
        check_start = time.time()
        
        health_report = {
            'timestamp': datetime.now().isoformat(),
            'check_duration_ms': 0,
            'overall_status': 'healthy',
            'systems': {},
            'alerts': [],
            'metrics': {},
            'recommendations': []
        }
        
        try:
            # Check orchestration engine
            if self.orchestration_engine:
                orchestration_health = await self._check_orchestration_health()
                health_report['systems']['orchestration_engine'] = orchestration_health
            
            # Check production pipeline
            if self.production_processor:
                pipeline_health = await self._check_pipeline_health()
                health_report['systems']['production_pipeline'] = pipeline_health
            
            # Check GPU resources
            if self.gpu_manager:
                gpu_health = await self._check_gpu_health()
                health_report['systems']['gpu_manager'] = gpu_health
            
            # Check system resources
            system_health = await self._check_system_resources()
            health_report['systems']['system_resources'] = system_health
            
            # Check individual AI systems
            ai_systems_health = await self._check_ai_systems_health()
            health_report['systems']['ai_systems'] = ai_systems_health
            
            # Calculate overall status and metrics
            health_report['overall_status'] = self._calculate_overall_status(health_report['systems'])
            health_report['metrics'] = self._calculate_health_metrics(health_report['systems'])
            health_report['alerts'] = self._generate_alerts(health_report['systems'])
            health_report['recommendations'] = self._generate_recommendations(health_report['systems'])
            
            # Update performance metrics
            check_duration = (time.time() - check_start) * 1000
            health_report['check_duration_ms'] = check_duration
            self._update_performance_metrics(check_duration)
            
            # Store in history
            self.health_history.append(health_report)
            if len(self.health_history) > 100:  # Keep last 100 checks
                self.health_history.pop(0)
            
            return health_report
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            health_report['overall_status'] = 'error'
            health_report['error'] = str(e)
            return health_report
    
    async def _check_orchestration_health(self) -> Dict[str, Any]:
        """Check orchestration engine health."""
        try:
            # Get system status
            system_status = self.orchestration_engine.get_system_status()
            performance_metrics = self.orchestration_engine.get_performance_metrics()
            
            total_systems = len(system_status)
            available_systems = sum(1 for s in system_status.values() if s.get('available', False))
            availability_pct = (available_systems / total_systems * 100) if total_systems > 0 else 0
            
            health_status = 'healthy' if availability_pct >= 90 else 'degraded' if availability_pct >= 70 else 'critical'
            
            return {
                'status': health_status,
                'total_systems': total_systems,
                'available_systems': available_systems,
                'availability_percentage': availability_pct,
                'average_performance_score': performance_metrics.get('average_performance_score', 0),
                'total_processed_requests': performance_metrics.get('total_processed_requests', 0),
                'gpu_utilization': performance_metrics.get('gpu_utilization', 0),
                'issues': [] if health_status == 'healthy' else [f"System availability at {availability_pct:.1f}%"]
            }
            
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'issues': [f"Failed to check orchestration engine: {e}"]
            }
    
    async def _check_pipeline_health(self) -> Dict[str, Any]:
        """Check production pipeline health."""
        try:
            performance_report = self.production_processor.get_performance_report()
            
            model_status = performance_report.get('model_status', {})
            processor_performance = performance_report.get('ai_processor_performance', {})
            
            total_models = model_status.get('total_models', 0)
            active_models = model_status.get('active_models', 0)
            success_rate = processor_performance.get('success_rate', 0)
            
            health_status = 'healthy' if success_rate >= 0.95 else 'degraded' if success_rate >= 0.8 else 'critical'
            
            return {
                'status': health_status,
                'total_models': total_models,
                'active_models': active_models,
                'success_rate': success_rate,
                'average_processing_time': processor_performance.get('average_processing_time', 0),
                'total_processed': processor_performance.get('total_processed', 0),
                'issues': [] if health_status == 'healthy' else [f"Success rate at {success_rate:.1%}"]
            }
            
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'issues': [f"Failed to check production pipeline: {e}"]
            }
    
    async def _check_gpu_health(self) -> Dict[str, Any]:
        """Check GPU resources health."""
        try:
            gpu_info = {
                'status': 'healthy',
                'available_gpus': 0,
                'gpu_utilization': 0.0,
                'memory_usage': 0.0,
                'temperature': 0.0,
                'issues': []
            }
            
            # Check if GPU manager has methods for getting GPU info
            if hasattr(self.gpu_manager, 'get_utilization'):
                gpu_utilization = self.gpu_manager.get_utilization()
                gpu_info['gpu_utilization'] = gpu_utilization
                
                if gpu_utilization > 90:
                    gpu_info['status'] = 'critical'
                    gpu_info['issues'].append(f"High GPU utilization: {gpu_utilization:.1f}%")
                elif gpu_utilization > 80:
                    gpu_info['status'] = 'degraded'
                    gpu_info['issues'].append(f"Elevated GPU utilization: {gpu_utilization:.1f}%")
            
            if hasattr(self.gpu_manager, 'available_gpus'):
                gpu_info['available_gpus'] = self.gpu_manager.available_gpus
            
            return gpu_info
            
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'issues': [f"Failed to check GPU health: {e}"]
            }
    
    async def _check_system_resources(self) -> Dict[str, Any]:
        """Check system resources (CPU, memory, disk)."""
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # Memory usage
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            
            # Disk usage
            disk = psutil.disk_usage('/')
            disk_percent = (disk.used / disk.total) * 100
            
            # Network I/O
            network = psutil.net_io_counters()
            
            # Determine overall status
            issues = []
            if cpu_percent > 90:
                issues.append(f"High CPU usage: {cpu_percent:.1f}%")
            if memory_percent > 90:
                issues.append(f"High memory usage: {memory_percent:.1f}%")
            if disk_percent > 90:
                issues.append(f"High disk usage: {disk_percent:.1f}%")
            
            status = 'critical' if any('High' in issue for issue in issues) else 'healthy'
            
            return {
                'status': status,
                'cpu_percent': cpu_percent,
                'memory_percent': memory_percent,
                'memory_available_gb': memory.available / (1024**3),
                'disk_percent': disk_percent,
                'disk_free_gb': disk.free / (1024**3),
                'network_bytes_sent': network.bytes_sent,
                'network_bytes_recv': network.bytes_recv,
                'issues': issues
            }
            
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'issues': [f"Failed to check system resources: {e}"]
            }
    
    async def _check_ai_systems_health(self) -> Dict[str, Any]:
        """Check health of individual AI systems."""
        try:
            if not self.orchestration_engine:
                return {
                    'status': 'error',
                    'error': 'Orchestration engine not available',
                    'issues': ['Cannot check AI systems without orchestration engine']
                }
            
            system_status = self.orchestration_engine.get_system_status()
            
            # Categorize systems
            categories = {
                'core_systems': ['intake', 'clip_selection', 'face_emotion', 'transcription', 'pattern_recognition'],
                'intelligence_systems': ['viral_intelligence', 'visual_learning', 'audio_intelligence'],
                'optimization_systems': ['quality_prediction', 'performance_optimization', 'platform_intelligence'],
                'processing_systems': ['batch_processing', 'real_time_learning', 'duration_intelligence']
            }
            
            category_health = {}
            overall_issues = []
            
            for category, systems in categories.items():
                category_status = {
                    'total_systems': len(systems),
                    'healthy_systems': 0,
                    'degraded_systems': 0,
                    'failed_systems': 0,
                    'issues': []
                }
                
                for system_name in systems:
                    if system_name in system_status:
                        system_info = system_status[system_name]
                        
                        if system_info.get('available', False):
                            performance_score = system_info.get('performance_score', 0)
                            if performance_score >= 0.8:
                                category_status['healthy_systems'] += 1
                            else:
                                category_status['degraded_systems'] += 1
                                category_status['issues'].append(
                                    f"{system_name}: Low performance ({performance_score:.2f})"
                                )
                        else:
                            category_status['failed_systems'] += 1
                            category_status['issues'].append(f"{system_name}: System unavailable")
                    else:
                        category_status['failed_systems'] += 1
                        category_status['issues'].append(f"{system_name}: System not found")
                
                # Determine category health
                if category_status['failed_systems'] > 0:
                    category_status['status'] = 'critical'
                elif category_status['degraded_systems'] > 0:
                    category_status['status'] = 'degraded'
                else:
                    category_status['status'] = 'healthy'
                
                category_health[category] = category_status
                overall_issues.extend(category_status['issues'])
            
            # Determine overall AI systems health
            critical_categories = sum(1 for cat in category_health.values() if cat['status'] == 'critical')
            degraded_categories = sum(1 for cat in category_health.values() if cat['status'] == 'degraded')
            
            if critical_categories > 0:
                overall_status = 'critical'
            elif degraded_categories > 0:
                overall_status = 'degraded'
            else:
                overall_status = 'healthy'
            
            return {
                'status': overall_status,
                'categories': category_health,
                'issues': overall_issues[:10]  # Limit to first 10 issues
            }
            
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'issues': [f"Failed to check AI systems health: {e}"]
            }
    
    def _calculate_overall_status(self, systems: Dict[str, Any]) -> str:
        """Calculate overall system status."""
        statuses = [system.get('status', 'unknown') for system in systems.values()]
        
        if 'error' in statuses or 'critical' in statuses:
            return 'critical'
        elif 'degraded' in statuses:
            return 'degraded'
        elif all(status == 'healthy' for status in statuses):
            return 'healthy'
        else:
            return 'unknown'
    
    def _calculate_health_metrics(self, systems: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate health metrics."""
        metrics = {
            'systems_healthy': 0,
            'systems_degraded': 0,
            'systems_critical': 0,
            'systems_error': 0,
            'total_issues': 0,
            'health_score': 0.0
        }
        
        for system in systems.values():
            status = system.get('status', 'unknown')
            issues_count = len(system.get('issues', []))
            
            if status == 'healthy':
                metrics['systems_healthy'] += 1
            elif status == 'degraded':
                metrics['systems_degraded'] += 1
            elif status == 'critical':
                metrics['systems_critical'] += 1
            elif status == 'error':
                metrics['systems_error'] += 1
            
            metrics['total_issues'] += issues_count
        
        total_systems = len(systems)
        if total_systems > 0:
            metrics['health_score'] = (
                (metrics['systems_healthy'] * 1.0 + 
                 metrics['systems_degraded'] * 0.5 + 
                 metrics['systems_critical'] * 0.2) / total_systems
            )
        
        return metrics
    
    def _generate_alerts(self, systems: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate alerts based on system health."""
        alerts = []
        
        for system_name, system_info in systems.items():
            status = system_info.get('status', 'unknown')
            issues = system_info.get('issues', [])
            
            if status == 'critical':
                alerts.append({
                    'level': 'critical',
                    'system': system_name,
                    'message': f"{system_name} is in critical state",
                    'issues': issues,
                    'timestamp': datetime.now().isoformat()
                })
            elif status == 'degraded':
                alerts.append({
                    'level': 'warning',
                    'system': system_name,
                    'message': f"{system_name} performance is degraded",
                    'issues': issues,
                    'timestamp': datetime.now().isoformat()
                })
            elif status == 'error':
                alerts.append({
                    'level': 'error',
                    'system': system_name,
                    'message': f"{system_name} encountered an error",
                    'issues': issues,
                    'timestamp': datetime.now().isoformat()
                })
        
        return alerts
    
    def _generate_recommendations(self, systems: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on system health."""
        recommendations = []
        
        # Check system resources
        system_resources = systems.get('system_resources', {})
        if system_resources.get('cpu_percent', 0) > 80:
            recommendations.append("Consider scaling up compute resources due to high CPU usage")
        if system_resources.get('memory_percent', 0) > 80:
            recommendations.append("Consider increasing memory allocation due to high memory usage")
        
        # Check AI systems
        ai_systems = systems.get('ai_systems', {})
        if ai_systems.get('status') == 'critical':
            recommendations.append("Investigate failed AI systems and restart if necessary")
        elif ai_systems.get('status') == 'degraded':
            recommendations.append("Monitor AI system performance and consider optimization")
        
        # Check orchestration engine
        orchestration = systems.get('orchestration_engine', {})
        if orchestration.get('availability_percentage', 100) < 90:
            recommendations.append("Check orchestration engine configuration and restart failed systems")
        
        # Check production pipeline
        pipeline = systems.get('production_pipeline', {})
        if pipeline.get('success_rate', 1.0) < 0.9:
            recommendations.append("Investigate production pipeline failures and optimize processing")
        
        return recommendations
    
    def _update_performance_metrics(self, check_duration: float):
        """Update monitoring performance metrics."""
        self.performance_metrics['checks_performed'] += 1
        self.performance_metrics['last_check'] = datetime.now()
        
        # Update average response time
        current_avg = self.performance_metrics['avg_response_time']
        checks = self.performance_metrics['checks_performed']
        self.performance_metrics['avg_response_time'] = (
            (current_avg * (checks - 1) + check_duration) / checks
        )
    
    async def start_monitoring(self):
        """Start continuous monitoring."""
        if not await self.initialize_connections():
            logger.error("Failed to initialize AI system connections. Cannot start monitoring.")
            return
        
        self.monitoring_active = True
        logger.info(f"🟢 Starting AI health monitoring (interval: {self.check_interval}s)")
        
        try:
            while self.monitoring_active:
                # Perform health check
                health_report = await self.check_system_health()
                
                # Log status
                overall_status = health_report['overall_status']
                metrics = health_report.get('metrics', {})
                
                status_emoji = {
                    'healthy': '✅',
                    'degraded': '⚠️',
                    'critical': '❌',
                    'error': '💥'
                }.get(overall_status, '❓')
                
                logger.info(
                    f"{status_emoji} Health Check: {overall_status.upper()} | "
                    f"Score: {metrics.get('health_score', 0):.2f} | "
                    f"Issues: {metrics.get('total_issues', 0)} | "
                    f"Duration: {health_report.get('check_duration_ms', 0):.0f}ms"
                )
                
                # Handle alerts
                alerts = health_report.get('alerts', [])
                for alert in alerts:
                    if alert['level'] == 'critical':
                        logger.error(f"🚨 CRITICAL ALERT: {alert['message']}")
                    elif alert['level'] == 'warning':
                        logger.warning(f"⚠️  WARNING: {alert['message']}")
                    elif alert['level'] == 'error':
                        logger.error(f"❌ ERROR: {alert['message']}")
                
                # Store alerts
                self.alerts.extend(alerts)
                if len(self.alerts) > 1000:  # Keep last 1000 alerts
                    self.alerts = self.alerts[-1000:]
                
                # Wait for next check
                await asyncio.sleep(self.check_interval)
                
        except asyncio.CancelledError:
            logger.info("Monitoring cancelled")
        except Exception as e:
            logger.error(f"Monitoring error: {e}")
        finally:
            self.monitoring_active = False
            logger.info("🔴 AI health monitoring stopped")
    
    def stop_monitoring(self):
        """Stop monitoring."""
        self.monitoring_active = False
    
    def get_dashboard_data(self) -> Dict[str, Any]:
        """Get data for dashboard display."""
        if not self.health_history:
            return {'status': 'no_data'}
        
        latest_report = self.health_history[-1]
        
        # Calculate trends
        if len(self.health_history) >= 2:
            prev_report = self.health_history[-2]
            health_trend = (
                latest_report.get('metrics', {}).get('health_score', 0) -
                prev_report.get('metrics', {}).get('health_score', 0)
            )
        else:
            health_trend = 0
        
        return {
            'current_status': latest_report.get('overall_status', 'unknown'),
            'health_score': latest_report.get('metrics', {}).get('health_score', 0),
            'health_trend': health_trend,
            'total_issues': latest_report.get('metrics', {}).get('total_issues', 0),
            'systems_summary': {
                'healthy': latest_report.get('metrics', {}).get('systems_healthy', 0),
                'degraded': latest_report.get('metrics', {}).get('systems_degraded', 0),
                'critical': latest_report.get('metrics', {}).get('systems_critical', 0),
                'error': latest_report.get('metrics', {}).get('systems_error', 0)
            },
            'recent_alerts': self.alerts[-10:] if self.alerts else [],
            'uptime': str(datetime.now() - self.performance_metrics['uptime_start']),
            'checks_performed': self.performance_metrics['checks_performed'],
            'avg_response_time': self.performance_metrics['avg_response_time']
        }
    
    def print_dashboard(self):
        """Print a simple dashboard to console."""
        dashboard_data = self.get_dashboard_data()
        
        if dashboard_data.get('status') == 'no_data':
            print("📊 No monitoring data available yet")
            return
        
        print("\n" + "="*60)
        print("🤖 AURIEL AI SYSTEMS HEALTH DASHBOARD")
        print("="*60)
        
        # Overall status
        status = dashboard_data['current_status']
        health_score = dashboard_data['health_score']
        trend = dashboard_data['health_trend']
        
        status_emoji = {
            'healthy': '✅',
            'degraded': '⚠️',
            'critical': '❌',
            'error': '💥'
        }.get(status, '❓')
        
        trend_emoji = '📈' if trend > 0 else '📉' if trend < 0 else '➡️'
        
        print(f"Overall Status: {status_emoji} {status.upper()}")
        print(f"Health Score: {health_score:.2f}/1.0 {trend_emoji}")
        print(f"Total Issues: {dashboard_data['total_issues']}")
        
        # Systems summary
        systems = dashboard_data['systems_summary']
        print(f"\nSystems Status:")
        print(f"  ✅ Healthy: {systems['healthy']}")
        print(f"  ⚠️  Degraded: {systems['degraded']}")
        print(f"  ❌ Critical: {systems['critical']}")
        print(f"  💥 Error: {systems['error']}")
        
        # Performance metrics
        print(f"\nMonitoring Stats:")
        print(f"  Uptime: {dashboard_data['uptime']}")
        print(f"  Checks: {dashboard_data['checks_performed']}")
        print(f"  Avg Response: {dashboard_data['avg_response_time']:.1f}ms")
        
        # Recent alerts
        recent_alerts = dashboard_data['recent_alerts']
        if recent_alerts:
            print(f"\nRecent Alerts ({len(recent_alerts)}):")
            for alert in recent_alerts[-5:]:  # Show last 5
                level_emoji = {
                    'critical': '🚨',
                    'warning': '⚠️',
                    'error': '❌'
                }.get(alert['level'], '📢')
                
                timestamp = datetime.fromisoformat(alert['timestamp']).strftime('%H:%M:%S')
                print(f"  {level_emoji} [{timestamp}] {alert['system']}: {alert['message']}")
        
        print("="*60)


async def main():
    """Main function for health monitoring."""
    parser = argparse.ArgumentParser(description="Monitor Auriel AI Systems Health")
    parser.add_argument(
        "--interval",
        type=int,
        default=30,
        help="Health check interval in seconds (default: 30)"
    )
    parser.add_argument(
        "--dashboard",
        action="store_true",
        help="Show dashboard every check"
    )
    parser.add_argument(
        "--alert-threshold",
        type=float,
        default=0.8,
        help="Alert threshold for health score (default: 0.8)"
    )
    parser.add_argument(
        "--single-check",
        action="store_true",
        help="Perform single health check and exit"
    )
    
    args = parser.parse_args()
    
    # Create monitor
    monitor = AISystemHealthMonitor(
        alert_threshold=args.alert_threshold,
        check_interval=args.interval
    )
    
    try:
        if args.single_check:
            # Single health check
            if not await monitor.initialize_connections():
                print("❌ Failed to connect to AI systems")
                return 1
            
            health_report = await monitor.check_system_health()
            
            # Print results
            print(json.dumps(health_report, indent=2, default=str))
            return 0
        
        else:
            # Continuous monitoring
            monitor_task = asyncio.create_task(monitor.start_monitoring())
            
            if args.dashboard:
                # Dashboard display task
                async def dashboard_display():
                    while monitor.monitoring_active:
                        await asyncio.sleep(args.interval)
                        if monitor.monitoring_active:
                            monitor.print_dashboard()
                
                dashboard_task = asyncio.create_task(dashboard_display())
                
                # Wait for both tasks
                await asyncio.gather(monitor_task, dashboard_task)
            else:
                await monitor_task
        
        return 0
        
    except KeyboardInterrupt:
        print("\n🛑 Monitoring stopped by user")
        monitor.stop_monitoring()
        return 0
    except Exception as e:
        print(f"\n💥 Monitoring error: {e}")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)