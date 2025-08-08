#!/usr/bin/env python3
"""
Root Directory Documentation Test
Ensures that fewer than 20 documentation files remain in the root directory.
"""

import os
import sys
from pathlib import Path
from typing import List, Tuple

class RootDirectoryValidator:
    def __init__(self, root_dir: str):
        self.root_dir = Path(root_dir)
        self.essential_files = {
            'README.md',           # Main project readme
            'CLAUDE.md',          # Active deployment workflow
            'LICENSE',            # License file
            'projectplan.md',     # Main project plan
            '.gitignore',         # Git configuration
            'requirements.txt',   # Python dependencies
            '.pre-commit-config.yaml', # Pre-commit configuration
            'pnpm-lock.yaml',     # Package lock file
        }
        
    def find_root_documentation_files(self) -> Tuple[List[Path], List[Path]]:
        """Find all documentation files in the root directory."""
        all_files = []
        doc_files = []
        
        # Get all files in root (not directories)
        for item in self.root_dir.iterdir():
            if item.is_file():
                all_files.append(item)
                
                # Check if it's a documentation file
                if item.suffix.lower() in ['.md', '.txt', '.rst', '.adoc']:
                    doc_files.append(item)
                    
                # Also check for documentation-like files without extensions
                name_lower = item.name.lower()
                if any(keyword in name_lower for keyword in ['readme', 'guide', 'doc', 'manual']):
                    if item not in doc_files:
                        doc_files.append(item)
        
        return all_files, doc_files
    
    def categorize_files(self, doc_files: List[Path]) -> dict:
        """Categorize documentation files by type."""
        categories = {
            'essential': [],
            'project_plans': [],
            'checkpoints': [],
            'setup_guides': [],
            'deployment': [],
            'temporary': [],
            'other': []
        }
        
        for file in doc_files:
            name = file.name
            name_lower = name.lower()
            
            # Check essential files
            if name in self.essential_files:
                categories['essential'].append(file)
            
            # Project plans
            elif name.startswith('projectplan'):
                categories['project_plans'].append(file)
            
            # Checkpoints
            elif 'checkpoint' in name_lower:
                categories['checkpoints'].append(file)
            
            # Setup guides
            elif any(word in name_lower for word in ['setup', 'install', 'quick_start']):
                categories['setup_guides'].append(file)
            
            # Deployment
            elif any(word in name_lower for word in ['deploy', 'production']):
                categories['deployment'].append(file)
            
            # Temporary files
            elif any(word in name_lower for word in ['temp', 'todo', 'next_', 'test_']):
                categories['temporary'].append(file)
            
            # Other
            else:
                categories['other'].append(file)
        
        return categories
    
    def check_file_should_be_moved(self, file: Path) -> str:
        """Determine where a file should be moved based on its content."""
        name_lower = file.name.lower()
        
        # Map file patterns to target directories
        move_map = {
            'setup': 'docs/01-getting-started/',
            'quick': 'docs/01-getting-started/',
            'install': 'docs/01-getting-started/',
            'architecture': 'docs/02-architecture/',
            'database': 'docs/02-architecture/',
            'system': 'docs/02-architecture/',
            'api': 'docs/03-development/',
            'development': 'docs/03-development/',
            'deploy': 'docs/04-deployment/',
            'production': 'docs/04-deployment/',
            'operation': 'docs/05-operations/',
            'video': 'docs/05-operations/',
            'security': 'docs/06-security/',
            'reference': 'docs/07-reference/',
            'command': 'docs/07-reference/',
        }
        
        for keyword, target in move_map.items():
            if keyword in name_lower:
                return target
        
        # Default suggestions based on file name patterns
        if name_lower.startswith('projectplan'):
            return 'project-plans/'
        elif 'checkpoint' in name_lower:
            return 'archive/ (or delete)'
        elif any(word in name_lower for word in ['temp', 'todo', 'next_']):
            return 'delete'
        
        return 'docs/07-reference/'
    
    def validate_root_directory(self) -> Tuple[bool, dict]:
        """Validate that root directory has fewer than 20 documentation files."""
        all_files, doc_files = self.find_root_documentation_files()
        categories = self.categorize_files(doc_files)
        
        # Calculate totals
        total_docs = len(doc_files)
        essential_count = len(categories['essential'])
        non_essential_count = total_docs - essential_count
        
        # Determine pass/fail
        passed = total_docs < 20
        
        results = {
            'total_files': len(all_files),
            'total_docs': total_docs,
            'essential_count': essential_count,
            'non_essential_count': non_essential_count,
            'passed': passed,
            'categories': categories,
            'doc_files': doc_files
        }
        
        return passed, results


def main():
    # Get the root directory
    root_dir = Path(__file__).parent.parent.parent
    
    print(f"Validating root directory documentation files in: {root_dir}")
    print("=" * 60)
    
    validator = RootDirectoryValidator(root_dir)
    passed, results = validator.validate_root_directory()
    
    # Print results
    print(f"\n📊 Root Directory Validation Results")
    print("=" * 60)
    print(f"Total files in root: {results['total_files']}")
    print(f"Documentation files: {results['total_docs']}")
    print(f"Essential files: {results['essential_count']}")
    print(f"Non-essential files: {results['non_essential_count']}")
    print(f"\nTarget: < 20 documentation files")
    print(f"Status: {'✅ PASSED' if passed else '❌ FAILED'}")
    
    # Print file categories
    print("\n📁 Documentation Files by Category:")
    print("-" * 40)
    
    categories = results['categories']
    for category, files in categories.items():
        if files:
            print(f"\n{category.replace('_', ' ').title()} ({len(files)}):")
            for file in files:
                suggestion = validator.check_file_should_be_moved(file)
                status = "✅" if category == 'essential' else "📄"
                print(f"  {status} {file.name}")
                if category != 'essential' and suggestion:
                    print(f"     → Move to: {suggestion}")
    
    # Print summary recommendations
    if not passed:
        print("\n⚠️  Recommendations:")
        print("-" * 40)
        print(f"Need to move/delete {results['non_essential_count']} files to meet target")
        
        # Count files by suggested destination
        move_counts = {}
        for category, files in categories.items():
            if category != 'essential':
                for file in files:
                    dest = validator.check_file_should_be_moved(file)
                    move_counts[dest] = move_counts.get(dest, 0) + 1
        
        print("\nSuggested moves:")
        for dest, count in sorted(move_counts.items()):
            print(f"  - {count} files to {dest}")
    
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())