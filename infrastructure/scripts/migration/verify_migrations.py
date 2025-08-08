#!/usr/bin/env python3
"""
Migration Verification Script for Auriel AI MVP
Verifies that migrations have been applied correctly and database is in expected state
"""

import os
import sys
import json
import time
import argparse
import logging
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Any
import psycopg2
from psycopg2.extras import RealDictCursor
import yaml
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MigrationVerifier:
    def __init__(self, environment: str):
        self.environment = environment
        self.connection = None
        self.verification_results = {
            'database_connectivity': False,
            'migration_tracking': False,
            'schema_integrity': False,
            'constraints_valid': False,
            'indexes_present': False,
            'performance_acceptable': False,
            'data_integrity': False,
            'security_policies': False
        }
        self.issues = []
        self.warnings = []
        self.performance_metrics = {}
        
        # Load configuration
        self.config = self._load_environment_config()
        self._setup_database_connection()
    
    def _load_environment_config(self) -> Dict:
        """Load environment-specific configuration"""
        config_file = Path(f"config/environments/{self.environment}.yaml")
        if not config_file.exists():
            return {
                'database': {
                    'host': os.getenv('POSTGRES_HOST', 'localhost'),
                    'port': int(os.getenv('POSTGRES_PORT', '5432')),
                    'database': os.getenv('POSTGRES_DB', 'auriel_ai'),
                    'user': os.getenv('POSTGRES_USER', 'postgres'),
                    'password': os.getenv('POSTGRES_PASSWORD', ''),
                },
                'performance': {
                    'max_query_time_ms': 1000,
                    'max_connection_time_ms': 500,
                    'min_index_usage_ratio': 0.8,
                    'max_table_scan_ratio': 0.2
                }
            }
        
        with open(config_file, 'r') as f:
            return yaml.safe_load(f)
    
    def _setup_database_connection(self) -> None:
        """Set up database connection"""
        db_config = self.config['database']
        
        try:
            start_time = time.time()
            self.connection = psycopg2.connect(
                host=db_config['host'],
                port=db_config['port'],
                database=db_config['database'],
                user=db_config['user'],
                password=db_config['password'],
                cursor_factory=RealDictCursor,
                connect_timeout=10
            )
            
            connection_time = (time.time() - start_time) * 1000
            self.performance_metrics['connection_time_ms'] = connection_time
            
            self.verification_results['database_connectivity'] = True
            logger.info(f"Connected to {self.environment} database in {connection_time:.2f}ms")
            
        except psycopg2.Error as e:
            self.issues.append(f"Database connection failed: {e}")
            logger.error(f"Failed to connect to database: {e}")
    
    def verify_migration_tracking(self) -> bool:
        """Verify migration tracking system is working"""
        if not self.connection:
            return False
        
        try:
            with self.connection.cursor() as cursor:
                # Check if migration tracking table exists
                cursor.execute("""
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_schema = 'public' 
                        AND table_name = 'schema_migrations'
                    )
                """)
                
                if not cursor.fetchone()[0]:
                    self.issues.append("Migration tracking table 'schema_migrations' not found")
                    return False
                
                # Check table structure
                cursor.execute("""
                    SELECT column_name, data_type, is_nullable
                    FROM information_schema.columns
                    WHERE table_name = 'schema_migrations'
                    ORDER BY ordinal_position
                """)
                
                expected_columns = {
                    'id', 'migration_name', 'checksum', 'applied_at', 
                    'environment', 'rollback_sql', 'execution_time_ms', 'status'
                }
                
                actual_columns = {row['column_name'] for row in cursor.fetchall()}
                
                missing_columns = expected_columns - actual_columns
                if missing_columns:
                    self.issues.append(f"Migration tracking table missing columns: {missing_columns}")
                    return False
                
                # Check for recent migrations
                cursor.execute("""
                    SELECT COUNT(*) as migration_count,
                           MAX(applied_at) as last_migration
                    FROM schema_migrations
                    WHERE environment = %s AND status = 'applied'
                """, (self.environment,))
                
                result = cursor.fetchone()
                self.performance_metrics['total_migrations'] = result['migration_count']
                self.performance_metrics['last_migration'] = result['last_migration']
                
                logger.info(f"Found {result['migration_count']} applied migrations")
                self.verification_results['migration_tracking'] = True
                return True
                
        except psycopg2.Error as e:
            self.issues.append(f"Migration tracking verification failed: {e}")
            return False
    
    def verify_schema_integrity(self) -> bool:
        """Verify database schema integrity"""
        if not self.connection:
            return False
        
        try:
            with self.connection.cursor() as cursor:
                # Get expected tables from schema files
                expected_tables = self._get_expected_tables()
                
                # Get actual tables
                cursor.execute("""
                    SELECT table_name 
                    FROM information_schema.tables 
                    WHERE table_schema = 'public' 
                    AND table_type = 'BASE TABLE'
                """)
                
                actual_tables = {row['table_name'] for row in cursor.fetchall()}
                
                # Check for missing tables
                missing_tables = expected_tables - actual_tables
                if missing_tables:
                    self.issues.append(f"Missing tables: {missing_tables}")
                
                # Check for unexpected tables (could indicate incomplete cleanup)
                extra_tables = actual_tables - expected_tables - {'schema_migrations'}
                if extra_tables:
                    self.warnings.append(f"Unexpected tables found: {extra_tables}")
                
                # Verify critical tables exist
                critical_tables = {
                    'users', 'videos', 'video_analysis', 'patterns', 
                    'ml_models', 'performance_metrics', 'viral_predictions'
                }
                
                missing_critical = critical_tables - actual_tables
                if missing_critical:
                    self.issues.append(f"Critical tables missing: {missing_critical}")
                    return False
                
                # Check table structures for critical tables
                for table in critical_tables.intersection(actual_tables):
                    if not self._verify_table_structure(cursor, table):
                        return False
                
                self.performance_metrics['total_tables'] = len(actual_tables)
                self.verification_results['schema_integrity'] = len(missing_tables) == 0
                
                logger.info(f"Schema verification: {len(actual_tables)} tables found")
                return len(missing_tables) == 0
                
        except psycopg2.Error as e:
            self.issues.append(f"Schema integrity verification failed: {e}")
            return False
    
    def _get_expected_tables(self) -> set:
        """Get expected tables from schema files"""
        expected_tables = set()
        
        # Parse migration files for CREATE TABLE statements
        migration_dirs = ['migration', 'sql', 'supabase/migrations']
        
        for dir_path in migration_dirs:
            if not os.path.exists(dir_path):
                continue
                
            for sql_file in Path(dir_path).rglob('*.sql'):
                try:
                    content = sql_file.read_text(encoding='utf-8')
                    # Extract table names from CREATE TABLE statements
                    import re
                    pattern = r'CREATE TABLE (?:IF NOT EXISTS )?(\w+)'
                    matches = re.findall(pattern, content, re.IGNORECASE)
                    expected_tables.update(matches)
                except Exception as e:
                    logger.warning(f"Could not parse {sql_file}: {e}")
        
        return expected_tables
    
    def _verify_table_structure(self, cursor, table_name: str) -> bool:
        """Verify individual table structure"""
        try:
            # Check if table has primary key
            cursor.execute("""
                SELECT COUNT(*) as pk_count
                FROM information_schema.table_constraints
                WHERE table_name = %s 
                AND constraint_type = 'PRIMARY KEY'
                AND table_schema = 'public'
            """, (table_name,))
            
            if cursor.fetchone()['pk_count'] == 0:
                self.warnings.append(f"Table '{table_name}' has no primary key")
            
            # Check for proper indexing on foreign key columns
            cursor.execute("""
                SELECT kcu.column_name
                FROM information_schema.key_column_usage kcu
                JOIN information_schema.table_constraints tc 
                    ON kcu.constraint_name = tc.constraint_name
                WHERE tc.table_name = %s 
                AND tc.constraint_type = 'FOREIGN KEY'
                AND tc.table_schema = 'public'
            """, (table_name,))
            
            fk_columns = [row['column_name'] for row in cursor.fetchall()]
            
            for fk_column in fk_columns:
                cursor.execute("""
                    SELECT COUNT(*) as index_count
                    FROM pg_indexes
                    WHERE tablename = %s 
                    AND indexdef LIKE %s
                """, (table_name, f'%{fk_column}%'))
                
                if cursor.fetchone()['index_count'] == 0:
                    self.warnings.append(f"Foreign key column '{table_name}.{fk_column}' lacks index")
            
            return True
            
        except psycopg2.Error as e:
            self.issues.append(f"Table structure verification failed for {table_name}: {e}")
            return False
    
    def verify_constraints(self) -> bool:
        """Verify database constraints are valid"""
        if not self.connection:
            return False
        
        try:
            with self.connection.cursor() as cursor:
                # Check for invalid foreign keys
                cursor.execute("""
                    SELECT conname, conrelid::regclass as table_name, 
                           confrelid::regclass as referenced_table
                    FROM pg_constraint 
                    WHERE contype = 'f' AND NOT convalidated
                """)
                
                invalid_fks = cursor.fetchall()
                if invalid_fks:
                    for fk in invalid_fks:
                        self.issues.append(
                            f"Invalid foreign key '{fk['conname']}' on {fk['table_name']} "
                            f"referencing {fk['referenced_table']}"
                        )
                
                # Check for check constraints
                cursor.execute("""
                    SELECT COUNT(*) as check_count
                    FROM information_schema.check_constraints
                    WHERE constraint_schema = 'public'
                """)
                
                check_count = cursor.fetchone()['check_count']
                self.performance_metrics['check_constraints'] = check_count
                
                # Verify specific business logic constraints exist
                expected_constraints = {
                    'videos': ['video_duration_positive', 'video_status_valid'],
                    'video_analysis': ['confidence_score_range'],
                    'performance_metrics': ['score_range_valid']
                }
                
                missing_constraints = []
                for table, constraints in expected_constraints.items():
                    for constraint in constraints:
                        cursor.execute("""
                            SELECT COUNT(*) as exists
                            FROM information_schema.check_constraints
                            WHERE constraint_name = %s
                        """, (constraint,))
                        
                        if cursor.fetchone()['exists'] == 0:
                            missing_constraints.append(f"{table}.{constraint}")
                
                if missing_constraints:
                    self.warnings.append(f"Missing expected constraints: {missing_constraints}")
                
                self.verification_results['constraints_valid'] = len(invalid_fks) == 0
                logger.info(f"Constraint verification: {len(invalid_fks)} invalid constraints found")
                return len(invalid_fks) == 0
                
        except psycopg2.Error as e:
            self.issues.append(f"Constraint verification failed: {e}")
            return False
    
    def verify_indexes(self) -> bool:
        """Verify critical indexes are present and efficient"""
        if not self.connection:
            return False
        
        try:
            with self.connection.cursor() as cursor:
                # Get all indexes
                cursor.execute("""
                    SELECT schemaname, tablename, indexname, indexdef
                    FROM pg_indexes
                    WHERE schemaname = 'public'
                    ORDER BY tablename, indexname
                """)
                
                indexes = cursor.fetchall()
                self.performance_metrics['total_indexes'] = len(indexes)
                
                # Check for critical indexes
                critical_indexes = {
                    'videos': ['idx_videos_user_id', 'idx_videos_created_at', 'idx_videos_status'],
                    'video_analysis': ['idx_video_analysis_video_id', 'idx_video_analysis_created_at'],
                    'patterns': ['idx_patterns_type', 'idx_patterns_video_id'],
                    'performance_metrics': ['idx_performance_video_id', 'idx_performance_timestamp']
                }
                
                existing_indexes = {f"{idx['tablename']}_{idx['indexname']}" for idx in indexes}
                
                missing_indexes = []
                for table, required_indexes in critical_indexes.items():
                    for index in required_indexes:
                        # Check both exact match and partial match patterns
                        if not any(index in existing_idx for existing_idx in existing_indexes):
                            missing_indexes.append(f"{table}.{index}")
                
                if missing_indexes:
                    self.warnings.append(f"Missing recommended indexes: {missing_indexes}")
                
                # Check index usage statistics
                cursor.execute("""
                    SELECT schemaname, tablename, indexname, idx_scan, idx_tup_read, idx_tup_fetch
                    FROM pg_stat_user_indexes
                    WHERE schemaname = 'public'
                    AND idx_scan > 0
                    ORDER BY idx_scan DESC
                """)
                
                index_stats = cursor.fetchall()
                self.performance_metrics['active_indexes'] = len(index_stats)
                
                # Check for unused indexes (potential cleanup candidates)
                cursor.execute("""
                    SELECT schemaname, tablename, indexname
                    FROM pg_stat_user_indexes
                    WHERE schemaname = 'public'
                    AND idx_scan = 0
                    AND indexname NOT LIKE '%_pkey'
                """)
                
                unused_indexes = cursor.fetchall()
                if unused_indexes:
                    unused_list = [f"{idx['tablename']}.{idx['indexname']}" for idx in unused_indexes]
                    self.warnings.append(f"Unused indexes found: {unused_list}")
                
                self.verification_results['indexes_present'] = len(missing_indexes) == 0
                logger.info(f"Index verification: {len(indexes)} total, {len(missing_indexes)} missing")
                return True
                
        except psycopg2.Error as e:
            self.issues.append(f"Index verification failed: {e}")
            return False
    
    def verify_performance(self, baseline_file: Optional[str] = None) -> bool:
        """Verify database performance meets requirements"""
        if not self.connection:
            return False
        
        try:
            with self.connection.cursor() as cursor:
                performance_tests = []
                
                # Test 1: Simple SELECT performance
                start_time = time.time()
                cursor.execute("SELECT COUNT(*) FROM videos")
                video_count = cursor.fetchone()[0]
                select_time = (time.time() - start_time) * 1000
                
                performance_tests.append({
                    'test': 'simple_select',
                    'duration_ms': select_time,
                    'result': video_count
                })
                
                # Test 2: JOIN performance
                start_time = time.time()
                cursor.execute("""
                    SELECT COUNT(*)
                    FROM videos v
                    JOIN video_analysis va ON v.id = va.video_id
                    WHERE v.created_at >= NOW() - INTERVAL '7 days'
                """)
                join_result = cursor.fetchone()[0]
                join_time = (time.time() - start_time) * 1000
                
                performance_tests.append({
                    'test': 'join_query',
                    'duration_ms': join_time,
                    'result': join_result
                })
                
                # Test 3: Aggregation performance
                start_time = time.time()
                cursor.execute("""
                    SELECT pattern_type, COUNT(*), AVG(confidence_score)
                    FROM patterns
                    WHERE created_at >= NOW() - INTERVAL '30 days'
                    GROUP BY pattern_type
                """)
                agg_results = cursor.fetchall()
                agg_time = (time.time() - start_time) * 1000
                
                performance_tests.append({
                    'test': 'aggregation_query',
                    'duration_ms': agg_time,
                    'result': len(agg_results)
                })
                
                # Test 4: Full-text search performance (if available)
                try:
                    start_time = time.time()
                    cursor.execute("""
                        SELECT COUNT(*)
                        FROM videos
                        WHERE to_tsvector('english', title || ' ' || description) 
                              @@ to_tsquery('english', 'video')
                    """)
                    fts_result = cursor.fetchone()[0]
                    fts_time = (time.time() - start_time) * 1000
                    
                    performance_tests.append({
                        'test': 'fulltext_search',
                        'duration_ms': fts_time,
                        'result': fts_result
                    })
                except psycopg2.Error:
                    # Full-text search might not be set up
                    pass
                
                # Evaluate performance against thresholds
                max_query_time = self.config['performance']['max_query_time_ms']
                performance_issues = []
                
                for test in performance_tests:
                    if test['duration_ms'] > max_query_time:
                        performance_issues.append(
                            f"{test['test']} took {test['duration_ms']:.2f}ms "
                            f"(threshold: {max_query_time}ms)"
                        )
                
                self.performance_metrics['query_tests'] = performance_tests
                
                # Compare with baseline if provided
                if baseline_file and os.path.exists(baseline_file):
                    with open(baseline_file, 'r') as f:
                        baseline = json.load(f)
                    
                    self._compare_with_baseline(performance_tests, baseline)
                
                if performance_issues:
                    self.warnings.extend(performance_issues)
                
                # Check database statistics
                cursor.execute("""
                    SELECT 
                        sum(seq_scan) as total_seq_scans,
                        sum(seq_tup_read) as total_seq_reads,
                        sum(idx_scan) as total_idx_scans,
                        sum(idx_tup_fetch) as total_idx_reads
                    FROM pg_stat_user_tables
                """)
                
                stats = cursor.fetchone()
                if stats['total_seq_scans'] and stats['total_idx_scans']:
                    seq_scan_ratio = stats['total_seq_scans'] / (stats['total_seq_scans'] + stats['total_idx_scans'])
                    
                    max_seq_scan_ratio = self.config['performance']['max_table_scan_ratio']
                    if seq_scan_ratio > max_seq_scan_ratio:
                        self.warnings.append(
                            f"High sequential scan ratio: {seq_scan_ratio:.2%} "
                            f"(threshold: {max_seq_scan_ratio:.2%})"
                        )
                
                self.verification_results['performance_acceptable'] = len(performance_issues) == 0
                logger.info(f"Performance verification: {len(performance_issues)} issues found")
                return len(performance_issues) == 0
                
        except psycopg2.Error as e:
            self.issues.append(f"Performance verification failed: {e}")
            return False
    
    def _compare_with_baseline(self, current_tests: List[Dict], baseline: Dict) -> None:
        """Compare current performance with baseline"""
        baseline_tests = baseline.get('query_tests', [])
        baseline_by_test = {test['test']: test for test in baseline_tests}
        
        for test in current_tests:
            test_name = test['test']
            if test_name in baseline_by_test:
                baseline_time = baseline_by_test[test_name]['duration_ms']
                current_time = test['duration_ms']
                
                # Flag if performance degraded by more than 50%
                if current_time > baseline_time * 1.5:
                    self.warnings.append(
                        f"Performance regression in {test_name}: "
                        f"{current_time:.2f}ms vs baseline {baseline_time:.2f}ms"
                    )
    
    def verify_security_policies(self) -> bool:
        """Verify Row Level Security and other security policies"""
        if not self.connection:
            return False
        
        try:
            with self.connection.cursor() as cursor:
                # Check RLS is enabled on critical tables
                cursor.execute("""
                    SELECT schemaname, tablename, rowsecurity
                    FROM pg_tables
                    WHERE schemaname = 'public'
                    AND tablename IN ('users', 'videos', 'video_analysis', 'patterns')
                """)
                
                rls_status = cursor.fetchall()
                tables_without_rls = [
                    row['tablename'] for row in rls_status 
                    if not row['rowsecurity']
                ]
                
                if tables_without_rls:
                    self.warnings.append(f"Tables without RLS: {tables_without_rls}")
                
                # Check for RLS policies
                cursor.execute("""
                    SELECT schemaname, tablename, policyname, cmd, qual
                    FROM pg_policies
                    WHERE schemaname = 'public'
                """)
                
                policies = cursor.fetchall()
                self.performance_metrics['rls_policies'] = len(policies)
                
                # Verify critical policies exist
                expected_policies = {
                    'users': ['users_select_own', 'users_insert_own'],
                    'videos': ['videos_select_owner', 'videos_insert_owner'],
                }
                
                existing_policies = {f"{p['tablename']}_{p['policyname']}" for p in policies}
                
                missing_policies = []
                for table, required_policies in expected_policies.items():
                    for policy in required_policies:
                        if f"{table}_{policy}" not in existing_policies:
                            missing_policies.append(f"{table}.{policy}")
                
                if missing_policies:
                    self.warnings.append(f"Missing RLS policies: {missing_policies}")
                
                self.verification_results['security_policies'] = len(tables_without_rls) == 0
                logger.info(f"Security verification: {len(policies)} RLS policies found")
                return True
                
        except psycopg2.Error as e:
            self.issues.append(f"Security verification failed: {e}")
            return False
    
    def verify_data_integrity(self) -> bool:
        """Verify data integrity with sample checks"""
        if not self.connection:
            return False
        
        try:
            with self.connection.cursor() as cursor:
                integrity_issues = []
                
                # Check for orphaned records
                cursor.execute("""
                    SELECT COUNT(*) as orphaned_analysis
                    FROM video_analysis va
                    LEFT JOIN videos v ON va.video_id = v.id
                    WHERE v.id IS NULL
                """)
                
                orphaned_analysis = cursor.fetchone()['orphaned_analysis']
                if orphaned_analysis > 0:
                    integrity_issues.append(f"{orphaned_analysis} orphaned video_analysis records")
                
                # Check for invalid enum values (example)
                cursor.execute("""
                    SELECT COUNT(*) as invalid_status
                    FROM videos
                    WHERE status NOT IN ('uploaded', 'processing', 'completed', 'failed')
                """)
                
                invalid_status = cursor.fetchone()['invalid_status']
                if invalid_status > 0:
                    integrity_issues.append(f"{invalid_status} videos with invalid status")
                
                # Check for negative or invalid numeric values
                cursor.execute("""
                    SELECT COUNT(*) as invalid_duration
                    FROM videos
                    WHERE duration_seconds < 0 OR duration_seconds > 86400
                """)
                
                invalid_duration = cursor.fetchone()['invalid_duration']
                if invalid_duration > 0:
                    integrity_issues.append(f"{invalid_duration} videos with invalid duration")
                
                # Check for future timestamps
                cursor.execute("""
                    SELECT COUNT(*) as future_timestamps
                    FROM videos
                    WHERE created_at > NOW() + INTERVAL '1 hour'
                """)
                
                future_timestamps = cursor.fetchone()['future_timestamps']
                if future_timestamps > 0:
                    integrity_issues.append(f"{future_timestamps} records with future timestamps")
                
                if integrity_issues:
                    self.warnings.extend(integrity_issues)
                
                self.verification_results['data_integrity'] = len(integrity_issues) == 0
                logger.info(f"Data integrity verification: {len(integrity_issues)} issues found")
                return len(integrity_issues) == 0
                
        except psycopg2.Error as e:
            self.issues.append(f"Data integrity verification failed: {e}")
            return False
    
    def run_verification(self, 
                        check_constraints: bool = True,
                        check_indexes: bool = True, 
                        check_performance: bool = True,
                        performance_baseline_file: Optional[str] = None) -> Dict:
        """Run complete migration verification"""
        
        logger.info(f"Starting migration verification for {self.environment}")
        
        # Core verifications
        if self.connection:
            self.verify_migration_tracking()
            self.verify_schema_integrity()
            
            if check_constraints:
                self.verify_constraints()
            
            if check_indexes:
                self.verify_indexes()
            
            if check_performance:
                self.verify_performance(performance_baseline_file)
            
            self.verify_security_policies()
            self.verify_data_integrity()
        
        # Generate report
        return self._generate_verification_report()
    
    def _generate_verification_report(self) -> Dict:
        """Generate comprehensive verification report"""
        
        # Calculate overall success
        passed_checks = sum(1 for result in self.verification_results.values() if result)
        total_checks = len(self.verification_results)
        success_rate = passed_checks / total_checks if total_checks > 0 else 0
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'environment': self.environment,
            'verification_results': self.verification_results,
            'success_rate': success_rate,
            'overall_status': 'PASSED' if success_rate == 1.0 and not self.issues else 'FAILED',
            'issues': self.issues,
            'warnings': self.warnings,
            'performance_metrics': self.performance_metrics,
            'summary': {
                'total_checks': total_checks,
                'passed_checks': passed_checks,
                'failed_checks': total_checks - passed_checks,
                'issues_count': len(self.issues),
                'warnings_count': len(self.warnings)
            }
        }
        
        return report
    
    def cleanup(self) -> None:
        """Cleanup resources"""
        if self.connection:
            self.connection.close()

