#!/usr/bin/env python3
"""
Simple security check for Checkpoint 0.02 without external dependencies.
"""

import os
import re
from pathlib import Path

def check_security():
    """Run security checks on Checkpoint 0.02 code."""
    project_root = Path(__file__).parent.parent.parent
    issues = []
    
    # Files to check
    checkpoint_files = [
        "src/core/platform/*.py",
        "src/core/filesystem/*.py",
        "src/core/gpu/*.py",
        "src/core/credentials/*.py",
        "src/core/process/*.py",
        "src/core/binary_manager.py",
        "src/core/dependency_manager.py",
        "src/core/tool_config.py",
        "src/core/tool_fallback.py",
        "src/core/venv_manager.py",
        "main.py"
    ]
    
    # Security patterns to check
    patterns = {
        'hardcoded_secrets': [
            (r'password\s*=\s*["\'][^"\']+["\']', 'Hardcoded password'),
            (r'api_key\s*=\s*["\'][^"\']+["\']', 'Hardcoded API key'),
            (r'secret\s*=\s*["\'][^"\']+["\']', 'Hardcoded secret'),
            (r'token\s*=\s*["\'][^"\']+["\']', 'Hardcoded token'),
        ],
        'dangerous_functions': [
            (r'eval\s*\(', 'eval() usage - code injection risk'),
            (r'exec\s*\(', 'exec() usage - code injection risk'),
            (r'subprocess.*shell\s*=\s*True', 'Shell injection risk'),
            (r'pickle\.loads?\s*\(', 'Pickle deserialization risk'),
            (r'yaml\.load\s*\([^)]*\)', 'Unsafe YAML loading'),
        ],
        'path_validation': [
            (r'\.\./', 'Path traversal pattern'),
            (r'os\.path\.join\([^)]*\+[^)]*\)', 'Unvalidated path concatenation'),
        ],
        'permissions': [
            (r'chmod.*777', 'Insecure file permissions'),
            (r'umask\s*\(\s*0+\s*\)', 'Insecure umask'),
        ]
    }
    
    # Check each file
    for pattern in checkpoint_files:
        for file_path in project_root.glob(pattern):
            if file_path.is_file() and file_path.exists():
                try:
                    content = file_path.read_text(encoding='utf-8', errors='ignore')
                    
                    for category, checks in patterns.items():
                        for regex, description in checks:
                            matches = re.finditer(regex, content, re.IGNORECASE)
                            for match in matches:
                                line_num = content[:match.start()].count('\n') + 1
                                line = content.split('\n')[line_num - 1].strip()
                                
                                # Skip comments and docstrings
                                if line.startswith('#') or '"""' in line or "'''" in line:
                                    continue
                                
                                # Special case: skip dataclass fields and function parameters
                                if (category == 'hardcoded_secrets' and 
                                    ('=' not in line or 'def ' in line or 'class ' in line or
                                     ': str' in line or ': Optional' in line)):
                                    continue
                                
                                issues.append({
                                    'file': str(file_path.relative_to(project_root)),
                                    'line': line_num,
                                    'category': category,
                                    'description': description,
                                    'match': match.group(0)
                                })
                except Exception as e:
                    print(f"Error reading {file_path}: {e}")
    
    return issues

def check_input_validation():
    """Check if input validation is properly implemented."""
    project_root = Path(__file__).parent.parent.parent
    validation_issues = []
    
    # Check key modules that handle user input
    modules_to_check = {
        'src/core/filesystem/paths.py': ['validate', 'sanitize', 'check'],
        'src/core/credentials/manager.py': ['validate', 'verify', 'check'],
        'src/core/process/manager.py': ['validate', 'sanitize', 'check'],
        'src/core/binary_manager.py': ['validate', 'verify', 'check'],
    }
    
    for module, keywords in modules_to_check.items():
        file_path = project_root / module
        if file_path.exists():
            content = file_path.read_text(encoding='utf-8', errors='ignore')
            
            # Check if validation keywords are present
            has_validation = any(keyword in content.lower() for keyword in keywords)
            
            if not has_validation:
                validation_issues.append({
                    'file': module,
                    'issue': 'Missing input validation'
                })
    
    return validation_issues

def check_best_practices():
    """Check security best practices."""
    project_root = Path(__file__).parent.parent.parent
    practice_issues = []
    
    # Check for use of secrets module for tokens
    for file_path in project_root.glob("src/core/**/*.py"):
        if file_path.is_file():
            content = file_path.read_text(encoding='utf-8', errors='ignore')
            
            # Check for random usage without secrets
            if 'random.' in content and 'token' in content and 'secrets' not in content:
                practice_issues.append({
                    'file': str(file_path.relative_to(project_root)),
                    'issue': 'Using random instead of secrets for tokens'
                })
            
            # Check for temp file security
            if 'tempfile' in content and 'mktemp' in content:
                practice_issues.append({
                    'file': str(file_path.relative_to(project_root)),
                    'issue': 'Using mktemp instead of mkstemp'
                })
    
    return practice_issues

def main():
    """Run all security checks."""
    print("\033[94mCheckpoint 0.02 Security Analysis\033[0m")
    print("=" * 60)
    
    # Run checks
    security_issues = check_security()
    validation_issues = check_input_validation()
    practice_issues = check_best_practices()
    
    # Summary
    total_issues = len(security_issues) + len(validation_issues) + len(practice_issues)
    
    print(f"\nTotal issues found: {total_issues}")
    print(f"Security patterns: {len(security_issues)}")
    print(f"Validation issues: {len(validation_issues)}")
    print(f"Best practice issues: {len(practice_issues)}")
    
    # Display issues
    if security_issues:
        print("\n\033[91mSecurity Issues:\033[0m")
        for issue in security_issues[:10]:
            print(f"  {issue['file']}:{issue['line']} - {issue['description']}")
            print(f"    Match: {issue['match']}")
    
    if validation_issues:
        print("\n\033[93mValidation Issues:\033[0m")
        for issue in validation_issues:
            print(f"  {issue['file']} - {issue['issue']}")
    
    if practice_issues:
        print("\n\033[93mBest Practice Issues:\033[0m")
        for issue in practice_issues:
            print(f"  {issue['file']} - {issue['issue']}")
    
    if total_issues == 0:
        print("\n\033[92m✓ No security issues found!\033[0m")
    
    return 0 if total_issues == 0 else 1

if __name__ == "__main__":
    exit(main())