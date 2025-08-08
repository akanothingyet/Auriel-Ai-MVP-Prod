#!/usr/bin/env python3
"""
Comprehensive Credential Scanner for Auriel AI
Scans codebase for hardcoded credentials and security vulnerabilities
"""

import os
import re
import json
import logging
from pathlib import Path
from typing import Dict, List, Any, Tuple
from datetime import datetime
import argparse

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class CredentialScanner:
    """Comprehensive credential and security scanner"""
    
    def __init__(self, root_path: str):
        self.root_path = Path(root_path)
        self.findings = []
        
        # Patterns for different types of credentials
        self.credential_patterns = {
            'api_keys': [
                r'api[_-]?key\s*[:=]\s*["\']([^"\']{20,})["\']',
                r'apikey\s*[:=]\s*["\']([^"\']{20,})["\']',
                r'key\s*[:=]\s*["\']([A-Za-z0-9_-]{20,})["\']',
            ],
            'passwords': [
                r'password\s*[:=]\s*["\']([^"\']{8,})["\']',
                r'passwd\s*[:=]\s*["\']([^"\']{8,})["\']',
                r'pwd\s*[:=]\s*["\']([^"\']{8,})["\']',
            ],
            'secrets': [
                r'secret\s*[:=]\s*["\']([^"\']{16,})["\']',
                r'token\s*[:=]\s*["\']([^"\']{16,})["\']',
                r'access[_-]?token\s*[:=]\s*["\']([^"\']{16,})["\']',
            ],
            'database_urls': [
                r'postgresql://[^:]+:[^@]+@[^/]+/\w+',
                r'mysql://[^:]+:[^@]+@[^/]+/\w+',
                r'mongodb://[^:]+:[^@]+@[^/]+/\w+',
            ],
            'aws_credentials': [
                r'AKIA[0-9A-Z]{16}',  # AWS Access Key ID
                r'aws[_-]?secret[_-]?access[_-]?key\s*[:=]\s*["\']([^"\']{40})["\']',
            ],
            'jwt_secrets': [
                r'jwt[_-]?secret\s*[:=]\s*["\']([^"\']{32,})["\']',
                r'secret[_-]?key\s*[:=]\s*["\']([^"\']{32,})["\']',
            ],
            'encryption_keys': [
                r'encryption[_-]?key\s*[:=]\s*["\']([^"\']{16,})["\']',
                r'private[_-]?key\s*[:=]\s*["\']([^"\']{32,})["\']',
            ]
        }
        
        # Common credential indicators
        self.suspicious_keywords = [
            'password', 'passwd', 'pwd', 'secret', 'token', 'key', 'api_key',
            'access_token', 'auth_token', 'client_secret', 'private_key',
            'encryption_key', 'jwt_secret', 'session_secret'
        ]
        
        # Known safe patterns to exclude
        self.safe_patterns = [
            r'your_[a-z_]+',  # Template placeholders
            r'[A-Z_]+_HERE',  # Template placeholders
            r'CHANGE_ME',     # Template placeholders
            r'example[_-]?[a-z]+',  # Example values
            r'test[_-]?[a-z]+',     # Test values
            r'dummy[_-]?[a-z]+',    # Dummy values
            r'placeholder',          # Placeholder values
        ]
        
        # File extensions to scan
        self.scan_extensions = {'.py', '.js', '.ts', '.json', '.yaml', '.yml', '.env'}
        
        # Directories to exclude
        self.excluded_dirs = {
            '.git', '__pycache__', 'node_modules', '.venv', 'venv', 
            'build', 'dist', '.cache', 'logs', 'tmp'
        }
    
    def scan_repository(self) -> Dict[str, Any]:
        """Scan the entire repository for credentials"""
        logger.info(f"Starting credential scan of {self.root_path}")
        
        start_time = datetime.now()
        files_scanned = 0
        
        try:
            for file_path in self._get_files_to_scan():
                try:
                    self._scan_file(file_path)
                    files_scanned += 1
                except Exception as e:
                    logger.error(f"Error scanning {file_path}: {e}")
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            # Generate report
            report = {
                'scan_metadata': {
                    'repository_path': str(self.root_path),
                    'scan_start': start_time.isoformat(),
                    'scan_end': end_time.isoformat(),
                    'duration_seconds': duration,
                    'files_scanned': files_scanned
                },
                'security_summary': self._generate_security_summary(),
                'findings': self.findings,
                'recommendations': self._generate_recommendations()
            }
            
            logger.info(f"Scan completed. Found {len(self.findings)} potential issues.")
            return report
            
        except Exception as e:
            logger.error(f"Scan failed: {e}")
            return {
                'scan_metadata': {
                    'repository_path': str(self.root_path),
                    'scan_start': start_time.isoformat(),
                    'error': str(e)
                },
                'findings': [],
                'security_summary': {'status': 'error'}
            }
    
    def _get_files_to_scan(self) -> List[Path]:
        """Get list of files to scan"""
        files_to_scan = []
        
        for root, dirs, files in os.walk(self.root_path):
            # Remove excluded directories
            dirs[:] = [d for d in dirs if d not in self.excluded_dirs]
            
            for file in files:
                file_path = Path(root) / file
                
                # Check if file should be scanned
                if (file_path.suffix in self.scan_extensions or 
                    file.startswith('.env') or
                    file in ['Dockerfile', 'docker-compose.yml']):
                    files_to_scan.append(file_path)
        
        return files_to_scan
    
    def _scan_file(self, file_path: Path):
        """Scan a single file for credentials"""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            # Scan for each credential pattern
            for category, patterns in self.credential_patterns.items():
                for pattern in patterns:
                    matches = re.finditer(pattern, content, re.IGNORECASE | re.MULTILINE)
                    
                    for match in matches:
                        # Extract the credential value
                        credential_value = match.group(1) if match.groups() else match.group(0)
                        
                        # Skip if it's a safe pattern
                        if self._is_safe_pattern(credential_value):
                            continue
                        
                        # Get line number
                        line_num = content[:match.start()].count('\n') + 1
                        
                        # Create finding
                        finding = {
                            'type': 'hardcoded_credential',
                            'category': category,
                            'severity': self._assess_severity(category, credential_value),
                            'file': str(file_path.relative_to(self.root_path)),
                            'line': line_num,
                            'pattern': pattern,
                            'matched_text': match.group(0),
                            'credential_preview': credential_value[:10] + '...' if len(credential_value) > 10 else credential_value,
                            'description': f"Potential {category.replace('_', ' ')} found in {file_path.name}"
                        }
                        
                        self.findings.append(finding)
            
            # Additional checks for suspicious patterns
            self._check_suspicious_patterns(file_path, content)
            
        except Exception as e:
            logger.warning(f"Could not scan {file_path}: {e}")
    
    def _is_safe_pattern(self, value: str) -> bool:
        """Check if a pattern is considered safe (template/placeholder)"""
        for safe_pattern in self.safe_patterns:
            if re.match(safe_pattern, value, re.IGNORECASE):
                return True
        return False
    
    def _assess_severity(self, category: str, value: str) -> str:
        """Assess the severity of a credential finding"""
        # High severity patterns
        high_severity_categories = ['aws_credentials', 'database_urls', 'jwt_secrets']
        
        if category in high_severity_categories:
            return 'high'
        
        # Check for obvious production indicators
        production_indicators = ['prod', 'production', 'live', 'real']
        if any(indicator in value.lower() for indicator in production_indicators):
            return 'high'
        
        # Medium severity for most credentials
        if category in ['api_keys', 'secrets', 'encryption_keys']:
            return 'medium'
        
        # Low severity for passwords (might be examples)
        return 'low'
    
    def _check_suspicious_patterns(self, file_path: Path, content: str):
        """Check for additional suspicious patterns"""
        lines = content.split('\n')
        
        for line_num, line in enumerate(lines, 1):
            line_lower = line.lower()
            
            # Check for suspicious keywords with assignments
            for keyword in self.suspicious_keywords:
                if f'{keyword}=' in line_lower or f'{keyword}:' in line_lower:
                    # Skip if it's clearly a placeholder or comment
                    if any(safe in line_lower for safe in ['todo', 'fixme', 'example', 'placeholder']):
                        continue
                    
                    # Skip if it's using environment variables
                    if 'os.getenv' in line or 'process.env' in line or '${' in line:
                        continue
                    
                    # This might be a suspicious assignment
                    finding = {
                        'type': 'suspicious_assignment',
                        'category': 'potential_credential',
                        'severity': 'low',
                        'file': str(file_path.relative_to(self.root_path)),
                        'line': line_num,
                        'matched_text': line.strip(),
                        'description': f"Suspicious {keyword} assignment in {file_path.name}"
                    }
                    
                    self.findings.append(finding)
    
    def _generate_security_summary(self) -> Dict[str, Any]:
        """Generate security summary"""
        if not self.findings:
            return {
                'status': 'clean',
                'total_findings': 0,
                'severity_breakdown': {'high': 0, 'medium': 0, 'low': 0},
                'categories': {}
            }
        
        severity_counts = {'high': 0, 'medium': 0, 'low': 0}
        category_counts = {}
        
        for finding in self.findings:
            severity = finding.get('severity', 'low')
            category = finding.get('category', 'unknown')
            
            severity_counts[severity] += 1
            category_counts[category] = category_counts.get(category, 0) + 1
        
        # Determine overall status
        if severity_counts['high'] > 0:
            status = 'critical'
        elif severity_counts['medium'] > 0:
            status = 'warning'
        else:
            status = 'review_needed'
        
        return {
            'status': status,
            'total_findings': len(self.findings),
            'severity_breakdown': severity_counts,
            'categories': category_counts
        }
    
    def _generate_recommendations(self) -> List[str]:
        """Generate security recommendations"""
        recommendations = []
        
        if not self.findings:
            recommendations.append("✅ No hardcoded credentials detected. Good security practice!")
            recommendations.append("Continue to use environment variables for all sensitive configuration.")
            return recommendations
        
        # Generic recommendations
        recommendations.extend([
            "🔒 Replace all hardcoded credentials with environment variables",
            "📝 Use the .env.secure.template file as a guide for proper credential management",
            "🔄 Rotate any credentials that may have been exposed",
            "👀 Set up git hooks to prevent credential commits in the future",
            "🔍 Consider using a secrets management service like HashiCorp Vault for production"
        ])
        
        # Specific recommendations based on findings
        severity_counts = self._generate_security_summary()['severity_breakdown']
        
        if severity_counts['high'] > 0:
            recommendations.insert(0, f"🚨 URGENT: {severity_counts['high']} high-severity credential(s) found - address immediately!")
        
        if severity_counts['medium'] > 0:
            recommendations.append(f"⚠️  {severity_counts['medium']} medium-severity issues require attention")
        
        # Category-specific recommendations
        categories = set(finding.get('category', '') for finding in self.findings)
        
        if 'database_urls' in categories:
            recommendations.append("🗄️  Database credentials detected - ensure these are using environment variables")
        
        if 'aws_credentials' in categories:
            recommendations.append("☁️  AWS credentials detected - use IAM roles or secure credential storage")
        
        if 'api_keys' in categories:
            recommendations.append("🔑 API keys detected - store in secure environment variables")
        
        return recommendations