def main():
    parser = argparse.ArgumentParser(description='Verify database migrations')
    parser.add_argument('--environment', required=True, choices=['staging', 'production'], help='Target environment')
    parser.add_argument('--check-constraints', action='store_true', default=True, help='Check database constraints')
    parser.add_argument('--check-indexes', action='store_true', default=True, help='Check database indexes')
    parser.add_argument('--check-performance', action='store_true', default=True, help='Check performance metrics')
    parser.add_argument('--performance-baseline-file', help='Performance baseline file for comparison')
    parser.add_argument('--output-file', help='Output file for verification report')
    
    args = parser.parse_args()
    
    verifier = MigrationVerifier(args.environment)
    
    try:
        report = verifier.run_verification(
            check_constraints=args.check_constraints,
            check_indexes=args.check_indexes,
            check_performance=args.check_performance,
            performance_baseline_file=args.performance_baseline_file
        )
        
        # Output report
        report_json = json.dumps(report, indent=2, default=str)
        
        if args.output_file:
            with open(args.output_file, 'w') as f:
                f.write(report_json)
        else:
            print(report_json)
        
        # Set GitHub Actions outputs if running in CI
        if os.getenv('GITHUB_ACTIONS'):
            print(f"::set-output name=verification-status::{report['overall_status']}")
            print(f"::set-output name=success-rate::{report['success_rate']:.2%}")
            print(f"::set-output name=issues-count::{len(report['issues'])}")
            
            # Add annotations for issues
            for issue in report['issues']:
                print(f"::error::{issue}")
            
            for warning in report['warnings']:
                print(f"::warning::{warning}")
        
        logger.info(f"Verification completed: {report['overall_status']}")
        logger.info(f"Success rate: {report['success_rate']:.2%}")
        
        sys.exit(0 if report['overall_status'] == 'PASSED' else 1)
        
    except Exception as e:
        logger.error(f"Verification failed with error: {e}")
        sys.exit(1)
    finally:
        verifier.cleanup()

if __name__ == '__main__':
    main()