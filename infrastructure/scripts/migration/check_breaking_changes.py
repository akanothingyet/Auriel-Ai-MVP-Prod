#!/usr/bin/env python3
"""
Breaking Changes Checker for Auriel AI MVP
Detects potentially breaking database schema changes in migrations
"""

import os
import json
import argparse
import subprocess
from pathlib import Path
from typing import List, Dict, Set, Optional, Tuple
import re
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BreakingChangesChecker:
    def __init__(self, base_ref: str, head_ref: str):
        self.base_ref = base_ref
        self.head_ref = head_ref
        self.breaking_changes = []
        self.warnings = []
        self.schema_changes = {
            'tables_added': [],
            'tables_dropped': [],
            'tables_renamed': [],
            'columns_added': [],
            'columns_dropped': [],
            'columns_renamed': [],
            'columns_type_changed': [],
            'indexes_added': [],
            'indexes_dropped': [],
            'constraints_added': [],
            'constraints_dropped': [],
        }
        
        # Define what constitutes breaking changes
        self.breaking_patterns = {
            'DROP TABLE': 'Dropping tables breaks existing applications',
            'DROP COLUMN': 'Dropping columns breaks existing queries',
            'ALTER COLUMN.*TYPE': 'Changing column types may break existing data and queries',
            'ALTER COLUMN.*NOT NULL': 'Adding NOT NULL constraints may break existing inserts',
            'DROP INDEX': 'Dropping indexes may severely impact query performance',
            'DROP CONSTRAINT': 'Dropping constraints may allow invalid data',
            'RENAME TABLE': 'Renaming tables breaks existing applications',
            'RENAME COLUMN': 'Renaming columns breaks existing queries',
        }
        
        self.warning_patterns = {
            'CREATE INDEX(?! CONCURRENTLY)': 'Creating indexes without CONCURRENTLY may lock tables',
            'ALTER TABLE.*ADD COLUMN.*DEFAULT': 'Adding columns with defaults may require table rewrite',
            'CREATE UNIQUE INDEX': 'Adding unique constraints may fail on existing duplicate data',
            'TRUNCATE': 'TRUNCATE operations will delete all data',
        }
    
    def get_changed_files(self) -> List[str]:
        """Get list of changed migration files"""
        try:
            # Get changed files between base and head
            result = subprocess.run([
                'git', 'diff', '--name-only', 
                f'{self.base_ref}...{self.head_ref}'
            ], capture_output=True, text=True, check=True)
            
            all_files = result.stdout.strip().split('\n')
            
            # Filter for migration files
            migration_files = []
            migration_patterns = [
                r'migration/.*\.sql$',
                r'sql/.*\.sql$',
                r'supabase/migrations/.*\.sql$',
            ]
            
            for file_path in all_files:
                if any(re.search(pattern, file_path) for pattern in migration_patterns):
                    migration_files.append(file_path)
            
            logger.info(f"Found {len(migration_files)} changed migration files")
            return migration_files
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to get changed files: {e}")
            return []
    
    def get_file_content(self, file_path: str, ref: str) -> Optional[str]:
        """Get file content at specific git reference"""
        try:
            result = subprocess.run([
                'git', 'show', f'{ref}:{file_path}'
            ], capture_output=True, text=True, check=True)
            return result.stdout
        except subprocess.CalledProcessError:
            # File might not exist in the reference
            return None
    
    def analyze_sql_changes(self, file_path: str, old_content: Optional[str], new_content: Optional[str]) -> None:
        """Analyze SQL changes for breaking patterns"""
        if new_content is None:
            return  # File was deleted or doesn't exist
        
        if old_content is None:
            # New file - analyze for risky patterns
            old_content = ""
        
        # Analyze new content for breaking patterns
        self._check_breaking_patterns(file_path, new_content)
        
        # Compare old vs new for structural changes
        self._compare_schema_changes(file_path, old_content, new_content)
    
    def _check_breaking_patterns(self, file_path: str, content: str) -> None:
        """Check content for breaking change patterns"""
        lines = content.split('\n')
        
        for line_num, line in enumerate(lines, 1):
            line_upper = line.strip().upper()
            
            # Check breaking patterns
            for pattern, description in self.breaking_patterns.items():
                if re.search(pattern, line_upper):
                    self.breaking_changes.append({
                        'type': 'breaking_change',
                        'file': file_path,
                        'line': line_num,
                        'pattern': pattern,
                        'description': description,
                        'sql': line.strip(),
                        'severity': 'high'
                    })
            
            # Check warning patterns
            for pattern, description in self.warning_patterns.items():
                if re.search(pattern, line_upper):
                    self.warnings.append({
                        'type': 'warning',
                        'file': file_path,
                        'line': line_num,
                        'pattern': pattern,
                        'description': description,
                        'sql': line.strip(),
                        'severity': 'medium'
                    })
    
    def _compare_schema_changes(self, file_path: str, old_content: str, new_content: str) -> None:
        """Compare old and new content for schema changes"""
        old_tables = self._extract_tables(old_content)
        new_tables = self._extract_tables(new_content)
        
        old_columns = self._extract_columns(old_content)
        new_columns = self._extract_columns(new_content)
        
        old_indexes = self._extract_indexes(old_content)
        new_indexes = self._extract_indexes(new_content)
        
        # Detect table changes
        added_tables = new_tables - old_tables
        dropped_tables = old_tables - new_tables
        
        if added_tables:
            self.schema_changes['tables_added'].extend([
                {'file': file_path, 'table': table} for table in added_tables
            ])
        
        if dropped_tables:
            self.schema_changes['tables_dropped'].extend([
                {'file': file_path, 'table': table} for table in dropped_tables
            ])
            for table in dropped_tables:
                self.breaking_changes.append({
                    'type': 'table_dropped',
                    'file': file_path,
                    'table': table,
                    'description': f'Table {table} was dropped',
                    'severity': 'high'
                })
        
        # Detect column changes
        for table in old_tables.intersection(new_tables):
            old_table_columns = {col for col in old_columns if col.startswith(f"{table}.")}
            new_table_columns = {col for col in new_columns if col.startswith(f"{table}.")}
            
            dropped_columns = old_table_columns - new_table_columns
            if dropped_columns:
                for column in dropped_columns:
                    self.breaking_changes.append({
                        'type': 'column_dropped',
                        'file': file_path,
                        'table': table,
                        'column': column.split('.')[1],
                        'description': f'Column {column} was dropped',
                        'severity': 'high'
                    })
        
        # Detect index changes
        dropped_indexes = old_indexes - new_indexes
        if dropped_indexes:
            for index in dropped_indexes:
                self.breaking_changes.append({
                    'type': 'index_dropped',
                    'file': file_path,
                    'index': index,
                    'description': f'Index {index} was dropped',
                    'severity': 'medium'
                })
    
    def _extract_tables(self, content: str) -> Set[str]:
        """Extract table names from SQL content"""
        tables = set()
        
        # Match CREATE TABLE statements
        create_table_pattern = r'CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?(\w+)'
        matches = re.findall(create_table_pattern, content, re.IGNORECASE)
        tables.update(matches)
        
        return tables
    
    def _extract_columns(self, content: str) -> Set[str]:
        """Extract column definitions from SQL content"""
        columns = set()
        
        # This is a simplified extraction - could be enhanced
        lines = content.split('\n')
        current_table = None
        
        for line in lines:
            line = line.strip()
            
            # Detect CREATE TABLE
            create_match = re.search(r'CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?(\w+)', line, re.IGNORECASE)
            if create_match:
                current_table = create_match.group(1)
                continue
            
            # Detect end of CREATE TABLE
            if current_table and (line.startswith(');') or line == ')'):
                current_table = None
                continue
            
            # Extract column definitions within CREATE TABLE
            if current_table and line and not line.startswith('--'):
                # Simple column pattern: column_name data_type
                column_match = re.match(r'(\w+)\s+\w+', line)
                if column_match and not any(keyword in line.upper() for keyword in ['PRIMARY', 'FOREIGN', 'CONSTRAINT', 'INDEX']):
                    column_name = column_match.group(1)
                    columns.add(f"{current_table}.{column_name}")
        
        return columns
    
    def _extract_indexes(self, content: str) -> Set[str]:
        """Extract index names from SQL content"""
        indexes = set()
        
        # Match CREATE INDEX statements
        index_pattern = r'CREATE\s+(?:UNIQUE\s+)?INDEX\s+(?:CONCURRENTLY\s+)?(?:IF\s+NOT\s+EXISTS\s+)?(\w+)'
        matches = re.findall(index_pattern, content, re.IGNORECASE)
        indexes.update(matches)
        
        return indexes
    
    def check_compatibility_with_existing_data(self) -> None:
        """Check if changes are compatible with existing data"""
        # This would ideally connect to a staging database to test changes
        # For now, we'll add heuristic checks
        
        for change in self.breaking_changes:
            if change['type'] == 'breaking_change':
                sql = change.get('sql', '').upper()
                
                # Check for ALTER COLUMN operations that might fail
                if 'ALTER COLUMN' in sql and 'TYPE' in sql:
                    self.warnings.append({
                        'type': 'data_compatibility_warning',
                        'file': change['file'],
                        'description': 'Column type change may fail if existing data is incompatible',
                        'severity': 'high',
                        'recommendation': 'Test migration on copy of production data'
                    })
                
                # Check for NOT NULL constraints
                if 'NOT NULL' in sql:
                    self.warnings.append({
                        'type': 'data_compatibility_warning',
                        'file': change['file'],
                        'description': 'NOT NULL constraint may fail if existing data contains nulls',
                        'severity': 'high',
                        'recommendation': 'Ensure all existing rows have values for this column'
                    })
    
    def estimate_downtime_impact(self) -> Dict[str, any]:
        """Estimate potential downtime impact of changes"""
        impact = {
            'estimated_minutes': 0,
            'blocking_operations': [],
            'risk_level': 'low'
        }
        
        blocking_patterns = {
            'ALTER TABLE.*ADD COLUMN.*NOT NULL': 5,  # minutes
            'CREATE INDEX(?! CONCURRENTLY)': 10,
            'ALTER TABLE.*TYPE': 15,
            'VACUUM FULL': 30,
            'CLUSTER': 20,
        }
        
        for change in self.breaking_changes + self.warnings:
            sql = change.get('sql', '').upper()
            
            for pattern, minutes in blocking_patterns.items():
                if re.search(pattern, sql):
                    impact['estimated_minutes'] += minutes
                    impact['blocking_operations'].append({
                        'operation': pattern,
                        'estimated_minutes': minutes,
                        'file': change['file']
                    })
        
        # Determine risk level
        if impact['estimated_minutes'] > 10:
            impact['risk_level'] = 'high'
        elif impact['estimated_minutes'] > 5:
            impact['risk_level'] = 'medium'
        
        return impact
    
    def generate_recommendations(self) -> List[Dict]:
        """Generate recommendations for handling breaking changes"""
        recommendations = []
        
        # Group recommendations by type
        if any(change['type'] == 'table_dropped' for change in self.breaking_changes):
            recommendations.append({
                'type': 'table_dropped',
                'title': 'Tables are being dropped',
                'recommendation': 'Consider deprecation period instead of immediate drop',
                'action_items': [
                    'Verify no applications are using these tables',
                    'Create backup of data before dropping',
                    'Update application code to remove references',
                    'Consider renaming tables with _deprecated suffix first'
                ]
            })
        
        if any(change['type'] == 'column_dropped' for change in self.breaking_changes):
            recommendations.append({
                'type': 'column_dropped',
                'title': 'Columns are being dropped',
                'recommendation': 'Use gradual column removal process',
                'action_items': [
                    'Stop writing to columns in application code',
                    'Monitor for any remaining reads',
                    'Wait for monitoring period before dropping',
                    'Update database documentation'
                ]
            })
        
        # Performance recommendations
        blocking_ops = [w for w in self.warnings if 'CONCURRENTLY' in w.get('pattern', '')]
        if blocking_ops:
            recommendations.append({
                'type': 'performance',
                'title': 'Operations may cause table locks',
                'recommendation': 'Use CONCURRENTLY option where possible',
                'action_items': [
                    'Add CONCURRENTLY to CREATE INDEX statements',
                    'Consider running during low-traffic periods',
                    'Monitor lock duration during deployment',
                    'Have rollback plan ready'
                ]
            })
        
        return recommendations
    
    def run_analysis(self) -> Dict:
        """Run complete breaking changes analysis"""
        logger.info("Starting breaking changes analysis...")
        
        # Get changed files
        changed_files = self.get_changed_files()
        
        if not changed_files:
            logger.info("No migration files changed")
            return self._generate_report()
        
        # Analyze each changed file
        for file_path in changed_files:
            logger.info(f"Analyzing: {file_path}")
            
            old_content = self.get_file_content(file_path, self.base_ref)
            new_content = self.get_file_content(file_path, self.head_ref)
            
            self.analyze_sql_changes(file_path, old_content, new_content)
        
        # Additional analysis
        self.check_compatibility_with_existing_data()
        
        return self._generate_report()
    
    def _generate_report(self) -> Dict:
        """Generate comprehensive report"""
        downtime_impact = self.estimate_downtime_impact()
        recommendations = self.generate_recommendations()
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'analysis': {
                'base_ref': self.base_ref,
                'head_ref': self.head_ref,
                'files_analyzed': len(self.get_changed_files())
            },
            'breaking_changes': {
                'count': len(self.breaking_changes),
                'details': self.breaking_changes
            },
            'warnings': {
                'count': len(self.warnings),
                'details': self.warnings
            },
            'schema_changes': self.schema_changes,
            'downtime_impact': downtime_impact,
            'recommendations': recommendations,
            'overall_risk': self._calculate_overall_risk(),
            'approval_required': len(self.breaking_changes) > 0
        }
        
        return report
    
    def _calculate_overall_risk(self) -> str:
        """Calculate overall risk level"""
        if len(self.breaking_changes) > 5:
            return 'very_high'
        elif len(self.breaking_changes) > 2:
            return 'high'
        elif len(self.breaking_changes) > 0:
            return 'medium'
        elif len(self.warnings) > 5:
            return 'medium'
        else:
            return 'low'

