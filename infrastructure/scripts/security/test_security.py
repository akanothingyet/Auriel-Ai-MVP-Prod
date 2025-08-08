#!/usr/bin/env python3
"""Test security implementations."""
import sys
import os
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root / "src" / "python"))

from core.security import (
    KeychainManager, 
    RateLimiter, 
    SessionManager,
    InputValidator,
    secure_file_handler
)
from core.config import config
import tempfile

# Colors for output
GREEN = '\033[92m'
YELLOW = '\033[93m'
RED = '\033[91m'
BLUE = '\033[94m'
RESET = '\033[0m'


def test_keychain_manager():
    """Test Keychain Manager functionality."""
    print(f"\n{BLUE}Testing Keychain Manager...{RESET}")
    
    keychain = KeychainManager("AurielAI_Test")
    
    # Test setting and getting secrets
    test_key = "test_api_key"
    test_value = "test_secret_value_123"
    
    if keychain.set_secret(test_key, test_value):
        print(f"{GREEN}✓ Successfully stored test secret{RESET}")
    else:
        print(f"{RED}✗ Failed to store test secret{RESET}")
        return False
    
    retrieved = keychain.get_secret(test_key)
    if retrieved == test_value:
        print(f"{GREEN}✓ Successfully retrieved test secret{RESET}")
    else:
        print(f"{RED}✗ Failed to retrieve test secret{RESET}")
        return False
    
    # Clean up
    keychain.delete_secret(test_key)
    print(f"{GREEN}✓ Keychain Manager tests passed{RESET}")
    return True


def test_rate_limiter():
    """Test Rate Limiter functionality."""
    print(f"\n{BLUE}Testing Rate Limiter...{RESET}")
    
    limiter = RateLimiter(max_calls=5, time_window=10)
    test_id = "test_user"
    
    # Test allowing calls within limit
    for i in range(5):
        if limiter.is_allowed(test_id):
            print(f"{GREEN}✓ Call {i+1} allowed{RESET}")
        else:
            print(f"{RED}✗ Call {i+1} blocked unexpectedly{RESET}")
            return False
    
    # Test blocking when limit exceeded
    if not limiter.is_allowed(test_id):
        print(f"{GREEN}✓ Call 6 blocked correctly (rate limit){RESET}")
    else:
        print(f"{RED}✗ Call 6 allowed when it should be blocked{RESET}")
        return False
    
    remaining = limiter.get_remaining_calls(test_id)
    print(f"{GREEN}✓ Remaining calls: {remaining}{RESET}")
    
    print(f"{GREEN}✓ Rate Limiter tests passed{RESET}")
    return True


def test_session_manager():
    """Test Session Manager functionality."""
    print(f"\n{BLUE}Testing Session Manager...{RESET}")
    
    manager = SessionManager(session_timeout=5)
    
    # Create session
    session_id = manager.create_session("test_user_123")
    print(f"{GREEN}✓ Created session: {session_id[:10]}...{RESET}")
    
    # Get session
    session = manager.get_session(session_id)
    if session and session.user_id == "test_user_123":
        print(f"{GREEN}✓ Retrieved session successfully{RESET}")
    else:
        print(f"{RED}✗ Failed to retrieve session{RESET}")
        return False
    
    # Delete session
    if manager.delete_session(session_id):
        print(f"{GREEN}✓ Deleted session successfully{RESET}")
    else:
        print(f"{RED}✗ Failed to delete session{RESET}")
        return False
    
    print(f"{GREEN}✓ Session Manager tests passed{RESET}")
    return True


