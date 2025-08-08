#!/usr/bin/env python3
"""
Documentation Manifest Validation Test
Ensures all files listed in DOCUMENTATION_MANIFEST.md are actually moved/deleted as specified.
"""

import os
import re
import sys
from pathlib import Path
from typing import List, Dict, Set, Tuple

class ManifestValidator:
    def __init__(self, root_dir: str):
        self.root_dir = Path(root_dir)
        self.manifest_path = self.root_dir / 'docs' / 'archive' / 'legacy' / 'DOCUMENTATION_MANIFEST.md'
        self.errors = []
        self.warnings = []
        
    def parse_manifest(self) -> Dict[str, List[Dict]]:
        """Parse the documentation manifest file."""
        if not self.manifest_path.exists():
            self.errors.append({
                'type': 'missing_manifest',
                'message': 'DOCUMENTATION_MANIFEST.md not found'
            })
            return {}
        
        manifest_data = {
            'moves': [],
            'deletes': [],
            'creates': []
        }
        
        try:
            with open(self.manifest_path, 'r', encoding='utf-8') as f:
                content = f.read()
                lines = content.split('\n')
            
            current_section = None
            
            for line_num, line in enumerate(lines, 1):
                stripped = line.strip()
                
                # Detect sections
                if '## Files to Move' in line:
                    current_section = 'moves'
                elif '## Files to Delete' in line:
                    current_section = 'deletes'
                elif '## New Files to Create' in line:
                    current_section = 'creates'
                
                # Parse move operations (with various formats)
                if current_section == 'moves' and '→' in line:
                    # Handle different formats:
                    # - SOURCE → DEST
                    # - ~~SOURCE → DEST~~ ✅
                    # - SOURCE → DEST (Note: ...)
                    
                    # Remove strikethrough and checkmarks
                    clean_line = line.replace('~~', '').replace('✅', '').strip()
                    
                    # Extract source and destination
                    if '→' in clean_line:
                        parts = clean_line.split('→')
                        if len(parts) >= 2:
                            source = parts[0].strip().lstrip('- ')
                            dest = parts[1].strip()
                            
                            # Remove any notes in parentheses from destination
                            if '(' in dest:
                                dest = dest[:dest.index('(')].strip()
                            
                            # Determine if completed
                            completed = '✅' in line or '~~' in line
                            
                            manifest_data['moves'].append({
                                'source': source,
                                'destination': dest,
                                'completed': completed,
                                'line': line_num
                            })
                
                # Parse delete operations
                elif current_section == 'deletes' and line.strip().startswith('-'):
                    file_name = line.strip().lstrip('- ').strip()
                    if file_name and not file_name.startswith('#'):
                        manifest_data['deletes'].append({
                            'file': file_name,
                            'line': line_num
                        })
                
                # Parse create operations
                elif current_section == 'creates' and line.strip().startswith('-'):
                    file_path = line.strip().lstrip('- ').strip()
                    if file_path and not file_path.startswith('#'):
                        # Extract just the path, removing any descriptions
                        if '(' in file_path:
                            file_path = file_path[:file_path.index('(')].strip()
                        manifest_data['creates'].append({
                            'file': file_path,
                            'line': line_num
                        })
        
        except Exception as e:
            self.errors.append({
                'type': 'parse_error',
                'message': f'Error parsing manifest: {e}'
            })
        
        return manifest_data
    
    def validate_move_operations(self, moves: List[Dict]) -> Tuple[List[Dict], List[Dict]]:
        """Validate that move operations were completed correctly."""
        move_errors = []
        move_warnings = []
        
        for move in moves:
            source_path = self.root_dir / move['source']
            dest_path = self.root_dir / move['destination']
            
            if move['completed']:
                # For completed moves, source should not exist, destination should exist
                if source_path.exists():
                    move_errors.append({
                        'type': 'incomplete_move',
                        'source': move['source'],
                        'destination': move['destination'],
                        'message': f'Source file still exists (marked as completed)',
                        'line': move['line']
                    })
                
                if not dest_path.exists():
                    move_errors.append({
                        'type': 'missing_destination',
                        'source': move['source'],
                        'destination': move['destination'],
                        'message': f'Destination file does not exist (marked as completed)',
                        'line': move['line']
                    })
            else:
                # For incomplete moves, source should exist
                if not source_path.exists():
                    move_warnings.append({
                        'type': 'missing_source',
                        'source': move['source'],
                        'message': f'Source file does not exist (not marked as completed)',
                        'line': move['line']
                    })
                
                if dest_path.exists():
                    move_warnings.append({
                        'type': 'destination_exists',
                        'source': move['source'],
                        'destination': move['destination'],
                        'message': f'Destination already exists (not marked as completed)',
                        'line': move['line']
                    })
        
        return move_errors, move_warnings
    
    def validate_delete_operations(self, deletes: List[Dict]) -> List[Dict]:
        """Validate that files marked for deletion have been removed."""
        delete_errors = []
        
        for delete in deletes:
            file_path = self.root_dir / delete['file']
            
            if file_path.exists():
                delete_errors.append({
                    'type': 'file_not_deleted',
                    'file': delete['file'],
                    'message': 'File still exists',
                    'line': delete['line']
                })
        
        return delete_errors
    
    def validate_create_operations(self, creates: List[Dict]) -> Tuple[List[Dict], List[Dict]]:
        """Validate that files marked for creation exist."""
        create_errors = []
        create_warnings = []
        
        for create in creates:
            file_path = self.root_dir / create['file']
            
            if not file_path.exists():
                # Check if it's a critical file (README) or optional
                if 'README' in create['file']:
                    create_errors.append({
                        'type': 'missing_created_file',
                        'file': create['file'],
                        'message': 'Required file not created',
                        'line': create['line']
                    })
                else:
                    create_warnings.append({
                        'type': 'missing_created_file',
                        'file': create['file'],
                        'message': 'Optional file not created',
                        'line': create['line']
                    })
        
        return create_errors, create_warnings
    
    def check_orphaned_files(self, manifest_data: Dict[str, List[Dict]]) -> List[str]:
        """Check for documentation files that aren't mentioned in the manifest."""
        # Get all files mentioned in manifest
        mentioned_files = set()
        
        for move in manifest_data['moves']:
            mentioned_files.add(move['source'])
            mentioned_files.add(move['destination'])
        
        for delete in manifest_data['deletes']:
            mentioned_files.add(delete['file'])
        
        for create in manifest_data['creates']:
            mentioned_files.add(create['file'])
        
        # Find all markdown files
        orphaned = []
        for md_file in self.root_dir.glob('*.md'):
            relative_path = str(md_file.relative_to(self.root_dir))
            
            # Skip essential files
            if md_file.name in ['README.md', 'CLAUDE.md', 'projectplan.md', 'DOCUMENTATION_MANIFEST.md']:
                continue
            
            # Check if mentioned in manifest
            if not any(relative_path in mentioned or mentioned in relative_path 
                      for mentioned in mentioned_files):
                orphaned.append(relative_path)
        
        return orphaned
    
    def validate_manifest(self) -> Tuple[bool, Dict]:
        """Validate the complete manifest."""
        manifest_data = self.parse_manifest()
        
        if not manifest_data:
            return False, {'errors': self.errors}
        
        # Validate moves
        move_errors, move_warnings = self.validate_move_operations(manifest_data['moves'])
        self.errors.extend(move_errors)
        self.warnings.extend(move_warnings)
        
        # Validate deletes
        delete_errors = self.validate_delete_operations(manifest_data['deletes'])
        self.errors.extend(delete_errors)
        
        # Validate creates
        create_errors, create_warnings = self.validate_create_operations(manifest_data['creates'])
        self.errors.extend(create_errors)
        self.warnings.extend(create_warnings)
        
        # Check for orphaned files
        orphaned = self.check_orphaned_files(manifest_data)
        
        # Calculate statistics
        total_moves = len(manifest_data['moves'])
        completed_moves = sum(1 for m in manifest_data['moves'] if m['completed'])
        total_deletes = len(manifest_data['deletes'])
        total_creates = len(manifest_data['creates'])
        
        passed = len(self.errors) == 0
        
        results = {
            'passed': passed,
            'errors': self.errors,
            'warnings': self.warnings,
            'orphaned': orphaned,
            'statistics': {
                'total_moves': total_moves,
                'completed_moves': completed_moves,
                'pending_moves': total_moves - completed_moves,
                'total_deletes': total_deletes,
                'total_creates': total_creates,
                'error_count': len(self.errors),
                'warning_count': len(self.warnings),
                'orphaned_count': len(orphaned)
            },
            'manifest_data': manifest_data
        }
        
        return passed, results


