#!/usr/bin/env python3
"""
Test script for Checkpoint 0.01 additions.
Tests all new implementations and runs security checks.
"""

import os
import sys
import json
import tempfile
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from backend.python.core.logging import get_logger
from backend.python.core.temp_file_manager import TempFileManager, get_temp_manager
from backend.python.core.config_manager import ConfigManager, get_config_manager
from backend.python.core.user_preferences import UserPreferences, get_user_preferences, PreferenceCategory
from tests.fixtures import (
    load_fixture, load_json_fixture, create_mock_video_metadata,
    generate_mock_transcript, generate_mock_face_detection_results
)

logger = get_logger(__name__)


def test_temp_file_manager():
    """Test the temporary file management system."""
    print("\n\033[94mTesting Temporary File Manager\033[0m")
    print("=" * 60)
    
    try:
        # Create temp manager
        temp_mgr = TempFileManager(cleanup_interval_hours=0.1)  # Short interval for testing
        
        # Test file creation
        temp_file = temp_mgr.create_temp_file(prefix="test_", suffix=".txt")
        print(f"\033[92m✓ Created temp file: {temp_file}\033[0m")
        
        # Write data
        temp_file.write_text("Test data")
        assert temp_file.exists()
        print("\033[92m✓ Temp file written successfully\033[0m")
        
        # Test directory creation
        temp_dir = temp_mgr.create_temp_dir(prefix="test_dir_")
        print(f"\033[92m✓ Created temp directory: {temp_dir}\033[0m")
        
        # Test subdirectory
        video_file = temp_mgr.create_temp_file(prefix="video_", suffix=".mp4", subdir="videos")
        print(f"\033[92m✓ Created file in subdirectory: {video_file}\033[0m")
        
        # Test usage stats
        stats = temp_mgr.get_temp_usage()
        print(f"\033[92m✓ Usage stats: {stats['file_count']} files, {stats['total_size_mb']:.2f} MB\033[0m")
        
        # Test cleanup
        temp_mgr.cleanup_old_files(max_age_hours=0)
        print("\033[92m✓ Cleanup completed successfully\033[0m")
        
        # Stop cleanup thread
        temp_mgr.stop_cleanup_thread()
        
        return True
        
    except Exception as e:
        print(f"\033[91m✗ Temp file manager test failed: {e}\033[0m")
        return False


def test_config_manager():
    """Test the configuration override system."""
    print("\n\033[94mTesting Configuration Manager\033[0m")
    print("=" * 60)
    
    try:
        # Create config manager
        config_mgr = ConfigManager()
        
        # Test getting values
        env = config_mgr.get('app.environment', 'default')
        print(f"\033[92m✓ Got config value: app.environment = {env}\033[0m")
        
        # Test setting override
        config_mgr.set('test.value', 'test123')
        test_val = config_mgr.get('test.value')
        assert test_val == 'test123'
        print(f"\033[92m✓ Set and retrieved override: test.value = {test_val}\033[0m")
        
        # Test nested override
        config_mgr.override({
            'test': {
                'nested': {
                    'value': 42
                }
            }
        })
        nested_val = config_mgr.get('test.nested.value')
        assert nested_val == 42
        print(f"\033[92m✓ Nested override working: test.nested.value = {nested_val}\033[0m")
        
        # Test source info
        sources = config_mgr.get_source_info()
        print("\033[92m✓ Configuration sources:\033[0m")
        for source in sources:
            print(f"  - {source['name']}: {source['items']} items (priority {source['priority']})")
        
        # Reset overrides
        config_mgr.reset_overrides()
        print("\033[92m✓ Reset overrides successfully\033[0m")
        
        return True
        
    except Exception as e:
        print(f"\033[91m✗ Config manager test failed: {e}\033[0m")
        return False


