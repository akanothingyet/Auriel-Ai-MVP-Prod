#!/usr/bin/env python3
"""
AI Systems Health Monitor for Auriel AI
Comprehensive monitoring and diagnostics for all 52 AI intelligence systems
"""

import os
import sys
import json
import time
import logging
import asyncio
from datetime import datetime
from typing import Dict, List, Any, Optional
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

logger = logging.getLogger(__name__)

class AISystemsHealthMonitor:
    """Comprehensive health monitoring for all AI systems"""
    
    def __init__(self):
        self.orchestration_engine = None
        self.health_history = []
        self.alert_thresholds = {
            'critical_systems_threshold': 10,
            'warning_systems_threshold': 15,
            'min_availability_percentage': 70.0,
            'max_error_count': 5
        }
        
    async def initialize_orchestration(self) -> bool:
        """Initialize the AI orchestration engine."""
        try:
            from .orchestration.ai_orchestration_engine import AIOrchestrationEngine
            
            logger.info("Initializing AI Orchestration Engine for health monitoring...")
            self.orchestration_engine = AIOrchestrationEngine()
            
            # Wait a moment for initialization to complete
            await asyncio.sleep(2)
            
            logger.info("AI Orchestration Engine initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize AI Orchestration Engine: {e}")
            return False
    
    async def perform_comprehensive_health_check(self) -> Dict[str, Any]:
        """Perform comprehensive health check of all AI systems."""
        if not self.orchestration_engine:
            logger.error("AI Orchestration Engine not initialized")
            return {
                'error': 'AI Orchestration Engine not initialized',
                'timestamp': datetime.now().isoformat()
            }
        
        logger.info("Starting comprehensive AI systems health check...")
        
        start_time = time.time()
        
        # Get health report from orchestration engine
        health_report = self.orchestration_engine.health_check()
        
        # Add additional monitoring data
        health_report['monitoring_metadata'] = {
            'check_duration_seconds': time.time() - start_time,
            'monitor_version': '1.0.0',
            'total_systems_expected': 52,
            'check_type': 'comprehensive'
        }
        
        # Get performance metrics
        performance_metrics = self.orchestration_engine.get_performance_metrics()
        health_report['performance_metrics'] = performance_metrics
        
        # Add system status details
        system_status = self.orchestration_engine.get_system_status()
        health_report['detailed_system_status'] = system_status
        
        # Store in history
        self.health_history.append({
            'timestamp': health_report['timestamp'],
            'overall_status': health_report['overall_status'],
            'availability_percentage': health_report['summary']['availability_percentage'],
            'healthy_systems': health_report['summary']['healthy_systems'],
            'critical_systems': health_report['summary']['critical_systems']
        })
        
        # Keep only last 100 entries
        if len(self.health_history) > 100:
            self.health_history = self.health_history[-100:]
        
        logger.info(f"Health check completed in {health_report['monitoring_metadata']['check_duration_seconds']:.2f}s")
        logger.info(f"Overall status: {health_report['overall_status']}")
        logger.info(f"Available systems: {health_report['summary']['healthy_systems']}/{health_report['total_systems']}")
        
        return health_report
    
    async def restart_failed_systems(self) -> Dict[str, Any]:
        """Attempt to restart failed AI systems."""
        if not self.orchestration_engine:
            logger.error("AI Orchestration Engine not initialized")
            return {
                'error': 'AI Orchestration Engine not initialized',
                'timestamp': datetime.now().isoformat()
            }
        
        logger.info("Attempting to restart failed AI systems...")
        
        restart_report = self.orchestration_engine.restart_failed_systems()
        
        logger.info(f"Restart completed. Success rate: {restart_report['summary']['success_rate']:.1f}%")
        
        return restart_report
    
    def generate_health_report(self, health_data: Dict[str, Any]) -> str:
        """Generate a human-readable health report."""
        report_lines = [
            "=" * 60,
            "AURIEL AI SYSTEMS HEALTH REPORT",
            "=" * 60,
            f"Timestamp: {health_data['timestamp']}",
            f"Overall Status: {health_data['overall_status'].upper()}",
            "",
            "SYSTEM SUMMARY:",
            f"  Total Systems: {health_data['total_systems']}",
            f"  Healthy Systems: {health_data['summary']['healthy_systems']}",
            f"  Warning Systems: {health_data['summary']['warning_systems']}",
            f"  Critical Systems: {health_data['summary']['critical_systems']}",
            f"  Availability: {health_data['summary']['availability_percentage']:.1f}%",
            ""
        ]
        
        if health_data.get('critical_issues'):
            report_lines.extend([
                "CRITICAL ISSUES:",
                *[f"  • {issue}" for issue in health_data['critical_issues']],
                ""
            ])
        
        if health_data.get('warnings'):
            report_lines.extend([
                "WARNINGS:",
                *[f"  • {warning}" for warning in health_data['warnings']],
                ""
            ])
        
        if health_data.get('recommendations'):
            report_lines.extend([
                "RECOMMENDATIONS:",
                *[f"  • {rec}" for rec in health_data['recommendations']],
                ""
            ])
        
        if health_data.get('performance_metrics'):
            pm = health_data['performance_metrics']
            report_lines.extend([
                "PERFORMANCE METRICS:",
                f"  GPU Utilization: {pm.get('gpu_utilization', 0):.1f}%",
                f"  Total Processed Requests: {pm.get('total_processed_requests', 0)}",
                f"  Average Performance Score: {pm.get('average_performance_score', 0):.2f}",
                f"  Platform: {pm.get('platform', 'unknown')}",
                ""
            ])
        
        # Add top 10 system details
        if health_data.get('system_details'):
            report_lines.extend([
                "TOP SYSTEM STATUS (showing first 10):",
            ])
            
            systems = list(health_data['system_details'].items())[:10]
            for system_name, details in systems:
                status_icon = "✅" if details['status'] == 'healthy' else "⚠️" if details['status'] == 'warning' else "❌"
                report_lines.append(
                    f"  {status_icon} {system_name}: {details['status']} "
                    f"(score: {details['performance_score']:.2f}, errors: {details['error_count']})"
                )
            
            if len(health_data['system_details']) > 10:
                report_lines.append(f"  ... and {len(health_data['system_details']) - 10} more systems")
            
            report_lines.append("")
        
        report_lines.extend([
            "=" * 60,
            ""
        ])
        
        return "\n".join(report_lines)
    
    async def continuous_monitoring(self, interval_seconds: int = 300) -> None:
        """Run continuous monitoring of AI systems."""
        logger.info(f"Starting continuous AI systems monitoring (interval: {interval_seconds}s)")
        
        if not await self.initialize_orchestration():
            logger.error("Failed to initialize orchestration engine. Exiting.")
            return
        
        consecutive_failures = 0
        
        while True:
            try:
                # Perform health check
                health_data = await self.perform_comprehensive_health_check()
                
                if 'error' not in health_data:
                    consecutive_failures = 0
                    
                    # Check if we need to alert or take action
                    if self._should_alert(health_data):
                        await self._handle_alert(health_data)
                    
                    # Auto-restart if too many critical systems
                    if (health_data['summary']['critical_systems'] >= self.alert_thresholds['critical_systems_threshold'] 
                        and health_data['summary']['availability_percentage'] < self.alert_thresholds['min_availability_percentage']):
                        
                        logger.warning("Too many critical systems detected. Attempting auto-restart...")
                        restart_report = await self.restart_failed_systems()
                        logger.info(f"Auto-restart completed with {restart_report['summary']['success_rate']:.1f}% success rate")
                
                else:
                    consecutive_failures += 1
                    logger.error(f"Health check failed ({consecutive_failures} consecutive failures): {health_data.get('error')}")
                    
                    if consecutive_failures >= 3:
                        logger.critical("Too many consecutive health check failures. System may be in critical state.")
                
                # Wait for next check
                await asyncio.sleep(interval_seconds)
                
            except KeyboardInterrupt:
                logger.info("Continuous monitoring stopped by user")
                break
            except Exception as e:
                consecutive_failures += 1
                logger.error(f"Error during continuous monitoring: {e}")
                await asyncio.sleep(min(interval_seconds, 60))  # Wait shorter time on error
    
    def _should_alert(self, health_data: Dict[str, Any]) -> bool:
        """Determine if an alert should be sent based on health data."""
        return (
            health_data['overall_status'] in ['critical', 'warning'] or
            health_data['summary']['availability_percentage'] < self.alert_thresholds['min_availability_percentage'] or
            health_data['summary']['critical_systems'] > 0
        )
    
    async def _handle_alert(self, health_data: Dict[str, Any]):
        """Handle alert conditions."""
        logger.warning("Alert condition detected!")
        
        # Generate and log detailed report
        report = self.generate_health_report(health_data)
        logger.warning(f"Health Report:\n{report}")
        
        # Save alert to file
        alert_file = f"ai_systems_alert_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        alert_path = Path("alerts") / alert_file
        alert_path.parent.mkdir(exist_ok=True)
        
        with open(alert_path, 'w') as f:
            json.dump(health_data, f, indent=2)
        
        logger.info(f"Alert data saved to {alert_path}")
    
    async def run_single_check(self) -> Dict[str, Any]:
        """Run a single health check and return results."""
        if not await self.initialize_orchestration():
            return {
                'error': 'Failed to initialize AI Orchestration Engine',
                'timestamp': datetime.now().isoformat()
            }
        
        return await self.perform_comprehensive_health_check()


