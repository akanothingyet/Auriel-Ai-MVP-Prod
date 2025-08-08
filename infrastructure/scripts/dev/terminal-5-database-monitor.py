#!/usr/bin/env python3
"""
Terminal 5 - Database Operations Monitor
==========================================

Specialized monitoring system for Terminal 5 focused on:
- Directus specialist: Control plane management, collection configuration, workflow automation
- Supabase specialist: Real-time features, edge functions, database optimization  
- Database architect: Schema design, query optimization, data modeling
- Performance optimizer: PostgreSQL optimization, Redis cluster, caching strategies

Key responsibilities:
1. PostgreSQL memory optimization (256MB → 4GB)
2. Redis cluster initialization
3. Directus health monitoring
4. Database schema validation
5. Performance monitoring integration
"""

import os
import sys
import time
import json
import logging
import threading
import subprocess
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# Import Auriel AI database components
try:
    from backend.core.database.postgres_config import PostgreSQLConfig, AurielAIDatabase
    from backend.core.database.performance_monitor import DatabasePerformanceMonitor
    from backend.intelligence.database.monitoring import DatabaseMonitor
except ImportError as e:
    print(f"Warning: Could not import database modules: {e}")
    PostgreSQLConfig = None
    DatabasePerformanceMonitor = None
    DatabaseMonitor = None

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/tmp/auriel-ai-status-db.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger('Terminal5-Database')

