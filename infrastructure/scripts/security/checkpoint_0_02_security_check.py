#!/usr/bin/env python3
"""
Comprehensive security check for Checkpoint 0.02
Checks all new modules for security vulnerabilities and best practices.
"""

import os
import sys
import re
import ast
from pathlib import Path
from typing import List, Dict, Tuple, Set

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from backend.python.core.security.input_validator import InputValidator
from backend.python.core.security.secure_file_handler import SecureFileHandler


class SecurityChecker:
    """Comprehensive security checker for Checkpoint 0.02 code."""
    
    def __init__(self):
        self.project_root = project_root
        self.input_validator = InputValidator()
        self.secure_file = SecureFileHandler()
        self.issues = []
        
        # Checkpoint 0.02 modules to check
        self.checkpoint_modules = [
            "src/core/platform",
            "src/core/filesystem", 
            "src/core/gpu",
            "src/core/credentials",
            "src/core/process",
            "src/core/binary_manager.py",
            "src/core/dependency_manager.py",
            "src/core/tool_config.py",
            "src/core/tool_fallback.py",
            "src/core/venv_manager.py",
            "main.py",
            "launch.sh",
            "launch.bat"
        ]
        
        # Patterns that indicate actual secrets (not just variable names)
        self.secret_patterns = [
            (re.compile(r'["\'](?:password|api_key|secret|token)["\']\\s*[:=]\\s*["\'][^"\']+["\']', re.I), "Hardcoded secret value"),
            (re.compile(r'(?:password|api_key|secret|token)\\s*=\\s*["\'][^"\']+["\']', re.I), "Hardcoded credential"),
            (re.compile(r'["\'](?:sk-|pk-|key-|token-)[a-zA-Z0-9]+["\']'), "API key pattern"),
            (re.compile(r'["\'](?:AKIA|ASIA)[A-Z0-9]{16}["\']'), "AWS access key"),
        ]
        
        # Input validation patterns
        self.input_validation_patterns = [
            (re.compile(r'subprocess\\.(?:run|call|Popen)\\([^)]*shell\\s*=\\s*True'), "Shell injection risk"),
            (re.compile(r'eval\\s*\\('), "Eval usage - code injection risk"),
            (re.compile(r'exec\\s*\\('), "Exec usage - code injection risk"),
            (re.compile(r'__import__\\s*\\('), "Dynamic import - potential security risk"),
            (re.compile(r'pickle\\.loads?\\s*\\('), "Pickle deserialization - arbitrary code execution"),
            (re.compile(r'yaml\\.load\\s*\\([^)]*Loader\\s*=\\s*yaml\\.Loader'), "Unsafe YAML loading"),
        ]
        
        # Path traversal patterns
        self.path_traversal_patterns = [
            (re.compile(r'\\.\\.[\\/]'), "Path traversal pattern"),
            (re.compile(r'os\\.path\\.join\\([^)]*user_input'), "Unvalidated path join"),
        ]
        
        # Best practices patterns
        self.best_practices = {
            "permissions": re.compile(r'os\\.chmod\\([^,]+,\\s*0o?777\\)'),
            "temp_files": re.compile(r'tempfile\\.(?:mktemp|NamedTemporaryFile\\([^)]*delete\\s*=\\s*False)'),
            "random": re.compile(r'random\\.(?:random|randint|choice)\\s*\\('),
            "ssl": re.compile(r'ssl\\._create_unverified_context'),
            "requests": re.compile(r'requests\\.(?:get|post)\\([^)]*verify\\s*=\\s*False'),
        }
    
    def check_file(self, file_path: Path) -> List[Dict]:
        """Check a single file for security issues."""
        if not file_path.exists() or file_path.suffix not in ['.py', '.sh', '.bat']:
            return []
        
        issues = []
        content = file_path.read_text(encoding='utf-8', errors='ignore')
        
        # Check for hardcoded secrets
        for pattern, desc in self.secret_patterns:
            for match in pattern.finditer(content):
                # Skip if it's in a comment or docstring
                line_num = content[:match.start()].count('\\n') + 1
                line = content.split('\\n')[line_num - 1]
                if not (line.strip().startswith('#') or line.strip().startswith('"""')):
                    issues.append({
                        'file': str(file_path.relative_to(self.project_root)),
                        'line': line_num,
                        'type': 'secret',
                        'severity': 'high',
                        'description': desc,
                        'match': match.group(0)[:50] + '...' if len(match.group(0)) > 50 else match.group(0)
                    })
        
        # Check for input validation issues
        for pattern, desc in self.input_validation_patterns:
            for match in pattern.finditer(content):
                line_num = content[:match.start()].count('\\n') + 1
                issues.append({
                    'file': str(file_path.relative_to(self.project_root)),
                    'line': line_num,
                    'type': 'input_validation',
                    'severity': 'high',
                    'description': desc,
                    'match': match.group(0)
                })
        
        # Check for path traversal
        for pattern, desc in self.path_traversal_patterns:
            for match in pattern.finditer(content):
                line_num = content[:match.start()].count('\\n') + 1
                issues.append({
                    'file': str(file_path.relative_to(self.project_root)),
                    'line': line_num,
                    'type': 'path_traversal',
                    'severity': 'medium',
                    'description': desc,
                    'match': match.group(0)
                })
        
        # Check best practices
        for practice, pattern in self.best_practices.items():
            for match in pattern.finditer(content):
                line_num = content[:match.start()].count('\\n') + 1
                issues.append({
                    'file': str(file_path.relative_to(self.project_root)),
                    'line': line_num,
                    'type': 'best_practice',
                    'severity': 'medium',
                    'description': f"Insecure {practice} usage",
                    'match': match.group(0)
                })
        
        # Python-specific checks
        if file_path.suffix == '.py':
            issues.extend(self.check_python_specific(file_path, content))
        
        return issues
    
    def check_python_specific(self, file_path: Path, content: str) -> List[Dict]:
        """Python-specific security checks."""
        issues = []
        
        try:
            tree = ast.parse(content)
            
            # Check for missing input validation
            for node in ast.walk(tree):
                # Check function definitions
                if isinstance(node, ast.FunctionDef):
                    # Look for functions that take user input but don't validate
                    if any(param.arg in ['path', 'filename', 'url', 'email', 'user_input'] 
                           for param in node.args.args):
                        has_validation = False
                        for child in ast.walk(node):
                            if isinstance(child, ast.Call):
                                if isinstance(child.func, ast.Attribute):
                                    if child.func.attr in ['validate_path', 'validate_filename', 
                                                         'validate_url', 'validate_email']:
                                        has_validation = True
                                        break
                        
                        if not has_validation and node.lineno:
                            issues.append({
                                'file': str(file_path.relative_to(self.project_root)),
                                'line': node.lineno,
                                'type': 'missing_validation',
                                'severity': 'medium',
                                'description': f"Function '{node.name}' takes input but may lack validation",
                                'match': node.name
                            })
        except:
            # If AST parsing fails, skip Python-specific checks
            pass
        
        return issues
    
    def check_file_permissions(self) -> List[Dict]:
        """Check file permissions for security issues."""
        issues = []
        
        # Check Python files for executable permissions (shouldn't have them except scripts)
        for module in self.checkpoint_modules:
            path = self.project_root / module
            if path.is_file():
                files = [path]
            else:
                files = list(path.rglob("*.py"))
            
            for file_path in files:
                if file_path.exists():
                    stat = file_path.stat()
                    mode = stat.st_mode
                    
                    # Check for world-writable files
                    if mode & 0o002:
                        issues.append({
                            'file': str(file_path.relative_to(self.project_root)),
                            'line': 0,
                            'type': 'permissions',
                            'severity': 'high',
                            'description': 'File is world-writable',
                            'match': f"Mode: {oct(mode)}"
                        })
                    
                    # Check for executable Python files (except main.py and scripts)
                    if (mode & 0o111) and file_path.suffix == '.py':
                        if 'scripts' not in str(file_path) and file_path.name != 'main.py':
                            issues.append({
                                'file': str(file_path.relative_to(self.project_root)),
                                'line': 0,
                                'type': 'permissions',
                                'severity': 'low',
                                'description': 'Python file has executable permission',
                                'match': f"Mode: {oct(mode)}"
                            })
        
        return issues
    
    def check_imports(self) -> List[Dict]:
        """Check for dangerous imports."""
        issues = []
        dangerous_imports = {
            'pickle': 'Can execute arbitrary code during deserialization',
            'marshal': 'Can execute arbitrary code during deserialization',
            'eval': 'Can execute arbitrary code',
            'exec': 'Can execute arbitrary code',
            '__import__': 'Dynamic imports can be dangerous',
        }
        
        for module in self.checkpoint_modules:
            path = self.project_root / module
            if path.is_file():
                files = [path] if path.suffix == '.py' else []
            else:
                files = list(path.rglob("*.py"))
            
            for file_path in files:
                if file_path.exists():
                    content = file_path.read_text(encoding='utf-8', errors='ignore')
                    for imp, desc in dangerous_imports.items():
                        if f'import {imp}' in content or f'from {imp}' in content:
                            line_num = 0
                            for i, line in enumerate(content.split('\\n'), 1):
                                if imp in line and ('import' in line or 'from' in line):
                                    line_num = i
                                    break
                            
                            issues.append({
                                'file': str(file_path.relative_to(self.project_root)),
                                'line': line_num,
                                'type': 'dangerous_import',
                                'severity': 'medium',
                                'description': f"{imp}: {desc}",
                                'match': imp
                            })
        
        return issues
    
    def check_security_module_usage(self) -> List[Dict]:
        """Check if our security modules are being used properly."""
        issues = []
        
        # Modules that should use our security utilities
        should_use_security = {
            'src/core/credentials': ['SecureFileHandler', 'InputValidator'],
            'src/core/filesystem': ['InputValidator'],
            'src/core/process': ['InputValidator'],
            'src/core/binary_manager.py': ['InputValidator'],
            'src/core/tool_config.py': ['SecureFileHandler'],
        }
        
        for module_path, required_utils in should_use_security.items():
            path = self.project_root / module_path
            if path.is_file():
                files = [path]
            else:
                files = list(path.rglob("*.py")) if path.exists() else []
            
            for file_path in files:
                if file_path.exists() and '__init__' not in file_path.name:
                    content = file_path.read_text(encoding='utf-8', errors='ignore')
                    
                    for util in required_utils:
                        if util not in content:
                            issues.append({
                                'file': str(file_path.relative_to(self.project_root)),
                                'line': 0,
                                'type': 'missing_security_util',
                                'severity': 'medium',
                                'description': f"Should use {util} for security",
                                'match': util
                            })
        
        return issues
    
    def run_comprehensive_check(self) -> Tuple[List[Dict], Dict[str, int]]:
        """Run all security checks."""
        all_issues = []
        
        print("\\033[94mRunning Checkpoint 0.02 Security Check\\033[0m")
        print("=" * 60)
        
        # Check each module
        for module in self.checkpoint_modules:
            path = self.project_root / module
            if path.is_file():
                all_issues.extend(self.check_file(path))
            elif path.exists():
                for file_path in path.rglob("*"):
                    if file_path.is_file():
                        all_issues.extend(self.check_file(file_path))
        
        # Additional checks
        all_issues.extend(self.check_file_permissions())
        all_issues.extend(self.check_imports())
        all_issues.extend(self.check_security_module_usage())
        
        # Count by severity
        severity_counts = {
            'high': 0,
            'medium': 0,
            'low': 0
        }
        
        for issue in all_issues:
            severity_counts[issue['severity']] += 1
        
        return all_issues, severity_counts


