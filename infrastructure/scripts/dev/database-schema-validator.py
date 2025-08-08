#!/usr/bin/env python3
"""
Database Schema Validator for Terminal 5
========================================

Validates database schema structure for Auriel AI operations.
Ensures data integrity, proper indexing, and optimal performance.

Key functions:
- Schema structure validation
- Index optimization verification
- Data integrity constraints
- Performance-related schema checks
- Migration status validation
"""

import os
import sys
import json
import logging
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
from datetime import datetime

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

try:
    from backend.core.database.postgres_config import PostgreSQLConfig
except ImportError:
    PostgreSQLConfig = None

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger('Database-Schema-Validator')

class DatabaseSchemaValidator:
    """Database schema validation and optimization checker"""
    
    def __init__(self):
        self.db_config = None
        self.validation_results = {
            'timestamp': datetime.now().isoformat(),
            'schema_valid': False,
            'tables_validated': 0,
            'indexes_validated': 0,
            'constraints_validated': 0,
            'issues_found': [],
            'recommendations': [],
            'performance_score': 0
        }
        
        # Expected schema structure for Auriel AI
        self.expected_schema = {
            'video_projects': {
                'columns': {
                    'id': {'type': 'uuid', 'nullable': False, 'primary_key': True},
                    'name': {'type': 'varchar', 'nullable': False, 'max_length': 255},
                    'description': {'type': 'text', 'nullable': True},
                    'user_id': {'type': 'uuid', 'nullable': True},
                    'metadata': {'type': 'jsonb', 'nullable': True},
                    'created_at': {'type': 'timestamp', 'nullable': False, 'default': 'CURRENT_TIMESTAMP'},
                    'updated_at': {'type': 'timestamp', 'nullable': False, 'default': 'CURRENT_TIMESTAMP'}
                },
                'indexes': [
                    {'name': 'idx_video_projects_user_id', 'columns': ['user_id']},
                    {'name': 'idx_video_projects_created_at', 'columns': ['created_at']},
                    {'name': 'idx_video_projects_name', 'columns': ['name']}
                ],
                'foreign_keys': []
            },
            'video_clips': {
                'columns': {
                    'id': {'type': 'uuid', 'nullable': False, 'primary_key': True},
                    'project_id': {'type': 'uuid', 'nullable': False},
                    'name': {'type': 'varchar', 'nullable': False, 'max_length': 255},
                    'file_path': {'type': 'varchar', 'nullable': False, 'max_length': 500},
                    'file_size': {'type': 'bigint', 'nullable': True},
                    'duration': {'type': 'numeric', 'nullable': True, 'precision': 10, 'scale': 3},
                    'resolution': {'type': 'varchar', 'nullable': True, 'max_length': 20},
                    'fps': {'type': 'numeric', 'nullable': True, 'precision': 5, 'scale': 2},
                    'format': {'type': 'varchar', 'nullable': True, 'max_length': 10},
                    'metadata': {'type': 'jsonb', 'nullable': True},
                    'created_at': {'type': 'timestamp', 'nullable': False, 'default': 'CURRENT_TIMESTAMP'}
                },
                'indexes': [
                    {'name': 'idx_video_clips_project_id', 'columns': ['project_id']},
                    {'name': 'idx_video_clips_created_at', 'columns': ['created_at']},
                    {'name': 'idx_video_clips_duration', 'columns': ['duration']},
                    {'name': 'idx_video_clips_metadata_gin', 'columns': ['metadata'], 'type': 'gin'}
                ],
                'foreign_keys': [
                    {'name': 'fk_video_clips_project_id', 'column': 'project_id', 'references': 'video_projects(id)'}
                ]
            },
            'ai_analysis_results': {
                'columns': {
                    'id': {'type': 'uuid', 'nullable': False, 'primary_key': True},
                    'clip_id': {'type': 'uuid', 'nullable': False},
                    'analysis_type': {'type': 'varchar', 'nullable': False, 'max_length': 100},
                    'analysis_data': {'type': 'jsonb', 'nullable': False},
                    'confidence_score': {'type': 'numeric', 'nullable': True, 'precision': 5, 'scale': 4},
                    'ai_system_version': {'type': 'varchar', 'nullable': True, 'max_length': 50},
                    'created_at': {'type': 'timestamp', 'nullable': False, 'default': 'CURRENT_TIMESTAMP'}
                },
                'indexes': [
                    {'name': 'idx_ai_analysis_clip_id', 'columns': ['clip_id']},
                    {'name': 'idx_ai_analysis_type', 'columns': ['analysis_type']},
                    {'name': 'idx_ai_analysis_confidence', 'columns': ['confidence_score']},
                    {'name': 'idx_ai_analysis_data_gin', 'columns': ['analysis_data'], 'type': 'gin'}
                ],
                'foreign_keys': [
                    {'name': 'fk_ai_analysis_clip_id', 'column': 'clip_id', 'references': 'video_clips(id)'}
                ]
            },
            'viral_predictions': {
                'columns': {
                    'id': {'type': 'uuid', 'nullable': False, 'primary_key': True},
                    'clip_id': {'type': 'uuid', 'nullable': False},
                    'platform': {'type': 'varchar', 'nullable': False, 'max_length': 50},
                    'viral_score': {'type': 'numeric', 'nullable': False, 'precision': 5, 'scale': 4},
                    'predicted_views': {'type': 'bigint', 'nullable': True},
                    'predicted_engagement_rate': {'type': 'numeric', 'nullable': True, 'precision': 5, 'scale': 4},
                    'factors': {'type': 'jsonb', 'nullable': True},
                    'created_at': {'type': 'timestamp', 'nullable': False, 'default': 'CURRENT_TIMESTAMP'}
                },
                'indexes': [
                    {'name': 'idx_viral_predictions_clip_id', 'columns': ['clip_id']},
                    {'name': 'idx_viral_predictions_platform', 'columns': ['platform']},
                    {'name': 'idx_viral_predictions_score', 'columns': ['viral_score']},
                    {'name': 'idx_viral_predictions_composite', 'columns': ['clip_id', 'platform'], 'unique': True}
                ],
                'foreign_keys': [
                    {'name': 'fk_viral_predictions_clip_id', 'column': 'clip_id', 'references': 'video_clips(id)'}
                ]
            },
            'processing_jobs': {
                'columns': {
                    'id': {'type': 'uuid', 'nullable': False, 'primary_key': True},
                    'job_type': {'type': 'varchar', 'nullable': False, 'max_length': 100},
                    'status': {'type': 'varchar', 'nullable': False, 'max_length': 20, 'default': "'pending'"},
                    'input_data': {'type': 'jsonb', 'nullable': False},
                    'output_data': {'type': 'jsonb', 'nullable': True},
                    'progress_percent': {'type': 'integer', 'nullable': True, 'default': '0'},
                    'error_message': {'type': 'text', 'nullable': True},
                    'created_at': {'type': 'timestamp', 'nullable': False, 'default': 'CURRENT_TIMESTAMP'},
                    'started_at': {'type': 'timestamp', 'nullable': True},
                    'completed_at': {'type': 'timestamp', 'nullable': True}
                },
                'indexes': [
                    {'name': 'idx_processing_jobs_status', 'columns': ['status']},
                    {'name': 'idx_processing_jobs_type', 'columns': ['job_type']},
                    {'name': 'idx_processing_jobs_created_at', 'columns': ['created_at']},
                    {'name': 'idx_processing_jobs_composite', 'columns': ['status', 'job_type']}
                ],
                'foreign_keys': []
            },
            'platform_configs': {
                'columns': {
                    'id': {'type': 'uuid', 'nullable': False, 'primary_key': True},
                    'platform': {'type': 'varchar', 'nullable': False, 'max_length': 50},
                    'config': {'type': 'jsonb', 'nullable': False},
                    'active': {'type': 'boolean', 'nullable': False, 'default': 'true'},
                    'created_at': {'type': 'timestamp', 'nullable': False, 'default': 'CURRENT_TIMESTAMP'},
                    'updated_at': {'type': 'timestamp', 'nullable': False, 'default': 'CURRENT_TIMESTAMP'}
                },
                'indexes': [
                    {'name': 'idx_platform_configs_platform', 'columns': ['platform'], 'unique': True},
                    {'name': 'idx_platform_configs_active', 'columns': ['active']},
                    {'name': 'idx_platform_configs_config_gin', 'columns': ['config'], 'type': 'gin'}
                ],
                'foreign_keys': []
            }
        }
    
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
    
    def get_existing_schema(self) -> Dict[str, Any]:
        """Get existing database schema information"""
        try:
            schema_info = {}
            
            with self.db_config.get_cursor(commit=False) as cursor:
                # Get all tables in public schema
                cursor.execute("""
                    SELECT table_name
                    FROM information_schema.tables
                    WHERE table_schema = 'public'
                    AND table_type = 'BASE TABLE'
                    ORDER BY table_name
                """)
                
                tables = [row[0] for row in cursor.fetchall()]
                
                for table_name in tables:
                    table_info = self.get_table_schema(table_name)
                    if table_info:
                        schema_info[table_name] = table_info
            
            return schema_info
            
        except Exception as e:
            logger.error(f"Failed to get existing schema: {e}")
            return {}
    
    def get_table_schema(self, table_name: str) -> Dict[str, Any]:
        """Get detailed schema information for a specific table"""
        try:
            table_info = {
                'columns': {},
                'indexes': [],
                'foreign_keys': [],
                'constraints': []
            }
            
            with self.db_config.get_cursor(commit=False) as cursor:
                # Get column information
                cursor.execute("""
                    SELECT 
                        column_name,
                        data_type,
                        is_nullable,
                        column_default,
                        character_maximum_length,
                        numeric_precision,
                        numeric_scale
                    FROM information_schema.columns
                    WHERE table_schema = 'public'
                    AND table_name = %s
                    ORDER BY ordinal_position
                """, (table_name,))
                
                for row in cursor.fetchall():
                    column_name, data_type, is_nullable, column_default, max_length, precision, scale = row
                    
                    column_info = {
                        'type': data_type,
                        'nullable': is_nullable == 'YES',
                        'default': column_default
                    }
                    
                    if max_length:
                        column_info['max_length'] = max_length
                    if precision:
                        column_info['precision'] = precision
                    if scale:
                        column_info['scale'] = scale
                    
                    table_info['columns'][column_name] = column_info
                
                # Get primary key information
                cursor.execute("""
                    SELECT column_name
                    FROM information_schema.key_column_usage kcu
                    JOIN information_schema.table_constraints tc
                        ON kcu.constraint_name = tc.constraint_name
                    WHERE tc.table_schema = 'public'
                    AND tc.table_name = %s
                    AND tc.constraint_type = 'PRIMARY KEY'
                """, (table_name,))
                
                primary_key_columns = [row[0] for row in cursor.fetchall()]
                for col_name in primary_key_columns:
                    if col_name in table_info['columns']:
                        table_info['columns'][col_name]['primary_key'] = True
                
                # Get index information
                cursor.execute("""
                    SELECT 
                        i.indexname,
                        array_agg(a.attname ORDER BY a.attnum) as columns,
                        i.indexdef
                    FROM pg_indexes i
                    JOIN pg_class c ON c.relname = i.indexname
                    JOIN pg_index idx ON idx.indexrelid = c.oid
                    JOIN pg_attribute a ON a.attrelid = idx.indrelid AND a.attnum = ANY(idx.indkey)
                    WHERE i.schemaname = 'public'
                    AND i.tablename = %s
                    GROUP BY i.indexname, i.indexdef
                    ORDER BY i.indexname
                """, (table_name,))
                
                for row in cursor.fetchall():
                    index_name, columns, index_def = row
                    
                    index_info = {
                        'name': index_name,
                        'columns': columns,
                        'definition': index_def,
                        'unique': 'UNIQUE' in index_def.upper(),
                        'type': 'btree'  # default
                    }
                    
                    if 'gin' in index_def.lower():
                        index_info['type'] = 'gin'
                    elif 'gist' in index_def.lower():
                        index_info['type'] = 'gist'
                    elif 'hash' in index_def.lower():
                        index_info['type'] = 'hash'
                    
                    table_info['indexes'].append(index_info)
                
                # Get foreign key information
                cursor.execute("""
                    SELECT 
                        kcu.column_name,
                        tc.constraint_name,
                        ccu.table_name AS foreign_table_name,
                        ccu.column_name AS foreign_column_name
                    FROM information_schema.table_constraints AS tc
                    JOIN information_schema.key_column_usage AS kcu
                        ON tc.constraint_name = kcu.constraint_name
                    JOIN information_schema.constraint_column_usage AS ccu
                        ON ccu.constraint_name = tc.constraint_name
                    WHERE tc.constraint_type = 'FOREIGN KEY'
                    AND tc.table_schema = 'public'
                    AND tc.table_name = %s
                """, (table_name,))
                
                for row in cursor.fetchall():
                    column_name, constraint_name, foreign_table, foreign_column = row
                    
                    fk_info = {
                        'name': constraint_name,
                        'column': column_name,
                        'references': f"{foreign_table}({foreign_column})"
                    }
                    
                    table_info['foreign_keys'].append(fk_info)
            
            return table_info
            
        except Exception as e:
            logger.error(f"Failed to get table schema for {table_name}: {e}")
            return {}
    
    def validate_table_structure(self, table_name: str, expected_schema: Dict[str, Any], actual_schema: Dict[str, Any]) -> List[str]:
        """Validate table structure against expected schema"""
        issues = []
        
        if table_name not in actual_schema:
            issues.append(f"Table '{table_name}' does not exist")
            return issues
        
        actual_table = actual_schema[table_name]
        expected_table = expected_schema[table_name]
        
        # Validate columns
        expected_columns = expected_table.get('columns', {})
        actual_columns = actual_table.get('columns', {})
        
        for col_name, col_spec in expected_columns.items():
            if col_name not in actual_columns:
                issues.append(f"Table '{table_name}': Missing column '{col_name}'")
                continue
            
            actual_col = actual_columns[col_name]
            
            # Check data type (with some flexibility for PostgreSQL type variations)
            expected_type = col_spec['type'].lower()
            actual_type = actual_col['type'].lower()
            
            if not self._types_compatible(expected_type, actual_type):
                issues.append(f"Table '{table_name}', column '{col_name}': Type mismatch - expected {expected_type}, got {actual_type}")
            
            # Check nullable constraint
            if col_spec.get('nullable', True) != actual_col['nullable']:
                nullable_str = "nullable" if col_spec.get('nullable', True) else "not nullable"
                actual_nullable_str = "nullable" if actual_col['nullable'] else "not nullable"
                issues.append(f"Table '{table_name}', column '{col_name}': Nullability mismatch - expected {nullable_str}, got {actual_nullable_str}")
            
            # Check primary key
            if col_spec.get('primary_key', False) and not actual_col.get('primary_key', False):
                issues.append(f"Table '{table_name}', column '{col_name}': Should be primary key")
        
        # Check for unexpected columns
        for col_name in actual_columns:
            if col_name not in expected_columns:
                logger.info(f"Table '{table_name}': Unexpected column '{col_name}' (not in expected schema)")
        
        return issues
    
    def validate_indexes(self, table_name: str, expected_schema: Dict[str, Any], actual_schema: Dict[str, Any]) -> List[str]:
        """Validate table indexes"""
        issues = []
        
        if table_name not in actual_schema:
            return issues
        
        expected_indexes = expected_schema[table_name].get('indexes', [])
        actual_indexes = actual_schema[table_name].get('indexes', [])
        
        # Create lookup for actual indexes by columns
        actual_index_lookup = {}
        for idx in actual_indexes:
            columns_key = tuple(sorted(idx['columns']))
            actual_index_lookup[columns_key] = idx
        
        # Check for missing indexes
        for expected_idx in expected_indexes:
            expected_columns = tuple(sorted(expected_idx['columns']))
            
            if expected_columns not in actual_index_lookup:
                issues.append(f"Table '{table_name}': Missing index on columns {expected_idx['columns']}")
            else:
                actual_idx = actual_index_lookup[expected_columns]
                
                # Check index type
                expected_type = expected_idx.get('type', 'btree')
                actual_type = actual_idx.get('type', 'btree')
                
                if expected_type != actual_type:
                    issues.append(f"Table '{table_name}': Index type mismatch on {expected_idx['columns']} - expected {expected_type}, got {actual_type}")
                
                # Check uniqueness
                expected_unique = expected_idx.get('unique', False)
                actual_unique = actual_idx.get('unique', False)
                
                if expected_unique != actual_unique:
                    unique_str = "unique" if expected_unique else "non-unique"
                    actual_unique_str = "unique" if actual_unique else "non-unique"
                    issues.append(f"Table '{table_name}': Index uniqueness mismatch on {expected_idx['columns']} - expected {unique_str}, got {actual_unique_str}")
        
        return issues
    
    def validate_foreign_keys(self, table_name: str, expected_schema: Dict[str, Any], actual_schema: Dict[str, Any]) -> List[str]:
        """Validate foreign key constraints"""
        issues = []
        
        if table_name not in actual_schema:
            return issues
        
        expected_fks = expected_schema[table_name].get('foreign_keys', [])
        actual_fks = actual_schema[table_name].get('foreign_keys', [])
        
        # Create lookup for actual foreign keys
        actual_fk_lookup = {fk['column']: fk for fk in actual_fks}
        
        for expected_fk in expected_fks:
            column = expected_fk['column']
            
            if column not in actual_fk_lookup:
                issues.append(f"Table '{table_name}': Missing foreign key constraint on column '{column}'")
            else:
                actual_fk = actual_fk_lookup[column]
                
                if expected_fk['references'] != actual_fk['references']:
                    issues.append(f"Table '{table_name}': Foreign key reference mismatch on '{column}' - expected {expected_fk['references']}, got {actual_fk['references']}")
        
        return issues
    
    def _types_compatible(self, expected_type: str, actual_type: str) -> bool:
        """Check if database types are compatible"""
        # Normalize type names
        type_mappings = {
            'varchar': ['character varying', 'text'],
            'text': ['character varying', 'varchar'],
            'integer': ['int', 'int4'],
            'bigint': ['int8'],
            'numeric': ['decimal'],
            'timestamp': ['timestamp without time zone'],
            'boolean': ['bool'],
            'uuid': ['uuid']
        }
        
        if expected_type == actual_type:
            return True
        
        # Check mappings
        compatible_types = type_mappings.get(expected_type, [])
        return actual_type in compatible_types
    
    def check_performance_optimizations(self, actual_schema: Dict[str, Any]) -> List[str]:
        """Check for performance-related schema optimizations"""
        recommendations = []
        
        for table_name, table_info in actual_schema.items():
            indexes = table_info.get('indexes', [])
            columns = table_info.get('columns', {})
            
            # Check for JSONB GIN indexes
            jsonb_columns = [col for col, spec in columns.items() if spec['type'] == 'jsonb']
            gin_indexed_columns = [idx['columns'] for idx in indexes if idx.get('type') == 'gin']
            
            for jsonb_col in jsonb_columns:
                if not any(jsonb_col in idx_cols for idx_cols in gin_indexed_columns):
                    recommendations.append(f"Consider adding GIN index on JSONB column '{table_name}.{jsonb_col}' for better query performance")
            
            # Check for missing indexes on foreign key columns
            fk_columns = [fk['column'] for fk in table_info.get('foreign_keys', [])]
            indexed_columns = set()
            for idx in indexes:
                indexed_columns.update(idx['columns'])
            
            for fk_col in fk_columns:
                if fk_col not in indexed_columns:
                    recommendations.append(f"Consider adding index on foreign key column '{table_name}.{fk_col}'")
            
            # Check for tables with many rows but few indexes
            if len(indexes) < 2 and table_name in ['video_clips', 'ai_analysis_results']:
                recommendations.append(f"Table '{table_name}' may benefit from additional indexes for common query patterns")
        
        return recommendations
    
    def run_comprehensive_validation(self) -> Dict[str, Any]:
        """Run comprehensive schema validation"""
        logger.info("Running comprehensive database schema validation...")
        
        if not self.initialize_connection():
            self.validation_results['issues_found'].append("Failed to connect to database")
            return self.validation_results
        
        try:
            # Get existing schema
            actual_schema = self.get_existing_schema()
            
            all_issues = []
            tables_validated = 0
            indexes_validated = 0
            constraints_validated = 0
            
            # Validate each expected table
            for table_name, expected_table_schema in self.expected_schema.items():
                logger.info(f"Validating table: {table_name}")
                
                # Validate table structure
                table_issues = self.validate_table_structure(table_name, self.expected_schema, actual_schema)
                all_issues.extend(table_issues)
                
                if table_name in actual_schema:
                    tables_validated += 1
                    
                    # Validate indexes
                    index_issues = self.validate_indexes(table_name, self.expected_schema, actual_schema)
                    all_issues.extend(index_issues)
                    indexes_validated += len(expected_table_schema.get('indexes', []))
                    
                    # Validate foreign keys
                    fk_issues = self.validate_foreign_keys(table_name, self.expected_schema, actual_schema)
                    all_issues.extend(fk_issues)
                    constraints_validated += len(expected_table_schema.get('foreign_keys', []))
            
            # Check performance optimizations
            performance_recommendations = self.check_performance_optimizations(actual_schema)
            
            # Update validation results
            self.validation_results.update({
                'schema_valid': len(all_issues) == 0,
                'tables_validated': tables_validated,
                'indexes_validated': indexes_validated,
                'constraints_validated': constraints_validated,
                'issues_found': all_issues,
                'recommendations': performance_recommendations,
                'performance_score': max(0, 100 - (len(all_issues) * 10) - (len(performance_recommendations) * 2))
            })
            
            if all_issues:
                logger.warning(f"Found {len(all_issues)} schema issues")
                for issue in all_issues:
                    logger.warning(f"  • {issue}")
            else:
                logger.info("Schema validation completed successfully - no issues found")
            
            if performance_recommendations:
                logger.info(f"Found {len(performance_recommendations)} performance recommendations")
                for rec in performance_recommendations:
                    logger.info(f"  • {rec}")
            
        except Exception as e:
            logger.error(f"Schema validation failed: {e}")
            self.validation_results['issues_found'].append(f"Validation error: {e}")
        
        return self.validation_results
    
    def generate_migration_script(self) -> str:
        """Generate SQL migration script to fix schema issues"""
        if not self.validation_results['issues_found']:
            return "-- No schema issues found, no migration needed"
        
        migration_sql = [
            "-- Auriel AI Database Schema Migration",
            f"-- Generated: {datetime.now().isoformat()}",
            "-- This script addresses schema validation issues",
            "",
            "BEGIN;"
        ]
        
        for issue in self.validation_results['issues_found']:
            migration_sql.append(f"-- Issue: {issue}")
            
            # Generate fix based on issue type
            if "Missing table" in issue:
                table_name = issue.split("'")[1]
                if table_name in self.expected_schema:
                    migration_sql.append(self._generate_create_table_sql(table_name))
            
            elif "Missing column" in issue:
                # Extract table and column from issue
                parts = issue.split("'")
                if len(parts) >= 4:
                    table_name = parts[1]
                    column_name = parts[3]
                    migration_sql.append(self._generate_add_column_sql(table_name, column_name))
            
            elif "Missing index" in issue:
                # Extract table name and generate index
                if "Table '" in issue:
                    table_name = issue.split("'")[1]
                    migration_sql.append(f"-- TODO: Add missing index for {table_name}")
            
            migration_sql.append("")
        
        migration_sql.extend([
            "COMMIT;",
            "",
            "-- End of migration script"
        ])
        
        return "\n".join(migration_sql)
    
    def _generate_create_table_sql(self, table_name: str) -> str:
        """Generate CREATE TABLE SQL for a table"""
        if table_name not in self.expected_schema:
            return f"-- Cannot generate CREATE TABLE for unknown table: {table_name}"
        
        table_schema = self.expected_schema[table_name]
        columns = table_schema.get('columns', {})
        
        sql_parts = [f"CREATE TABLE {table_name} ("]
        
        column_definitions = []
        for col_name, col_spec in columns.items():
            col_def = f"    {col_name} {col_spec['type'].upper()}"
            
            if col_spec.get('max_length'):
                col_def += f"({col_spec['max_length']})"
            elif col_spec.get('precision') and col_spec.get('scale'):
                col_def += f"({col_spec['precision']},{col_spec['scale']})"
            
            if not col_spec.get('nullable', True):
                col_def += " NOT NULL"
            
            if col_spec.get('default'):
                col_def += f" DEFAULT {col_spec['default']}"
            
            if col_spec.get('primary_key'):
                col_def += " PRIMARY KEY"
            
            column_definitions.append(col_def)
        
        sql_parts.append(",\n".join(column_definitions))
        sql_parts.append(");")
        
        return "\n".join(sql_parts)
    
    def _generate_add_column_sql(self, table_name: str, column_name: str) -> str:
        """Generate ALTER TABLE ADD COLUMN SQL"""
        if table_name not in self.expected_schema:
            return f"-- Cannot add column to unknown table: {table_name}"
        
        columns = self.expected_schema[table_name].get('columns', {})
        if column_name not in columns:
            return f"-- Unknown column specification: {table_name}.{column_name}"
        
        col_spec = columns[column_name]
        sql = f"ALTER TABLE {table_name} ADD COLUMN {column_name} {col_spec['type'].upper()}"
        
        if col_spec.get('max_length'):
            sql += f"({col_spec['max_length']})"
        
        if not col_spec.get('nullable', True):
            sql += " NOT NULL"
        
        if col_spec.get('default'):
            sql += f" DEFAULT {col_spec['default']}"
        
        sql += ";"
        
        return sql