class Terminal5DatabaseMonitor:
    """Terminal 5 Database Operations Monitor"""
    
    def __init__(self):
        self.status = {
            'terminal_id': 'Terminal-5',
            'focus': 'Database Operations',
            'status': 'initializing',
            'start_time': datetime.now().isoformat(),
            'specialists': {
                'directus_specialist': {'status': 'pending', 'health': 0},
                'supabase_specialist': {'status': 'pending', 'health': 0},
                'database_architect': {'status': 'pending', 'health': 0},
                'performance_optimizer': {'status': 'pending', 'health': 0}
            },
            'tasks': {
                'postgresql_memory_optimization': {'status': 'pending', 'target': '4GB', 'current': '256MB'},
                'redis_cluster_initialization': {'status': 'pending', 'nodes': 0},
                'directus_health_monitoring': {'status': 'pending', 'health_score': 0},
                'database_schema_validation': {'status': 'pending', 'validated_tables': 0},
                'performance_monitoring_integration': {'status': 'pending', 'metrics_active': False}
            },
            'metrics': {
                'database_connections': 0,
                'query_performance_ms': 0,
                'memory_usage_mb': 0,
                'redis_memory_mb': 0,
                'directus_response_time_ms': 0
            },
            'alerts': []
        }
        
        # Initialize components
        self.db_config = None
        self.db_monitor = None
        self.performance_monitor = None
        self.monitoring_active = False
        self.monitoring_thread = None
        
        # Coordination
        self.status_file = '/tmp/auriel-ai-status-db.log'
        self.coordination_file = '/tmp/auriel-ai-terminal-coordination.json'
        
        logger.info("Terminal 5 Database Monitor initialized")
    
    def initialize_database_components(self):
        """Initialize database monitoring components"""
        try:
            # Initialize PostgreSQL configuration
            if PostgreSQLConfig:
                self.db_config = PostgreSQLConfig()
                logger.info("PostgreSQL configuration initialized")
                self.status['specialists']['database_architect']['status'] = 'active'
            
            # Initialize database monitor
            if DatabaseMonitor:
                self.db_monitor = DatabaseMonitor()
                logger.info("Database monitor initialized")
                self.status['specialists']['supabase_specialist']['status'] = 'active'
            
            # Initialize performance monitor
            if DatabasePerformanceMonitor and self.db_config:
                self.performance_monitor = DatabasePerformanceMonitor(self.db_config)
                logger.info("Performance monitor initialized")
                self.status['specialists']['performance_optimizer']['status'] = 'active'
                
        except Exception as e:
            logger.error(f"Failed to initialize database components: {e}")
            self.add_alert('error', f"Database initialization failed: {e}")
    
    def check_postgresql_memory_optimization(self):
        """Check and optimize PostgreSQL memory settings"""
        try:
            logger.info("Checking PostgreSQL memory optimization (256MB → 4GB)")
            
            # Check current PostgreSQL configuration
            if self.db_config and self.db_config.test_connection():
                with self.db_config.get_cursor(commit=False) as cursor:
                    # Check shared_buffers setting
                    cursor.execute("SHOW shared_buffers")
                    current_shared_buffers = cursor.fetchone()[0]
                    
                    # Check effective_cache_size
                    cursor.execute("SHOW effective_cache_size")
                    current_cache_size = cursor.fetchone()[0]
                    
                    # Check work_mem
                    cursor.execute("SHOW work_mem")
                    current_work_mem = cursor.fetchone()[0]
                    
                    logger.info(f"Current PostgreSQL memory settings:")
                    logger.info(f"  shared_buffers: {current_shared_buffers}")
                    logger.info(f"  effective_cache_size: {current_cache_size}")
                    logger.info(f"  work_mem: {current_work_mem}")
                    
                    # Update task status
                    self.status['tasks']['postgresql_memory_optimization']['current'] = current_shared_buffers
                    
                    # Check if optimization is needed
                    if '256' in current_shared_buffers or 'MB' in current_shared_buffers:
                        self.apply_postgresql_memory_optimization()
                    else:
                        self.status['tasks']['postgresql_memory_optimization']['status'] = 'completed'
                        logger.info("PostgreSQL memory already optimized")
            
        except Exception as e:
            logger.error(f"PostgreSQL memory check failed: {e}")
            self.add_alert('error', f"PostgreSQL memory check failed: {e}")
    
    def apply_postgresql_memory_optimization(self):
        """Apply PostgreSQL memory optimizations"""
        try:
            logger.info("Applying PostgreSQL memory optimizations")
            
            # Recommended settings for 4GB+ systems
            optimizations = {
                'shared_buffers': '1GB',
                'effective_cache_size': '3GB',
                'work_mem': '16MB',
                'maintenance_work_mem': '256MB',
                'checkpoint_completion_target': '0.9',
                'wal_buffers': '16MB',
                'default_statistics_target': '100',
                'random_page_cost': '1.1',
                'effective_io_concurrency': '200'
            }
            
            # Check if we can apply optimizations via ALTER SYSTEM
            if self.db_config:
                with self.db_config.get_cursor() as cursor:
                    for setting, value in optimizations.items():
                        try:
                            cursor.execute(f"ALTER SYSTEM SET {setting} = %s", (value,))
                            logger.info(f"Set {setting} = {value}")
                        except Exception as e:
                            logger.warning(f"Could not set {setting}: {e}")
                    
                    # Reload configuration
                    cursor.execute("SELECT pg_reload_conf()")
                    logger.info("PostgreSQL configuration reloaded")
                    
                    self.status['tasks']['postgresql_memory_optimization']['status'] = 'completed'
                    self.status['tasks']['postgresql_memory_optimization']['target'] = '4GB'
            
        except Exception as e:
            logger.error(f"PostgreSQL memory optimization failed: {e}")
            self.add_alert('error', f"PostgreSQL memory optimization failed: {e}")
    
    def check_redis_cluster_status(self):
        """Check Redis cluster initialization status"""
        try:
            logger.info("Checking Redis cluster status")
            
            # Check Redis connection
            try:
                import redis
                redis_client = redis.Redis(host='localhost', port=6379, decode_responses=True)
                redis_info = redis_client.info()
                
                self.status['metrics']['redis_memory_mb'] = redis_info.get('used_memory', 0) / (1024 * 1024)
                
                # Check cluster status
                if redis_info.get('cluster_enabled', 0) == 1:
                    cluster_info = redis_client.cluster('info')
                    self.status['tasks']['redis_cluster_initialization']['status'] = 'completed'
                    self.status['tasks']['redis_cluster_initialization']['nodes'] = len(redis_client.cluster('nodes').split('\n'))
                    logger.info("Redis cluster is active")
                else:
                    self.status['tasks']['redis_cluster_initialization']['status'] = 'pending'
                    logger.info("Redis running in standalone mode")
                
            except ImportError:
                logger.warning("Redis python client not available")
                self.status['tasks']['redis_cluster_initialization']['status'] = 'error'
            except Exception as e:
                logger.warning(f"Redis connection failed: {e}")
                self.status['tasks']['redis_cluster_initialization']['status'] = 'error'
                
        except Exception as e:
            logger.error(f"Redis cluster check failed: {e}")
            self.add_alert('warning', f"Redis cluster check failed: {e}")
    
    def check_directus_health(self):
        """Check Directus health and monitoring"""
        try:
            logger.info("Checking Directus health status")
            
            # Check Directus service availability
            directus_url = os.getenv('DIRECTUS_URL', 'http://localhost:8055')
            
            try:
                import requests
                
                # Health check endpoint
                response = requests.get(f"{directus_url}/server/health", timeout=5)
                if response.status_code == 200:
                    health_data = response.json()
                    self.status['specialists']['directus_specialist']['status'] = 'active'
                    self.status['specialists']['directus_specialist']['health'] = 100
                    self.status['tasks']['directus_health_monitoring']['status'] = 'active'
                    self.status['tasks']['directus_health_monitoring']['health_score'] = 100
                    self.status['metrics']['directus_response_time_ms'] = response.elapsed.total_seconds() * 1000
                    
                    logger.info("Directus health check passed")
                else:
                    raise Exception(f"Directus health check failed with status {response.status_code}")
                    
            except ImportError:
                logger.warning("Requests library not available for Directus health check")
                self.status['tasks']['directus_health_monitoring']['status'] = 'error'
            except Exception as e:
                logger.warning(f"Directus health check failed: {e}")
                self.status['specialists']['directus_specialist']['status'] = 'error'
                self.status['tasks']['directus_health_monitoring']['status'] = 'error'
                self.add_alert('warning', f"Directus health check failed: {e}")
                
        except Exception as e:
            logger.error(f"Directus health monitoring failed: {e}")
            self.add_alert('error', f"Directus health monitoring failed: {e}")
    
    def validate_database_schema(self):
        """Validate database schema and structure"""
        try:
            logger.info("Validating database schema")
            
            validated_tables = 0
            
            if self.db_config and self.db_config.test_connection():
                with self.db_config.get_cursor(commit=False) as cursor:
                    # Get list of tables
                    cursor.execute("""
                        SELECT table_name FROM information_schema.tables 
                        WHERE table_schema = 'public'
                        ORDER BY table_name
                    """)
                    
                    tables = cursor.fetchall()
                    logger.info(f"Found {len(tables)} tables in database")
                    
                    # Validate key tables exist
                    expected_tables = [
                        'video_projects', 'video_clips', 'ai_analysis_results',
                        'viral_predictions', 'processing_jobs', 'platform_configs'
                    ]
                    
                    existing_table_names = [table[0] for table in tables]
                    
                    for expected_table in expected_tables:
                        if expected_table in existing_table_names:
                            validated_tables += 1
                            logger.info(f"✓ Table '{expected_table}' exists")
                        else:
                            logger.warning(f"✗ Table '{expected_table}' missing")
                            self.add_alert('warning', f"Missing table: {expected_table}")
                    
                    self.status['tasks']['database_schema_validation']['validated_tables'] = validated_tables
                    
                    if validated_tables == len(expected_tables):
                        self.status['tasks']['database_schema_validation']['status'] = 'completed'
                        logger.info("Database schema validation completed successfully")
                    else:
                        self.status['tasks']['database_schema_validation']['status'] = 'partial'
                        logger.warning(f"Schema validation partial: {validated_tables}/{len(expected_tables)} tables validated")
            
        except Exception as e:
            logger.error(f"Database schema validation failed: {e}")
            self.add_alert('error', f"Database schema validation failed: {e}")
    
    def start_performance_monitoring(self):
        """Start performance monitoring integration"""
        try:
            logger.info("Starting performance monitoring integration")
            
            if self.performance_monitor:
                self.performance_monitor.start_monitoring()
                self.status['tasks']['performance_monitoring_integration']['status'] = 'active'
                self.status['tasks']['performance_monitoring_integration']['metrics_active'] = True
                logger.info("Performance monitoring started")
            
            if self.db_monitor:
                logger.info("Database intelligence monitoring active")
                
        except Exception as e:
            logger.error(f"Performance monitoring start failed: {e}")
            self.add_alert('error', f"Performance monitoring start failed: {e}")
    
    def collect_metrics(self):
        """Collect current database metrics"""
        try:
            if self.db_config and self.db_config.test_connection():
                # Get database info
                db_info = self.db_config.get_database_info()
                self.status['metrics']['database_connections'] = db_info.get('active_connections', 0)
                
                # Get performance metrics if available
                if self.performance_monitor:
                    performance_summary = self.performance_monitor.get_current_performance_summary()
                    
                    # Extract key metrics
                    if 'metrics' in performance_summary:
                        cpu_metric = performance_summary['metrics'].get('cpu_usage', {})
                        memory_metric = performance_summary['metrics'].get('memory_usage', {})
                        
                        if cpu_metric:
                            self.status['metrics']['cpu_usage_percent'] = cpu_metric.get('value', 0)
                        if memory_metric:
                            self.status['metrics']['memory_usage_percent'] = memory_metric.get('value', 0)
                
                # Calculate query performance
                with self.db_config.get_cursor(commit=False) as cursor:
                    start_time = time.time()
                    cursor.execute("SELECT 1")
                    end_time = time.time()
                    self.status['metrics']['query_performance_ms'] = (end_time - start_time) * 1000
                
        except Exception as e:
            logger.error(f"Metrics collection failed: {e}")
    
    def add_alert(self, severity: str, message: str):
        """Add alert to status"""
        alert = {
            'timestamp': datetime.now().isoformat(),
            'severity': severity,
            'message': message
        }
        self.status['alerts'].append(alert)
        
        # Keep only last 50 alerts
        if len(self.status['alerts']) > 50:
            self.status['alerts'] = self.status['alerts'][-50:]
    
    def update_coordination_status(self):
        """Update coordination status with other terminals"""
        try:
            coordination_data = {
                'terminal_5': {
                    'status': self.status['status'],
                    'last_update': datetime.now().isoformat(),
                    'health_score': self.calculate_health_score(),
                    'active_specialists': sum(1 for s in self.status['specialists'].values() if s['status'] == 'active'),
                    'completed_tasks': sum(1 for t in self.status['tasks'].values() if t['status'] == 'completed'),
                    'active_alerts': len([a for a in self.status['alerts'] if a['severity'] in ['error', 'critical']])
                }
            }
            
            # Read existing coordination data
            if os.path.exists(self.coordination_file):
                try:
                    with open(self.coordination_file, 'r') as f:
                        existing_data = json.load(f)
                    coordination_data.update(existing_data)
                except:
                    pass
            
            # Write updated coordination data
            with open(self.coordination_file, 'w') as f:
                json.dump(coordination_data, f, indent=2)
                
        except Exception as e:
            logger.error(f"Coordination status update failed: {e}")
    
    def calculate_health_score(self) -> int:
        """Calculate overall health score"""
        score = 100
        
        # Deduct for failed specialists
        for specialist in self.status['specialists'].values():
            if specialist['status'] == 'error':
                score -= 20
            elif specialist['status'] == 'pending':
                score -= 10
        
        # Deduct for failed tasks
        for task in self.status['tasks'].values():
            if task['status'] == 'error':
                score -= 15
            elif task['status'] == 'pending':
                score -= 5
        
        # Deduct for alerts
        critical_alerts = len([a for a in self.status['alerts'] if a['severity'] == 'critical'])
        error_alerts = len([a for a in self.status['alerts'] if a['severity'] == 'error'])
        
        score -= critical_alerts * 25
        score -= error_alerts * 10
        
        return max(0, score)
    
    def monitoring_loop(self):
        """Main monitoring loop"""
        logger.info("Terminal 5 monitoring loop started")
        
        while self.monitoring_active:
            try:
                # Update status
                self.status['status'] = 'active'
                
                # Perform checks
                self.check_postgresql_memory_optimization()
                self.check_redis_cluster_status()
                self.check_directus_health()
                self.validate_database_schema()
                self.collect_metrics()
                
                # Update coordination
                self.update_coordination_status()
                
                # Log status
                health_score = self.calculate_health_score()
                logger.info(f"Terminal 5 Status: Health={health_score}%, "
                          f"Active Specialists={sum(1 for s in self.status['specialists'].values() if s['status'] == 'active')}/4, "
                          f"Completed Tasks={sum(1 for t in self.status['tasks'].values() if t['status'] == 'completed')}/5")
                
                # Wait before next check
                time.sleep(30)
                
            except Exception as e:
                logger.error(f"Monitoring loop error: {e}")
                time.sleep(10)
    
    def start_monitoring(self):
        """Start the monitoring system"""
        logger.info("Starting Terminal 5 Database Operations Monitor")
        
        # Initialize components
        self.initialize_database_components()
        
        # Start performance monitoring
        self.start_performance_monitoring()
        
        # Start monitoring loop
        self.monitoring_active = True
        self.monitoring_thread = threading.Thread(target=self.monitoring_loop, daemon=True)
        self.monitoring_thread.start()
        
        logger.info("Terminal 5 monitoring started successfully")
    
    def stop_monitoring(self):
        """Stop the monitoring system"""
        logger.info("Stopping Terminal 5 Database Operations Monitor")
        
        self.monitoring_active = False
        
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=5)
        
        if self.performance_monitor:
            self.performance_monitor.stop_monitoring()
        
        logger.info("Terminal 5 monitoring stopped")
    
    def get_status_report(self) -> Dict[str, Any]:
        """Get comprehensive status report"""
        return {
            **self.status,
            'health_score': self.calculate_health_score(),
            'report_generated': datetime.now().isoformat()
        }


