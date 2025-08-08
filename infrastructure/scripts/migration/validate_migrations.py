#!/usr/bin/env python3
"""
Migration Validation Script for Auriel AI MVP
Validates database migration files for correctness, ordering, and rollback safety
"""

import os
import sys
import json
import re
import argparse
from pathlib import Path
from typing import List, Dict, Tuple, Optional
import sqlparse
from sqlparse.sql import Statement
from sqlparse.tokens import Token
import yaml
import hashlib
from datetime import datetime

class MigrationValidator:
    def __init__(self, migration_dirs: List[str]):
        self.migration_dirs = migration_dirs
        self.migrations = []
        self.errors = []
        self.warnings = []
        self.rollback_statements = []
        
    def discover_migrations(self) -> None:
        """Discover all migration files in specified directories"""
        migration_patterns = [
            r'^\d{2}_.*\.sql$',  # 01_create_schema.sql
            r'^\d{4}_\d{2}_\d{2}_.*\.sql$',  # 2024_01_15_add_table.sql
            r'^\d{14}_.*\.sql$',  # 20240115123456_migration.sql
        ]
        
        for dir_path in self.migration_dirs:
            if not os.path.exists(dir_path):
                self.warnings.append(f"Migration directory not found: {dir_path}")
                continue
                
            for file_path in Path(dir_path).rglob('*.sql'):
                file_name = file_path.name
                
                # Check if file matches migration naming pattern
                is_migration = any(re.match(pattern, file_name) for pattern in migration_patterns)
                
                if is_migration:
                    self.migrations.append({
                        'path': str(file_path),
                        'name': file_name,
                        'directory': dir_path,
                        'content': file_path.read_text(encoding='utf-8'),
                        'checksum': self._calculate_checksum(file_path),
                        'order': self._extract_order(file_name)
                    })
        
        # Sort migrations by order
        self.migrations.sort(key=lambda x: x['order'])
        
    def _calculate_checksum(self, file_path: Path) -> str:
        """Calculate SHA256 checksum of migration file"""
        return hashlib.sha256(file_path.read_bytes()).hexdigest()
    
    def _extract_order(self, file_name: str) -> int:
        """Extract ordering number from migration file name"""
        # Handle different naming patterns
        if re.match(r'^\d{2}_', file_name):
            return int(file_name[:2])
        elif re.match(r'^\d{4}_\d{2}_\d{2}_', file_name):
            # Convert date format to numeric order
            date_part = file_name[:10].replace('_', '')
            return int(date_part)
        elif re.match(r'^\d{14}_', file_name):
            return int(file_name[:14])
        else:
            return 999999  # Put unrecognized patterns at the end
    
    def validate_syntax(self) -> None:
        """Validate SQL syntax in migration files"""
        for migration in self.migrations:
            try:
                parsed = sqlparse.parse(migration['content'])
                if not parsed:
                    self.errors.append(f"Empty or invalid SQL in {migration['name']}")
                    continue
                
                # Check for common syntax issues
                for statement in parsed:
                    self._validate_statement(statement, migration)
                    
            except Exception as e:
                self.errors.append(f"SQL parsing error in {migration['name']}: {str(e)}")
    
    def _validate_statement(self, statement: Statement, migration: Dict) -> None:
        """Validate individual SQL statement"""
        sql_text = str(statement).strip()
        
        # Check for dangerous operations
        dangerous_patterns = {
            r'DROP\s+DATABASE': 'DROP DATABASE is dangerous in migrations',
            r'TRUNCATE\s+TABLE': 'TRUNCATE TABLE without WHERE clause is dangerous',
            r'DELETE\s+FROM\s+\w+\s*;': 'DELETE without WHERE clause is dangerous',
            r'UPDATE\s+\w+\s+SET.*WHERE\s*;': 'UPDATE without WHERE clause is dangerous',
        }
        
        for pattern, message in dangerous_patterns.items():
            if re.search(pattern, sql_text, re.IGNORECASE):
                self.warnings.append(f"{migration['name']}: {message}")
        
        # Check for required elements in schema changes
        if re.search(r'CREATE\s+TABLE', sql_text, re.IGNORECASE):
            if not re.search(r'PRIMARY\s+KEY', sql_text, re.IGNORECASE):
                self.warnings.append(f"{migration['name']}: Table created without explicit PRIMARY KEY")
        
        # Check for proper indexing
        if re.search(r'ALTER\s+TABLE.*ADD\s+COLUMN', sql_text, re.IGNORECASE):
            if re.search(r'FOREIGN\s+KEY', sql_text, re.IGNORECASE):
                self.warnings.append(f"{migration['name']}: Consider adding index for foreign key column")
    
    def validate_dependencies(self) -> None:
        """Validate migration dependencies and ordering"""
        created_tables = set()
        created_columns = {}
        
        for migration in self.migrations:
            parsed = sqlparse.parse(migration['content'])
            
            for statement in parsed:
                sql_text = str(statement).strip()
                
                # Track table creation
                create_match = re.search(r'CREATE\s+TABLE\s+(\w+)', sql_text, re.IGNORECASE)
                if create_match:
                    table_name = create_match.group(1)
                    created_tables.add(table_name)
                    created_columns[table_name] = self._extract_columns(sql_text)
                
                # Check foreign key references
                fk_matches = re.findall(r'REFERENCES\s+(\w+)', sql_text, re.IGNORECASE)
                for referenced_table in fk_matches:
                    if referenced_table not in created_tables:
                        self.errors.append(
                            f"{migration['name']}: References table '{referenced_table}' "
                            f"which hasn't been created yet"
                        )
                
                # Check column references in ALTER TABLE
                alter_match = re.search(r'ALTER\s+TABLE\s+(\w+)', sql_text, re.IGNORECASE)
                if alter_match:
                    table_name = alter_match.group(1)
                    if table_name not in created_tables:
                        self.errors.append(
                            f"{migration['name']}: Alters table '{table_name}' "
                            f"which hasn't been created yet"
                        )
    
    def _extract_columns(self, create_table_sql: str) -> List[str]:
        """Extract column names from CREATE TABLE statement"""
        # Simplified column extraction - could be enhanced
        columns = []
        lines = create_table_sql.split('\n')
        for line in lines:
            line = line.strip()
            if line.startswith('(') or line.startswith(')') or not line:
                continue
            if any(keyword in line.upper() for keyword in ['CREATE', 'TABLE', 'PRIMARY', 'FOREIGN', 'CONSTRAINT']):
                continue
            
            # Extract column name (first word)
            parts = line.split()
            if parts:
                column_name = parts[0].strip(',')
                if column_name and not column_name.upper() in ['PRIMARY', 'FOREIGN', 'CONSTRAINT']:
                    columns.append(column_name)
        
        return columns
    
    def generate_rollback_plan(self) -> None:
        """Generate rollback statements for migrations"""
        rollback_statements = []
        
        for migration in reversed(self.migrations):  # Reverse order for rollback
            migration_rollback = []
            parsed = sqlparse.parse(migration['content'])
            
            for statement in parsed:
                sql_text = str(statement).strip()
                rollback_sql = self._generate_rollback_statement(sql_text)
                if rollback_sql:
                    migration_rollback.append(rollback_sql)
            
            if migration_rollback:
                rollback_statements.append({
                    'migration': migration['name'],
                    'statements': migration_rollback
                })
        
        self.rollback_statements = rollback_statements
    
    def _generate_rollback_statement(self, sql: str) -> Optional[str]:
        """Generate rollback statement for a given SQL statement"""
        sql_upper = sql.upper().strip()
        
        # CREATE TABLE -> DROP TABLE
        create_table_match = re.search(r'CREATE\s+TABLE\s+(\w+)', sql, re.IGNORECASE)
        if create_table_match:
            table_name = create_table_match.group(1)
            return f"DROP TABLE IF EXISTS {table_name};"
        
        # ALTER TABLE ADD COLUMN -> ALTER TABLE DROP COLUMN
        add_column_match = re.search(r'ALTER\s+TABLE\s+(\w+)\s+ADD\s+COLUMN\s+(\w+)', sql, re.IGNORECASE)
        if add_column_match:
            table_name, column_name = add_column_match.groups()
            return f"ALTER TABLE {table_name} DROP COLUMN IF EXISTS {column_name};"
        
        # CREATE INDEX -> DROP INDEX
        create_index_match = re.search(r'CREATE\s+(?:UNIQUE\s+)?INDEX\s+(\w+)', sql, re.IGNORECASE)
        if create_index_match:
            index_name = create_index_match.group(1)
            return f"DROP INDEX IF EXISTS {index_name};"
        
        # INSERT -> DELETE (be very careful here)
        if sql_upper.startswith('INSERT INTO'):
            return f"-- WARNING: Manual rollback required for INSERT statement\n-- {sql}"
        
        return None
    
    def check_performance_impact(self) -> None:
        """Check for potential performance impacts"""
        for migration in self.migrations:
            parsed = sqlparse.parse(migration['content'])
            
            for statement in parsed:
                sql_text = str(statement).strip()
                
                # Check for operations that might lock tables
                blocking_operations = [
                    (r'ALTER\s+TABLE.*ADD\s+COLUMN.*NOT\s+NULL', 'Adding NOT NULL column without default may lock table'),
                    (r'CREATE\s+INDEX\s+(?!CONCURRENTLY)', 'CREATE INDEX without CONCURRENTLY may lock table'),
                    (r'ALTER\s+TABLE.*DROP\s+COLUMN', 'DROP COLUMN may require table rewrite'),
                    (r'ALTER\s+TABLE.*ALTER\s+COLUMN.*TYPE', 'Changing column type may require table rewrite'),
                ]
                
                for pattern, warning in blocking_operations:
                    if re.search(pattern, sql_text, re.IGNORECASE):
                        self.warnings.append(f"{migration['name']}: {warning}")
    
    def validate_aurora_compatibility(self) -> None:
        """Check for Aurora PostgreSQL compatibility"""
        for migration in self.migrations:
            parsed = sqlparse.parse(migration['content'])
            
            for statement in parsed:
                sql_text = str(statement).strip()
                
                # Check for unsupported features in Aurora
                aurora_issues = [
                    (r'CREATE\s+EXTENSION\s+(.*)', 'Verify extension {} is available in Aurora'),
                    (r'\\copy', '\\copy command not available in Aurora, use COPY instead'),
                    (r'pg_dump', 'pg_dump references not compatible with Aurora'),
                ]
                
                for pattern, warning in aurora_issues:
                    match = re.search(pattern, sql_text, re.IGNORECASE)
                    if match:
                        if '{}' in warning:
                            warning = warning.format(match.group(1))
                        self.warnings.append(f"{migration['name']}: {warning}")
    
    def generate_validation_report(self, output_format: str = 'json') -> str:
        """Generate validation report"""
        report_data = {
            'timestamp': datetime.now().isoformat(),
            'total_migrations': len(self.migrations),
            'errors': self.errors,
            'warnings': self.warnings,
            'migrations': [
                {
                    'name': m['name'],
                    'path': m['path'],
                    'directory': m['directory'],
                    'order': m['order'],
                    'checksum': m['checksum']
                }
                for m in self.migrations
            ],
            'rollback_plan_available': len(self.rollback_statements) > 0,
            'validation_status': 'PASS' if not self.errors else 'FAIL'
        }
        
        if output_format == 'json':
            return json.dumps(report_data, indent=2)
        elif output_format == 'github':
            return self._format_github_output(report_data)
        elif output_format == 'html':
            return self._format_html_report(report_data)
        else:
            return str(report_data)
    
    def _format_github_output(self, report_data: Dict) -> str:
        """Format output for GitHub Actions"""
        output = []
        
        # Set GitHub Actions outputs
        print(f"::set-output name=valid::{str(not bool(self.errors)).lower()}")
        print(f"::set-output name=rollback-plan::{str(bool(self.rollback_statements)).lower()}")
        
        if self.errors:
            output.append("::error::Migration validation failed")
            for error in self.errors:
                output.append(f"::error::{error}")
        
        for warning in self.warnings:
            output.append(f"::warning::{warning}")
        
        # Summary
        if not self.errors:
            output.append(f"✅ All {len(self.migrations)} migrations validated successfully")
        else:
            output.append(f"❌ Validation failed with {len(self.errors)} errors and {len(self.warnings)} warnings")
        
        return '\n'.join(output)
    
    def _format_html_report(self, report_data: Dict) -> str:
        """Generate HTML report"""
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Migration Validation Report</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .header {{ background: #f5f5f5; padding: 20px; border-radius: 5px; }}
                .status-pass {{ color: green; font-weight: bold; }}
                .status-fail {{ color: red; font-weight: bold; }}
                .error {{ background: #ffebee; padding: 10px; margin: 5px 0; border-left: 4px solid #f44336; }}
                .warning {{ background: #fff3e0; padding: 10px; margin: 5px 0; border-left: 4px solid #ff9800; }}
                .migration {{ background: #f9f9f9; padding: 10px; margin: 10px 0; border-radius: 3px; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>Migration Validation Report</h1>
                <p><strong>Generated:</strong> {report_data['timestamp']}</p>
                <p><strong>Total Migrations:</strong> {report_data['total_migrations']}</p>
                <p><strong>Status:</strong> <span class="status-{'pass' if report_data['validation_status'] == 'PASS' else 'fail'}">{report_data['validation_status']}</span></p>
            </div>
            
            <h2>Validation Results</h2>
            <p><strong>Errors:</strong> {len(self.errors)}</p>
            <p><strong>Warnings:</strong> {len(self.warnings)}</p>
            
            {"<h3>Errors</h3>" if self.errors else ""}
            {"".join(f'<div class="error">{error}</div>' for error in self.errors)}
            
            {"<h3>Warnings</h3>" if self.warnings else ""}
            {"".join(f'<div class="warning">{warning}</div>' for warning in self.warnings)}
            
            <h2>Migration Files</h2>
            {"".join(f'<div class="migration"><strong>{m["name"]}</strong><br>Directory: {m["directory"]}<br>Order: {m["order"]}<br>Checksum: {m["checksum"][:16]}...</div>' for m in report_data['migrations'])}
        </body>
        </html>
        """
        return html
    
    def save_rollback_plan(self, output_file: str) -> None:
        """Save rollback plan to file"""
        if not self.rollback_statements:
            return
        
        with open(output_file, 'w') as f:
            f.write("-- Automated Rollback Plan\n")
            f.write(f"-- Generated: {datetime.now().isoformat()}\n")
            f.write("-- Execute these statements in order to rollback migrations\n\n")
            
            for rollback in self.rollback_statements:
                f.write(f"-- Rollback for: {rollback['migration']}\n")
                for statement in rollback['statements']:
                    f.write(statement + '\n')
                f.write('\n')
    
    def run_validation(self) -> bool:
        """Run complete validation process"""
        print("🔍 Discovering migration files...")
        self.discover_migrations()
        print(f"Found {len(self.migrations)} migration files")
        
        print("🔍 Validating SQL syntax...")
        self.validate_syntax()
        
        print("🔍 Validating dependencies...")
        self.validate_dependencies()
        
        print("🔍 Checking performance impact...")
        self.check_performance_impact()
        
        print("🔍 Checking Aurora compatibility...")
        self.validate_aurora_compatibility()
        
        print("🔍 Generating rollback plan...")
        self.generate_rollback_plan()
        
        return len(self.errors) == 0

def main():
    parser = argparse.ArgumentParser(description='Validate database migrations')
    parser.add_argument('--migration-dirs', required=True, help='Comma-separated list of migration directories')
    parser.add_argument('--output-format', choices=['json', 'github', 'html'], default='json', help='Output format')
    parser.add_argument('--generate-rollback-plan', action='store_true', help='Generate rollback plan')
    parser.add_argument('--output-file', help='Output file for report')
    
    args = parser.parse_args()
    
    migration_dirs = [d.strip() for d in args.migration_dirs.split(',')]
    validator = MigrationValidator(migration_dirs)
    
    success = validator.run_validation()
    
    # Generate report
    report = validator.generate_validation_report(args.output_format)
    if args.output_file:
        with open(args.output_file, 'w') as f:
            f.write(report)
    else:
        print(report)
    
    # Generate rollback plan if requested
    if args.generate_rollback_plan:
        validator.save_rollback_plan('rollback-plan.sql')
        print("💾 Rollback plan saved to rollback-plan.sql")
    
    sys.exit(0 if success else 1)

if __name__ == '__main__':
    main()