def main():
    """Main schema validation function"""
    print("=" * 60)
    print("Database Schema Validator - Terminal 5")
    print("Auriel AI Database Schema Validation")
    print("=" * 60)
    
    validator = DatabaseSchemaValidator()
    
    try:
        # Run comprehensive validation
        results = validator.run_comprehensive_validation()
        
        print(f"\nSchema Validation Results:")
        print(f"  • Schema Valid: {'✅' if results['schema_valid'] else '❌'}")
        print(f"  • Tables Validated: {results['tables_validated']}/{len(validator.expected_schema)}")
        print(f"  • Indexes Validated: {results['indexes_validated']}")
        print(f"  • Constraints Validated: {results['constraints_validated']}")
        print(f"  • Performance Score: {results['performance_score']}%")
        
        if results['issues_found']:
            print(f"\n❌ Issues Found ({len(results['issues_found'])}):")
            for issue in results['issues_found'][:10]:  # Show first 10 issues
                print(f"  • {issue}")
            
            if len(results['issues_found']) > 10:
                print(f"  ... and {len(results['issues_found']) - 10} more issues")
        
        if results['recommendations']:
            print(f"\n💡 Performance Recommendations ({len(results['recommendations'])}):")
            for rec in results['recommendations'][:5]:  # Show first 5 recommendations
                print(f"  • {rec}")
            
            if len(results['recommendations']) > 5:
                print(f"  ... and {len(results['recommendations']) - 5} more recommendations")
        
        # Generate migration script if needed
        if results['issues_found']:
            migration_script = validator.generate_migration_script()
            migration_file = "/tmp/auriel-ai-schema-migration.sql"
            
            with open(migration_file, 'w') as f:
                f.write(migration_script)
            
            print(f"\n📝 Migration script generated: {migration_file}")
        
        # Save validation results
        results_file = "/tmp/auriel-ai-schema-validation.json"
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"📊 Validation results saved: {results_file}")
        
        if results['schema_valid']:
            print("\n✅ Database schema validation completed successfully!")
            return 0
        else:
            print(f"\n⚠️ Schema validation found {len(results['issues_found'])} issues requiring attention")
            return 1
        
    except Exception as e:
        print(f"❌ Schema validation failed: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())