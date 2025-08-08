#!/usr/bin/env python3
"""Fix all src. imports to backend. imports in the codebase"""
import os
import re
from pathlib import Path

def fix_imports_in_file(file_path):
    """Fix imports in a single file"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Replace src. imports with backend.
        original_content = content
        content = re.sub(r'\bfrom src\.', 'from backend.', content)
        content = re.sub(r'\bimport src\.', 'import backend.', content)
        
        if content != original_content:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            return True
        return False
    except Exception as e:
        print(f"Error processing {file_path}: {e}")
        return False

def main():
    """Fix all Python files with src. imports"""
    root_path = Path(".")
    fixed_count = 0
    total_count = 0
    
    # Find all Python files
    python_files = list(root_path.glob("**/*.py"))
    
    print(f"Found {len(python_files)} Python files to check...")
    
    for file_path in python_files:
        # Skip virtual environments and cache directories
        if any(part in file_path.parts for part in ['.venv', 'venv', '__pycache__', '.git']):
            continue
            
        total_count += 1
        if fix_imports_in_file(file_path):
            fixed_count += 1
            print(f"Fixed imports in: {file_path}")
    
    print(f"\nProcessed {total_count} files, fixed {fixed_count} files")

if __name__ == "__main__":
    main()