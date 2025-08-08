#!/usr/bin/env python3
"""
Auriel AI - Phase 1 PostgreSQL Optimization Checker
This script checks and reports on PostgreSQL optimizations for the running database
"""

import os
import sys
import json
import datetime
import psycopg2
from psycopg2 import sql
import logging
from typing import Dict, List, Tuple, Optional

# Add the project root to Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'phase1_optimizations_{datetime.datetime.now().strftime("%Y%m%d_%H%M%S")}.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

class PostgresOptimizationChecker:
    """Check and report on PostgreSQL Phase 1 optimizations"""
    
    def __init__(self):
        self.db_config = {
            'host': os.getenv('POSTGRES_HOST', 'localhost'),
            'port': os.getenv('POSTGRES_PORT', '5432'),
            'database': os.getenv('POSTGRES_DB', 'auriel_ai_db'),
            'user': os.getenv('POSTGRES_USER', 'os.getenv('MINIO_ROOT_USER')'),
            'password': os.getenv('POSTGRES_PASSWORD', 'os.getenv('MINIO_ROOT_PASSWORD')')
        }
        
        self.required_extensions = [
            'uuid-ossp', 'pg_trgm', 'btree_gin', 'btree_gist', 
            'bloom', 'unaccent', 'fuzzystrmatch', 'pg_partman', 'pg_cron'
        ]
        
        self.partitioned_tables = [
            'system_metrics', 'jobs', 'clip_performance', 
            'user_activity_logs', 'api_request_logs', 'video_analytics_events'
        ]
        
        self.key_indexes = [
            'idx_video_clips_status_created',
            'idx_video_clips_metadata_gin',
            'idx_pattern_library_type_confidence',
            'idx_videos_search_gin'
        ]
        
        self.optimization_report = {
            'timestamp': datetime.datetime.now().isoformat(),
            'database': self.db_config['database'],
            'missing_extensions': [],
            'unpartitioned_tables': [],
            'missing_indexes': [],
            'config_issues': [],
            'recommendations': []
        }
    
    def connect(self) -> psycopg2.extensions.connection:
        """Create database connection"""
        try:
            conn = psycopg2.connect(**self.db_config)
            logger.info(f"✓ Connected to database: {self.db_config['database']}")
            return conn
        except Exception as e:
            logger.error(f"✗ Failed to connect to database: {e}")
            sys.exit(1)
    
    def check_extensions(self, conn) -> None:
        """Check installed extensions"""
        logger.info("\n=== Checking Required Extensions ===")
        
        with conn.cursor() as cur:
            for ext in self.required_extensions:
                cur.execute("SELECT 1 FROM pg_extension WHERE extname = %s", (ext,))
                if cur.fetchone():
                    logger.info(f"✓ Extension '{ext}' is installed")
                else:
                    logger.warning(f"⚠ Extension '{ext}' is not installed")
                    self.optimization_report['missing_extensions'].append(ext)
    
    def check_partitioning(self, conn) -> None:
        """Check table partitioning status"""
        logger.info("\n=== Checking Table Partitioning Status ===")
        
        with conn.cursor() as cur:
            for table in self.partitioned_tables:
                # Check if table exists and is partitioned
                cur.execute("""
                    SELECT c.relkind 
                    FROM pg_class c 
                    JOIN pg_namespace n ON n.oid = c.relnamespace 
                    WHERE n.nspname = 'public' AND c.relname = %s
                """, (table,))
                
                result = cur.fetchone()
                if result and result[0] == 'p':  # 'p' indicates partitioned table
                    logger.info(f"✓ Table '{table}' is partitioned")
                else:
                    logger.warning(f"⚠ Table '{table}' is not partitioned")
                    self.optimization_report['unpartitioned_tables'].append(table)
    
    def check_indexes(self, conn) -> None:
        """Check for key indexes"""
        logger.info("\n=== Checking Advanced Indexes ===")
        
        with conn.cursor() as cur:
            for idx in self.key_indexes:
                cur.execute("""
                    SELECT 1 FROM pg_indexes 
                    WHERE schemaname = 'public' AND indexname = %s
                """, (idx,))
                
                if cur.fetchone():
                    logger.info(f"✓ Index '{idx}' exists")
                else:
                    logger.warning(f"⚠ Index '{idx}' is missing")
                    self.optimization_report['missing_indexes'].append(idx)
    
    def check_postgres_config(self, conn) -> None:
        """Check PostgreSQL configuration"""
        logger.info("\n=== Checking PostgreSQL Configuration ===")
        
        config_params = {
            'shared_buffers': '2GB',
            'effective_cache_size': '6GB',
            'work_mem': '50MB',
            'maintenance_work_mem': '512MB',
            'max_parallel_workers': '8'
        }
        
        with conn.cursor() as cur:
            for param, recommended in config_params.items():
                cur.execute(f"SHOW {param}")
                current = cur.fetchone()[0]
                logger.info(f"{param}: {current} (recommended: {recommended})")
                
                # Simple comparison - in production, would need more sophisticated parsing
                if current != recommended:
                    self.optimization_report['config_issues'].append({
                        'parameter': param,
                        'current': current,
                        'recommended': recommended
                    })
    
    def check_fulltext_search(self, conn) -> None:
        """Check full-text search configuration"""
        logger.info("\n=== Checking Full-Text Search Configuration ===")
        
        with conn.cursor() as cur:
            cur.execute("""
                SELECT 1 FROM pg_ts_config WHERE cfgname = 'video_search'
            """)
            
            if cur.fetchone():
                logger.info("✓ Custom text search configuration 'video_search' exists")
            else:
                logger.warning("⚠ Custom text search configuration 'video_search' is missing")
                self.optimization_report['recommendations'].append(
                    "Apply full-text search configuration from sql/search/03_full_text_search.sql"
                )
    
    def generate_recommendations(self) -> None:
        """Generate optimization recommendations"""
        report = self.optimization_report
        
        if report['missing_extensions']:
            report['recommendations'].append(
                f"Install missing extensions: {', '.join(report['missing_extensions'])}"
            )
        
        if report['unpartitioned_tables']:
            report['recommendations'].append(
                "Apply partitioning script: sql/partitioning/01_time_series_partitioning.sql"
            )
        
        if report['missing_indexes']:
            report['recommendations'].append(
                "Apply indexing script: sql/indexing/02_advanced_indexing.sql"
            )
        
        if report['config_issues']:
            report['recommendations'].append(
                "Update PostgreSQL configuration: config/postgres/postgresql.conf"
            )
    
    def save_report(self) -> None:
        """Save optimization report"""
        report_file = f'optimization_report_{datetime.datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
        
        with open(report_file, 'w') as f:
            json.dump(self.optimization_report, f, indent=2)
        
        logger.info(f"\n✓ Optimization report saved to: {report_file}")
    
    def generate_apply_script(self) -> None:
        """Generate SQL script to apply missing optimizations"""
        script_lines = [
            "-- Auriel AI Phase 1 PostgreSQL Optimizations",
            f"-- Generated on {datetime.datetime.now()}",
            "-- This script applies missing optimizations",
            "",
            "BEGIN;",
            ""
        ]
        
        # Add missing extensions
        if self.optimization_report['missing_extensions']:
            script_lines.append("-- Install missing extensions")
            for ext in self.optimization_report['missing_extensions']:
                script_lines.append(f'CREATE EXTENSION IF NOT EXISTS "{ext}";')
            script_lines.append("")
        
        # Add note about other optimizations
        if self.optimization_report['unpartitioned_tables']:
            script_lines.extend([
                "-- Note: Table partitioning requires running:",
                "-- psql -f sql/partitioning/01_time_series_partitioning.sql",
                ""
            ])
        
        if self.optimization_report['missing_indexes']:
            script_lines.extend([
                "-- Note: Advanced indexing requires running:",
                "-- psql -f sql/indexing/02_advanced_indexing.sql",
                ""
            ])
        
        script_lines.append("COMMIT;")
        
        script_file = 'apply_missing_optimizations.sql'
        with open(script_file, 'w') as f:
            f.write('\n'.join(script_lines))
        
        logger.info(f"✓ Generated optimization script: {script_file}")
    
    def run(self) -> None:
        """Run all optimization checks"""
        logger.info("=== Auriel AI Phase 1 PostgreSQL Optimization Check ===")
        logger.info(f"Database: {self.db_config['database']} on {self.db_config['host']}:{self.db_config['port']}")
        
        conn = self.connect()
        
        try:
            # Run all checks
            self.check_extensions(conn)
            self.check_partitioning(conn)
            self.check_indexes(conn)
            self.check_postgres_config(conn)
            self.check_fulltext_search(conn)
            
            # Generate recommendations
            self.generate_recommendations()
            
            # Save reports and scripts
            self.save_report()
            self.generate_apply_script()
            
            # Print summary
            self.print_summary()
            
        finally:
            conn.close()
    
    def print_summary(self) -> None:
        """Print optimization summary"""
        report = self.optimization_report
        
        logger.info("\n=== Optimization Summary ===")
        
        total_issues = (
            len(report['missing_extensions']) +
            len(report['unpartitioned_tables']) +
            len(report['missing_indexes']) +
            len(report['config_issues'])
        )
        
        if total_issues == 0:
            logger.info("✓ All Phase 1 optimizations are already applied!")
        else:
            logger.warning(f"⚠ Found {total_issues} optimization opportunities:")
            
            if report['missing_extensions']:
                logger.warning(f"  - Missing extensions: {len(report['missing_extensions'])}")
            
            if report['unpartitioned_tables']:
                logger.warning(f"  - Unpartitioned tables: {len(report['unpartitioned_tables'])}")
            
            if report['missing_indexes']:
                logger.warning(f"  - Missing indexes: {len(report['missing_indexes'])}")
            
            if report['config_issues']:
                logger.warning(f"  - Configuration issues: {len(report['config_issues'])}")
        
        if report['recommendations']:
            logger.info("\n=== Recommendations ===")
            for i, rec in enumerate(report['recommendations'], 1):
                logger.info(f"{i}. {rec}")


def main():
    """Main execution"""
    checker = PostgresOptimizationChecker()
    
    try:
        checker.run()
    except KeyboardInterrupt:
        logger.info("\n✗ Check interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"\n✗ Error during optimization check: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()