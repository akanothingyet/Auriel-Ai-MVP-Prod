#!/usr/bin/env python3
"""
Auriel AI - Health Monitoring System
====================================

This script monitors the health and performance of all 52 AI intelligence systems.
Provides real-time status, performance metrics, and alerting capabilities.
"""

import asyncio
import json
import logging
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional

# Add src to path
project_root = Path(__file__).parent
sys.path.append(str(project_root / "src"))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class AISystemsHealthMonitor:
    """Comprehensive health monitoring for all AI systems."""
    
    def __init__(self):
        self.monitor_id = datetime.now().strftime('%Y%m%d_%H%M%S')
        self.start_time = datetime.now()
        self.health_history = []
        self.alert_thresholds = {
            'system_availability': 0.90,  # 90% systems should be available
            'response_time_ms': 5000,     # Max 5 second response time
            'error_rate': 0.05,           # Max 5% error rate
            'memory_usage': 0.85,         # Max 85% memory usage
            'gpu_utilization': 0.95       # Max 95% GPU usage
        }
        
    async def start_monitoring(self, interval_seconds: int = 30):
        """Start continuous health monitoring."""
        logger.info(f"Starting AI systems health monitoring (interval: {interval_seconds}s)")
        
        try:
            while True:
                # Collect health metrics
                health_report = await self._collect_health_metrics()
                
                # Store in history
                self.health_history.append(health_report)
                
                # Keep only last 100 reports
                if len(self.health_history) > 100:
                    self.health_history = self.health_history[-100:]
                
                # Check for alerts
                alerts = self._check_alerts(health_report)
                
                # Log status
                self._log_health_status(health_report, alerts)
                
                # Save periodic reports
                if len(self.health_history) % 10 == 0:
                    await self._save_health_report()
                
                # Wait for next check
                await asyncio.sleep(interval_seconds)
                
        except KeyboardInterrupt:
            logger.info("Health monitoring stopped by user")
            await self._save_health_report()
        except Exception as e:
            logger.error(f"Health monitoring failed: {e}")
            await self._save_health_report()
    
    async def _collect_health_metrics(self) -> Dict[str, Any]:
        """Collect comprehensive health metrics from all systems."""
        health_report = {
            'timestamp': datetime.now().isoformat(),
            'monitor_id': self.monitor_id,
            'uptime_seconds': (datetime.now() - self.start_time).total_seconds(),
            'orchestration_engine': await self._check_orchestration_health(),
            'production_processor': await self._check_processor_health(),
            'model_serving': await self._check_serving_health(),
            'viral_intelligence': await self._check_viral_intelligence_health(),
            'system_resources': await self._check_system_resources(),
            'overall_status': 'unknown'
        }
        
        # Calculate overall status
        health_report['overall_status'] = self._calculate_overall_status(health_report)
        
        return health_report
    
    async def _check_orchestration_health(self) -> Dict[str, Any]:
        """Check AI orchestration engine health."""
        try:
            from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AIOrchestrationEngine
            
            # Initialize engine if needed
            engine = AIOrchestrationEngine()
            
            # Get system status
            system_status = engine.get_system_status()
            performance_metrics = engine.get_performance_metrics()
            
            available_systems = sum(1 for s in system_status.values() if s['available'])
            total_systems = len(system_status)
            availability_rate = available_systems / total_systems if total_systems > 0 else 0
            
            return {
                'status': 'healthy' if availability_rate >= self.alert_thresholds['system_availability'] else 'degraded',
                'systems_available': available_systems,
                'systems_total': total_systems,
                'availability_rate': availability_rate,
                'performance_metrics': performance_metrics,
                'error': None
            }
            
        except Exception as e:
            logger.error(f"Failed to check orchestration health: {e}")
            return {
                'status': 'error',
                'error': str(e)
            }
    
    async def _check_processor_health(self) -> Dict[str, Any]:
        """Check production AI processor health."""
        try:
            from backend.agents.ai_ml.production_ai_pipeline import ProductionAIProcessor
            
            # Initialize processor
            processor = ProductionAIProcessor()
            
            # Get performance report
            performance_report = processor.get_performance_report()
            
            return {
                'status': 'healthy',
                'performance_report': performance_report,
                'models_active': performance_report['model_status']['total_models'],
                'error': None
            }
            
        except Exception as e:
            logger.error(f"Failed to check processor health: {e}")
            return {
                'status': 'error',
                'error': str(e)
            }
    
    async def _check_serving_health(self) -> Dict[str, Any]:
        """Check model serving engine health."""
        try:
            from backend.agents.ai_ml.infrastructure.model_serving_engine import get_serving_engine
            
            # Get serving engine
            engine = get_serving_engine()
            
            # Check if running
            if not engine.running:
                await engine.start()
            
            # Get status
            status = await engine.get_engine_status()
            
            return {
                'status': 'healthy' if status['running'] else 'stopped',
                'engine_status': status,
                'workers_active': status.get('worker_count', 0),
                'queue_size': status.get('queue_status', {}).get('queue_size', 0),
                'error': None
            }
            
        except Exception as e:
            logger.error(f"Failed to check serving health: {e}")
            return {
                'status': 'error',
                'error': str(e)
            }
    
    async def _check_viral_intelligence_health(self) -> Dict[str, Any]:
        """Check viral intelligence engine health."""
        try:
            from backend.agents.ai_ml.viral_intelligence.viral_intelligence_engine import ViralIntelligenceEngine
            
            # Initialize viral intelligence
            viral_engine = ViralIntelligenceEngine()
            
            # Get intelligence report
            report = viral_engine.get_intelligence_report()
            
            return {
                'status': 'healthy',
                'intelligence_report': report,
                'predictions_count': report['system_status']['total_predictions'],
                'pattern_database_size': report['system_status']['pattern_database_size'],
                'error': None
            }
            
        except Exception as e:
            logger.error(f"Failed to check viral intelligence health: {e}")
            return {
                'status': 'error',
                'error': str(e)
            }
    
    async def _check_system_resources(self) -> Dict[str, Any]:
        """Check system resource usage."""
        try:
            from backend.core.gpu.manager import GPUManager
            from backend.core.platform.detector import PlatformDetector
            
            # Initialize managers
            gpu_manager = GPUManager()
            platform_detector = PlatformDetector()
            
            # Get resource info
            gpu_available = gpu_manager.is_available()
            platform = platform_detector.current_platform.value
            
            resource_info = {
                'platform': platform,
                'gpu_available': gpu_available,
                'timestamp': datetime.now().isoformat()
            }
            
            if gpu_available:
                try:
                    gpu_info = gpu_manager.get_device_info()
                    resource_info['gpu_info'] = gpu_info
                except:
                    pass
            
            return {
                'status': 'healthy',
                'resources': resource_info,
                'error': None
            }
            
        except Exception as e:
            logger.error(f"Failed to check system resources: {e}")
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def _calculate_overall_status(self, health_report: Dict[str, Any]) -> str:
        """Calculate overall system health status."""
        component_statuses = []
        
        for component in ['orchestration_engine', 'production_processor', 'model_serving', 'viral_intelligence', 'system_resources']:
            if component in health_report:
                status = health_report[component].get('status', 'unknown')
                component_statuses.append(status)
        
        # Determine overall status
        if not component_statuses:
            return 'unknown'
        elif all(status == 'healthy' for status in component_statuses):
            return 'healthy'
        elif any(status == 'error' for status in component_statuses):
            return 'error'
        elif any(status == 'degraded' for status in component_statuses):
            return 'degraded'
        else:
            return 'unknown'
    
    def _check_alerts(self, health_report: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Check for alert conditions."""
        alerts = []
        
        # Check system availability
        if 'orchestration_engine' in health_report:
            orch_data = health_report['orchestration_engine']
            if orch_data.get('availability_rate', 0) < self.alert_thresholds['system_availability']:
                alerts.append({
                    'type': 'system_availability',
                    'severity': 'warning',
                    'message': f"System availability below threshold: {orch_data.get('availability_rate', 0):.2%}",
                    'timestamp': datetime.now().isoformat()
                })
        
        # Check for errors
        for component, data in health_report.items():
            if isinstance(data, dict) and data.get('status') == 'error':
                alerts.append({
                    'type': 'component_error',
                    'severity': 'critical',
                    'message': f"Component {component} has error: {data.get('error', 'Unknown')}",
                    'timestamp': datetime.now().isoformat()
                })
        
        # Check overall status
        if health_report.get('overall_status') in ['error', 'degraded']:
            alerts.append({
                'type': 'overall_health',
                'severity': 'critical' if health_report['overall_status'] == 'error' else 'warning',
                'message': f"Overall system status: {health_report['overall_status']}",
                'timestamp': datetime.now().isoformat()
            })
        
        return alerts
    
    def _log_health_status(self, health_report: Dict[str, Any], alerts: List[Dict[str, Any]]):
        """Log current health status."""
        overall_status = health_report.get('overall_status', 'unknown')
        
        # Log basic status
        if overall_status == 'healthy':
            logger.info(f"✅ All systems healthy - {health_report['timestamp']}")
        elif overall_status == 'degraded':
            logger.warning(f"⚠️  Systems degraded - {health_report['timestamp']}")
        elif overall_status == 'error':
            logger.error(f"❌ System errors detected - {health_report['timestamp']}")
        else:
            logger.info(f"❓ System status unknown - {health_report['timestamp']}")
        
        # Log component details
        for component in ['orchestration_engine', 'production_processor', 'model_serving', 'viral_intelligence']:
            if component in health_report:
                comp_data = health_report[component]
                status = comp_data.get('status', 'unknown')
                status_emoji = {'healthy': '✅', 'degraded': '⚠️', 'error': '❌', 'stopped': '⏹️'}.get(status, '❓')
                logger.info(f"  {status_emoji} {component}: {status}")
        
        # Log alerts
        for alert in alerts:
            severity = alert['severity']
            message = alert['message']
            if severity == 'critical':
                logger.error(f"🚨 CRITICAL ALERT: {message}")
            elif severity == 'warning':
                logger.warning(f"⚠️  WARNING: {message}")
            else:
                logger.info(f"ℹ️  INFO: {message}")
    
    async def _save_health_report(self):
        """Save health report to file."""
        try:
            report_data = {
                'monitor_id': self.monitor_id,
                'start_time': self.start_time.isoformat(),
                'current_time': datetime.now().isoformat(),
                'total_checks': len(self.health_history),
                'latest_health': self.health_history[-1] if self.health_history else None,
                'health_history': self.health_history[-10:]  # Last 10 reports
            }
            
            report_file = f"ai_health_report_{self.monitor_id}.json"
            with open(report_file, 'w') as f:
                json.dump(report_data, f, indent=2, default=str)
            
            logger.info(f"Health report saved to: {report_file}")
            
        except Exception as e:
            logger.error(f"Failed to save health report: {e}")
    
    async def get_current_status(self) -> Dict[str, Any]:
        """Get current system status."""
        return await self._collect_health_metrics()
    
    def get_health_summary(self) -> Dict[str, Any]:
        """Get health summary statistics."""
        if not self.health_history:
            return {'status': 'no_data'}
        
        # Calculate uptime and availability
        total_checks = len(self.health_history)
        healthy_checks = sum(1 for report in self.health_history if report.get('overall_status') == 'healthy')
        
        uptime_percentage = (healthy_checks / total_checks) * 100 if total_checks > 0 else 0
        
        return {
            'monitor_id': self.monitor_id,
            'start_time': self.start_time.isoformat(),
            'total_checks': total_checks,
            'healthy_checks': healthy_checks,
            'uptime_percentage': uptime_percentage,
            'current_status': self.health_history[-1].get('overall_status', 'unknown') if self.health_history else 'unknown',
            'last_check': self.health_history[-1]['timestamp'] if self.health_history else None
        }


async def main():
    """Main monitoring function."""
    print("=" * 60)
    print("Auriel AI - Health Monitoring System")
    print("=" * 60)
    
    monitor = AISystemsHealthMonitor()
    
    # Check if we should run continuous monitoring or single check
    if len(sys.argv) > 1 and sys.argv[1] == "--single":
        # Single health check
        print("Performing single health check...")
        status = await monitor.get_current_status()
        
        print(f"\nOverall Status: {status['overall_status'].upper()}")
        print(f"Timestamp: {status['timestamp']}")
        
        # Display component status
        components = ['orchestration_engine', 'production_processor', 'model_serving', 'viral_intelligence']
        for component in components:
            if component in status:
                comp_status = status[component].get('status', 'unknown')
                print(f"  {component}: {comp_status}")
        
        # Save single report
        report_file = f"ai_health_single_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w') as f:
            json.dump(status, f, indent=2, default=str)
        print(f"\nReport saved to: {report_file}")
        
    else:
        # Continuous monitoring
        print("Starting continuous health monitoring...")
        print("Press Ctrl+C to stop")
        
        await monitor.start_monitoring(interval_seconds=30)


if __name__ == "__main__":
    asyncio.run(main())