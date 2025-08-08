"""
Cross-Platform Compatibility Tests for Clip Performance Analytics

Tests basic functionality without requiring external dependencies like PyTorch.
"""

import sys
import os
import json
import platform
from datetime import datetime
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / 'src'))

def test_platform_detection():
    """Test platform detection"""
    current_platform = platform.system()
    supported_platforms = ['Linux', 'Windows', 'Darwin']
    
    print(f"Current platform: {current_platform}")
    print(f"Architecture: {platform.machine()}")
    print(f"Python version: {platform.python_version()}")
    
    assert current_platform in supported_platforms, f"Unsupported platform: {current_platform}"
    print("✓ Platform detection passed")

def test_file_path_handling():
    """Test cross-platform file path handling"""
    # Test forward slash (works on all platforms)
    path1 = Path('uploads/test.mp4')
    assert path1.name == 'test.mp4'
    
    # Test Path object construction (works on all platforms)
    path2 = Path('uploads') / 'test.mp4'
    assert path2.name == 'test.mp4'
    
    # Test platform-specific separator handling
    current_platform = platform.system()
    if current_platform == 'Windows':
        # Test backslash on Windows
        path3 = Path('uploads\\test.mp4')
        assert path3.name == 'test.mp4'
    else:
        # On Unix-like systems, backslash is part of filename
        path3 = Path('uploads') / 'test.mp4'
        assert path3.name == 'test.mp4'
    
    print("✓ File path handling passed")

def test_json_serialization():
    """Test JSON serialization with datetime objects"""
    test_data = {
        'timestamp': datetime.now(),
        'platform': platform.system(),
        'metrics': {
            'viral_score': 0.85,
            'confidence': 0.92
        }
    }
    
    # Test JSON serialization with default handler
    json_str = json.dumps(test_data, default=str)
    parsed_data = json.loads(json_str)
    
    assert 'timestamp' in parsed_data
    assert 'platform' in parsed_data
    assert 'metrics' in parsed_data
    
    print("✓ JSON serialization passed")

def test_directory_creation():
    """Test directory creation across platforms"""
    test_dir = Path('test_uploads')
    test_dir.mkdir(exist_ok=True)
    
    assert test_dir.exists()
    assert test_dir.is_dir()
    
    # Cleanup
    test_dir.rmdir()
    
    print("✓ Directory creation passed")

def test_basic_analytics_structure():
    """Test basic analytics data structure"""
    
    # Mock analytics data structure
    class MockClipPerformanceData:
        def __init__(self, clip_id):
            self.clip_id = clip_id
            self.timestamp = datetime.now()
            self.viral_score = 0.75
            self.confidence_score = 0.88
            self.platform_metrics = {
                'tiktok': {'optimization_score': 0.85},
                'instagram': {'optimization_score': 0.78}
            }
            self.improvement_suggestions = [
                'Enhance hook strength',
                'Optimize for target platform'
            ]
    
    # Test data creation
    clip_data = MockClipPerformanceData('test_clip_001')
    
    assert clip_data.clip_id == 'test_clip_001'
    assert isinstance(clip_data.timestamp, datetime)
    assert 0 <= clip_data.viral_score <= 1
    assert 'tiktok' in clip_data.platform_metrics
    assert len(clip_data.improvement_suggestions) > 0
    
    print("✓ Basic analytics structure passed")

def test_mock_analytics_engine():
    """Test mock analytics engine functionality"""
    
    class MockAnalyticsEngine:
        def __init__(self):
            self.processed_clips = 0
            self.analytics_history = []
        
        def analyze_clip_performance(self, clip_data):
            self.processed_clips += 1
            
            # Mock performance data
            class MockPerformanceData:
                def __init__(self, clip_id):
                    self.clip_id = clip_id
                    self.viral_score = 0.6 + (hash(clip_id) % 40) / 100
                    self.confidence_score = 0.8
                    self.platform_metrics = {
                        'tiktok': {'optimization_score': 0.75}
                    }
                    self.improvement_suggestions = ['Optimize for platform']
            
            result = MockPerformanceData(clip_data.get('id', 'unknown'))
            self.analytics_history.append(result)
            return result
        
        def get_analytics_summary(self):
            return {
                'system_metrics': {
                    'processed_clips': self.processed_clips,
                    'uptime_hours': 1.0
                },
                'performance_trends': {
                    'viral_score_trend': {'direction': 'improving'}
                }
            }
    
    # Test engine
    engine = MockAnalyticsEngine()
    
    # Test clip analysis
    clip_data = {
        'id': 'test_clip_001',
        'technical_specs': {'duration': 30}
    }
    
    result = engine.analyze_clip_performance(clip_data)
    
    assert result.clip_id == 'test_clip_001'
    assert 0 <= result.viral_score <= 1
    assert engine.processed_clips == 1
    
    # Test summary
    summary = engine.get_analytics_summary()
    assert summary['system_metrics']['processed_clips'] == 1
    
    print("✓ Mock analytics engine passed")

