#!/usr/bin/env python3
"""
Code Examples Validation Test
Ensures all code examples in documentation are syntactically valid.
"""

import os
import re
import sys
import ast
import json
import subprocess
from pathlib import Path
from typing import List, Tuple, Dict, Optional

class CodeExampleValidator:
    def __init__(self, root_dir: str):
        self.root_dir = Path(root_dir)
        self.errors = []
        self.warnings = []
        
        # Code block patterns
        self.code_block_pattern = re.compile(r'```(\w+)?\n(.*?)```', re.DOTALL)
        self.inline_code_pattern = re.compile(r'`([^`]+)`')
        
        # Language validators
        self.validators = {
            'python': self.validate_python,
            'py': self.validate_python,
            'javascript': self.validate_javascript,
            'js': self.validate_javascript,
            'typescript': self.validate_typescript,
            'ts': self.validate_typescript,
            'json': self.validate_json,
            'yaml': self.validate_yaml,
            'yml': self.validate_yaml,
            'sql': self.validate_sql,
            'bash': self.validate_bash,
            'sh': self.validate_bash,
            'shell': self.validate_bash,
        }
    
    def find_all_markdown_files(self) -> List[Path]:
        """Find all markdown files in the repository."""
        return list(self.root_dir.glob('**/*.md'))
    
    def extract_code_blocks(self, file_path: Path) -> List[Tuple[str, str, int]]:
        """Extract all code blocks from a markdown file."""
        code_blocks = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Find line numbers for each code block
            lines = content.split('\n')
            current_line = 0
            
            for match in self.code_block_pattern.finditer(content):
                language = match.group(1) or 'text'
                code = match.group(2).strip()
                
                # Calculate line number
                match_start = match.start()
                line_number = content[:match_start].count('\n') + 1
                
                if language.lower() != 'text' and code:
                    code_blocks.append((language.lower(), code, line_number))
                    
        except Exception as e:
            self.errors.append({
                'file': str(file_path.relative_to(self.root_dir)),
                'error': f"Error reading file: {e}",
                'line': 0
            })
        
        return code_blocks
    
    def validate_python(self, code: str, file_path: Path, line_num: int) -> bool:
        """Validate Python code syntax."""
        try:
            # Try to parse as a complete module
            ast.parse(code)
            return True
        except SyntaxError as e:
            # Try to parse as an expression
            try:
                ast.parse(code, mode='eval')
                return True
            except:
                # Try to parse as a single statement
                try:
                    ast.parse(code, mode='single')
                    return True
                except:
                    self.errors.append({
                        'file': str(file_path.relative_to(self.root_dir)),
                        'language': 'python',
                        'line': line_num + (e.lineno - 1 if e.lineno else 0),
                        'error': str(e.msg),
                        'code_snippet': code.split('\n')[e.lineno - 1] if e.lineno and e.lineno <= len(code.split('\n')) else ''
                    })
                    return False
    
    def validate_javascript(self, code: str, file_path: Path, line_num: int) -> bool:
        """Validate JavaScript code syntax using Node.js."""
        try:
            # Check if node is available
            result = subprocess.run(['node', '--version'], capture_output=True, text=True)
            if result.returncode != 0:
                self.warnings.append(f"Node.js not available for JavaScript validation")
                return True
            
            # Use node to check syntax
            result = subprocess.run(
                ['node', '-c'],
                input=code,
                capture_output=True,
                text=True
            )
            
            if result.returncode != 0:
                error_msg = result.stderr.strip()
                self.errors.append({
                    'file': str(file_path.relative_to(self.root_dir)),
                    'language': 'javascript',
                    'line': line_num,
                    'error': error_msg,
                    'code_snippet': code.split('\n')[0][:80]
                })
                return False
            
            return True
            
        except FileNotFoundError:
            self.warnings.append("Node.js not found - skipping JavaScript validation")
            return True
    
    def validate_typescript(self, code: str, file_path: Path, line_num: int) -> bool:
        """Validate TypeScript code syntax."""
        # For now, treat TypeScript as JavaScript
        # A full implementation would use the TypeScript compiler
        return self.validate_javascript(code, file_path, line_num)
    
    def validate_json(self, code: str, file_path: Path, line_num: int) -> bool:
        """Validate JSON syntax."""
        try:
            json.loads(code)
            return True
        except json.JSONDecodeError as e:
            self.errors.append({
                'file': str(file_path.relative_to(self.root_dir)),
                'language': 'json',
                'line': line_num + (e.lineno - 1 if hasattr(e, 'lineno') else 0),
                'error': str(e),
                'code_snippet': code.split('\n')[0][:80]
            })
            return False
    
    def validate_yaml(self, code: str, file_path: Path, line_num: int) -> bool:
        """Validate YAML syntax."""
        try:
            import yaml
            yaml.safe_load(code)
            return True
        except ImportError:
            self.warnings.append("PyYAML not installed - skipping YAML validation")
            return True
        except yaml.YAMLError as e:
            self.errors.append({
                'file': str(file_path.relative_to(self.root_dir)),
                'language': 'yaml',
                'line': line_num,
                'error': str(e),
                'code_snippet': code.split('\n')[0][:80]
            })
            return False
    
    def validate_sql(self, code: str, file_path: Path, line_num: int) -> bool:
        """Basic SQL syntax validation."""
        # Basic checks for common SQL syntax errors
        sql_keywords = ['SELECT', 'FROM', 'WHERE', 'INSERT', 'UPDATE', 'DELETE', 'CREATE', 'DROP', 'ALTER']
        
        # Remove comments
        lines = code.split('\n')
        cleaned_lines = []
        for line in lines:
            if '--' in line:
                line = line[:line.index('--')]
            cleaned_lines.append(line.strip())
        
        cleaned_code = ' '.join(cleaned_lines).upper()
        
        # Check for basic syntax
        if not any(keyword in cleaned_code for keyword in sql_keywords):
            # Might be a fragment, not a full query
            return True
        
        # Check for unclosed quotes
        single_quotes = cleaned_code.count("'")
        if single_quotes % 2 != 0:
            self.errors.append({
                'file': str(file_path.relative_to(self.root_dir)),
                'language': 'sql',
                'line': line_num,
                'error': 'Unclosed single quote',
                'code_snippet': code.split('\n')[0][:80]
            })
            return False
        
        # Check for basic structure
        if 'SELECT' in cleaned_code and 'FROM' not in cleaned_code:
            self.warnings.append(f"SQL in {file_path.name}:{line_num} has SELECT without FROM")
        
        return True
    
    def validate_bash(self, code: str, file_path: Path, line_num: int) -> bool:
        """Validate Bash script syntax."""
        try:
            # Use bash -n for syntax checking
            result = subprocess.run(
                ['bash', '-n'],
                input=code,
                capture_output=True,
                text=True
            )
            
            if result.returncode != 0:
                error_msg = result.stderr.strip()
                self.errors.append({
                    'file': str(file_path.relative_to(self.root_dir)),
                    'language': 'bash',
                    'line': line_num,
                    'error': error_msg,
                    'code_snippet': code.split('\n')[0][:80]
                })
                return False
            
            return True
            
        except FileNotFoundError:
            self.warnings.append("Bash not found - skipping shell script validation")
            return True
    
    def validate_all_code_examples(self) -> Tuple[List[Dict], List[str], Dict[str, int]]:
        """Validate all code examples in all markdown files."""
        markdown_files = self.find_all_markdown_files()
        language_counts = {}
        validated_count = 0
        
        print(f"Found {len(markdown_files)} markdown files to check")
        
        for file_path in markdown_files:
            code_blocks = self.extract_code_blocks(file_path)
            
            if code_blocks:
                relative_path = file_path.relative_to(self.root_dir)
                print(f"Checking {len(code_blocks)} code blocks in {relative_path}")
            
            for language, code, line_num in code_blocks:
                language_counts[language] = language_counts.get(language, 0) + 1
                
                if language in self.validators:
                    self.validators[language](code, file_path, line_num)
                    validated_count += 1
                else:
                    # Unknown language, just count it
                    pass
        
        print(f"\nValidated {validated_count} code blocks")
        
        return self.errors, self.warnings, language_counts


