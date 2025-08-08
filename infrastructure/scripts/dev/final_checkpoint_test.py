#!/usr/bin/env python3
"""Final test for Checkpoint 0.0 completion."""
import sys
import subprocess
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root / "src" / "python"))

from core.config import config
from core.logging import setup_logging, get_logger
from core.database import get_engine
from core.redis_client import redis_client
from core.security.keychain_manager import KeychainManager
from core.gpu_optimization import metal_optimizer

# Colors
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
RESET = '\033[0m'


def test_component(name, test_func):
    """Test a component and report results."""
    try:
        result = test_func()
        if result:
            print(f"{GREEN}✅ {name}: PASSED{RESET}")
            return True
        else:
            print(f"{RED}❌ {name}: FAILED{RESET}")
            return False
    except Exception as e:
        print(f"{RED}❌ {name}: ERROR - {e}{RESET}")
        return False


def test_python_environment():
    """Test Python environment setup."""
    import sys
    return sys.version.startswith("3.12")


def test_homebrew():
    """Test Homebrew installation."""
    result = subprocess.run(["brew", "--version"], capture_output=True)
    return result.returncode == 0


def test_redis():
    """Test Redis connectivity."""
    return redis_client.ping()


def test_database():
    """Test database connectivity."""
    engine = get_engine()
    return engine is not None


def test_logging():
    """Test logging setup."""
    setup_logging(log_level="INFO")
    logger = get_logger(__name__)
    logger.info("Test log message")
    return True


def test_keychain():
    """Test Keychain integration."""
    km = KeychainManager()
    test_key = "checkpoint_test"
    test_value = "test_value"
    
    # Store, retrieve, and delete
    if km.set_secret(test_key, test_value):
        retrieved = km.get_secret(test_key)
        km.delete_secret(test_key)
        return retrieved == test_value
    return False


def test_gpu_optimization():
    """Test GPU optimization detection."""
    return metal_optimizer.is_apple_silicon


def test_development_tools():
    """Test development tools installation."""
    # Import tools to check if they're installed
    try:
        import black
        import isort
        import flake8
        import mypy
        import pytest
        import sphinx
        return True
    except ImportError:
        return False


def test_directories():
    """Test directory structure."""
    dirs = ["data", "logs", "data/processing/temp", "data/processing/output", "scripts", ".github/workflows"]
    for dir_path in dirs:
        if not Path(dir_path).exists():
            return False
    return True


def test_git_setup():
    """Test Git configuration."""
    # Check if .gitignore exists
    if not Path(".gitignore").exists():
        return False
    
    # Check if pre-commit is installed
    if not Path(".git/hooks/pre-commit").exists():
        return False
    
    return True


def main():
    """Run all checkpoint tests."""
    print(f"\n{YELLOW}=== Checkpoint 0.0 Final Verification ==={RESET}\n")
    
    tests = [
        ("Python 3.12 Environment", test_python_environment),
        ("Homebrew Installation", test_homebrew),
        ("Redis Connection", test_redis),
        ("Database Setup", test_database),
        ("Logging Infrastructure", test_logging),
        ("macOS Keychain Integration", test_keychain),
        ("GPU/Metal Detection", test_gpu_optimization),
        ("Development Tools", test_development_tools),
        ("Directory Structure", test_directories),
        ("Git Configuration", test_git_setup),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        if test_component(test_name, test_func):
            passed += 1
    
    print(f"\n{YELLOW}=== Summary ==={RESET}")
    print(f"Tests passed: {passed}/{total}")
    
    if passed == total:
        print(f"\n{GREEN}🎉 Checkpoint 0.0 is COMPLETE and VERIFIED! 🎉{RESET}")
        print(f"\n{GREEN}The development environment is fully configured and ready.{RESET}")
        print(f"\n{YELLOW}Next steps:{RESET}")
        print("1. Review the projectplan-updates.md for completed work")
        print("2. Proceed to Checkpoint 0.01: File & Folder System Architecture")
        print("3. Add your API keys using the Keychain manager")
        return 0
    else:
        print(f"\n{RED}Some tests failed. Please review and fix the issues.{RESET}")
        return 1


if __name__ == "__main__":
    sys.exit(main())