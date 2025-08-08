"""
Comprehensive test suite for Clip Performance Analytics System

Tests cross-platform compatibility, core functionality, and integration.
"""

import pytest
import sys
import os
import json
import time
import platform
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / 'src'))

# Import components to test
try:
    from agents.ai_ml.clip_performance_analytics.clip_performance_analytics_engine import (
        ClipPerformanceAnalyticsEngine, PerformanceAnalyticsConfig, ClipPerformanceData
    )
    from agents.ai_ml.clip_performance_analytics.viral_score_tracker import ViralScoreTracker
    from agents.ai_ml.clip_performance_analytics.pattern_success_correlator import PatternSuccessCorrelator
    from agents.ai_ml.clip_performance_analytics.platform_optimization_analyzer import PlatformOptimizationAnalyzer
    from agents.ai_ml.clip_performance_analytics.performance_metrics_tracker import PerformanceMetricsTracker
    from agents.ai_ml.clip_performance_analytics.ab_testing_framework import ABTestingFramework
    from gui.clip_performance_analytics_dashboard import ClipPerformanceAnalyticsDashboard
    from gui.app_integrated_clip_analytics import IntegratedClipAnalyticsApp
except ImportError as e:
    print(f"Import error: {e}")
    # Skip tests if components not available
    pytest.skip("Analytics components not available", allow_module_level=True)

class TestClipPerformanceAnalyticsEngine:
    """Test the main analytics engine"""
    
    def test_engine_initialization(self):
        """Test engine initialization with different configurations"""
        # Test default configuration
        engine = ClipPerformanceAnalyticsEngine()
        assert engine is not None
        assert engine.config is not None
        assert len(engine.config.platforms) > 0
        
        # Test custom configuration
        config = PerformanceAnalyticsConfig(
            platforms=['tiktok', 'instagram'],
            viral_score_threshold=0.8,
            enable_real_time_tracking=False
        )
        engine = ClipPerformanceAnalyticsEngine(config)
        assert engine.config.platforms == ['tiktok', 'instagram']
        assert engine.config.viral_score_threshold == 0.8
        assert engine.config.enable_real_time_tracking is False
    
    def test_analyze_clip_performance(self):
        """Test clip performance analysis"""
        engine = ClipPerformanceAnalyticsEngine()
        
        # Mock clip data
        clip_data = {
            'id': 'test_clip_001',
            'technical_specs': {
                'duration': 30,
                'resolution': '1920x1080',
                'frame_rate': 30,
                'file_size': 50000000
            },
            'content_analysis': {
                'hook_strength': 0.8,
                'story_completeness': 0.7,
                'visual_appeal': 0.9
            },
            'target_platform': 'tiktok'
        }
        
        # Test analysis
        result = engine.analyze_clip_performance(clip_data)
        
        assert isinstance(result, ClipPerformanceData)
        assert result.clip_id == 'test_clip_001'
        assert 0 <= result.viral_score <= 1
        assert 0 <= result.confidence_score <= 1
        assert isinstance(result.platform_metrics, dict)
        assert isinstance(result.improvement_suggestions, list)
    
    def test_get_analytics_summary(self):
        """Test analytics summary generation"""
        engine = ClipPerformanceAnalyticsEngine()
        
        # Add some mock data
        clip_data = {
            'id': 'test_clip_001',
            'technical_specs': {'duration': 30},
            'content_analysis': {'hook_strength': 0.8}
        }
        
        engine.analyze_clip_performance(clip_data)
        
        # Get summary
        summary = engine.get_analytics_summary()
        
        assert isinstance(summary, dict)
        assert 'system_metrics' in summary
        assert 'performance_trends' in summary
        assert summary['system_metrics']['processed_clips'] > 0
    
    def test_export_analytics_data(self):
        """Test analytics data export"""
        engine = ClipPerformanceAnalyticsEngine()
        
        # Add mock data
        clip_data = {
            'id': 'test_clip_001',
            'technical_specs': {'duration': 30}
        }
        engine.analyze_clip_performance(clip_data)
        
        # Test export
        export_data = engine.export_analytics_data('json')
        
        assert isinstance(export_data, str)
        
        # Parse JSON to verify structure
        data = json.loads(export_data)
        assert 'export_timestamp' in data
        assert 'analytics_summary' in data
        assert 'performance_history' in data

