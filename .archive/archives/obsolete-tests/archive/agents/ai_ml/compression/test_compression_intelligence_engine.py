"""
Unit tests for Compression Intelligence Engine
=============================================
"""

import pytest
import asyncio
import tempfile
import os
import json
from unittest.mock import Mock, patch, MagicMock
from typing import List, Dict, Any

from backend.agents.ai_ml.compression.compression_intelligence_engine import (
    CompressionIntelligenceEngine,
    CompressionProfile,
    PlatformTarget,
    VideoCodec,
    AudioCodec,
    CompressionSettings,
    QualityMetrics,
    PlatformRequirements,
    CompressionResult,
    PlatformOptimizer,
    QualityAnalyzer,
    create_compression_intelligence_engine,
    compress_videos_batch
)


class TestCompressionIntelligenceEngine:
    """Test cases for Compression Intelligence Engine."""
    
    @pytest.fixture
    def engine(self):
        """Create a compression intelligence engine for testing."""
        return CompressionIntelligenceEngine()
    
    @pytest.fixture
    def mock_input_video(self):
        """Create mock input video info."""
        return {
            'width': 1920,
            'height': 1080,
            'fps': 30.0,
            'duration': 60.0,
            'bitrate': 5000,
            'codec': 'h264',
            'file_size_mb': 100.0
        }
    
    def test_engine_initialization(self, engine):
        """Test engine initialization."""
        assert engine is not None
        assert engine.platform_optimizer is not None
        assert engine.quality_analyzer is not None
        assert engine.ffmpeg_path == 'ffmpeg'
    
    def test_factory_function(self):
        """Test factory function."""
        config = {'ffmpeg_path': '/usr/bin/ffmpeg'}
        engine = create_compression_intelligence_engine(config)
        assert engine is not None
        assert engine.config == config
        assert engine.ffmpeg_path == '/usr/bin/ffmpeg'
    
    @pytest.mark.asyncio
    async def test_analyze_input_video_mock(self, engine):
        """Test input video analysis with mocked FFprobe."""
        mock_probe_output = {
            'format': {
                'duration': '60.0',
                'bit_rate': '5000000'
            },
            'streams': [
                {
                    'codec_type': 'video',
                    'codec_name': 'h264',
                    'width': 1920,
                    'height': 1080,
                    'r_frame_rate': '30/1',
                    'pix_fmt': 'yuv420p'
                },
                {
                    'codec_type': 'audio',
                    'codec_name': 'aac'
                }
            ]
        }
        
        with patch('subprocess.run') as mock_run:
            mock_run.return_value.returncode = 0
            mock_run.return_value.stdout = json.dumps(mock_probe_output)
            
            with patch('os.path.getsize', return_value=104857600):  # 100MB
                result = await engine._analyze_input_video('/path/to/video.mp4')
            
            assert result['width'] == 1920
            assert result['height'] == 1080
            assert result['fps'] == 30.0
            assert result['duration'] == 60.0
            assert result['bitrate'] == 5000
            assert result['codec'] == 'h264'
            assert result['file_size_mb'] == 100.0
    
    def test_compression_settings_creation(self):
        """Test compression settings data structure."""
        settings = CompressionSettings(
            video_codec=VideoCodec.H264,
            audio_codec=AudioCodec.AAC,
            video_bitrate=3000,
            audio_bitrate=192,
            resolution=(1920, 1080),
            frame_rate=30.0,
            crf=23,
            preset="medium",
            profile="main",
            pixel_format="yuv420p",
            gop_size=60,
            b_frames=3,
            two_pass=False
        )
        
        assert settings.video_codec == VideoCodec.H264
        assert settings.audio_codec == AudioCodec.AAC
        assert settings.video_bitrate == 3000
        assert settings.audio_bitrate == 192
        assert settings.resolution == (1920, 1080)
        assert settings.frame_rate == 30.0
        assert settings.crf == 23
        assert settings.preset == "medium"
        assert settings.profile == "main"
        assert settings.pixel_format == "yuv420p"
        assert settings.gop_size == 60
        assert settings.b_frames == 3
        assert settings.two_pass == False
    
    def test_quality_metrics_creation(self):
        """Test quality metrics data structure."""
        metrics = QualityMetrics(
            psnr=35.5,
            ssim=0.95,
            vmaf=85.0,
            bitrate_efficiency=0.75,
            file_size_mb=50.0,
            compression_ratio=2.0,
            quality_score=0.85
        )
        
        assert metrics.psnr == 35.5
        assert metrics.ssim == 0.95
        assert metrics.vmaf == 85.0
        assert metrics.bitrate_efficiency == 0.75
        assert metrics.file_size_mb == 50.0
        assert metrics.compression_ratio == 2.0
        assert metrics.quality_score == 0.85
    
    def test_platform_requirements_creation(self):
        """Test platform requirements data structure."""
        requirements = PlatformRequirements(
            max_file_size_mb=100.0,
            max_duration_seconds=60.0,
            recommended_resolution=(1080, 1920),
            max_resolution=(1080, 1920),
            aspect_ratios=[(9, 16)],
            max_bitrate_kbps=5000,
            preferred_codecs=[VideoCodec.H264, VideoCodec.H265],
            frame_rate_range=(24.0, 60.0)
        )
        
        assert requirements.max_file_size_mb == 100.0
        assert requirements.max_duration_seconds == 60.0
        assert requirements.recommended_resolution == (1080, 1920)
        assert requirements.max_resolution == (1080, 1920)
        assert requirements.aspect_ratios == [(9, 16)]
        assert requirements.max_bitrate_kbps == 5000
        assert len(requirements.preferred_codecs) == 2
        assert requirements.frame_rate_range == (24.0, 60.0)