def test_user_preferences():
    """Test the user preferences system."""
    print("\n\033[94mTesting User Preferences\033[0m")
    print("=" * 60)
    
    try:
        # Create preferences manager with test directory
        test_dir = Path(tempfile.mkdtemp()) / 'test_prefs'
        prefs = UserPreferences(preferences_dir=str(test_dir))
        
        # Test getting default
        theme = prefs.get('theme')
        print(f"\033[92m✓ Got default preference: theme = {theme}\033[0m")
        
        # Test setting preference
        success = prefs.set('theme', 'dark')
        assert success
        assert prefs.get('theme') == 'dark'
        print("\033[92m✓ Set preference successfully\033[0m")
        
        # Test invalid preference
        success = prefs.set('theme', 'invalid_theme')
        assert not success
        print("\033[92m✓ Invalid preference rejected\033[0m")
        
        # Test numeric validation
        success = prefs.set('max_concurrent_videos', 5)
        assert success
        success = prefs.set('max_concurrent_videos', 20)  # Over max
        assert not success
        print("\033[92m✓ Numeric validation working\033[0m")
        
        # Test category retrieval
        video_prefs = prefs.get_by_category(PreferenceCategory.VIDEO_PROCESSING)
        print(f"\033[92m✓ Retrieved {len(video_prefs)} video processing preferences\033[0m")
        
        # Test schema
        schema = prefs.get_schema('max_concurrent_videos')
        if schema:
            print(f"\033[92m✓ Schema retrieved: {schema.name} ({schema.type})\033[0m")
        
        # Clean up
        import shutil
        shutil.rmtree(test_dir.parent)
        
        return True
        
    except Exception as e:
        print(f"\033[91m✗ User preferences test failed: {e}\033[0m")
        return False


def test_mock_data_fixtures():
    """Test the mock data organization."""
    print("\n\033[94mTesting Mock Data Fixtures\033[0m")
    print("=" * 60)
    
    try:
        # Test config fixture
        config_path = load_fixture('configs', 'test_config.yaml')
        print(f"\033[92m✓ Loaded config fixture: {config_path}\033[0m")
        
        # Test API response fixture
        api_response = load_json_fixture('api_responses', 'twitter_post_response.json')
        assert api_response['success'] == True
        print(f"\033[92m✓ Loaded API response fixture: {api_response['data']['id']}\033[0m")
        
        # Test mock generators
        metadata = create_mock_video_metadata(duration=120)
        assert metadata['duration'] == 120
        print(f"\033[92m✓ Generated mock video metadata: {metadata['width']}x{metadata['height']}\033[0m")
        
        # Test transcript generator
        transcript = generate_mock_transcript(duration=10)
        assert len(transcript) == 25  # 2.5 words per second * 10 seconds
        print(f"\033[92m✓ Generated mock transcript: {len(transcript)} segments\033[0m")
        
        # Test face detection generator
        faces = generate_mock_face_detection_results(num_faces=2, num_frames=10)
        assert len(faces) == 10
        assert len(faces[0]['faces']) == 2
        print(f"\033[92m✓ Generated face detection results: {len(faces)} frames\033[0m")
        
        return True
        
    except Exception as e:
        print(f"\033[91m✗ Mock data fixtures test failed: {e}\033[0m")
        return False


def test_directory_structure():
    """Test that all required directories exist."""
    print("\n\033[94mTesting Directory Structure\033[0m")
    print("=" * 60)
    
    project_root = Path(__file__).parent.parent.parent
    
    required_dirs = [
        # Agent test directories
        'tests/unit/agents/security',
        'tests/unit/agents/architecture',
        'tests/integration/agents/security',
        'tests/integration/agents/video_processing',
        # Mock data directories
        'tests/fixtures/video',
        'tests/fixtures/audio',
        'tests/fixtures/images',
        'tests/fixtures/configs',
        'tests/fixtures/api_responses',
        'tests/fixtures/database',
        # Documentation script directory
        'scripts/documentation',
    ]
    
    all_exist = True
    for dir_path in required_dirs:
        full_path = project_root / dir_path
        if full_path.exists():
            print(f"\033[92m✓ {dir_path}\033[0m")
        else:
            print(f"\033[91m✗ {dir_path} NOT FOUND\033[0m")
            all_exist = False
            
    return all_exist


