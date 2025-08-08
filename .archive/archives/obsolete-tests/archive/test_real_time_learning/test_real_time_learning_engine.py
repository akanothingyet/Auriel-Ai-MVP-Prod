"""
Tests for Real-Time Learning Engine.
"""

import pytest
import numpy as np
import time
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock

from backend.agents.ai_ml.real_time_learning.real_time_learning_engine import RealTimeLearningEngine
from backend.agents.ai_ml.real_time_learning.live_optimizer import ProcessingMetric


class TestRealTimeLearningEngine:
    """Test cases for RealTimeLearningEngine."""
    
    @pytest.fixture
    def engine(self):
        """Create engine instance for testing."""
        config = {
            'update_interval': 1.0,  # Faster for testing
            'min_samples_for_update': 5,
            'buffer_size': 100
        }
        return RealTimeLearningEngine(config)
    
    @pytest.fixture
    def sample_metrics(self):
        """Create sample metrics."""
        metric = ProcessingMetric()
        metric.fps = 30.5
        metric.cpu_usage = 65.2
        metric.gpu_usage = 45.8
        metric.memory_usage = 72.1
        metric.quality_score = 0.85
        return metric
    
    def test_initialization(self, engine):
        """Test engine initialization."""
        assert engine is not None
        assert engine.update_interval == 1.0
        assert engine.min_samples_for_update == 5
        assert not engine.is_running
        assert len(engine.metric_buffer) == 0
    
    def test_start_stop(self, engine):
        """Test starting and stopping engine."""
        # Start engine
        engine.start()
        assert engine.is_running
        assert engine.update_thread is not None
        assert engine.update_thread.is_alive()
        
        # Stop engine
        engine.stop()
        assert not engine.is_running
        
        # Give thread time to stop
        time.sleep(0.5)
        assert not engine.update_thread.is_alive()
    
    def test_register_video_processing(self, engine):
        """Test video registration."""
        video_id = "test_video_123"
        params = {
            'resolution': [1920, 1080],
            'fps': 30,
            'bitrate': 4000,
            'content_type': 'gaming'
        }
        
        session_id = engine.register_video_processing(video_id, params)
        
        assert session_id is not None
        assert session_id.startswith(video_id)
        assert session_id in engine.active_videos
        assert engine.active_videos[session_id]['video_id'] == video_id
        assert engine.active_videos[session_id]['params'] == params
    
    def test_update_processing_metrics(self, engine, sample_metrics):
        """Test metric updates."""
        # Register video first
        session_id = engine.register_video_processing("test_video", {})
        
        # Update metrics
        engine.update_processing_metrics(session_id, sample_metrics.to_dict())
        
        # Check buffer
        assert len(engine.metric_buffer) == 1
        assert engine.metric_buffer[0]['session_id'] == session_id
        assert engine.metric_buffer[0]['metrics'] == sample_metrics.to_dict()
        
        # Check session metrics
        session = engine.active_videos[session_id]
        assert len(session['metrics']) == 1
        assert session['metrics'][0] == sample_metrics.to_dict()
    
    def test_get_parameter_adjustments_insufficient_data(self, engine):
        """Test adjustments with insufficient data."""
        session_id = engine.register_video_processing("test_video", {})
        
        # Try to get adjustments with no metrics
        adjustments = engine.get_parameter_adjustments(session_id)
        assert adjustments == {}
        
        # Add some metrics but not enough
        for i in range(3):
            metric = ProcessingMetric()
            metric.fps = 20 + i
            engine.update_processing_metrics(session_id, metric.to_dict())
        
        adjustments = engine.get_parameter_adjustments(session_id)
        assert adjustments == {}
    
    def test_get_parameter_adjustments_with_data(self, engine):
        """Test adjustments with sufficient data."""
        session_id = engine.register_video_processing("test_video", {
            'resolution_scale': 1.0,
            'bitrate_multiplier': 1.0,
            'filter_strength': 0.5
        })
        
        # Add metrics showing poor performance
        for i in range(10):
            metric = ProcessingMetric()
            metric.fps = 15  # Low FPS
            metric.cpu_usage = 90  # High CPU
            metric.gpu_usage = 85
            metric.quality_score = 0.6
            engine.update_processing_metrics(session_id, metric.to_dict())
        
        # Get adjustments
        adjustments = engine.get_parameter_adjustments(session_id)
        
        # Should suggest reducing load
        assert adjustments is not None
        assert len(adjustments) > 0
    
    @patch('src.agents.ai_ml.real_time_learning.real_time_learning_engine.torch.tensor')
    def test_update_models(self, mock_tensor, engine):
        """Test model updates."""
        # Mock GPU device
        engine.gpu_manager.get_device = Mock(return_value='cpu')
        
        # Add sufficient data
        session_id = engine.register_video_processing("test_video", {})
        
        for i in range(10):
            metric = ProcessingMetric()
            metric.fps = 25 + i
            engine.update_processing_metrics(session_id, metric.to_dict())
        
        # Trigger update
        engine._perform_learning_update()
        
        # Check stats
        assert engine.stats['updates_performed'] == 1
    
    def test_cleanup_inactive_sessions(self, engine):
        """Test session cleanup."""
        # Create old session
        old_session_id = engine.register_video_processing("old_video", {})
        old_session = engine.active_videos[old_session_id]
        
        # Manually set old start time
        from datetime import timedelta
        old_session['start_time'] = datetime.utcnow() - timedelta(hours=1)
        
        # Create recent session
        recent_session_id = engine.register_video_processing("recent_video", {})
        
        # Run cleanup
        engine._cleanup_inactive_sessions()
        
        # Old session should be removed
        assert old_session_id not in engine.active_videos
        assert recent_session_id in engine.active_videos
    
    def test_callback_registration(self, engine):
        """Test callback mechanism."""
        callback_fired = {'count': 0, 'data': None}
        
        def test_callback(event_data):
            callback_fired['count'] += 1
            callback_fired['data'] = event_data
        
        # Register callback
        engine.register_callback('learning_update', test_callback)
        
        # Fire callback
        engine._fire_callback('learning_update', {'test': 'data'})
        
        assert callback_fired['count'] == 1
        assert callback_fired['data'] == {'test': 'data'}
    
    def test_statistics(self, engine):
        """Test statistics reporting."""
        # Initial stats
        stats = engine.get_statistics()
        assert stats['engine_status'] == 'stopped'
        assert stats['active_sessions'] == 0
        
        # Start engine and add session
        engine.start()
        session_id = engine.register_video_processing("test_video", {})
        
        stats = engine.get_statistics()
        assert stats['engine_status'] == 'running'
        assert stats['active_sessions'] == 1
        
        engine.stop()
    
    def test_export_learning_data(self, engine, tmp_path):
        """Test data export."""
        # Add some data
        session_id = engine.register_video_processing("test_video", {})
        
        for i in range(5):
            metric = ProcessingMetric()
            metric.fps = 30
            engine.update_processing_metrics(session_id, metric.to_dict())
        
        # Export data
        output_file = tmp_path / "learning_data.json"
        result = engine.export_learning_data(output_file)
        
        assert result['status'] == 'success'
        assert output_file.exists()
        
        # Verify content
        import json
        with open(output_file) as f:
            data = json.load(f)
        
        assert 'statistics' in data
        assert 'performance_history' in data
        assert 'active_sessions' in data
    
    def test_optimization_targets(self, engine):
        """Test optimization target selection."""
        # Test different content types
        gaming_targets = engine._get_optimization_targets('gaming')
        assert gaming_targets['target_fps'] == 60
        assert gaming_targets['quality_weight'] == 0.7
        
        education_targets = engine._get_optimization_targets('education')
        assert education_targets['target_fps'] == 30
        assert education_targets['quality_weight'] == 0.9
        
        # Test default
        unknown_targets = engine._get_optimization_targets('unknown')
        assert unknown_targets['target_fps'] == 30
    
    def test_feature_extraction(self, engine):
        """Test feature extraction from session."""
        session_id = engine.register_video_processing("test_video", {
            'resolution_scale': 0.8,
            'bitrate_multiplier': 1.2
        })
        
        # Add metrics
        for i in range(5):
            metric = ProcessingMetric()
            metric.fps = 25 + i
            metric.cpu_usage = 60 + i
            engine.update_processing_metrics(session_id, metric.to_dict())
        
        # Extract features
        session = engine.active_videos[session_id]
        features = engine._extract_session_features(session)
        
        assert features is not None
        assert isinstance(features, np.ndarray)
        assert features.shape == (256,)  # Expected feature size
    
    def test_concurrent_sessions(self, engine):
        """Test handling multiple concurrent sessions."""
        # Register multiple sessions
        sessions = []
        for i in range(5):
            session_id = engine.register_video_processing(f"video_{i}", {})
            sessions.append(session_id)
        
        # Update metrics for all sessions
        for session_id in sessions:
            for j in range(5):
                metric = ProcessingMetric()
                metric.fps = 20 + j
                engine.update_processing_metrics(session_id, metric.to_dict())
        
        # Check all sessions are active
        assert len(engine.active_videos) == 5
        
        # Get adjustments for each
        for session_id in sessions:
            adjustments = engine.get_parameter_adjustments(session_id)
            assert isinstance(adjustments, dict)
    
    def test_error_handling(self, engine):
        """Test error handling."""
        # Try to update metrics for non-existent session
        engine.update_processing_metrics("invalid_session", {})
        # Should not crash
        
        # Try to get adjustments for non-existent session
        adjustments = engine.get_parameter_adjustments("invalid_session")
        assert adjustments == {}
        
        # Test with invalid metrics
        session_id = engine.register_video_processing("test_video", {})
        engine.update_processing_metrics(session_id, "not_a_dict")
        # Should handle gracefully


class TestCrossPlatformCompatibility:
    """Test cross-platform compatibility."""
    
    def test_platform_detection(self):
        """Test platform detection in different environments."""
        # This would be more comprehensive in real testing
        engine = RealTimeLearningEngine()
        
        # Engine should initialize regardless of platform
        assert engine is not None
        
    def test_path_handling(self):
        """Test cross-platform path handling."""
        from pathlib import Path
        
        engine = RealTimeLearningEngine()
        
        # Test export with Path object
        test_path = Path("test_export.json")
        # Should handle Path objects correctly
        
    def test_threading_compatibility(self):
        """Test threading works across platforms."""
        engine = RealTimeLearningEngine()
        
        engine.start()
        time.sleep(0.1)
        assert engine.is_running
        
        engine.stop()
        time.sleep(0.5)
        assert not engine.is_running