class TestPlatformOptimizer:
    """Test cases for Platform Optimizer."""
    
    @pytest.fixture
    def optimizer(self):
        """Create platform optimizer."""
        return PlatformOptimizer()
    
    @pytest.fixture
    def sample_input_info(self):
        """Create sample input video info."""
        return {
            'width': 1920,
            'height': 1080,
            'fps': 30.0,
            'duration': 60.0,
            'bitrate': 5000
        }
    
    def test_optimizer_initialization(self, optimizer):
        """Test optimizer initialization."""
        assert len(optimizer.platform_requirements) > 0
        assert PlatformTarget.TIKTOK in optimizer.platform_requirements
        assert PlatformTarget.YOUTUBE_SHORTS in optimizer.platform_requirements
    
    def test_get_optimal_settings_tiktok(self, optimizer, sample_input_info):
        """Test optimal settings generation for TikTok."""
        settings = optimizer.get_optimal_settings(
            PlatformTarget.TIKTOK,
            sample_input_info,
            CompressionProfile.BALANCED
        )
        
        assert isinstance(settings, CompressionSettings)
        assert settings.video_codec == VideoCodec.H264
        assert settings.audio_codec == AudioCodec.AAC
        assert settings.video_bitrate > 0
        assert settings.audio_bitrate > 0
        assert settings.resolution[1] > settings.resolution[0]  # Portrait aspect ratio
        assert settings.frame_rate > 0
        assert settings.crf is not None
        assert settings.preset in ["veryslow", "slower", "slow", "medium", "fast", "faster", "veryfast"]
    
    def test_get_optimal_settings_youtube(self, optimizer, sample_input_info):
        """Test optimal settings generation for YouTube."""
        settings = optimizer.get_optimal_settings(
            PlatformTarget.YOUTUBE_REGULAR,
            sample_input_info,
            CompressionProfile.HIGH_QUALITY
        )
        
        assert isinstance(settings, CompressionSettings)
        assert settings.video_codec in [VideoCodec.H264, VideoCodec.H265, VideoCodec.VP9, VideoCodec.AV1]
        assert settings.resolution[0] >= settings.resolution[1]  # Landscape aspect ratio
        assert settings.crf <= 21  # High quality should have lower CRF
    
    def test_calculate_optimal_resolution(self, optimizer):
        """Test optimal resolution calculation."""
        input_resolution = (1920, 1080)
        recommended_resolution = (1080, 1920)  # Portrait
        max_resolution = (1080, 1920)
        aspect_ratios = [(9, 16)]
        
        result = optimizer._calculate_optimal_resolution(
            input_resolution, recommended_resolution, max_resolution, aspect_ratios
        )
        
        assert isinstance(result, tuple)
        assert len(result) == 2
        assert result[0] > 0 and result[1] > 0
        assert result[0] % 2 == 0 and result[1] % 2 == 0  # Even dimensions
        
        # Should be portrait for 9:16 aspect ratio
        assert result[1] > result[0]
    
    def test_calculate_optimal_bitrate(self, optimizer):
        """Test optimal bitrate calculation."""
        resolution = (1920, 1080)
        fps = 30.0
        duration = 60.0
        quality_preference = CompressionProfile.BALANCED
        max_file_size_mb = 100.0
        max_bitrate_kbps = 5000
        
        bitrate = optimizer._calculate_optimal_bitrate(
            resolution, fps, duration, quality_preference, max_file_size_mb, max_bitrate_kbps
        )
        
        assert isinstance(bitrate, int)
        assert bitrate > 0
        assert bitrate <= max_bitrate_kbps
        assert bitrate >= 500  # Minimum bitrate
    
    def test_calculate_audio_bitrate(self, optimizer):
        """Test audio bitrate calculation."""
        for profile in CompressionProfile:
            bitrate = optimizer._calculate_audio_bitrate(profile)
            assert isinstance(bitrate, int)
            assert bitrate > 0
            assert bitrate <= 320  # Maximum reasonable audio bitrate


