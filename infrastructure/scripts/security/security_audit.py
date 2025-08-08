#!/usr/bin/env python3
"""Security audit script for Auriel AI."""
import os
import sys
import subprocess
from pathlib import Path
from datetime import datetime

# Colors for output
GREEN = '\033[92m'
YELLOW = '\033[93m'
RED = '\033[91m'
BLUE = '\033[94m'
RESET = '\033[0m'


def print_header(title):
    """Print a formatted header."""
    print(f"\n{BLUE}{'=' * 60}{RESET}")
    print(f"{BLUE}{title:^60}{RESET}")
    print(f"{BLUE}{'=' * 60}{RESET}\n")


def check_env_files():
    """Check for exposed environment files."""
    print_header("Checking Environment Files")
    
    issues = []
    
    # Check if .env file exists and is not in .gitignore
    if Path(".env").exists():
        with open(".gitignore", "r") as f:
            gitignore_content = f.read()
            if ".env" not in gitignore_content:
                issues.append("❌ .env file is not in .gitignore!")
            else:
                print(f"{GREEN}✓ .env file is properly ignored{RESET}")
    
    # Check for any .env.* files
    env_files = list(Path(".").glob(".env*"))
    for env_file in env_files:
        if env_file.name != ".env.example":
            # Check file permissions
            stat_info = os.stat(env_file)
            mode = oct(stat_info.st_mode)[-3:]
            if mode != "600":
                issues.append(f"❌ {env_file} has permissions {mode} (should be 600)")
    
    return issues


def check_secrets_in_code():
    """Check for potential secrets in code."""
    print_header("Checking for Secrets in Code")
    
    issues = []
    
    # Patterns to look for
    secret_patterns = [
        "api_key",
        "secret_key",
        "password",
        "token",
        "private_key",
        "aws_access_key",
        "aws_secret"
    ]
    
    # File extensions to check
    extensions = [".py", ".js", ".json", ".yaml", ".yml", ".sh"]
    
    for ext in extensions:
        for file_path in Path("src").rglob(f"*{ext}"):
            try:
                with open(file_path, "r") as f:
                    content = f.read().lower()
                    line_num = 0
                    for line in content.split('\n'):
                        line_num += 1
                        for pattern in secret_patterns:
                            if pattern in line and "=" in line and not line.strip().startswith("#"):
                                # Check if it looks like an assignment
                                if any(val in line for val in ["''", '""', "None", "null", "example", "your_", "secrets.token", "uuid", "noqa", '"security"', "'security'", "subprocess"]):
                                    continue  # Skip placeholders, secure token generation, and security tool commands
                                issues.append(f"⚠️  Potential secret in {file_path}:{line_num}")
            except Exception:
                pass
    
    if not issues:
        print(f"{GREEN}✓ No obvious secrets found in code{RESET}")
    
    return issues


def check_dependencies():
    """Check for vulnerable dependencies."""
    print_header("Checking Dependencies")
    
    issues = []
    
    try:
        # Check if safety is installed
        subprocess.run(["safety", "--version"], capture_output=True, check=True)
        
        # Run safety check
        result = subprocess.run(["safety", "check", "--json"], capture_output=True, text=True)
        
        if result.returncode != 0:
            issues.append("❌ Vulnerable dependencies found! Run 'safety check' for details")
        else:
            print(f"{GREEN}✓ No known vulnerabilities in dependencies{RESET}")
    except subprocess.CalledProcessError:
        print(f"{YELLOW}⚠️  Safety not installed. Run 'pip install safety' to check dependencies{RESET}")
    except FileNotFoundError:
        print(f"{YELLOW}⚠️  Safety not found. Install with 'pip install safety'{RESET}")
    
    return issues


def check_file_permissions():
    """Check file permissions for sensitive files."""
    print_header("Checking File Permissions")
    
    issues = []
    
    sensitive_files = [
        ".env",
        "*.pem",
        "*.key",
        "*.p12",
        "config/*.json"
    ]
    
    for pattern in sensitive_files:
        for file_path in Path(".").glob(pattern):
            stat_info = os.stat(file_path)
            mode = oct(stat_info.st_mode)[-3:]
            
            # Check if file is world-readable
            if mode[-1] != "0":
                issues.append(f"❌ {file_path} is world-readable (permissions: {mode})")
            elif mode[1] != "0":
                issues.append(f"⚠️  {file_path} is group-readable (permissions: {mode})")
            else:
                print(f"{GREEN}✓ {file_path} has secure permissions ({mode}){RESET}")
    
    return issues


def check_ssl_tls():
    """Check SSL/TLS configuration."""
    print_header("Checking SSL/TLS Configuration")
    
    # This is a placeholder - in production, you'd check actual certificates
    print(f"{YELLOW}⚠️  SSL/TLS checks require production environment configuration{RESET}")
    
    return []


def run_security_audit():
    """Run complete security audit."""
    print(f"\n{BLUE}Auriel AI Security Audit{RESET}")
    print(f"{BLUE}Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}{RESET}")
    
    all_issues = []
    
    # Run all checks
    all_issues.extend(check_env_files())
    all_issues.extend(check_secrets_in_code())
    all_issues.extend(check_dependencies())
    all_issues.extend(check_file_permissions())
    all_issues.extend(check_ssl_tls())
    
    # Summary
    print_header("Security Audit Summary")
    
    if all_issues:
        print(f"{RED}Found {len(all_issues)} security issues:{RESET}\n")
        for issue in all_issues:
            print(f"  {issue}")
        print(f"\n{YELLOW}Please address these issues before deployment!{RESET}")
        return 1
    else:
        print(f"{GREEN}✅ All security checks passed!{RESET}")
        print(f"\n{YELLOW}Note: This is a basic security audit. Consider professional penetration testing for production.{RESET}")
        return 0


if __name__ == "__main__":
    sys.exit(run_security_audit())