def main():
    # Get the root directory
    root_dir = Path(__file__).parent.parent.parent
    
    print(f"Validating code examples in documentation: {root_dir}")
    print("=" * 60)
    
    validator = CodeExampleValidator(root_dir)
    errors, warnings, language_counts = validator.validate_all_code_examples()
    
    # Print language statistics
    print("\n📊 Code Block Statistics")
    print("-" * 40)
    for language, count in sorted(language_counts.items(), key=lambda x: x[1], reverse=True):
        print(f"  {language}: {count} blocks")
    
    # Print validation results
    print(f"\n📊 Code Validation Results")
    print("=" * 60)
    
    if errors:
        print(f"\n❌ Found {len(errors)} syntax errors:\n")
        for error in errors[:10]:  # Show first 10 errors
            print(f"  File: {error['file']}:{error['line']}")
            print(f"  Language: {error['language']}")
            print(f"  Error: {error['error']}")
            if error.get('code_snippet'):
                print(f"  Code: {error['code_snippet']}...")
            print()
        
        if len(errors) > 10:
            print(f"  ... and {len(errors) - 10} more errors")
    else:
        print("\n✅ All code examples are syntactically valid!")
    
    if warnings:
        print(f"\n⚠️  Warnings ({len(warnings)}):")
        for warning in set(warnings):  # Remove duplicates
            print(f"  - {warning}")
    
    # Return exit code
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())