class TestQualityAnalyzer:
    """Test cases for Quality Analyzer."""
    
    @pytest.fixture
    def analyzer(self):
        """Create quality analyzer."""
        return QualityAnalyzer()
    
    @pytest.fixture
    def mock_settings(self):
        """Create mock compression settings."""
        return CompressionSettings(
            video_codec=VideoCodec.H264,
            audio_codec=AudioCodec.AAC,
            video_bitrate=3000,
            audio_bitrate=192,
            resolution=(1920, 1080),
            frame_rate=30.0,
            crf=23,
            preset="medium"
        )
    
    @pytest.mark.asyncio
    async def test_analyze_quality_mock(self, analyzer, mock_settings):
        """Test quality analysis with mocked video files."""
        with patch('cv2.VideoCapture') as mock_cap_class:
            # Mock original video
            mock_original_cap = Mock()
            mock_compressed_cap = Mock()
            
            mock_cap_class.side_effect = [mock_original_cap, mock_compressed_cap]
            
            # Mock video properties
            mock_original_cap.get.side_effect = lambda prop: {
                cv2.CAP_PROP_FRAME_COUNT: 90
            }.get(prop, 0)
            
            mock_compressed_cap.get.side_effect = lambda prop: {
                cv2.CAP_PROP_FRAME_COUNT: 90
            }.get(prop, 0)
            
            # Mock frame reading
            sample_frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
            mock_original_cap.read.side_effect = [(True, sample_frame)] * 10 + [(False, None)]
            mock_compressed_cap.read.side_effect = [(True, sample_frame)] * 10 + [(False, None)]
            
            with patch('os.path.getsize') as mock_getsize:
                mock_getsize.side_effect = [104857600, 52428800]  # 100MB, 50MB
                
                import numpy as np
                import cv2
                
                result = await analyzer.analyze_quality(
                    '/path/to/original.mp4',
                    '/path/to/compressed.mp4',
                    mock_settings
                )
        
        assert isinstance(result, QualityMetrics)
        assert result.psnr >= 0.0
        assert 0.0 <= result.ssim <= 1.0
        assert result.file_size_mb > 0.0
        assert result.compression_ratio > 0.0
        assert 0.0 <= result.quality_score <= 1.0
    
    def test_bitrate_efficiency_calculation(self, analyzer):
        """Test bitrate efficiency calculation."""
        psnr = 35.0
        ssim = 0.9
        bitrate_kbps = 3000
        
        efficiency = analyzer._calculate_bitrate_efficiency(psnr, ssim, bitrate_kbps)
        
        assert 0.0 <= efficiency <= 1.0
    
    def test_quality_score_calculation(self, analyzer, mock_settings):
        """Test quality score calculation."""
        psnr = 35.0
        ssim = 0.9
        compression_ratio = 2.0
        
        score = analyzer._calculate_quality_score(psnr, ssim, compression_ratio, mock_settings)
        
        assert 0.0 <= score <= 1.0
    
    def test_settings_quality_bonus(self, analyzer, mock_settings):
        """Test settings quality bonus calculation."""
        # Test with high quality settings
        mock_settings.crf = 18
        mock_settings.preset = "slow"
        mock_settings.two_pass = True
        
        bonus = analyzer._get_settings_quality_bonus(mock_settings)
        
        assert bonus >= 0.0  # Should get bonus for good settings
        
        # Test with low quality settings
        mock_settings.crf = 30
        mock_settings.preset = "veryfast"
        mock_settings.two_pass = False
        
        bonus = analyzer._get_settings_quality_bonus(mock_settings)
        
        # May get negative bonus for poor settings, but capped at -0.1
        assert bonus >= -0.1