async def main():
    """Main function for running the health monitor."""
    import argparse
    
    parser = argparse.ArgumentParser(description='AI Systems Health Monitor')
    parser.add_argument('--mode', choices=['single', 'continuous'], default='single',
                      help='Run mode: single check or continuous monitoring')
    parser.add_argument('--interval', type=int, default=300,
                      help='Monitoring interval in seconds (for continuous mode)')
    parser.add_argument('--restart', action='store_true',
                      help='Attempt to restart failed systems')
    parser.add_argument('--verbose', '-v', action='store_true',
                      help='Enable verbose logging')
    
    args = parser.parse_args()
    
    # Configure logging
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    monitor = AISystemsHealthMonitor()
    
    if args.mode == 'single':
        # Run single health check
        health_data = await monitor.run_single_check()
        
        if 'error' not in health_data:
            # Print human-readable report
            report = monitor.generate_health_report(health_data)
            print(report)
            
            # Save JSON report
            report_file = f"ai_health_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(report_file, 'w') as f:
                json.dump(health_data, f, indent=2)
            print(f"Detailed report saved to: {report_file}")
            
            # Attempt restart if requested
            if args.restart and health_data['summary']['critical_systems'] > 0:
                print("\nAttempting to restart failed systems...")
                restart_report = await monitor.restart_failed_systems()
                print(f"Restart completed with {restart_report['summary']['success_rate']:.1f}% success rate")
        else:
            print(f"Health check failed: {health_data['error']}")
            sys.exit(1)
    
    elif args.mode == 'continuous':
        # Run continuous monitoring
        print(f"Starting continuous monitoring (interval: {args.interval}s)")
        print("Press Ctrl+C to stop")
        await monitor.continuous_monitoring(args.interval)


if __name__ == "__main__":
    asyncio.run(main())