class TestViralScoreTracker:
    """Test viral score tracking"""
    
    def test_viral_score_calculation(self):
        """Test viral score calculation"""
        tracker = ViralScoreTracker()
        
        # Mock clip data
        clip_data = {
            'content_features': {
                'hook_presence': 0.8,
                'story_completeness': 0.7,
                'emotional_arc': 0.9
            },
            'engagement_features': {
                'predicted_retention': 0.75,
                'shareability_score': 0.8
            }
        }
        
        score = tracker.calculate_viral_score(clip_data)
        
        assert isinstance(score, float)
        assert 0 <= score <= 1
    
    def test_score_distribution(self):
        """Test score distribution analysis"""
        tracker = ViralScoreTracker()
        
        # Generate multiple scores
        for i in range(10):
            clip_data = {
                'id': f'clip_{i}',
                'content_features': {
                    'hook_presence': 0.5 + (i * 0.05),
                    'story_completeness': 0.6 + (i * 0.03)
                }
            }
            tracker.calculate_viral_score(clip_data)
        
        # Get distribution
        distribution = tracker.get_score_distribution()
        
        assert isinstance(distribution, dict)
        assert 'total_clips' in distribution
        assert 'distribution' in distribution
        assert distribution['total_clips'] == 10

class TestPlatformOptimizationAnalyzer:
    """Test platform optimization analysis"""
    
    def test_platform_analysis(self):
        """Test platform-specific analysis"""
        analyzer = PlatformOptimizationAnalyzer(['tiktok', 'instagram'])
        
        # Mock clip data
        clip_data = {
            'technical_specs': {
                'resolution': '1920x1080',
                'duration': 30,
                'frame_rate': 30,
                'file_size': 50000000
            },
            'content_analysis': {
                'trending_audio': 0.8,
                'visual_appeal': 0.9
            }
        }
        
        result = analyzer.analyze_platform_metrics(clip_data)
        
        assert isinstance(result, dict)
        assert 'platform_metrics' in result
        assert 'tiktok' in result['platform_metrics']
        assert 'instagram' in result['platform_metrics']
        
        # Check TikTok metrics
        tiktok_metrics = result['platform_metrics']['tiktok']
        assert 'optimization_score' in tiktok_metrics
        assert 0 <= tiktok_metrics['optimization_score'] <= 1
    
    def test_cross_platform_comparison(self):
        """Test cross-platform comparison"""
        analyzer = PlatformOptimizationAnalyzer(['tiktok', 'instagram', 'youtube'])
        
        clip_data = {
            'technical_specs': {
                'resolution': '1920x1080',
                'duration': 60,
                'aspect_ratio': '16:9'
            }
        }
        
        result = analyzer.analyze_platform_metrics(clip_data)
        comparison = result.get('comparison', {})
        
        assert 'best_platform' in comparison
        assert 'cross_platform_score' in comparison
        assert isinstance(comparison['cross_platform_score'], float)

class TestPerformanceMetricsTracker:
    """Test performance metrics tracking"""
    
    def test_metrics_tracking(self):
        """Test metrics tracking functionality"""
        tracker = PerformanceMetricsTracker()
        
        # Mock analytics data
        analytics_data = {
            'viral_score': 0.75,
            'pattern_correlation': {'overall_correlation': 0.8},
            'platform_metrics': {
                'tiktok': {'optimization_score': 0.85},
                'instagram': {'optimization_score': 0.70}
            },
            'engagement_prediction': {'overall': 0.72},
            'quality_measurements': {'overall_quality': 0.80},
            'confidence_score': 0.85
        }
        
        # Track metrics
        metrics = tracker.track_clip_performance('test_clip_001', analytics_data, 5.2)
        
        assert metrics.clip_id == 'test_clip_001'
        assert metrics.viral_score == 0.75
        assert metrics.processing_time == 5.2
        assert 'tiktok' in metrics.platform_optimization
        assert 'instagram' in metrics.platform_optimization
    
    def test_metrics_summary(self):
        """Test metrics summary generation"""
        tracker = PerformanceMetricsTracker()
        
        # Add multiple metrics
        for i in range(5):
            analytics_data = {
                'viral_score': 0.6 + (i * 0.05),
                'pattern_correlation': {'overall_correlation': 0.7},
                'platform_metrics': {'tiktok': {'optimization_score': 0.8}},
                'engagement_prediction': {'overall': 0.7},
                'quality_measurements': {'overall_quality': 0.75},
                'confidence_score': 0.8
            }
            tracker.track_clip_performance(f'clip_{i}', analytics_data, 3.0)
        
        # Get summary
        summary = tracker.get_metrics_summary()
        
        assert isinstance(summary, dict)
        assert 'total_clips' in summary
        assert 'viral_score_stats' in summary
        assert 'platform_performance' in summary
        assert summary['total_clips'] == 5

