#!/usr/bin/env python3
"""
PostgreSQL Memory Optimizer for Terminal 5
==========================================

Optimizes PostgreSQL memory settings from default 256MB to 4GB+ configuration
for high-performance Auriel AI operations.

Key optimizations:
- shared_buffers: 256MB → 1GB
- effective_cache_size: 4GB → 3GB  
- work_mem: 4MB → 16MB
- maintenance_work_mem: 64MB → 256MB
- wal_buffers: 16MB
- checkpoint_completion_target: 0.9
"""

import os
import sys
import logging
import subprocess
from pathlib import Path
from typing import Dict, Any, Tuple

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

try:
    from backend.core.database.postgres_config import PostgreSQLConfig
except ImportError:
    PostgreSQLConfig = None

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger('PostgreSQL-Optimizer')

class PostgreSQLMemoryOptimizer:
    """PostgreSQL memory configuration optimizer"""
    
    def __init__(self):
        self.db_config = None
        self.optimization_targets = {
            # Memory settings for systems with 8GB+ RAM
            'shared_buffers': '1GB',           # 25% of RAM for cache
            'effective_cache_size': '3GB',     # 75% of available RAM
            'work_mem': '16MB',                # Per-operation memory
            'maintenance_work_mem': '256MB',   # Maintenance operations
            'wal_buffers': '16MB',             # WAL buffer size
            
            # Performance settings
            'checkpoint_completion_target': '0.9',
            'default_statistics_target': '100',
            'random_page_cost': '1.1',         # For SSD storage
            'effective_io_concurrency': '200', # For SSD storage
            
            # Connection settings
            'max_connections': '200',
            'shared_preload_libraries': "'pg_stat_statements'",
            
            # Logging for monitoring
            'log_min_duration_statement': '1000',  # Log slow queries
            'log_line_prefix': "'%t [%p]: [%l-1] user=%u,db=%d,app=%a,client=%h '",
            'log_checkpoints': 'on',
            'log_connections': 'on',
            'log_disconnections': 'on',
            'log_lock_waits': 'on'
        }
        
        self.current_settings = {}
        self.applied_settings = {}
    
    def initialize_connection(self) -> bool:
        """Initialize database connection"""
        try:
            if not PostgreSQLConfig:
                logger.error("PostgreSQLConfig not available - check imports")
                return False
            
            self.db_config = PostgreSQLConfig()
            
            if not self.db_config.test_connection():
                logger.error("Failed to connect to PostgreSQL database")
                return False
            
            logger.info("Successfully connected to PostgreSQL database")
            return True
            
        except Exception as e:
            logger.error(f"Database connection initialization failed: {e}")
            return False
    
    def get_current_settings(self) -> Dict[str, str]:
        """Get current PostgreSQL settings"""
        try:
            settings = {}
            
            with self.db_config.get_cursor(commit=False) as cursor:
                for setting_name in self.optimization_targets.keys():
                    try:
                        cursor.execute(f"SHOW {setting_name}")
                        result = cursor.fetchone()
                        if result:
                            settings[setting_name] = result[0]
                    except Exception as e:
                        logger.warning(f"Could not get setting {setting_name}: {e}")
                        settings[setting_name] = 'unknown'
            
            self.current_settings = settings
            return settings
            
        except Exception as e:
            logger.error(f"Failed to get current settings: {e}")
            return {}
    
    def analyze_system_resources(self) -> Dict[str, Any]:
        """Analyze system resources to optimize settings"""
        try:
            import psutil
            
            # Get system memory
            memory = psutil.virtual_memory()
            total_memory_gb = memory.total / (1024**3)
            available_memory_gb = memory.available / (1024**3)
            
            # Get CPU count
            cpu_count = psutil.cpu_count()
            
            # Check storage type (approximate)
            storage_info = "unknown"
            try:
                # Check if likely SSD (fast random access)
                disk_io = psutil.disk_io_counters()
                if disk_io:
                    storage_info = "likely_ssd"  # Assume SSD for modern systems
            except:
                pass
            
            analysis = {
                'total_memory_gb': total_memory_gb,
                'available_memory_gb': available_memory_gb,
                'cpu_count': cpu_count,
                'storage_type': storage_info,
                'recommended_shared_buffers': f"{int(total_memory_gb * 0.25)}GB",
                'recommended_effective_cache_size': f"{int(total_memory_gb * 0.75)}GB",
                'recommended_work_mem': f"{max(4, int(total_memory_gb * 4))}MB",
                'recommended_max_connections': min(200, cpu_count * 25)
            }
            
            logger.info(f"System analysis: {total_memory_gb:.1f}GB RAM, {cpu_count} CPUs")
            return analysis
            
        except ImportError:
            logger.warning("psutil not available - using default settings")
            return {}
        except Exception as e:
            logger.error(f"System resource analysis failed: {e}")
            return {}
    
    def create_optimized_settings(self) -> Dict[str, str]:
        """Create optimized settings based on system analysis"""
        system_analysis = self.analyze_system_resources()
        optimized = dict(self.optimization_targets)
        
        if system_analysis:
            # Adjust settings based on system resources
            total_memory = system_analysis.get('total_memory_gb', 8)
            
            if total_memory >= 16:
                # High-memory system optimizations
                optimized['shared_buffers'] = '2GB'
                optimized['effective_cache_size'] = '12GB'
                optimized['work_mem'] = '32MB'
                optimized['maintenance_work_mem'] = '512MB'
            elif total_memory >= 8:
                # Standard optimizations for 8GB+ systems
                optimized['shared_buffers'] = '1GB'
                optimized['effective_cache_size'] = '6GB'
                optimized['work_mem'] = '16MB'
                optimized['maintenance_work_mem'] = '256MB'
            else:
                # Conservative optimizations for <8GB systems
                optimized['shared_buffers'] = '512MB'
                optimized['effective_cache_size'] = '2GB'
                optimized['work_mem'] = '8MB'
                optimized['maintenance_work_mem'] = '128MB'
            
            # Adjust connection limits based on CPU count
            cpu_count = system_analysis.get('cpu_count', 4)
            optimized['max_connections'] = str(min(200, cpu_count * 25))
        
        return optimized
    
    def apply_optimization(self, setting_name: str, setting_value: str) -> bool:
        """Apply a single optimization setting"""
        try:
            with self.db_config.get_cursor() as cursor:
                # Use ALTER SYSTEM to persistently change settings
                cursor.execute(f"ALTER SYSTEM SET {setting_name} = %s", (setting_value,))
                
                logger.info(f"Applied: {setting_name} = {setting_value}")
                self.applied_settings[setting_name] = setting_value
                return True
                
        except Exception as e:
            logger.error(f"Failed to apply {setting_name} = {setting_value}: {e}")
            return False
    
    def apply_all_optimizations(self) -> Tuple[int, int]:
        """Apply all optimization settings"""
        logger.info("Applying PostgreSQL memory optimizations...")
        
        optimized_settings = self.create_optimized_settings()
        applied_count = 0
        total_count = len(optimized_settings)
        
        for setting_name, setting_value in optimized_settings.items():
            if self.apply_optimization(setting_name, setting_value):
                applied_count += 1
        
        # Reload configuration
        try:
            with self.db_config.get_cursor() as cursor:
                cursor.execute("SELECT pg_reload_conf()")
                logger.info("PostgreSQL configuration reloaded")
        except Exception as e:
            logger.error(f"Failed to reload configuration: {e}")
        
        return applied_count, total_count
    
    def verify_optimizations(self) -> Dict[str, bool]:
        """Verify that optimizations were applied correctly"""
        logger.info("Verifying optimization settings...")
        
        verification_results = {}
        new_settings = self.get_current_settings()
        
        for setting_name, expected_value in self.applied_settings.items():
            current_value = new_settings.get(setting_name, 'unknown')
            
            # Handle different value formats (e.g., '1GB' vs '1024MB')
            verified = self._values_equivalent(current_value, expected_value)
            verification_results[setting_name] = verified
            
            status = "✓" if verified else "✗"
            logger.info(f"{status} {setting_name}: {current_value} (expected: {expected_value})")
        
        return verification_results
    
    def _values_equivalent(self, current: str, expected: str) -> bool:
        """Check if two setting values are equivalent"""
        if current == expected:
            return True
        
        # Handle memory size conversions (GB to MB)
        try:
            if 'GB' in expected and 'MB' in current:
                expected_mb = int(expected.replace('GB', '')) * 1024
                current_mb = int(current.replace('MB', ''))
                return abs(expected_mb - current_mb) < 50  # Allow small differences
            
            if 'MB' in expected and 'kB' in current:
                expected_kb = int(expected.replace('MB', '')) * 1024
                current_kb = int(current.replace('kB', ''))
                return abs(expected_kb - current_kb) < 1024  # Allow small differences
        except:
            pass
        
        return False
    
    def create_optimization_report(self) -> Dict[str, Any]:
        """Create comprehensive optimization report"""
        current_settings = self.get_current_settings()
        system_analysis = self.analyze_system_resources()
        
        report = {
            'timestamp': str(Path(__file__).stat().st_mtime),
            'system_analysis': system_analysis,
            'optimization_summary': {
                'total_settings': len(self.optimization_targets),
                'settings_applied': len(self.applied_settings),
                'settings_verified': sum(1 for v in self.verify_optimizations().values() if v)
            },
            'before_optimization': {},
            'after_optimization': current_settings,
            'applied_changes': self.applied_settings,
            'recommendations': []
        }
        
        # Add recommendations based on system analysis
        if system_analysis:
            total_memory = system_analysis.get('total_memory_gb', 0)
            if total_memory < 8:
                report['recommendations'].append("Consider upgrading to 8GB+ RAM for optimal performance")
            if total_memory >= 16:
                report['recommendations'].append("System has sufficient RAM for high-performance settings")
        
        # Check for potential issues
        max_conn_setting = current_settings.get('max_connections', '100')
        try:
            max_connections = int(max_conn_setting)
            if max_connections > 200:
                report['recommendations'].append("High max_connections may impact performance - consider connection pooling")
        except:
            pass
        
        return report
    
    def backup_current_config(self) -> bool:
        """Backup current PostgreSQL configuration"""
        try:
            backup_file = Path(f"/tmp/postgresql_config_backup_{int(time.time())}.json")
            
            import json
            import time
            
            current_settings = self.get_current_settings()
            
            with open(backup_file, 'w') as f:
                json.dump({
                    'timestamp': time.time(),
                    'settings': current_settings,
                    'backup_reason': 'Before Auriel AI optimization'
                }, f, indent=2)
            
            logger.info(f"Configuration backed up to: {backup_file}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to backup configuration: {e}")
            return False