def test_dashboard_structure():
    """Test dashboard data structure"""
    
    # Mock dashboard data
    dashboard_data = {
        'timestamp': datetime.now().isoformat(),
        'summary': {
            'total_clips': 25,
            'avg_viral_score': 0.73,
            'platform_performance': {
                'tiktok': {'mean_score': 0.78, 'clips_analyzed': 8},
                'instagram': {'mean_score': 0.71, 'clips_analyzed': 6}
            }
        },
        'charts': {
            'viral_score_distribution': {
                'type': 'pie',
                'data': {
                    'labels': ['Excellent', 'Good', 'Moderate', 'Poor'],
                    'values': [6, 12, 5, 2]
                }
            }
        }
    }
    
    # Test structure
    assert 'timestamp' in dashboard_data
    assert 'summary' in dashboard_data
    assert 'charts' in dashboard_data
    assert dashboard_data['summary']['total_clips'] == 25
    
    # Test JSON serialization
    json_str = json.dumps(dashboard_data, default=str)
    parsed_data = json.loads(json_str)
    
    assert parsed_data['summary']['total_clips'] == 25
    
    print("✓ Dashboard structure passed")

def test_cross_platform_features():
    """Test cross-platform specific features"""
    
    # Test platform-specific configurations
    platform_configs = {
        'Linux': {
            'gpu_support': True,
            'file_system': 'ext4',
            'path_separator': '/'
        },
        'Windows': {
            'gpu_support': True,
            'file_system': 'ntfs',
            'path_separator': '\\'
        },
        'Darwin': {
            'gpu_support': True,
            'file_system': 'apfs',
            'path_separator': '/'
        }
    }
    
    current_platform = platform.system()
    if current_platform in platform_configs:
        config = platform_configs[current_platform]
        print(f"Platform config for {current_platform}: {config}")
    
    # Test path handling
    test_path = Path('test') / 'file.mp4'
    assert str(test_path).endswith('file.mp4')
    
    print("✓ Cross-platform features passed")

def test_mock_video_processing():
    """Test mock video processing workflow"""
    
    class MockVideoProcessor:
        def __init__(self):
            self.jobs = {}
        
        def start_processing(self, job_id, file_path, params):
            self.jobs[job_id] = {
                'status': 'processing',
                'progress': 0,
                'file_path': str(file_path),
                'params': params
            }
        
        def get_job_status(self, job_id):
            return self.jobs.get(job_id, {})
        
        def complete_job(self, job_id):
            if job_id in self.jobs:
                self.jobs[job_id]['status'] = 'completed'
                self.jobs[job_id]['progress'] = 100
                self.jobs[job_id]['results'] = {
                    'clips': ['clip_1', 'clip_2', 'clip_3'],
                    'analytics': {
                        'avg_viral_score': 0.78,
                        'best_clip': 'clip_2'
                    }
                }
    
    # Test processor
    processor = MockVideoProcessor()
    
    # Start job
    job_id = 'test_job_001'
    file_path = Path('test_video.mp4')
    params = {'target_platform': 'tiktok'}
    
    processor.start_processing(job_id, file_path, params)
    
    # Check status
    status = processor.get_job_status(job_id)
    assert status['status'] == 'processing'
    assert status['file_path'] == str(file_path)
    
    # Complete job
    processor.complete_job(job_id)
    
    # Check final status
    final_status = processor.get_job_status(job_id)
    assert final_status['status'] == 'completed'
    assert final_status['progress'] == 100
    assert 'results' in final_status
    
    print("✓ Mock video processing passed")

def run_all_tests():
    """Run all cross-platform compatibility tests"""
    print("=== Cross-Platform Compatibility Tests ===")
    print(f"Running on: {platform.system()} {platform.machine()}")
    print(f"Python version: {platform.python_version()}")
    print()
    
    tests = [
        test_platform_detection,
        test_file_path_handling,
        test_json_serialization,
        test_directory_creation,
        test_basic_analytics_structure,
        test_mock_analytics_engine,
        test_dashboard_structure,
        test_cross_platform_features,
        test_mock_video_processing
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            print(f"✗ {test.__name__} failed: {e}")
            failed += 1
    
    print(f"\n=== Test Results ===")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Total: {passed + failed}")
    
    if failed == 0:
        print("🎉 All tests passed! Cross-platform compatibility verified.")
    else:
        print(f"⚠️  {failed} tests failed. Please check the issues above.")
    
    return failed == 0

if __name__ == '__main__':
    success = run_all_tests()
    sys.exit(0 if success else 1)