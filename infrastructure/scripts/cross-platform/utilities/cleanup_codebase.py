#!/usr/bin/env python3
"""
Auriel AI Codebase Cleanup Script
Performs comprehensive cleanup of unused files, dependencies, and security issues
"""

import os
import re
import json
import shutil
from pathlib import Path
from typing import List, Dict, Set, Tuple
import subprocess

class CodebaseCleanup:
    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.report = {
            "files_removed": [],
            "directories_removed": [],
            "credentials_fixed": [],
            "dependencies_removed": [],
            "size_before": 0,
            "size_after": 0,
            "issues_found": []
        }
    
    def cleanup_git_ignored_files(self):
        """Remove files that should be gitignored"""
        patterns_to_remove = [
            "**/__pycache__",
            "**/*.pyc",
            "**/*.pyo",
            "**/.DS_Store",
            "**/Thumbs.db",
            "**/*.log",
            "**/*.bak",
            "**/*.tmp",
            "**/*.temp",
            "**/node_modules",
            "**/build",
            "**/dist",
            "**/.pytest_cache",
            "**/.coverage",
            "**/htmlcov",
            "**/.venv",
            "**/venv",
            "**/env"
        ]
        
        for pattern in patterns_to_remove:
            for path in self.project_root.glob(pattern):
                if path.exists():
                    if path.is_dir():
                        shutil.rmtree(path)
                        self.report["directories_removed"].append(str(path))
                    else:
                        path.unlink()
                        self.report["files_removed"].append(str(path))
    
    def find_hardcoded_credentials(self) -> List[Tuple[Path, int, str]]:
        """Find files with hardcoded credentials"""
        credential_patterns = [
            r'SUPABASE_URL\s*=\s*["\']https?://[^"\']+["\']',
            r'SUPABASE_ANON_KEY\s*=\s*["\'][^"\']+["\']',
            r'password\s*=\s*["\'][^"\']+["\']',
            r'api[_-]?key\s*=\s*["\'][^"\']+["\']',
            r'secret\s*=\s*["\'][^"\']+["\']',
            r'token\s*=\s*["\'][^"\']+["\']'
        ]
        
        issues = []
        for ext in ['.py', '.js', '.ts', '.tsx', '.jsx']:
            for file_path in self.project_root.rglob(f'*{ext}'):
                if 'node_modules' in str(file_path) or '.env' in str(file_path):
                    continue
                
                try:
                    content = file_path.read_text()
                    for i, line in enumerate(content.splitlines(), 1):
                        for pattern in credential_patterns:
                            if re.search(pattern, line, re.IGNORECASE):
                                issues.append((file_path, i, line.strip()))
                except Exception:
                    pass
        
        return issues
    
    def remove_empty_directories(self):
        """Remove all empty directories"""
        for root, dirs, files in os.walk(self.project_root, topdown=False):
            for dir_name in dirs:
                dir_path = Path(root) / dir_name
                if not any(dir_path.iterdir()):
                    dir_path.rmdir()
                    self.report["directories_removed"].append(str(dir_path))
    
    def clean_commented_code(self):
        """Remove large blocks of commented code"""
        for ext in ['.py', '.js', '.ts', '.tsx', '.jsx']:
            for file_path in self.project_root.rglob(f'*{ext}'):
                if 'node_modules' in str(file_path):
                    continue
                
                try:
                    content = file_path.read_text()
                    lines = content.splitlines()
                    cleaned_lines = []
                    comment_block = []
                    
                    for line in lines:
                        if line.strip().startswith(('#', '//', '/*')):
                            comment_block.append(line)
                        else:
                            # Keep small comment blocks (< 5 lines)
                            if len(comment_block) < 5:
                                cleaned_lines.extend(comment_block)
                            comment_block = []
                            cleaned_lines.append(line)
                    
                    # Write back if changed
                    new_content = '\n'.join(cleaned_lines)
                    if new_content != content:
                        file_path.write_text(new_content)
                        self.report["issues_found"].append(f"Cleaned commented code in {file_path}")
                except Exception:
                    pass
    
    def analyze_dependencies(self):
        """Analyze package.json files for unused dependencies"""
        package_files = list(self.project_root.rglob('package.json'))
        
        for package_file in package_files:
            if 'node_modules' in str(package_file):
                continue
            
            try:
                with open(package_file) as f:
                    package_data = json.load(f)
                
                # Check for common unused dependencies
                deps = package_data.get('dependencies', {})
                dev_deps = package_data.get('devDependencies', {})
                
                # Add logic to detect unused dependencies
                # This is a placeholder - real implementation would analyze imports
                self.report["issues_found"].append(f"Found {len(deps)} dependencies in {package_file}")
                
            except Exception as e:
                self.report["issues_found"].append(f"Error analyzing {package_file}: {e}")
    
    def calculate_directory_size(self, path: Path) -> int:
        """Calculate total size of directory in bytes"""
        total = 0
        for entry in path.rglob('*'):
            if entry.is_file():
                total += entry.stat().st_size
        return total
    
    def generate_report(self) -> str:
        """Generate cleanup report"""
        report_lines = [
            "# Codebase Cleanup Report",
            "",
            f"## Summary",
            f"- Files removed: {len(self.report['files_removed'])}",
            f"- Directories removed: {len(self.report['directories_removed'])}",
            f"- Credentials found: {len(self.report['credentials_fixed'])}",
            f"- Size reduction: {(self.report['size_before'] - self.report['size_after']) / 1024 / 1024:.2f} MB",
            "",
            "## Details",
            ""
        ]
        
        if self.report['files_removed']:
            report_lines.extend([
                "### Files Removed",
                "```"
            ])
            for file in self.report['files_removed'][:50]:  # Limit to 50 entries
                report_lines.append(file)
            if len(self.report['files_removed']) > 50:
                report_lines.append(f"... and {len(self.report['files_removed']) - 50} more")
            report_lines.append("```\n")
        
        if self.report['directories_removed']:
            report_lines.extend([
                "### Directories Removed",
                "```"
            ])
            for dir in self.report['directories_removed'][:20]:
                report_lines.append(dir)
            if len(self.report['directories_removed']) > 20:
                report_lines.append(f"... and {len(self.report['directories_removed']) - 20} more")
            report_lines.append("```\n")
        
        if self.report['credentials_fixed']:
            report_lines.extend([
                "### Security Issues Found",
                "**Action Required:** Replace hardcoded credentials with environment variables",
                "```"
            ])
            for file, line, content in self.report['credentials_fixed'][:20]:
                report_lines.append(f"{file}:{line} - {content[:80]}...")
            report_lines.append("```\n")
        
        if self.report['issues_found']:
            report_lines.extend([
                "### Other Issues",
                "```"
            ])
            for issue in self.report['issues_found'][:30]:
                report_lines.append(issue)
            report_lines.append("```")
        
        return "\n".join(report_lines)
    
    def run_cleanup(self, dry_run: bool = False):
        """Run the complete cleanup process"""
        print("Starting codebase cleanup...")
        
        # Calculate size before
        self.report['size_before'] = self.calculate_directory_size(self.project_root)
        
        # Find security issues
        print("Searching for hardcoded credentials...")
        credentials = self.find_hardcoded_credentials()
        self.report['credentials_fixed'] = credentials
        
        if not dry_run:
            # Perform cleanup
            print("Removing git-ignored files...")
            self.cleanup_git_ignored_files()
            
            print("Removing empty directories...")
            self.remove_empty_directories()
            
            print("Cleaning commented code...")
            self.clean_commented_code()
        
        # Analyze dependencies
        print("Analyzing dependencies...")
        self.analyze_dependencies()
        
        # Calculate size after
        self.report['size_after'] = self.calculate_directory_size(self.project_root)
        
        # Generate and save report
        report = self.generate_report()
        report_path = self.project_root / "CLEANUP_REPORT.md"
        report_path.write_text(report)
        
        print(f"\nCleanup complete! Report saved to: {report_path}")
        print(f"Size reduction: {(self.report['size_before'] - self.report['size_after']) / 1024 / 1024:.2f} MB")
        print(f"Files removed: {len(self.report['files_removed'])}")
        print(f"Security issues found: {len(self.report['credentials_fixed'])}")

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Clean up Auriel AI codebase")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without making them")
    parser.add_argument("--path", default=".", help="Project root path")
    
    args = parser.parse_args()
    
    project_root = Path(args.path).resolve()
    cleanup = CodebaseCleanup(project_root)
    cleanup.run_cleanup(dry_run=args.dry_run)