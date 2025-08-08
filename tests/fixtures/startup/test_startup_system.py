"""
Comprehensive tests for the startup and configuration system
"""

import pytest
import asyncio
import tempfile
import shutil
import json
import os
from pathlib import Path
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock

import torch
import torch.nn as nn

from backend.core.startup.model_loader import ModelLoader, ModelLoadingOptimizer, ModelCache
from backend.core.startup.pattern_cache import PatternCache, CacheWarmer, PatternMetadata
from backend.core.startup.state_manager import StateManager, LearningStateRestorer, ModelState, LearningState
from backend.core.startup.config_manager import (
    ConfigurationManager, StartupConfig, LearningConfig,
    ModelSelectionConfig, PerformanceThresholds, FeedbackWeightings, PlatformPreferences
)
from backend.core.startup.process_manager import ProcessManager, ProcessMonitor, ResourceAllocation
from backend.core.startup.health_check import HealthChecker, HealthStatus, ComponentHealth
from backend.core.startup.startup_orchestrator import StartupOrchestrator


class TestModelLoader:
    """Test model loading optimization system"""
    
    def setup_method(self):
        """Set up test environment"""
        self.temp_dir = tempfile.mkdtemp()
        self.model_dir = Path(self.temp_dir) / "models"
        self.model_dir.mkdir()
        
    def teardown_method(self):
        """Clean up test environment"""
        shutil.rmtree(self.temp_dir)
    
    def test_model_cache(self):
        """Test model caching functionality"""
        cache = ModelCache(max_memory_gb=0.001)  # Very small for testing
        
        # Create dummy model
        model = nn.Linear(10, 10)
        metadata = MagicMock()
        metadata.memory_usage = 1000  # 1KB
        
        # Add to cache
        cache.put("model1", model, metadata)
        
        # Retrieve from cache
        cached_model = cache.get("model1")
        assert cached_model is not None
        assert isinstance(cached_model, nn.Linear)
        
        # Test LRU eviction
        model2 = nn.Linear(20, 20)
        metadata2 = MagicMock()
        metadata2.memory_usage = 2000  # 2KB, should trigger eviction
        
        cache.put("model2", model2, metadata2)
        
        # First model should be evicted
        assert cache.get("model1") is None
        assert cache.get("model2") is not None
    
    def test_model_loading_optimizer(self):
        """Test model loading optimization"""
        optimizer = ModelLoadingOptimizer(cache_size_gb=0.1)
        
        # Create test model class
        TestModel = type('TestModel', (nn.Module,), {
            '__init__': lambda self: nn.Module.__init__(self),
            'forward': lambda self, x: x
        })
        
        # Test model loading
        model_path = str(self.model_dir / "test_model.pth")
        model = optimizer.load_model_optimized(
            model_path,
            "test",
            TestModel,
            device="cpu"
        )
        
        assert model is not None
        assert isinstance(model, TestModel)
        
        # Test caching - second load should be faster
        import time
        start = time.time()
        model2 = optimizer.load_model_optimized(
            model_path,
            "test",
            TestModel,
            device="cpu"
        )
        load_time = time.time() - start
        
        assert model2 is not None
        assert load_time < 0.1  # Should be very fast from cache
    
    def test_parallel_model_loading(self):
        """Test parallel model loading"""
        optimizer = ModelLoadingOptimizer()
        
        # Create test model configs
        configs = [
            {
                'name': 'model1',
                'path': 'model1.pth',
                'type': 'test',
                'class': nn.Linear,
                'version': '1.0'
            },
            {
                'name': 'model2',
                'path': 'model2.pth',
                'type': 'test',
                'class': nn.Conv2d,
                'version': '1.0'
            }
        ]
        
        # Mock the load_model_optimized method
        with patch.object(optimizer, 'load_model_optimized') as mock_load:
            mock_load.return_value = Mock()
            
            models = optimizer.load_models_parallel(configs)
            
            assert len(models) == 2
            assert 'model1' in models
            assert 'model2' in models
            assert mock_load.call_count == 2