def main():
    """Main function"""
    parser = argparse.ArgumentParser(description='Scan repository for hardcoded credentials')
    parser.add_argument('--path', default='.', help='Path to repository root (default: current directory)')
    parser.add_argument('--output', help='Output file for report (JSON format)')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Initialize scanner
    scanner = CredentialScanner(args.path)
    
    # Run scan
    report = scanner.scan_repository()
    
    # Output results
    if args.output:
        with open(args.output, 'w') as f:
            json.dump(report, f, indent=2)
        logger.info(f"Report saved to {args.output}")
    else:
        print(json.dumps(report, indent=2))
    
    # Print summary
    summary = report['security_summary']
    print(f"\n🔍 Credential Scan Summary:")
    print(f"   Status: {summary['status']}")
    print(f"   Total Findings: {summary['total_findings']}")
    print(f"   High Severity: {summary['severity_breakdown']['high']}")
    print(f"   Medium Severity: {summary['severity_breakdown']['medium']}")
    print(f"   Low Severity: {summary['severity_breakdown']['low']}")
    
    # Print recommendations
    if report.get('recommendations'):
        print(f"\n📋 Recommendations:")
        for rec in report['recommendations'][:5]:  # Show top 5
            print(f"   {rec}")
    
    # Exit with appropriate code
    if summary['status'] in ['critical', 'warning']:
        exit(1)
    else:
        exit(0)

if __name__ == '__main__':
    main()