class TestCompressionIntegration:
    """Integration tests for compression intelligence."""
    
    @pytest.fixture
    def engine(self):
        """Create engine for integration tests."""
        return CompressionIntelligenceEngine()
    
    @pytest.mark.asyncio
    async def test_compress_video_mock(self, engine):
        """Test video compression with mocked FFmpeg."""
        input_path = "/path/to/input.mp4"
        output_path = "/path/to/output.mp4"
        platform = PlatformTarget.TIKTOK
        quality = CompressionProfile.BALANCED
        
        with patch.object(engine, '_analyze_input_video') as mock_analyze:
            mock_analyze.return_value = {
                'width': 1920,
                'height': 1080,
                'fps': 30.0,
                'duration': 60.0,
                'bitrate': 5000,
                'codec': 'h264',
                'file_size_mb': 100.0
            }
            
            with patch.object(engine, '_execute_compression') as mock_execute:
                mock_execute.return_value = True
                
                with patch.object(engine.quality_analyzer, 'analyze_quality') as mock_quality:
                    mock_quality.return_value = QualityMetrics(
                        psnr=35.0,
                        ssim=0.9,
                        file_size_mb=50.0,
                        compression_ratio=2.0,
                        quality_score=0.85
                    )
                    
                    with patch.object(engine, '_check_platform_compatibility') as mock_compat:
                        mock_compat.return_value = {PlatformTarget.TIKTOK: True}
                        
                        result = await engine.compress_video(
                            input_path, output_path, platform, quality
                        )
            
            assert isinstance(result, CompressionResult)
            assert result.input_file == input_path
            assert result.output_file == output_path
            assert isinstance(result.settings, CompressionSettings)
            assert isinstance(result.quality_metrics, QualityMetrics)
            assert result.processing_time > 0.0
            assert isinstance(result.platform_compatibility, dict)
            assert len(result.optimization_suggestions) >= 0
    
    def test_compression_recommendations(self, engine):
        """Test compression recommendations generation."""
        input_info = {
            'width': 1920,
            'height': 1080,
            'fps': 30.0,
            'duration': 60.0,
            'bitrate': 5000
        }
        
        target_platforms = [PlatformTarget.TIKTOK, PlatformTarget.YOUTUBE_SHORTS]
        
        recommendations = engine.get_compression_recommendations(input_info, target_platforms)
        
        assert isinstance(recommendations, dict)
        assert len(recommendations) == len(target_platforms)
        
        for platform, settings in recommendations.items():
            assert isinstance(platform, PlatformTarget)
            assert isinstance(settings, CompressionSettings)
    
    @pytest.mark.asyncio
    async def test_batch_compression_mock(self, engine):
        """Test batch compression with mocked operations."""
        video_paths = ["/path/to/video1.mp4", "/path/to/video2.mp4"]
        platform = PlatformTarget.TIKTOK
        
        with patch.object(engine, 'compress_video') as mock_compress:
            mock_result = CompressionResult(
                input_file="test.mp4",
                output_file="output.mp4",
                settings=CompressionSettings(
                    video_codec=VideoCodec.H264,
                    audio_codec=AudioCodec.AAC,
                    video_bitrate=3000,
                    audio_bitrate=192,
                    resolution=(1080, 1920),
                    frame_rate=30.0
                ),
                quality_metrics=QualityMetrics(
                    psnr=35.0,
                    ssim=0.9,
                    file_size_mb=50.0,
                    compression_ratio=2.0,
                    quality_score=0.85
                ),
                processing_time=60.0,
                platform_compatibility={platform: True},
                optimization_suggestions=[]
            )
            mock_compress.return_value = mock_result
            
            with patch('tempfile.mkdtemp', return_value='/tmp/test'):
                with patch('os.makedirs'):
                    results = await engine.batch_compress_videos(video_paths, platform)
            
            assert len(results) == 2
            assert all(isinstance(result, CompressionResult) for result in results)
    
    @pytest.mark.asyncio
    async def test_batch_processing_function(self):
        """Test batch processing wrapper function."""
        video_paths = ["/path/to/video1.mp4", "/path/to/video2.mp4"]
        platform = PlatformTarget.INSTAGRAM_REELS
        quality = CompressionProfile.HIGH_QUALITY
        
        with patch('backend.agents.ai_ml.compression.compression_intelligence_engine.CompressionIntelligenceEngine.batch_compress_videos') as mock_batch:
            mock_result = [Mock(spec=CompressionResult), Mock(spec=CompressionResult)]
            mock_batch.return_value = mock_result
            
            results = await compress_videos_batch(video_paths, platform, quality)
            
            assert len(results) == 2
    
    def test_enum_values(self):
        """Test enum value integrity."""
        # Test CompressionProfile enum
        assert CompressionProfile.ULTRA_HIGH_QUALITY.value == "ultra_high_quality"
        assert CompressionProfile.BALANCED.value == "balanced"
        
        # Test PlatformTarget enum
        assert PlatformTarget.TIKTOK.value == "tiktok"
        assert PlatformTarget.YOUTUBE_REGULAR.value == "youtube_regular"
        
        # Test VideoCodec enum
        assert VideoCodec.H264.value == "h264"
        assert VideoCodec.H265.value == "h265"
        
        # Test AudioCodec enum
        assert AudioCodec.AAC.value == "aac"
        assert AudioCodec.MP3.value == "mp3"
    
    def test_error_handling(self, engine):
        """Test error handling in compression."""
        # Test with invalid input
        with pytest.raises(Exception):
            asyncio.run(engine.compress_video(
                "nonexistent.mp4",
                "output.mp4",
                PlatformTarget.TIKTOK
            ))
    
    def test_configuration_override(self):
        """Test configuration override."""
        config = {
            'ffmpeg_path': '/custom/path/ffmpeg'
        }
        
        engine = CompressionIntelligenceEngine(config)
        assert engine.ffmpeg_path == '/custom/path/ffmpeg'