def main():
    """Main optimization function"""
    print("=" * 60)
    print("PostgreSQL Memory Optimizer - Terminal 5")
    print("Auriel AI Database Performance Optimization")
    print("=" * 60)
    
    optimizer = PostgreSQLMemoryOptimizer()
    
    try:
        # Initialize connection
        if not optimizer.initialize_connection():
            print("❌ Failed to connect to PostgreSQL database")
            return 1
        
        print("✅ Connected to PostgreSQL database")
        
        # Get current settings
        print("\n📊 Analyzing current configuration...")
        current_settings = optimizer.get_current_settings()
        system_analysis = optimizer.analyze_system_resources()
        
        print(f"Current shared_buffers: {current_settings.get('shared_buffers', 'unknown')}")
        print(f"Current effective_cache_size: {current_settings.get('effective_cache_size', 'unknown')}")
        print(f"Current work_mem: {current_settings.get('work_mem', 'unknown')}")
        
        if system_analysis:
            print(f"System RAM: {system_analysis['total_memory_gb']:.1f}GB")
            print(f"CPU cores: {system_analysis['cpu_count']}")
        
        # Backup current configuration
        print("\n💾 Backing up current configuration...")
        if optimizer.backup_current_config():
            print("✅ Configuration backup created")
        else:
            print("⚠️ Backup failed - continuing anyway")
        
        # Apply optimizations
        print("\n⚡ Applying optimizations...")
        applied, total = optimizer.apply_all_optimizations()
        
        print(f"Applied {applied}/{total} optimization settings")
        
        # Verify optimizations
        print("\n🔍 Verifying optimizations...")
        verification_results = optimizer.verify_optimizations()
        verified_count = sum(1 for v in verification_results.values() if v)
        
        print(f"Verified {verified_count}/{len(verification_results)} settings")
        
        # Generate report
        print("\n📋 Generating optimization report...")
        report = optimizer.create_optimization_report()
        
        print("\nOptimization Summary:")
        print(f"  • Settings applied: {report['optimization_summary']['settings_applied']}")
        print(f"  • Settings verified: {report['optimization_summary']['settings_verified']}")
        
        if report['recommendations']:
            print("\nRecommendations:")
            for rec in report['recommendations']:
                print(f"  • {rec}")
        
        print("\n✅ PostgreSQL optimization completed!")
        print("\nNote: Some settings may require a PostgreSQL restart to take full effect.")
        
        return 0
        
    except Exception as e:
        print(f"❌ Optimization failed: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())