def main():
    """Main function"""
    print("=" * 60)
    print("Terminal 5 - Database Operations Monitor")
    print("Auriel AI MVP Database Optimization & Monitoring")
    print("=" * 60)
    
    # Create monitor instance
    monitor = Terminal5DatabaseMonitor()
    
    try:
        # Start monitoring
        monitor.start_monitoring()
        
        print(f"✓ Terminal 5 monitoring active")
        print(f"✓ Status logging to: {monitor.status_file}")
        print(f"✓ Coordination file: {monitor.coordination_file}")
        print()
        print("Database Operations Focus Areas:")
        print("  • PostgreSQL memory optimization (256MB → 4GB)")
        print("  • Redis cluster initialization")
        print("  • Directus health monitoring")
        print("  • Database schema validation")
        print("  • Performance monitoring integration")
        print()
        print("Specialist Agents:")
        print("  • directus-specialist: Control plane management")
        print("  • supabase-specialist: Real-time features & edge functions")
        print("  • database-architect: Schema design & optimization")
        print("  • performance-optimizer: PostgreSQL & Redis optimization")
        print()
        print("Press Ctrl+C to stop monitoring...")
        
        # Keep running
        while True:
            time.sleep(60)
            
            # Print periodic status
            status = monitor.get_status_report()
            health_score = status['health_score']
            active_specialists = sum(1 for s in status['specialists'].values() if s['status'] == 'active')
            completed_tasks = sum(1 for t in status['tasks'].values() if t['status'] == 'completed')
            
            print(f"[{datetime.now().strftime('%H:%M:%S')}] "
                  f"Health: {health_score}% | "
                  f"Specialists: {active_specialists}/4 | "
                  f"Tasks: {completed_tasks}/5 | "
                  f"DB Connections: {status['metrics']['database_connections']}")
            
    except KeyboardInterrupt:
        print("\nStopping Terminal 5 monitor...")
        monitor.stop_monitoring()
        print("Terminal 5 monitor stopped.")
    except Exception as e:
        print(f"Error: {e}")
        monitor.stop_monitoring()
        sys.exit(1)


if __name__ == "__main__":
    main()