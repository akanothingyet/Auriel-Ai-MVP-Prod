#!/usr/bin/env python3
"""
Scan for hardcoded credentials in Auriel AI MVP codebase
"""

import os
import re
import json
from pathlib import Path
from datetime import datetime

# Define credentials to search for
CREDENTIALS = [
    "os.getenv('ADMIN_EMAIL')",
    "os.getenv('ADMIN_PASSWORD')",
    "os.getenv('LEGACY_ADMIN_EMAIL')",
    "os.getenv('LEGACY_ADMIN_PASSWORD')",
    "os.getenv('DB_PASSWORD')",
    "os.getenv('APP_SECRET')",
    "os.getenv('SUPABASE_DB_PASSWORD')",
    "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9",
    "os.getenv('JWT_SECRET')",
    "os.getenv('MINIO_ROOT_USER')",
    "os.getenv('MINIO_ROOT_PASSWORD')",
    "os.getenv('MINIO_DEFAULT_USER')",
]

# File extensions to check
EXTENSIONS = ['.ts', '.js', '.json', '.yml', '.yaml', '.md', '.sh', '.bat', '.py', '.env']

# Directories to skip
SKIP_DIRS = ['node_modules', '.git', 'build', 'dist', '__pycache__', '.next']

def scan_file(filepath):
    """Scan a file for hardcoded credentials"""
    findings = []
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
            for line_num, line in enumerate(content.splitlines(), 1):
                for credential in CREDENTIALS:
                    if credential in line:
                        findings.append({
                            'file': str(filepath),
                            'line': line_num,
                            'credential': credential,
                            'context': line.strip()[:100]
                        })
    except Exception as e:
        print(f"Error reading {filepath}: {e}")
    return findings

def scan_directory(root_path):
    """Scan directory recursively for credentials"""
    all_findings = []
    files_scanned = 0
    
    for root, dirs, files in os.walk(root_path):
        # Skip unwanted directories
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        
        for file in files:
            if any(file.endswith(ext) for ext in EXTENSIONS):
                filepath = Path(root) / file
                findings = scan_file(filepath)
                if findings:
                    all_findings.extend(findings)
                files_scanned += 1
    
    return all_findings, files_scanned

def generate_report(findings):
    """Generate a markdown report"""
    report = f"""# Credential Scan Report
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Summary
- Total findings: {len(findings)}
- Unique files affected: {len(set(f['file'] for f in findings))}

## Critical Credentials Found

"""
    
    # Group by credential type
    by_credential = {}
    for finding in findings:
        cred = finding['credential']
        if cred not in by_credential:
            by_credential[cred] = []
        by_credential[cred].append(finding)
    
    for credential, items in by_credential.items():
        report += f"### {credential}\n"
        report += f"Found in {len(items)} locations:\n\n"
        for item in items[:5]:  # Show first 5
            report += f"- `{item['file']}:{item['line']}`\n"
        if len(items) > 5:
            report += f"- ... and {len(items) - 5} more locations\n"
        report += "\n"
    
    report += """
## Recommendations

1. **Immediate Actions:**
   - Change all exposed passwords
   - Rotate all API keys
   - Update database credentials

2. **Code Changes:**
   - Replace hardcoded values with environment variables
   - Use `.env` files for local development
   - Never commit `.env` files to git

3. **Security Improvements:**
   - Enable 2FA on all admin accounts
   - Use secret management tools
   - Implement credential scanning in CI/CD
"""
    
    return report

def main():
    print("🔒 Auriel AI Credential Scanner")
    print("===============================\n")
    
    # Scan from current directory
    root_path = Path.cwd()
    print(f"Scanning directory: {root_path}")
    
    findings, files_scanned = scan_directory(root_path)
    
    print(f"\n✅ Scanned {files_scanned} files")
    print(f"⚠️  Found {len(findings)} instances of hardcoded credentials")
    
    if findings:
        # Save detailed findings
        with open('credential_scan_results.json', 'w') as f:
            json.dump(findings, f, indent=2)
        
        # Generate report
        report = generate_report(findings)
        with open('CREDENTIAL_SCAN_REPORT.md', 'w') as f:
            f.write(report)
        
        print(f"\n📄 Detailed results saved to:")
        print(f"   - credential_scan_results.json")
        print(f"   - CREDENTIAL_SCAN_REPORT.md")
        
        # Show summary
        unique_files = set(f['file'] for f in findings)
        print(f"\n🚨 Action Required:")
        print(f"   - {len(unique_files)} files need credential removal")
        print(f"   - Run: python scripts/security/remove-credentials.py")
    else:
        print("\n✅ No hardcoded credentials found!")

if __name__ == "__main__":
    main()