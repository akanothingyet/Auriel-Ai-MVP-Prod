#!/usr/bin/env python3
"""Test security of directory structure."""

import os
import sys
import stat
from pathlib import Path

# Add the project root to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from backend.python.core.security import SecurityConfigValidator


def check_directory_permissions():
    """Check that directories have appropriate permissions."""
    project_root = Path(__file__).parent.parent.parent
    
    issues = []
    
    # Define expected permissions for different directory types
    expected_permissions = {
        'config': 0o750,
        'data': 0o750,
        'data/uploads': 0o750,
        'data/processing': 0o750,
        'data/processed': 0o750,
        'data/cache': 0o750,
        'data/analytics': 0o750,
        'data/agents': 0o750,
        'backups': 0o700,
        'logs': 0o755,
    }
    
    print("\033[94mChecking Directory Permissions\033[0m")
    print("=" * 60)
    
    for dir_path, expected_mode in expected_permissions.items():
        full_path = project_root / dir_path
        if full_path.exists():
            current_mode = stat.S_IMODE(full_path.stat().st_mode)
            if current_mode != expected_mode:
                issues.append(f"{dir_path}: Expected {oct(expected_mode)}, got {oct(current_mode)}")
                print(f"\033[93m⚠️  {dir_path}: {oct(current_mode)} (expected {oct(expected_mode)})\033[0m")
            else:
                print(f"\033[92m✓ {dir_path}: {oct(current_mode)}\033[0m")
        else:
            print(f"\033[93m⚠️  {dir_path}: Directory not found\033[0m")
    
    # Check database file permissions
    db_path = project_root / 'data' / 'auriel_ai.db'
    if db_path.exists():
        db_mode = stat.S_IMODE(db_path.stat().st_mode)
        if db_mode != 0o600:
            issues.append(f"Database file: Expected 0o600, got {oct(db_mode)}")
            print(f"\033[93m⚠️  Database: {oct(db_mode)} (expected 0o600)\033[0m")
        else:
            print(f"\033[92m✓ Database: {oct(db_mode)}\033[0m")
    
    return issues


def test_security_config():
    """Test security configuration loading and validation."""
    print("\n\033[94mTesting Security Configuration\033[0m")
    print("=" * 60)
    
    try:
        # Get the correct config path
        project_root = Path(__file__).parent.parent.parent
        config_path = project_root / 'config'
        
        validator = SecurityConfigValidator(str(config_path))
        config = validator.load_security_config('development')
        
        # Test specific settings
        tests = [
            ('Session timeout', validator.get_security_setting('security.session.timeout_minutes'), 1440),
            ('Rate limiting enabled', validator.get_security_setting('security.rate_limiting.enabled'), True),
            ('Default rate limit', validator.get_security_setting('security.rate_limiting.default_limit'), 100),
            ('Max upload size', validator.get_security_setting('security.validation.max_upload_size_mb'), 5000),
            ('Secure delete passes', validator.get_security_setting('security.file_security.secure_delete_passes'), 3),
            ('Log sensitive data', validator.get_security_setting('security.logging.log_sensitive_data'), False),
        ]
        
        all_passed = True
        for test_name, actual, expected in tests:
            if actual == expected:
                print(f"\033[92m✓ {test_name}: {actual}\033[0m")
            else:
                print(f"\033[91m✗ {test_name}: Expected {expected}, got {actual}\033[0m")
                all_passed = False
        
        return all_passed
        
    except Exception as e:
        print(f"\033[91m✗ Failed to load security config: {e}\033[0m")
        return False


def check_gitignore():
    """Check that sensitive directories are in .gitignore."""
    print("\n\033[94mChecking .gitignore Configuration\033[0m")
    print("=" * 60)
    
    project_root = Path(__file__).parent.parent.parent
    gitignore_path = project_root / '.gitignore'
    
    required_entries = ['data/', 'backups/', 'logs/', '*.db', '.env']
    
    if gitignore_path.exists():
        with open(gitignore_path, 'r') as f:
            gitignore_content = f.read()
        
        all_found = True
        for entry in required_entries:
            if entry in gitignore_content:
                print(f"\033[92m✓ {entry} is ignored\033[0m")
            else:
                print(f"\033[91m✗ {entry} is NOT ignored\033[0m")
                all_found = False
        
        return all_found
    else:
        print("\033[91m✗ .gitignore file not found!\033[0m")
        return False


def main():
    """Run all security tests."""
    print("\033[94mAuriel AI Directory Security Test\033[0m")
    print("\033[94m" + "=" * 60 + "\033[0m\n")
    
    # Check directory permissions
    permission_issues = check_directory_permissions()
    
    # Test security configuration
    config_ok = test_security_config()
    
    # Check gitignore
    gitignore_ok = check_gitignore()
    
    # Summary
    print("\n\033[94mSecurity Test Summary\033[0m")
    print("=" * 60)
    
    if not permission_issues and config_ok and gitignore_ok:
        print("\033[92m✅ All security tests passed!\033[0m")
        return 0
    else:
        if permission_issues:
            print(f"\033[91m❌ Found {len(permission_issues)} permission issues\033[0m")
            print("   Run: ./scripts/security/set_directory_permissions.sh")
        if not config_ok:
            print("\033[91m❌ Security configuration test failed\033[0m")
        if not gitignore_ok:
            print("\033[91m❌ .gitignore configuration incomplete\033[0m")
        return 1


if __name__ == "__main__":
    sys.exit(main())