def test_file_permissions():
    """Test file permissions on new additions."""
    print("\n\033[94mTesting File Permissions\033[0m")
    print("=" * 60)
    
    import stat
    project_root = Path(__file__).parent.parent.parent
    
    # Check script permissions
    scripts = [
        'scripts/documentation/generate_docs.py',
        'scripts/security/test_checkpoint_0.01_additions.py',
    ]
    
    all_good = True
    for script_path in scripts:
        full_path = project_root / script_path
        if full_path.exists():
            mode = stat.S_IMODE(full_path.stat().st_mode)
            is_executable = bool(mode & stat.S_IXUSR)
            if is_executable:
                print(f"\033[92m✓ {script_path}: executable\033[0m")
            else:
                print(f"\033[93m⚠️  {script_path}: not executable\033[0m")
                all_good = False
        else:
            print(f"\033[91m✗ {script_path}: not found\033[0m")
            all_good = False
            
    return all_good


def run_security_scan():
    """Run security scan on new code."""
    print("\n\033[94mRunning Security Scan\033[0m")
    print("=" * 60)
    
    project_root = Path(__file__).parent.parent.parent
    new_files = [
        'src/python/core/temp_file_manager.py',
        'src/python/core/config_manager.py',
        'src/python/core/user_preferences.py',
    ]
    
    issues = []
    
    for file_path in new_files:
        full_path = project_root / file_path
        if full_path.exists():
            content = full_path.read_text()
            
            # Check for hardcoded secrets
            secret_patterns = ['password=', 'api_key=', 'secret=', 'token=']
            for pattern in secret_patterns:
                if pattern in content.lower() and '=' in content:
                    # Check if it's not just a parameter name
                    lines = content.split('\n')
                    for line in lines:
                        if pattern in line.lower() and '=' in line and not 'def ' in line:
                            if not any(safe in line for safe in ['None', 'default', 'get(', 'os.getenv']):
                                issues.append(f"{file_path}: Possible hardcoded secret in line: {line.strip()}")
            
            # Check for unsafe file operations
            if 'eval(' in content or 'exec(' in content:
                issues.append(f"{file_path}: Uses potentially unsafe eval/exec")
                
            # Check for proper path handling
            if 'os.path.join' in content and 'pathlib' in content:
                print(f"\033[93m⚠️  {file_path}: Mixed path handling (os.path and pathlib)\033[0m")
                
            print(f"\033[92m✓ Scanned {file_path}\033[0m")
        else:
            print(f"\033[91m✗ {file_path}: not found\033[0m")
            
    if issues:
        print("\n\033[91mSecurity issues found:\033[0m")
        for issue in issues:
            print(f"  - {issue}")
        return False
    else:
        print("\033[92m✓ No security issues found\033[0m")
        return True


def main():
    """Run all tests."""
    print("\033[94mCheckpoint 0.01 Additions Test Suite\033[0m")
    print("\033[94m" + "=" * 60 + "\033[0m")
    
    tests = [
        ("Directory Structure", test_directory_structure),
        ("Temporary File Manager", test_temp_file_manager),
        ("Configuration Manager", test_config_manager),
        ("User Preferences", test_user_preferences),
        ("Mock Data Fixtures", test_mock_data_fixtures),
        ("File Permissions", test_file_permissions),
        ("Security Scan", run_security_scan),
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"\033[91m✗ {test_name} failed with exception: {e}\033[0m")
            results.append((test_name, False))
    
    # Summary
    print("\n\033[94mTest Summary\033[0m")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "\033[92m✅ PASSED\033[0m" if result else "\033[91m❌ FAILED\033[0m"
        print(f"{test_name}: {status}")
    
    print(f"\n\033[94mTotal: {passed}/{total} tests passed\033[0m")
    
    if passed == total:
        print("\033[92m✅ All tests passed!\033[0m")
        return 0
    else:
        print("\033[91m❌ Some tests failed\033[0m")
        return 1


if __name__ == "__main__":
    sys.exit(main())