class TestABTestingFramework:
    """Test A/B testing framework"""
    
    def test_ab_test_creation(self):
        """Test A/B test creation"""
        framework = ABTestingFramework()
        
        variant_a = {'hook_style': 'question', 'duration': 30}
        variant_b = {'hook_style': 'statement', 'duration': 30}
        
        result = framework.create_ab_test(
            'test_001',
            variant_a,
            variant_b,
            ['viral_score', 'engagement_rate']
        )
        
        assert result['test_id'] == 'test_001'
        assert result['status'] == 'active'
        assert 'viral_score' in result['metrics_tracked']
    
    def test_ab_test_analysis(self):
        """Test A/B test analysis"""
        framework = ABTestingFramework()
        
        # Mock results
        variant_a_results = [0.6, 0.7, 0.65, 0.8, 0.75]
        variant_b_results = [0.8, 0.85, 0.9, 0.82, 0.88]
        
        result = framework.analyze_ab_test(
            'test_001',
            variant_a_results,
            variant_b_results,
            'viral_score'
        )
        
        assert result.test_id == 'test_001'
        assert result.variant_a_score < result.variant_b_score
        assert result.winner == 'variant_b'
        assert result.improvement > 0

class TestCrossPlatformCompatibility:
    """Test cross-platform compatibility"""
    
    def test_current_platform_detection(self):
        """Test that system works on current platform"""
        current_platform = platform.system()
        
        # Should work on Linux, Windows, macOS
        assert current_platform in ['Linux', 'Windows', 'Darwin']
        
        # Test basic functionality
        engine = ClipPerformanceAnalyticsEngine()
        assert engine is not None
    
    def test_file_path_handling(self):
        """Test file path handling across platforms"""
        # Test various path formats
        test_paths = [
            'uploads/test.mp4',
            'uploads\\test.mp4',
            Path('uploads') / 'test.mp4'
        ]
        
        for path in test_paths:
            normalized_path = Path(path)
            assert normalized_path.name == 'test.mp4'
    
    def test_json_serialization(self):
        """Test JSON serialization across platforms"""
        engine = ClipPerformanceAnalyticsEngine()
        
        clip_data = {
            'id': 'test_clip',
            'technical_specs': {'duration': 30},
            'timestamp': datetime.now()
        }
        
        # This should not raise an error
        result = engine.analyze_clip_performance(clip_data)
        export_data = engine.export_analytics_data('json')
        
        # Should be valid JSON
        parsed_data = json.loads(export_data)
        assert isinstance(parsed_data, dict)

class TestIntegrationWithGUI:
    """Test integration with GUI components"""
    
    def test_dashboard_initialization(self):
        """Test dashboard initialization"""
        dashboard = ClipPerformanceAnalyticsDashboard()
        
        assert dashboard.app is not None
        assert dashboard.socketio is not None
        
        # Test cross-platform status
        status = dashboard.get_cross_platform_status()
        assert 'platforms_supported' in status
        assert 'Linux' in status['platforms_supported']
        assert 'Windows' in status['platforms_supported']
        assert 'macOS' in status['platforms_supported']
    
    def test_integrated_app_initialization(self):
        """Test integrated app initialization"""
        app = IntegratedClipAnalyticsApp()
        
        assert app.app is not None
        assert app.socketio is not None
        assert app.upload_dir.exists()
        assert app.output_dir.exists()
    
    @patch('gui.app_integrated_clip_analytics.ClipPerformanceAnalyticsEngine')
    def test_mock_video_processing(self, mock_engine):
        """Test video processing with mocked analytics engine"""
        app = IntegratedClipAnalyticsApp()
        
        # Mock the analytics engine
        mock_engine.return_value.analyze_clip_performance.return_value = Mock(
            clip_id='test_clip',
            viral_score=0.85,
            platform_metrics={'tiktok': {'optimization_score': 0.9}},
            confidence_score=0.88
        )
        
        # Test clip analysis
        clip_data = {
            'id': 'test_clip',
            'technical_specs': {'duration': 30}
        }
        
        result = app.analyze_clip(clip_data)
        
        assert result['success'] is True
        assert result['clip_id'] == 'test_clip'

