"""
Tests for Intelligent Batch Processor
"""

import pytest
import asyncio
from pathlib import Path
from datetime import datetime
import numpy as np
from unittest.mock import Mock, patch, AsyncMock

from backend.agents.ai_ml.batch_processing.batch_processor import (
    IntelligentBatchProcessor,
    BatchJob,
    ProcessingResult
)


@pytest.fixture
def batch_processor():
    """Create batch processor instance for testing"""
    processor = IntelligentBatchProcessor(
        max_parallel_jobs=2,
        gpu_memory_fraction=0.5,
        enable_cross_learning=True,
        cache_size_gb=1
    )
    return processor


@pytest.fixture
def sample_videos():
    """Sample video paths for testing"""
    return [
        "/path/to/video1.mp4",
        "/path/to/video2.mp4",
        "/path/to/video3.mp4",
        "/path/to/video4.mp4"
    ]


@pytest.fixture
def mock_intake_system():
    """Mock intake system for testing"""
    mock = AsyncMock()
    mock.quick_analyze = AsyncMock(return_value={
        'success_score': 0.8,
        'patterns': ['hook_pattern', 'music_sync'],
        'optimization_suggestions': ['improve_pacing']
    })
    mock.analyze_with_context = AsyncMock(return_value={
        'success_score': 0.85,
        'patterns': ['hook_pattern', 'visual_quality'],
        'shared_insights': ['cross_pollinated_pattern']
    })
    return mock