def main():
    """Run the security check."""
    checker = SecurityChecker()
    issues, severity_counts = checker.run_comprehensive_check()
    
    # Display results
    print(f"\\n\\033[94mSecurity Check Results:\\033[0m")
    print(f"High severity: {severity_counts['high']}")
    print(f"Medium severity: {severity_counts['medium']}")
    print(f"Low severity: {severity_counts['low']}")
    print(f"Total issues: {len(issues)}")
    
    if issues:
        print(f"\\n\\033[93mIssues Found:\\033[0m")
        
        # Group by severity
        for severity in ['high', 'medium', 'low']:
            severity_issues = [i for i in issues if i['severity'] == severity]
            if severity_issues:
                print(f"\\n\\033[91m{severity.upper()} SEVERITY:\\033[0m")
                for issue in severity_issues[:10]:  # Show first 10 of each severity
                    print(f"  {issue['file']}:{issue['line']} - {issue['description']}")
                    print(f"    Type: {issue['type']}, Match: {issue['match']}")
                
                if len(severity_issues) > 10:
                    print(f"  ... and {len(severity_issues) - 10} more {severity} issues")
    else:
        print("\\n\\033[92m✓ No security issues found!\\033[0m")
    
    # Return exit code based on high severity issues
    return 1 if severity_counts['high'] > 0 else 0


if __name__ == "__main__":
    sys.exit(main())