def main():
    # Get the root directory
    root_dir = Path(__file__).parent.parent.parent
    
    print(f"Validating documentation manifest in: {root_dir}")
    print("=" * 60)
    
    validator = ManifestValidator(root_dir)
    passed, results = validator.validate_manifest()
    
    # Print statistics
    stats = results.get('statistics', {})
    print(f"\n📊 Manifest Statistics")
    print("-" * 40)
    print(f"Move operations: {stats.get('completed_moves', 0)}/{stats.get('total_moves', 0)} completed")
    print(f"Delete operations: {stats.get('total_deletes', 0)} files to delete")
    print(f"Create operations: {stats.get('total_creates', 0)} files to create")
    print(f"Orphaned files: {stats.get('orphaned_count', 0)} not in manifest")
    
    # Print validation results
    print(f"\n📊 Manifest Validation Results")
    print("=" * 60)
    print(f"Status: {'✅ PASSED' if passed else '❌ FAILED'}")
    
    # Print errors
    if results['errors']:
        print(f"\n❌ Errors ({len(results['errors'])}):")
        for error in results['errors'][:10]:  # Show first 10
            print(f"  - [{error['type']}] Line {error.get('line', '?')}")
            if 'file' in error:
                print(f"    File: {error['file']}")
            elif 'source' in error:
                print(f"    Source: {error['source']}")
                if 'destination' in error:
                    print(f"    Destination: {error['destination']}")
            print(f"    {error['message']}")
            print()
        
        if len(results['errors']) > 10:
            print(f"  ... and {len(results['errors']) - 10} more errors")
    
    # Print warnings
    if results['warnings']:
        print(f"\n⚠️  Warnings ({len(results['warnings'])}):")
        for warning in results['warnings'][:5]:  # Show first 5
            print(f"  - [{warning['type']}] Line {warning.get('line', '?')}")
            if 'file' in warning:
                print(f"    File: {warning['file']}")
            elif 'source' in warning:
                print(f"    Source: {warning['source']}")
            print(f"    {warning['message']}")
        
        if len(results['warnings']) > 5:
            print(f"  ... and {len(results['warnings']) - 5} more warnings")
    
    # Print orphaned files
    if results['orphaned']:
        print(f"\n📄 Orphaned Files (not in manifest):")
        for file in results['orphaned'][:10]:
            print(f"  - {file}")
        
        if len(results['orphaned']) > 10:
            print(f"  ... and {len(results['orphaned']) - 10} more orphaned files")
    
    # Progress summary
    if stats.get('pending_moves', 0) > 0:
        print(f"\n📈 Progress Summary:")
        print(f"  - {stats['pending_moves']} move operations still pending")
        print(f"  - {stats['completed_moves']} move operations completed")
        progress = (stats['completed_moves'] / stats['total_moves'] * 100) if stats['total_moves'] > 0 else 0
        print(f"  - Overall progress: {progress:.1f}%")
    
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())