class TestBatchProcessor:
    """Test cases for batch processor"""
    
    @pytest.mark.asyncio
    async def test_submit_batch(self, batch_processor, sample_videos):
        """Test batch submission"""
        # Submit batch
        batch_id = await batch_processor.submit_batch(
            sample_videos,
            platform_target="tiktok",
            optimization_profile="balanced"
        )
        
        # Verify batch was created
        assert batch_id in batch_processor.active_jobs
        batch_job = batch_processor.active_jobs[batch_id]
        
        assert len(batch_job.videos) == 4
        assert batch_job.platform_target == "tiktok"
        assert batch_job.optimization_profile == "balanced"
        assert batch_job.status == "pending"
        assert 0 <= batch_job.priority <= 1
        
    @pytest.mark.asyncio
    async def test_priority_calculation(self, batch_processor, sample_videos):
        """Test batch priority calculation"""
        with patch.object(batch_processor.intake_system, 'quick_analyze') as mock_analyze:
            # Mock different success scores
            mock_analyze.side_effect = [
                AsyncMock(return_value={'success_score': 0.9})(),
                AsyncMock(return_value={'success_score': 0.7})(),
                AsyncMock(return_value={'success_score': 0.8})()
            ]
            
            # Calculate priority
            batch_job = BatchJob(videos=sample_videos)
            priority = await batch_processor._calculate_batch_priority(batch_job)
            
            # Should be average of first 3 videos
            expected_priority = (0.9 + 0.7 + 0.8) / 3
            assert abs(priority - expected_priority) < 0.01
            
    @pytest.mark.asyncio
    async def test_series_detection_boost(self, batch_processor, sample_videos):
        """Test priority boost for series content"""
        # Create batch with series ID
        batch_job = BatchJob(
            videos=sample_videos,
            group_id="series_123"
        )
        
        with patch.object(batch_processor.intake_system, 'quick_analyze') as mock_analyze:
            mock_analyze.return_value = {'success_score': 0.5}
            
            priority = await batch_processor._calculate_batch_priority(batch_job)
            
            # Should have 20% boost for series
            expected_priority = 0.5 * 1.2
            assert abs(priority - expected_priority) < 0.01
            
    @pytest.mark.asyncio
    async def test_resource_checking(self, batch_processor):
        """Test resource availability checking"""
        with patch.object(
            batch_processor.resource_optimizer,
            'can_process_batch'
        ) as mock_can_process:
            # Test with sufficient resources
            mock_can_process.return_value = True
            can_process = await batch_processor.resource_optimizer.can_process_batch()
            assert can_process is True
            
            # Test with insufficient resources
            mock_can_process.return_value = False
            can_process = await batch_processor.resource_optimizer.can_process_batch()
            assert can_process is False
            
    @pytest.mark.asyncio
    async def test_batch_grouping(self, batch_processor, sample_videos):
        """Test video grouping by patterns"""
        with patch.object(
            batch_processor.pattern_grouper,
            'group_videos'
        ) as mock_group:
            # Mock grouping result
            mock_group.return_value = {
                'group_0': sample_videos[:2],
                'group_1': sample_videos[2:]
            }
            
            groups = await batch_processor.pattern_grouper.group_videos(
                sample_videos,
                max_groups=2
            )
            
            assert len(groups) == 2
            assert len(groups['group_0']) == 2
            assert len(groups['group_1']) == 2
            
    @pytest.mark.asyncio
    async def test_cross_pollination(self, batch_processor):
        """Test cross-pollination of patterns"""
        # Create mock results
        successful_result = ProcessingResult(
            video_path="/path/to/successful.mp4",
            success_score=0.9,
            patterns_detected=['viral_hook', 'perfect_timing'],
            optimization_applied={'platform': 'tiktok'},
            processing_time=120.0,
            shared_insights=[]
        )
        
        poor_result = ProcessingResult(
            video_path="/path/to/poor.mp4",
            success_score=0.4,
            patterns_detected=['basic_pattern'],
            optimization_applied={'platform': 'tiktok'},
            processing_time=100.0,
            shared_insights=[]
        )
        
        video_results = [successful_result, poor_result]
        shared_context = {}
        
        # Apply cross-pollination
        enhanced_results = await batch_processor.cross_pollinator.pollinate_results(
            video_results,
            shared_context
        )
        
        # Poor video should have improved
        enhanced_poor = next(r for r in enhanced_results if r.video_path == poor_result.video_path)
        assert enhanced_poor.success_score > poor_result.success_score
        assert len(enhanced_poor.shared_insights) > 0
        
    @pytest.mark.asyncio
    async def test_batch_status_tracking(self, batch_processor, sample_videos):
        """Test batch status tracking"""
        # Submit batch
        batch_id = await batch_processor.submit_batch(sample_videos)
        
        # Get status
        status = await batch_processor.get_batch_status(batch_id)
        
        assert status is not None
        assert status['id'] == batch_id
        assert status['status'] == 'pending'
        assert status['video_count'] == 4
        assert 0 <= status['progress'] <= 1
        
    @pytest.mark.asyncio
    async def test_batch_cancellation(self, batch_processor, sample_videos):
        """Test batch cancellation"""
        # Submit batch
        batch_id = await batch_processor.submit_batch(sample_videos)
        
        # Cancel batch
        cancelled = await batch_processor.cancel_batch(batch_id)
        assert cancelled is True
        
        # Verify batch is no longer in queue
        assert batch_id not in [job.id for job in batch_processor.processing_queue]
        
    def test_optimal_duration_by_platform(self, batch_processor):
        """Test platform-specific duration recommendations"""
        durations = {
            'tiktok': batch_processor._get_optimal_duration('tiktok'),
            'youtube': batch_processor._get_optimal_duration('youtube'),
            'instagram': batch_processor._get_optimal_duration('instagram'),
            'twitter': batch_processor._get_optimal_duration('twitter')
        }
        
        # Verify platform-specific durations
        assert durations['tiktok'] == (15, 60)
        assert durations['youtube'] == (30, 60)
        assert durations['instagram'] == (15, 90)
        assert durations['twitter'] == (15, 140)
        
    def test_platform_features(self, batch_processor):
        """Test platform-specific feature recommendations"""
        features = {
            'tiktok': batch_processor._get_platform_features('tiktok'),
            'youtube': batch_processor._get_platform_features('youtube'),
            'instagram': batch_processor._get_platform_features('instagram'),
            'twitter': batch_processor._get_platform_features('twitter')
        }
        
        # Verify features
        assert 'music_sync' in features['tiktok']
        assert 'retention_hooks' in features['youtube']
        assert 'visual_quality' in features['instagram']
        assert 'shareable_moment' in features['twitter']
        
    @pytest.mark.asyncio
    async def test_cleanup(self, batch_processor):
        """Test resource cleanup"""
        await batch_processor.cleanup()
        
        # Verify pools are shut down
        assert batch_processor.thread_pool._shutdown
        assert batch_processor.process_pool._shutdown