class TestPatternCache:
    """Test pattern cache warming system"""
    
    def test_pattern_cache_operations(self):
        """Test basic cache operations"""
        cache = PatternCache(max_size=10)
        
        # Create test pattern
        pattern = {'type': 'hook', 'duration': 3}
        metadata = PatternMetadata(
            pattern_id='test1',
            pattern_type='hook',
            success_rate=0.85,
            usage_count=100,
            last_used=datetime.now()
        )
        
        # Add to cache
        cache.put('test1', pattern, metadata)
        
        # Retrieve
        retrieved = cache.get('test1')
        assert retrieved == pattern
        
        # Test LRU
        for i in range(15):
            cache.put(f'test{i}', {'id': i}, PatternMetadata(
                pattern_id=f'test{i}',
                pattern_type='test',
                success_rate=0.5,
                usage_count=10,
                last_used=datetime.now()
            ))
        
        # Cache should only have 10 items
        assert len(cache.patterns) == 10
    
    def test_pattern_filtering(self):
        """Test pattern filtering methods"""
        cache = PatternCache()
        
        # Add various patterns
        patterns = [
            ('p1', {'type': 'hook'}, PatternMetadata('p1', 'hook', 0.9, 100, datetime.now(), 'tiktok')),
            ('p2', {'type': 'emotion'}, PatternMetadata('p2', 'emotion', 0.8, 50, datetime.now(), 'youtube')),
            ('p3', {'type': 'hook'}, PatternMetadata('p3', 'hook', 0.7, 200, datetime.now(), 'tiktok')),
        ]
        
        for pid, pattern, metadata in patterns:
            cache.put(pid, pattern, metadata)
        
        # Test filtering by type
        hook_patterns = cache.get_patterns_by_type('hook')
        assert len(hook_patterns) == 2
        
        # Test filtering by platform
        tiktok_patterns = cache.get_patterns_by_platform('tiktok')
        assert len(tiktok_patterns) == 2
        
        # Test high performance patterns
        high_perf = cache.get_high_performance_patterns(min_success_rate=0.85)
        assert len(high_perf) == 1
    
    def test_cache_warmer(self):
        """Test cache warming functionality"""
        cache = PatternCache()
        warmer = CacheWarmer(cache)
        
        # Test warming
        warmer.warm_cache(['recent', 'popular'])
        
        # Check that patterns were loaded
        stats = warmer.get_warming_stats()
        assert stats['patterns_loaded'] > 0
        assert stats['load_time'] > 0
        
        # Check cache stats
        cache_stats = cache.get_cache_stats()
        assert cache_stats['total_patterns'] > 0


class TestStateManager:
    """Test learning state management"""
    
    def setup_method(self):
        """Set up test environment"""
        self.temp_dir = tempfile.mkdtemp()
        self.state_dir = Path(self.temp_dir) / "state"
        
    def teardown_method(self):
        """Clean up test environment"""
        shutil.rmtree(self.temp_dir)
    
    def test_state_initialization(self):
        """Test state initialization"""
        manager = StateManager(str(self.state_dir))
        
        state = manager.initialize_state("test_session")
        
        assert state.session_id == "test_session"
        assert isinstance(state.start_time, datetime)
        assert len(state.models) == 0
        assert 'total_training_time' in state.global_metrics
    
    def test_state_persistence(self):
        """Test saving and loading state"""
        manager = StateManager(str(self.state_dir))
        
        # Initialize and modify state
        state = manager.initialize_state("test_session")
        state.global_metrics['test_metric'] = 42.0
        
        # Save state
        save_path = manager.save_state(state)
        assert os.path.exists(save_path)
        
        # Load state
        loaded_state = manager.load_state("test_session")
        assert loaded_state is not None
        assert loaded_state.session_id == "test_session"
        assert loaded_state.global_metrics['test_metric'] == 42.0
    
    def test_model_checkpoint(self):
        """Test model checkpoint save/load"""
        manager = StateManager(str(self.state_dir))
        manager.initialize_state()
        
        # Create dummy model
        model = nn.Linear(10, 10)
        optimizer = torch.optim.Adam(model.parameters())
        
        # Save checkpoint
        checkpoint_path = manager.save_model_checkpoint(
            "test_model",
            model,
            optimizer,
            epoch=5,
            loss=0.1,
            accuracy=0.95
        )
        
        assert os.path.exists(checkpoint_path)
        
        # Load checkpoint
        new_model = nn.Linear(10, 10)
        new_optimizer = torch.optim.Adam(new_model.parameters())
        
        checkpoint = manager.load_model_checkpoint(
            "test_model",
            new_model,
            new_optimizer
        )
        
        assert checkpoint is not None
        assert checkpoint['epoch'] == 5
        assert checkpoint['loss'] == 0.1
        assert checkpoint['accuracy'] == 0.95
    
    def test_training_queue(self):
        """Test training queue management"""
        manager = StateManager(str(self.state_dir))
        manager.initialize_state()
        
        # Add tasks
        task1 = {'id': 'task1', 'type': 'training', 'model': 'test'}
        task2 = {'id': 'task2', 'type': 'evaluation', 'model': 'test'}
        
        manager.add_to_training_queue(task1)
        manager.add_to_training_queue(task2)
        
        # Get tasks
        next_task = manager.get_next_training_task()
        assert next_task['id'] == 'task1'
        assert next_task['status'] == 'in_progress'
        
        # Complete task
        manager.complete_training_task('task1', {'accuracy': 0.9})
        
        # Check completion
        assert manager.current_state.training_queue[0]['status'] == 'completed'
        assert manager.current_state.training_queue[0]['results']['accuracy'] == 0.9