def main():
    parser = argparse.ArgumentParser(description='Check for breaking changes in database migrations')
    parser.add_argument('--base-ref', required=True, help='Base git reference (e.g., main)')
    parser.add_argument('--head-ref', required=True, help='Head git reference (e.g., feature-branch)')
    parser.add_argument('--output-file', help='Output file for report')
    parser.add_argument('--format', choices=['json', 'text'], default='json', help='Output format')
    
    args = parser.parse_args()
    
    checker = BreakingChangesChecker(args.base_ref, args.head_ref)
    report = checker.run_analysis()
    
    # Output report
    if args.format == 'json':
        report_text = json.dumps(report, indent=2)
    else:
        report_text = f"""
Breaking Changes Analysis Report
================================

Base: {args.base_ref}
Head: {args.head_ref}
Generated: {report['timestamp']}

Breaking Changes: {report['breaking_changes']['count']}
Warnings: {report['warnings']['count']}
Overall Risk: {report['overall_risk'].upper()}
Approval Required: {report['approval_required']}

Estimated Downtime: {report['downtime_impact']['estimated_minutes']} minutes
Risk Level: {report['downtime_impact']['risk_level'].upper()}

{'='*50}
BREAKING CHANGES:
{'='*50}
"""
        
        for change in report['breaking_changes']['details']:
            report_text += f"\n{change['file']}:{change.get('line', '?')}\n"
            report_text += f"  {change['description']}\n"
            report_text += f"  SQL: {change.get('sql', 'N/A')}\n"
    
    if args.output_file:
        with open(args.output_file, 'w') as f:
            f.write(report_text)
    else:
        print(report_text)
    
    # Set GitHub Actions outputs if running in CI
    if os.getenv('GITHUB_ACTIONS'):
        print(f"::set-output name=breaking-changes::{report['breaking_changes']['count']}")
        print(f"::set-output name=overall-risk::{report['overall_risk']}")
        print(f"::set-output name=approval-required::{str(report['approval_required']).lower()}")
        
        # Add annotations for breaking changes
        for change in report['breaking_changes']['details']:
            print(f"::error file={change['file']},line={change.get('line', 1)}::{change['description']}")
        
        for warning in report['warnings']['details']:
            print(f"::warning file={warning['file']},line={warning.get('line', 1)}::{warning['description']}")
    
    # Exit with error code if breaking changes found
    return 1 if report['breaking_changes']['count'] > 0 else 0

if __name__ == '__main__':
    exit(main())