class TestPlatformRequirements:
    """Test cases for platform-specific requirements."""
    
    def test_tiktok_requirements(self):
        """Test TikTok platform requirements."""
        optimizer = PlatformOptimizer()
        requirements = optimizer.platform_requirements[PlatformTarget.TIKTOK]
        
        assert requirements.max_file_size_mb is not None
        assert requirements.max_duration_seconds == 600  # 10 minutes
        assert requirements.recommended_resolution == (1080, 1920)  # 9:16
        assert (9, 16) in requirements.aspect_ratios
        assert VideoCodec.H264 in requirements.preferred_codecs
    
    def test_youtube_requirements(self):
        """Test YouTube platform requirements."""
        optimizer = PlatformOptimizer()
        requirements = optimizer.platform_requirements[PlatformTarget.YOUTUBE_REGULAR]
        
        assert requirements.max_file_size_mb is None  # No file size limit
        assert requirements.max_duration_seconds is None  # No duration limit
        assert requirements.recommended_resolution == (1920, 1080)  # 16:9
        assert (16, 9) in requirements.aspect_ratios
        assert VideoCodec.H264 in requirements.preferred_codecs
    
    def test_instagram_requirements(self):
        """Test Instagram platform requirements."""
        optimizer = PlatformOptimizer()
        
        # Test Instagram Reels
        reels_req = optimizer.platform_requirements[PlatformTarget.INSTAGRAM_REELS]
        assert reels_req.max_duration_seconds == 90
        assert reels_req.recommended_resolution == (1080, 1920)
        
        # Test Instagram Feed
        feed_req = optimizer.platform_requirements[PlatformTarget.INSTAGRAM_FEED]
        assert feed_req.max_duration_seconds == 60
        assert (1, 1) in feed_req.aspect_ratios  # Square posts


if __name__ == "__main__":
    pytest.main([__file__])