class TestConfigurationManager:
    """Test configuration management"""
    
    def setup_method(self):
        """Set up test environment"""
        self.temp_dir = tempfile.mkdtemp()
        self.config_dir = Path(self.temp_dir) / "config"
        
    def teardown_method(self):
        """Clean up test environment"""
        shutil.rmtree(self.temp_dir)
    
    def test_config_creation(self):
        """Test configuration creation and defaults"""
        config = StartupConfig()
        
        assert config.learning.batch_size == 32
        assert config.learning.learning_rate == 0.001
        assert config.model_selection.cache_size_gb == 4.0
        assert config.performance.min_clip_quality_score == 0.7
        assert config.feedback.view_count_weight == 0.3
        assert config.platforms.default_platform == "tiktok"
    
    def test_config_persistence(self):
        """Test saving and loading configuration"""
        manager = ConfigurationManager(str(self.config_dir))
        
        # Load default config
        config = manager.load_config()
        
        # Modify config
        config.learning.batch_size = 64
        config.debug_mode = True
        
        # Save config
        save_path = manager.save_config(config)
        assert os.path.exists(save_path)
        
        # Load saved config
        manager2 = ConfigurationManager(str(self.config_dir))
        loaded_config = manager2.load_config()
        
        assert loaded_config.learning.batch_size == 64
        assert loaded_config.debug_mode == True
    
    def test_config_updates(self):
        """Test configuration updates"""
        manager = ConfigurationManager(str(self.config_dir))
        config = manager.load_config()
        
        # Update config
        updates = {
            'learning.batch_size': 128,
            'learning.learning_rate': 0.01,
            'debug_mode': True
        }
        
        updated_config = manager.update_config(updates)
        
        assert updated_config.learning.batch_size == 128
        assert updated_config.learning.learning_rate == 0.01
        assert updated_config.debug_mode == True
    
    def test_config_validation(self):
        """Test configuration validation"""
        manager = ConfigurationManager(str(self.config_dir))
        
        # Test invalid updates
        with pytest.raises(ValueError):
            manager.update_config({
                'learning.batch_size': -1  # Invalid
            })
        
        with pytest.raises(ValueError):
            manager.update_config({
                'learning.learning_rate': 2.0  # Too high
            })
    
    def test_config_overrides(self):
        """Test temporary configuration overrides"""
        manager = ConfigurationManager(str(self.config_dir))
        config = manager.load_config()
        
        original_batch_size = config.learning.batch_size
        
        # Set override
        manager.set_override('learning.batch_size', 256)
        
        # Check override applied
        assert manager.current_config.learning.batch_size == 256
        
        # Clear overrides
        manager.clear_overrides()
        
        # Should revert to original
        assert manager.current_config.learning.batch_size == original_batch_size


class TestProcessManager:
    """Test process management system"""
    
    def test_process_creation(self):
        """Test process creation and tracking"""
        manager = ProcessManager(max_workers=2)
        
        def dummy_task(x):
            return x * 2
        
        # Start process
        process_id = manager.start_process(
            "test_process",
            "computation",
            dummy_task,
            args=(5,)
        )
        
        # Check process info
        info = manager.get_process_status(process_id)
        assert info is not None
        assert info.process_type == "computation"
        
        # Wait for completion
        import time
        time.sleep(0.5)
        
        # Check completion
        info = manager.get_process_status(process_id)
        assert info.status == 'completed'
        assert info.result == 10
    
    def test_resource_allocation(self):
        """Test resource allocation for processes"""
        manager = ProcessManager()
        
        allocation = ResourceAllocation(
            cpu_cores=2,
            memory_limit_mb=1024,
            priority=8
        )
        
        def resource_intensive_task():
            import time
            time.sleep(0.1)
            return "done"
        
        process_id = manager.start_process(
            "resource_test",
            "heavy",
            resource_intensive_task,
            allocation=allocation
        )
        
        # Check allocation stored
        assert process_id in manager.resource_allocations
        assert manager.resource_allocations[process_id].cpu_cores == 2
    
    def test_process_termination(self):
        """Test process termination"""
        manager = ProcessManager()
        
        def long_running_task():
            import time
            time.sleep(10)
        
        process_id = manager.start_process(
            "long_task",
            "test",
            long_running_task
        )
        
        # Give it time to start
        import time
        time.sleep(0.1)
        
        # Terminate
        success = manager.terminate_process(process_id)
        assert success
        
        # Check status
        info = manager.get_process_status(process_id)
        assert info.status == 'terminated'