class TestBatchProcessingIntegration:
    """Integration tests for batch processing"""
    
    @pytest.mark.asyncio
    async def test_end_to_end_batch_processing(self, batch_processor, sample_videos):
        """Test complete batch processing flow"""
        # Mock dependencies
        with patch.object(batch_processor.intake_system, 'analyze_with_context') as mock_analyze:
            mock_analyze.return_value = {
                'success_score': 0.75,
                'patterns': ['test_pattern'],
                'shared_insights': []
            }
            
            with patch.object(batch_processor.pattern_grouper, 'group_videos') as mock_group:
                mock_group.return_value = {
                    'group_0': sample_videos
                }
                
                with patch.object(batch_processor.resource_optimizer, 'can_process_batch') as mock_resources:
                    mock_resources.return_value = True
                    
                    with patch.object(batch_processor.resource_optimizer, 'allocate_for_group') as mock_allocate:
                        mock_allocate.return_value = Mock(
                            group_id='test_group',
                            cpu_cores=[0, 1],
                            memory_mb=4096,
                            gpu_devices=[0],
                            gpu_memory_mb={0: 2048}
                        )
                        
                        # Submit and process batch
                        batch_id = await batch_processor.submit_batch(sample_videos)
                        
                        # Wait for processing to start
                        await asyncio.sleep(0.1)
                        
                        # Verify batch is being processed
                        job = batch_processor.active_jobs.get(batch_id)
                        assert job is not None
                        
    @pytest.mark.asyncio
    async def test_series_processing_order(self, batch_processor):
        """Test optimal processing order for series"""
        # Create series videos
        series_videos = [
            "/path/to/episode_3.mp4",
            "/path/to/episode_1.mp4",
            "/path/to/episode_5.mp4",
            "/path/to/episode_2.mp4",
            "/path/to/episode_4.mp4"
        ]
        
        with patch.object(batch_processor.series_detector, 'detect_series') as mock_detect:
            # Mock series detection
            mock_detect.return_value = {
                'is_series': True,
                'series_id': 'test_series',
                'series_name': 'Test Series',
                'total_episodes': 5
            }
            
            # Submit batch
            batch_id = await batch_processor.submit_batch(series_videos)
            
            # Verify series was detected
            job = batch_processor.active_jobs[batch_id]
            assert job.group_id is not None
            
    @pytest.mark.asyncio
    async def test_cache_utilization(self, batch_processor, sample_videos):
        """Test cache usage during batch processing"""
        # Pre-populate cache
        test_features = {'visual': np.random.rand(512), 'audio': np.random.rand(256)}
        batch_processor.cache_manager.store_video_features(sample_videos[0], test_features)
        
        # Process batch
        with patch.object(batch_processor, '_extract_video_features') as mock_extract:
            mock_extract.return_value = test_features
            
            # Get features (should use cache)
            cached_features = batch_processor.cache_manager.get_video_features(sample_videos[0])
            assert cached_features is not None
            
            # Verify cache stats
            stats = batch_processor.cache_manager.get_cache_stats()
            assert stats['hit_count'] > 0


class TestBatchLearning:
    """Test batch learning capabilities"""
    
    @pytest.mark.asyncio
    async def test_pattern_learning(self, batch_processor):
        """Test learning from successful patterns"""
        # Create results with patterns
        results = [
            ProcessingResult(
                video_path=f"/path/to/video{i}.mp4",
                success_score=0.8 + i * 0.05,
                patterns_detected=['viral_hook', 'music_sync'] if i < 2 else ['basic_pattern'],
                optimization_applied={},
                processing_time=120.0,
                shared_insights=[]
            )
            for i in range(4)
        ]
        
        # Update learner
        insights = await batch_processor.batch_learner.update_from_batch(
            results,
            platform_target='tiktok'
        )
        
        # Should identify successful patterns
        assert len(insights) > 0
        
        # Check for pattern insights
        pattern_insights = [i for i in insights if i.insight_type == 'high_impact_pattern']
        assert len(pattern_insights) > 0
        
    @pytest.mark.asyncio
    async def test_optimization_effectiveness_tracking(self, batch_processor):
        """Test tracking optimization effectiveness"""
        # Create results with optimizations
        results = []
        for i in range(5):
            result = ProcessingResult(
                video_path=f"/path/to/video{i}.mp4",
                success_score=0.6 + i * 0.08,
                patterns_detected=['test_pattern'],
                optimization_applied={
                    'optimizations': [
                        {'type': 'visual_enhancement', 'confidence': 0.8},
                        {'type': 'audio_sync', 'confidence': 0.7}
                    ] if i < 3 else []
                },
                processing_time=100.0,
                shared_insights=[]
            )
            results.append(result)
            
        # Update learner
        insights = await batch_processor.batch_learner.update_from_batch(
            results,
            platform_target='youtube'
        )
        
        # Should identify effective optimizations
        opt_insights = [i for i in insights if i.insight_type == 'effective_optimization']
        assert len(opt_insights) > 0