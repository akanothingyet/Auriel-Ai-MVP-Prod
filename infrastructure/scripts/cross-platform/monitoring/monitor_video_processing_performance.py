#!/usr/bin/env python3
"""
Video Processing Performance Monitor
===================================

Real-time monitoring of video processing pipeline performance metrics.
Tracks processing times, system resources, and AI system performance.
"""

import asyncio
import time
import json
import statistics
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
import psutil
import aiohttp
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class VideoProcessingPerformanceMonitor:
    """Monitor video processing pipeline performance in real-time."""
    
    def __init__(self, api_base_url: str = "http://localhost:8000"):
        self.api_base_url = api_base_url
        self.monitoring_active = False
        self.performance_data = {
            'start_time': datetime.now().isoformat(),
            'processing_metrics': [],
            'system_resources': [],
            'ai_systems_performance': {},
            'cache_performance': {},
            'error_log': []
        }
        self.monitoring_interval = 5  # seconds
        
    async def start_monitoring(self, duration: int = 300):
        """
        Start performance monitoring for specified duration.
        
        Args:
            duration: Monitoring duration in seconds (default: 5 minutes)
        """
        logger.info(f"🚀 Starting performance monitoring for {duration} seconds...")
        
        self.monitoring_active = True
        start_time = time.time()
        
        # Start monitoring tasks
        tasks = [
            asyncio.create_task(self._monitor_processing_metrics()),
            asyncio.create_task(self._monitor_system_resources()),
            asyncio.create_task(self._monitor_ai_systems()),
            asyncio.create_task(self._monitor_cache_performance())
        ]
        
        # Run for specified duration
        await asyncio.sleep(duration)
        
        # Stop monitoring
        self.monitoring_active = False
        
        # Wait for tasks to complete
        for task in tasks:
            task.cancel()
        
        await asyncio.gather(*tasks, return_exceptions=True)
        
        # Generate report
        self._generate_performance_report()
        
        logger.info("✅ Performance monitoring completed")
        
    async def _monitor_processing_metrics(self):
        """Monitor video processing metrics."""
        async with aiohttp.ClientSession() as session:
            while self.monitoring_active:
                try:
                    # Get processing status
                    async with session.get(f"{self.api_base_url}/api/v1/processing/status") as response:
                        if response.status == 200:
                            status_data = await response.json()
                            
                            # Extract key metrics
                            metrics = {
                                'timestamp': datetime.now().isoformat(),
                                'active_jobs': status_data.get('active_jobs', 0),
                                'queued_jobs': status_data.get('queued_jobs', 0),
                                'completed_jobs': status_data.get('completed_jobs', 0),
                                'average_processing_time': status_data.get('avg_processing_time', 0),
                                'success_rate': status_data.get('success_rate', 0)
                            }
                            
                            self.performance_data['processing_metrics'].append(metrics)
                            
                            logger.info(f"📊 Processing: {metrics['active_jobs']} active, "
                                      f"{metrics['queued_jobs']} queued, "
                                      f"{metrics['average_processing_time']:.1f}s avg time")
                
                except Exception as e:
                    logger.error(f"Error monitoring processing metrics: {e}")
                    self.performance_data['error_log'].append({
                        'timestamp': datetime.now().isoformat(),
                        'error': str(e),
                        'component': 'processing_metrics'
                    })
                
                await asyncio.sleep(self.monitoring_interval)
    
    async def _monitor_system_resources(self):
        """Monitor system resource utilization."""
        while self.monitoring_active:
            try:
                # Collect system metrics
                cpu_percent = psutil.cpu_percent(interval=1)
                memory = psutil.virtual_memory()
                disk = psutil.disk_usage('/')
                
                # Network I/O if available
                network = psutil.net_io_counters()
                
                resources = {
                    'timestamp': datetime.now().isoformat(),
                    'cpu_percent': cpu_percent,
                    'memory_percent': memory.percent,
                    'memory_used_gb': memory.used / (1024**3),
                    'memory_available_gb': memory.available / (1024**3),
                    'disk_percent': disk.percent,
                    'network_sent_mb': network.bytes_sent / (1024**2) if network else 0,
                    'network_recv_mb': network.bytes_recv / (1024**2) if network else 0
                }
                
                self.performance_data['system_resources'].append(resources)
                
                # Log if resources are high
                if cpu_percent > 80:
                    logger.warning(f"⚠️ High CPU usage: {cpu_percent}%")
                if memory.percent > 85:
                    logger.warning(f"⚠️ High memory usage: {memory.percent}%")
                
            except Exception as e:
                logger.error(f"Error monitoring system resources: {e}")
                
            await asyncio.sleep(self.monitoring_interval)
    
    async def _monitor_ai_systems(self):
        """Monitor AI systems performance."""
        async with aiohttp.ClientSession() as session:
            while self.monitoring_active:
                try:
                    # Get AI systems status
                    async with session.get(f"{self.api_base_url}/api/v1/ai/systems/status") as response:
                        if response.status == 200:
                            ai_status = await response.json()
                            
                            # Track system performance
                            timestamp = datetime.now().isoformat()
                            
                            if timestamp not in self.performance_data['ai_systems_performance']:
                                self.performance_data['ai_systems_performance'][timestamp] = {}
                            
                            # Extract metrics for active systems
                            active_systems = ai_status.get('active_systems', [])
                            total_systems = ai_status.get('total_systems', 52)
                            
                            self.performance_data['ai_systems_performance'][timestamp] = {
                                'active_count': len(active_systems),
                                'total_count': total_systems,
                                'utilization_rate': (len(active_systems) / total_systems) * 100,
                                'system_health': ai_status.get('health', 'unknown')
                            }
                            
                            logger.info(f"🤖 AI Systems: {len(active_systems)}/{total_systems} active")
                
                except Exception as e:
                    logger.error(f"Error monitoring AI systems: {e}")
                
                await asyncio.sleep(self.monitoring_interval)
    
    async def _monitor_cache_performance(self):
        """Monitor cache performance metrics."""
        async with aiohttp.ClientSession() as session:
            while self.monitoring_active:
                try:
                    # Get cache stats
                    async with session.get(f"{self.api_base_url}/api/v1/cache/stats") as response:
                        if response.status == 200:
                            cache_stats = await response.json()
                            
                            timestamp = datetime.now().isoformat()
                            
                            # Calculate aggregate metrics
                            total_hits = sum(stats.get('hits', 0) for stats in cache_stats.values())
                            total_misses = sum(stats.get('misses', 0) for stats in cache_stats.values())
                            hit_ratio = (total_hits / (total_hits + total_misses) * 100) if (total_hits + total_misses) > 0 else 0
                            
                            self.performance_data['cache_performance'][timestamp] = {
                                'hit_ratio': hit_ratio,
                                'total_hits': total_hits,
                                'total_misses': total_misses,
                                'cache_types': list(cache_stats.keys())
                            }
                            
                            logger.info(f"💾 Cache: {hit_ratio:.1f}% hit ratio")
                
                except Exception as e:
                    logger.debug(f"Cache monitoring not available: {e}")
                
                await asyncio.sleep(self.monitoring_interval)
    
    def _generate_performance_report(self):
        """Generate comprehensive performance report."""
        logger.info("📊 Generating performance report...")
        
        # Calculate summary statistics
        if self.performance_data['processing_metrics']:
            processing_times = [m['average_processing_time'] for m in self.performance_data['processing_metrics'] if m['average_processing_time'] > 0]
            if processing_times:
                avg_processing_time = statistics.mean(processing_times)
                max_processing_time = max(processing_times)
                min_processing_time = min(processing_times)
            else:
                avg_processing_time = max_processing_time = min_processing_time = 0
        else:
            avg_processing_time = max_processing_time = min_processing_time = 0
        
        # Resource utilization summary
        if self.performance_data['system_resources']:
            cpu_usage = [r['cpu_percent'] for r in self.performance_data['system_resources']]
            memory_usage = [r['memory_percent'] for r in self.performance_data['system_resources']]
            
            avg_cpu = statistics.mean(cpu_usage) if cpu_usage else 0
            max_cpu = max(cpu_usage) if cpu_usage else 0
            avg_memory = statistics.mean(memory_usage) if memory_usage else 0
            max_memory = max(memory_usage) if memory_usage else 0
        else:
            avg_cpu = max_cpu = avg_memory = max_memory = 0
        
        # Create summary
        summary = {
            'monitoring_duration': (datetime.now() - datetime.fromisoformat(self.performance_data['start_time'])).total_seconds(),
            'processing_performance': {
                'average_processing_time': avg_processing_time,
                'max_processing_time': max_processing_time,
                'min_processing_time': min_processing_time,
                'meets_target': max_processing_time <= 300  # 5 minute target
            },
            'resource_utilization': {
                'average_cpu_percent': avg_cpu,
                'max_cpu_percent': max_cpu,
                'average_memory_percent': avg_memory,
                'max_memory_percent': max_memory
            },
            'ai_systems': {
                'average_active': statistics.mean([
                    v['active_count'] for v in self.performance_data['ai_systems_performance'].values()
                ]) if self.performance_data['ai_systems_performance'] else 0
            },
            'cache_performance': {
                'average_hit_ratio': statistics.mean([
                    v['hit_ratio'] for v in self.performance_data['cache_performance'].values()
                ]) if self.performance_data['cache_performance'] else 0
            },
            'error_count': len(self.performance_data['error_log']),
            'performance_rating': self._calculate_performance_rating(avg_processing_time, avg_cpu, avg_memory)
        }
        
        self.performance_data['summary'] = summary
        
        # Save report
        report_file = f"performance_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w') as f:
            json.dump(self.performance_data, f, indent=2)
        
        logger.info(f"📄 Performance report saved: {report_file}")
        
        # Print summary
        self._print_performance_summary(summary)
    
    def _calculate_performance_rating(self, avg_time: float, avg_cpu: float, avg_memory: float) -> str:
        """Calculate overall performance rating."""
        score = 0
        
        # Time score (max 40 points)
        if avg_time <= 150:  # 2.5 minutes
            score += 40
        elif avg_time <= 240:  # 4 minutes
            score += 30
        elif avg_time <= 300:  # 5 minutes
            score += 20
        else:
            score += 10
        
        # CPU score (max 30 points)
        if avg_cpu <= 50:
            score += 30
        elif avg_cpu <= 70:
            score += 20
        elif avg_cpu <= 85:
            score += 10
        
        # Memory score (max 30 points)
        if avg_memory <= 60:
            score += 30
        elif avg_memory <= 75:
            score += 20
        elif avg_memory <= 85:
            score += 10
        
        # Rating
        if score >= 90:
            return "EXCELLENT"
        elif score >= 70:
            return "GOOD"
        elif score >= 50:
            return "ACCEPTABLE"
        else:
            return "NEEDS_IMPROVEMENT"
    
    def _print_performance_summary(self, summary: Dict[str, Any]):
        """Print performance summary to console."""
        print("\n" + "="*60)
        print("⚡ VIDEO PROCESSING PERFORMANCE SUMMARY")
        print("="*60)
        
        print(f"\n📊 Processing Performance:")
        print(f"  Average Time: {summary['processing_performance']['average_processing_time']:.1f}s")
        print(f"  Max Time: {summary['processing_performance']['max_processing_time']:.1f}s")
        print(f"  Meets 5-min Target: {'✅ YES' if summary['processing_performance']['meets_target'] else '❌ NO'}")
        
        print(f"\n💻 Resource Utilization:")
        print(f"  CPU: {summary['resource_utilization']['average_cpu_percent']:.1f}% avg, "
              f"{summary['resource_utilization']['max_cpu_percent']:.1f}% max")
        print(f"  Memory: {summary['resource_utilization']['average_memory_percent']:.1f}% avg, "
              f"{summary['resource_utilization']['max_memory_percent']:.1f}% max")
        
        print(f"\n🤖 AI Systems:")
        print(f"  Average Active: {summary['ai_systems']['average_active']:.1f}/52")
        
        print(f"\n💾 Cache Performance:")
        print(f"  Hit Ratio: {summary['cache_performance']['average_hit_ratio']:.1f}%")
        
        print(f"\n🎯 Overall Rating: {summary['performance_rating']}")
        print(f"⚠️  Errors: {summary['error_count']}")
        
        print("\n" + "="*60)


async def main():
    """Run performance monitoring."""
    monitor = VideoProcessingPerformanceMonitor()
    
    # Monitor for 5 minutes by default
    await monitor.start_monitoring(duration=300)


if __name__ == "__main__":
    asyncio.run(main())