class TestErrorHandling:
    """Test error handling and edge cases"""
    
    def test_invalid_clip_data(self):
        """Test handling of invalid clip data"""
        engine = ClipPerformanceAnalyticsEngine()
        
        # Test with empty data
        result = engine.analyze_clip_performance({})
        assert isinstance(result, ClipPerformanceData)
        
        # Test with None
        result = engine.analyze_clip_performance(None)
        assert isinstance(result, ClipPerformanceData)
    
    def test_missing_components(self):
        """Test graceful handling of missing components"""
        with patch('agents.ai_ml.clip_performance_analytics.viral_score_tracker.ViralScoreTracker', None):
            # Should still initialize but with limited functionality
            engine = ClipPerformanceAnalyticsEngine()
            assert engine is not None
    
    def test_large_dataset_handling(self):
        """Test handling of large datasets"""
        engine = ClipPerformanceAnalyticsEngine()
        
        # Process many clips
        for i in range(100):
            clip_data = {
                'id': f'clip_{i}',
                'technical_specs': {'duration': 30}
            }
            engine.analyze_clip_performance(clip_data)
        
        # Should still work
        summary = engine.get_analytics_summary()
        assert summary['system_metrics']['processed_clips'] == 100

class TestPerformanceBenchmarks:
    """Test performance benchmarks"""
    
    def test_analysis_performance(self):
        """Test analysis performance"""
        engine = ClipPerformanceAnalyticsEngine()
        
        clip_data = {
            'id': 'performance_test',
            'technical_specs': {'duration': 30},
            'content_analysis': {'hook_strength': 0.8}
        }
        
        # Measure analysis time
        start_time = time.time()
        result = engine.analyze_clip_performance(clip_data)
        end_time = time.time()
        
        analysis_time = end_time - start_time
        
        # Should complete in reasonable time (< 10 seconds)
        assert analysis_time < 10.0
        assert isinstance(result, ClipPerformanceData)
    
    def test_concurrent_processing(self):
        """Test concurrent processing capability"""
        import threading
        
        engine = ClipPerformanceAnalyticsEngine()
        results = []
        
        def process_clip(clip_id):
            clip_data = {
                'id': clip_id,
                'technical_specs': {'duration': 30}
            }
            result = engine.analyze_clip_performance(clip_data)
            results.append(result)
        
        # Start multiple threads
        threads = []
        for i in range(5):
            thread = threading.Thread(target=process_clip, args=(f'concurrent_clip_{i}',))
            threads.append(thread)
            thread.start()
        
        # Wait for all threads
        for thread in threads:
            thread.join()
        
        # Should have processed all clips
        assert len(results) == 5
        assert all(isinstance(r, ClipPerformanceData) for r in results)

# Test fixtures
@pytest.fixture
def sample_clip_data():
    """Sample clip data for testing"""
    return {
        'id': 'sample_clip_001',
        'technical_specs': {
            'duration': 30,
            'resolution': '1920x1080',
            'frame_rate': 30,
            'file_size': 50000000,
            'format': 'mp4'
        },
        'content_analysis': {
            'hook_strength': 0.8,
            'story_completeness': 0.7,
            'visual_appeal': 0.9,
            'audio_quality': 0.85
        },
        'engagement_features': {
            'predicted_retention': 0.75,
            'shareability_score': 0.8,
            'interaction_potential': 0.7
        },
        'target_platform': 'tiktok'
    }

@pytest.fixture
def analytics_engine():
    """Analytics engine fixture"""
    return ClipPerformanceAnalyticsEngine()

# Integration test
def test_full_pipeline_integration(sample_clip_data, analytics_engine):
    """Test full pipeline integration"""
    # Analyze clip
    result = analytics_engine.analyze_clip_performance(sample_clip_data)
    
    # Verify result
    assert isinstance(result, ClipPerformanceData)
    assert result.clip_id == 'sample_clip_001'
    assert 0 <= result.viral_score <= 1
    
    # Get analytics summary
    summary = analytics_engine.get_analytics_summary()
    assert summary['system_metrics']['processed_clips'] > 0
    
    # Export data
    export_data = analytics_engine.export_analytics_data('json')
    parsed_data = json.loads(export_data)
    assert 'analytics_summary' in parsed_data

if __name__ == '__main__':
    # Run tests
    pytest.main([__file__, '-v', '--tb=short'])