def test_input_validator():
    """Test Input Validator functionality."""
    print(f"\n{BLUE}Testing Input Validator...{RESET}")
    
    # Test filename validation
    valid_filenames = ["test.mp4", "video_123.mov", "clip-1.avi"]
    invalid_filenames = ["../test.mp4", "test/../../etc/passwd", "test\x00.mp4"]
    
    for filename in valid_filenames:
        if InputValidator.validate_filename(filename, ['.mp4', '.mov', '.avi']):
            print(f"{GREEN}✓ Valid filename accepted: {filename}{RESET}")
        else:
            print(f"{RED}✗ Valid filename rejected: {filename}{RESET}")
            return False
    
    for filename in invalid_filenames:
        if not InputValidator.validate_filename(filename):
            print(f"{GREEN}✓ Invalid filename rejected: {filename}{RESET}")
        else:
            print(f"{RED}✗ Invalid filename accepted: {filename}{RESET}")
            return False
    
    # Test email validation
    if InputValidator.validate_email("test@example.com"):
        print(f"{GREEN}✓ Valid email accepted{RESET}")
    else:
        print(f"{RED}✗ Valid email rejected{RESET}")
        return False
    
    if not InputValidator.validate_email("invalid.email"):
        print(f"{GREEN}✓ Invalid email rejected{RESET}")
    else:
        print(f"{RED}✗ Invalid email accepted{RESET}")
        return False
    
    # Test URL validation
    if InputValidator.validate_url("https://example.com"):
        print(f"{GREEN}✓ Valid URL accepted{RESET}")
    else:
        print(f"{RED}✗ Valid URL rejected{RESET}")
        return False
    
    print(f"{GREEN}✓ Input Validator tests passed{RESET}")
    return True


def test_secure_file_handler():
    """Test Secure File Handler functionality."""
    print(f"\n{BLUE}Testing Secure File Handler...{RESET}")
    
    # Create test file
    test_content = b"Test file content for security testing"
    temp_file = secure_file_handler.SecureFileHandler.create_secure_temp_file(suffix='.txt')
    
    with open(temp_file, 'wb') as f:
        f.write(test_content)
    
    print(f"{GREEN}✓ Created secure temp file: {temp_file}{RESET}")
    
    # Test file hash
    file_hash = secure_file_handler.SecureFileHandler.calculate_file_hash(temp_file)
    if file_hash:
        print(f"{GREEN}✓ Calculated file hash: {file_hash[:16]}...{RESET}")
    else:
        print(f"{RED}✗ Failed to calculate file hash{RESET}")
        return False
    
    # Test file size validation
    if secure_file_handler.SecureFileHandler.validate_file_size(temp_file, 1.0):
        print(f"{GREEN}✓ File size validation passed{RESET}")
    else:
        print(f"{RED}✗ File size validation failed{RESET}")
        return False
    
    # Test secure delete
    if secure_file_handler.SecureFileHandler.secure_delete(temp_file):
        print(f"{GREEN}✓ Secure delete successful{RESET}")
    else:
        print(f"{RED}✗ Secure delete failed{RESET}")
        return False
    
    print(f"{GREEN}✓ Secure File Handler tests passed{RESET}")
    return True


def test_config_validation():
    """Test configuration validation."""
    print(f"\n{BLUE}Testing Config Validation...{RESET}")
    
    # Test valid key
    try:
        value = config.get("TEST_KEY", "default")
        print(f"{GREEN}✓ Config get with valid key successful{RESET}")
    except ValueError:
        print(f"{RED}✗ Config get with valid key failed{RESET}")
        return False
    
    # Test invalid key
    try:
        config.get("", "default")
        print(f"{RED}✗ Config accepted empty key{RESET}")
        return False
    except ValueError:
        print(f"{GREEN}✓ Config rejected empty key{RESET}")
    
    print(f"{GREEN}✓ Config Validation tests passed{RESET}")
    return True


def main():
    """Run all security tests."""
    print(f"\n{BLUE}{'=' * 60}{RESET}")
    print(f"{BLUE}Auriel AI Security Tests{RESET}")
    print(f"{BLUE}{'=' * 60}{RESET}")
    
    tests = [
        test_keychain_manager,
        test_rate_limiter,
        test_session_manager,
        test_input_validator,
        test_secure_file_handler,
        test_config_validation
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            if test():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"{RED}✗ Test {test.__name__} failed with error: {e}{RESET}")
            failed += 1
    
    print(f"\n{BLUE}{'=' * 60}{RESET}")
    print(f"{BLUE}Test Summary{RESET}")
    print(f"{BLUE}{'=' * 60}{RESET}")
    print(f"{GREEN}Passed: {passed}{RESET}")
    print(f"{RED}Failed: {failed}{RESET}")
    
    if failed == 0:
        print(f"\n{GREEN}✅ All security tests passed!{RESET}")
        return 0
    else:
        print(f"\n{RED}❌ Some tests failed. Please review and fix.{RESET}")
        return 1


if __name__ == "__main__":
    sys.exit(main())