class TestHealthChecker:
    """Test health check system"""
    
    def test_health_check_registration(self):
        """Test component registration"""
        checker = HealthChecker()
        
        # Register custom component
        def custom_check():
            return ComponentHealth(
                component_name="custom",
                status=HealthStatus.HEALTHY,
                last_check=datetime.now(),
                details={'test': True}
            )
        
        checker.register_component("custom", custom_check)
        
        # Check health
        health = checker.check_health()
        
        assert 'custom' in health.components
        assert health.components['custom'].status == HealthStatus.HEALTHY
    
    def test_overall_health_determination(self):
        """Test overall health status calculation"""
        checker = HealthChecker()
        
        # Mock component health statuses
        components = {
            'comp1': ComponentHealth('comp1', HealthStatus.HEALTHY, datetime.now()),
            'comp2': ComponentHealth('comp2', HealthStatus.DEGRADED, datetime.now()),
            'comp3': ComponentHealth('comp3', HealthStatus.HEALTHY, datetime.now())
        }
        
        overall = checker._determine_overall_status(components)
        assert overall == HealthStatus.DEGRADED
        
        # Test with unhealthy component
        components['comp2'].status = HealthStatus.UNHEALTHY
        overall = checker._determine_overall_status(components)
        assert overall == HealthStatus.UNHEALTHY
    
    def test_health_history(self):
        """Test health history tracking"""
        checker = HealthChecker()
        
        # Perform multiple checks
        for _ in range(3):
            checker.check_health()
        
        # Check history
        history = checker.get_health_history(hours=1)
        assert len(history) == 3
    
    @patch('psutil.cpu_percent')
    @patch('psutil.virtual_memory')
    def test_system_resource_check(self, mock_memory, mock_cpu):
        """Test system resource health check"""
        # Mock high CPU usage
        mock_cpu.return_value = 95.0
        mock_memory.return_value = Mock(percent=50.0, available=4*1024**3, total=16*1024**3)
        
        checker = HealthChecker()
        health = checker._check_system_resources()
        
        assert health.status == HealthStatus.UNHEALTHY
        assert health.details['cpu_percent'] == 95.0


class TestStartupOrchestrator:
    """Test startup orchestration"""
    
    def setup_method(self):
        """Set up test environment"""
        self.temp_dir = tempfile.mkdtemp()
        
    def teardown_method(self):
        """Clean up test environment"""
        shutil.rmtree(self.temp_dir)
    
    @pytest.mark.asyncio
    async def test_startup_phases(self):
        """Test startup phase execution"""
        orchestrator = StartupOrchestrator()
        
        # Mock components to avoid real initialization
        with patch.multiple(orchestrator,
                          _initialize_configuration=AsyncMock(),
                          _initialize_platform_components=AsyncMock(),
                          _initialize_database=AsyncMock(),
                          _initialize_process_management=AsyncMock(),
                          _initialize_ml_components=AsyncMock(),
                          _restore_system_state=AsyncMock(),
                          _warm_caches=AsyncMock(),
                          _start_monitoring=AsyncMock(),
                          _validate_startup=AsyncMock()):
            
            success = await orchestrator.startup()
            assert success
            assert orchestrator.startup_complete
    
    def test_component_tracking(self):
        """Test component initialization tracking"""
        orchestrator = StartupOrchestrator()
        
        # Simulate component initialization
        orchestrator.components_initialized['configuration'] = True
        orchestrator.components_initialized['platform'] = True
        orchestrator.components_initialized['database'] = False
        
        status = orchestrator.get_status()
        
        assert status['components']['configuration'] == True
        assert status['components']['platform'] == True
        assert status['components']['database'] == False


# Integration test
class TestStartupIntegration:
    """Integration tests for the entire startup system"""
    
    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_full_startup_sequence(self):
        """Test complete startup sequence"""
        # This test would require all components to be properly mocked
        # or a test environment to be set up
        pass


# Utility function for async mocking
def AsyncMock(*args, **kwargs):
    """Create an async mock"""
    m = Mock(*args, **kwargs)
    
    async def async_side_effect(*args, **kwargs):
        return m(*args, **kwargs)
    
    m.side_effect = async_side_effect
    return m


if __name__ == "__main__":
    pytest.main([__file__, "-v"])