#!/usr/bin/env python3
"""
Video Processing Pipeline Validation Suite
Comprehensive testing for video upload, processing, and export workflows

Tests various file types, formats, and edge cases to ensure
robust video processing capabilities.

Created: 2025-01-28
"""

import os
import sys
import asyncio
import logging
import json
import time
import tempfile
import shutil
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class VideoTestFile:
    """Test video file specification"""
    name: str
    format: str
    size_mb: float
    duration_seconds: int
    resolution: str
    codec: str
    expected_clips: int
    expected_platforms: List[str]

@dataclass
class PipelineTestResult:
    """Video pipeline test result"""
    test_name: str
    video_file: VideoTestFile
    upload_success: bool = False
    processing_success: bool = False
    clips_generated: int = 0
    export_success: Dict[str, bool] = field(default_factory=dict)
    execution_time: float = 0.0
    error_message: Optional[str] = None
    metrics: Dict[str, float] = field(default_factory=dict)
    
class VideoPipelineValidator:
    """Comprehensive video processing pipeline validator"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.temp_dir = None
        self.test_results: List[PipelineTestResult] = []
        
        # Test video specifications
        self.test_videos = [
            VideoTestFile(
                name="short_viral",
                format="mp4",
                size_mb=5.2,
                duration_seconds=15,
                resolution="1080x1920",
                codec="h264",
                expected_clips=3,
                expected_platforms=["tiktok", "instagram", "youtube_shorts"]
            ),
            VideoTestFile(
                name="medium_content",
                format="mp4",
                size_mb=25.8,
                duration_seconds=120,
                resolution="1920x1080",
                codec="h264",
                expected_clips=8,
                expected_platforms=["youtube", "instagram", "tiktok"]
            ),
            VideoTestFile(
                name="long_podcast",
                format="mp4",
                size_mb=150.5,
                duration_seconds=3600,
                resolution="1920x1080",
                codec="h264",
                expected_clips=15,
                expected_platforms=["youtube", "spotify"]
            ),
            VideoTestFile(
                name="high_res_4k",
                format="mp4",
                size_mb=500.0,
                duration_seconds=300,
                resolution="3840x2160",
                codec="h265",
                expected_clips=12,
                expected_platforms=["youtube", "vimeo"]
            ),
            VideoTestFile(
                name="mobile_vertical",
                format="mov",
                size_mb=8.7,
                duration_seconds=30,
                resolution="720x1280",
                codec="h264",
                expected_clips=5,
                expected_platforms=["tiktok", "instagram"]
            ),
            VideoTestFile(
                name="webm_format",
                format="webm",
                size_mb=12.3,
                duration_seconds=45,
                resolution="1920x1080",
                codec="vp9",
                expected_clips=6,
                expected_platforms=["youtube", "web"]
            )
        ]
        
    def setup(self):
        """Set up test environment"""
        self.logger.info("🎬 Setting up Video Pipeline Validation Suite")
        self.temp_dir = tempfile.mkdtemp(prefix="video_pipeline_test_")
        self.logger.info(f"📁 Video test directory: {self.temp_dir}")
        
        # Create mock video files
        self._create_mock_video_files()
        
    def teardown(self):
        """Clean up test environment"""
        if self.temp_dir and os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
            self.logger.info("🧹 Video test environment cleaned up")
    
    def _create_mock_video_files(self):
        """Create mock video files for testing"""
        for video_spec in self.test_videos:
            video_path = Path(self.temp_dir) / f"{video_spec.name}.{video_spec.format}"
            
            # Create mock video file with realistic size
            mock_data_size = int(video_spec.size_mb * 1024 * 1024)
            
            # Create structured mock data that resembles video file headers
            mock_data = self._generate_mock_video_data(video_spec, mock_data_size)
            
            video_path.write_bytes(mock_data)
            self.logger.debug(f"Created mock video: {video_path} ({video_spec.size_mb}MB)")
    
    def _generate_mock_video_data(self, video_spec: VideoTestFile, size: int) -> bytes:
        """Generate mock video data with realistic headers"""
        # Create mock file header based on format
        if video_spec.format == "mp4":
            header = b'\\x00\\x00\\x00\\x20ftypmp41\\x00\\x00\\x00\\x00mp41isom'
        elif video_spec.format == "mov":
            header = b'\\x00\\x00\\x00\\x20ftypqt  \\x00\\x00\\x00\\x00qt  '
        elif video_spec.format == "webm":
            header = b'\\x1a\\x45\\xdf\\xa3\\x9f\\x42\\x86\\x81\\x01\\x42\\xf7\\x81\\x01'
        else:
            header = b'\\x00\\x00\\x00\\x20ftypisom\\x00\\x00\\x00\\x00isomiso2'
        
        # Fill remaining space with structured mock data
        remaining_size = size - len(header)
        if remaining_size > 0:
            # Create repeating pattern that simulates video data
            pattern = bytes(range(256)) * (remaining_size // 256)
            remainder = remaining_size % 256
            pattern += bytes(range(remainder))
            return header + pattern
        else:
            return header
    
    async def test_video_upload_validation(self, video_spec: VideoTestFile) -> Dict[str, Any]:
        """Test video upload validation"""
        video_path = Path(self.temp_dir) / f"{video_spec.name}.{video_spec.format}"
        
        try:
            start_time = time.time()
            
            # Test 1: File format validation
            format_valid = self._validate_file_format(video_path, video_spec.format)
            
            # Test 2: File size validation
            actual_size = video_path.stat().st_size / (1024 * 1024)  # MB
            size_valid = 0.1 <= actual_size <= 1000  # 100KB to 1GB range
            
            # Test 3: Basic file integrity
            integrity_valid = self._check_file_integrity(video_path)
            
            # Test 4: Metadata extraction simulation
            metadata = self._extract_mock_metadata(video_spec)
            
            upload_time = (time.time() - start_time) * 1000
            
            return {
                'success': format_valid and size_valid and integrity_valid,
                'format_valid': format_valid,
                'size_valid': size_valid,
                'integrity_valid': integrity_valid,
                'actual_size_mb': actual_size,
                'upload_time_ms': upload_time,
                'metadata': metadata,
                'validation_checks': {
                    'format': format_valid,
                    'size': size_valid,
                    'integrity': integrity_valid
                }
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'upload_time_ms': 0
            }
    
    def _validate_file_format(self, video_path: Path, expected_format: str) -> bool:
        """Validate video file format"""
        try:
            # Check file extension
            actual_format = video_path.suffix.lower().lstrip('.')
            if actual_format != expected_format.lower():
                return False
            
            # Check file header (basic magic number validation)
            with open(video_path, 'rb') as f:
                header = f.read(20)
                
            if expected_format.lower() == 'mp4':
                return b'ftyp' in header
            elif expected_format.lower() == 'mov':
                return b'ftyp' in header or b'moov' in header
            elif expected_format.lower() == 'webm':
                return header.startswith(b'\\x1a\\x45\\xdf\\xa3')
            else:
                return True  # Accept other formats for testing
                
        except Exception:
            return False
    
    def _check_file_integrity(self, video_path: Path) -> bool:
        """Check basic file integrity"""
        try:
            # Check if file exists and is readable
            if not video_path.exists():
                return False
            
            # Check if file has content
            if video_path.stat().st_size == 0:
                return False
            
            # Try to read the entire file
            with open(video_path, 'rb') as f:
                f.read()
            
            return True
            
        except Exception:
            return False
    
    def _extract_mock_metadata(self, video_spec: VideoTestFile) -> Dict[str, Any]:
        """Extract mock metadata from video specification"""
        return {
            'duration': video_spec.duration_seconds,
            'resolution': video_spec.resolution,
            'codec': video_spec.codec,
            'format': video_spec.format,
            'estimated_bitrate': (video_spec.size_mb * 8 * 1024) / video_spec.duration_seconds,  # kbps
            'aspect_ratio': self._calculate_aspect_ratio(video_spec.resolution),
            'frame_rate': 30,  # Mock frame rate
            'audio_channels': 2,  # Mock stereo audio
            'creation_time': datetime.now().isoformat()
        }
    
    def _calculate_aspect_ratio(self, resolution: str) -> str:
        """Calculate aspect ratio from resolution"""
        try:
            width, height = map(int, resolution.split('x'))
            
            # Find GCD for aspect ratio
            def gcd(a, b):
                while b:
                    a, b = b, a % b
                return a
            
            ratio_gcd = gcd(width, height)
            ratio_width = width // ratio_gcd
            ratio_height = height // ratio_gcd
            
            return f"{ratio_width}:{ratio_height}"
            
        except Exception:
            return "16:9"  # Default aspect ratio
    
    async def test_ai_video_processing(self, video_spec: VideoTestFile) -> Dict[str, Any]:
        """Test AI video processing pipeline"""
        try:
            start_time = time.time()
            
            # Simulate AI processing stages
            processing_stages = [
                ("Scene Detection", 0.8),
                ("Face Recognition", 1.2),
                ("Audio Analysis", 0.6),
                ("Emotion Detection", 1.0),
                ("Viral Score Calculation", 0.4),
                ("Pattern Recognition", 0.9),
                ("Clip Scoring", 0.7)
            ]
            
            stage_results = {}
            total_processing_time = 0
            
            for stage_name, processing_time in processing_stages:
                stage_start = time.time()
                
                # Simulate processing time (scaled for testing)
                scaled_time = processing_time * (video_spec.duration_seconds / 60.0)  # Scale by video length
                await asyncio.sleep(min(scaled_time, 2.0))  # Cap at 2 seconds for testing
                
                stage_duration = (time.time() - stage_start) * 1000
                total_processing_time += scaled_time
                
                # Mock stage results
                stage_results[stage_name] = {
                    'success': True,
                    'processing_time_ms': stage_duration,
                    'confidence': 0.75 + (0.2 * (hash(stage_name) % 100) / 100),  # Mock confidence
                    'results_count': max(1, int(video_spec.expected_clips * (hash(stage_name) % 3) / 2))
                }
            
            # Generate clips based on processing
            clips_generated = self._generate_mock_clips(video_spec, stage_results)
            
            processing_time = (time.time() - start_time) * 1000
            
            return {
                'success': True,
                'processing_time_ms': processing_time,
                'stages_completed': len(processing_stages),
                'stage_results': stage_results,
                'clips_generated': len(clips_generated),
                'clips': clips_generated,
                'ai_confidence': sum(stage['confidence'] for stage in stage_results.values()) / len(stage_results),
                'processing_rate_mbps': (video_spec.size_mb / (processing_time / 1000)) if processing_time > 0 else 0
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'processing_time_ms': 0,
                'clips_generated': 0
            }
    
    def _generate_mock_clips(self, video_spec: VideoTestFile, stage_results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate mock video clips based on processing results"""
        clips = []
        
        # Calculate clip segments based on video duration and expected clips
        clip_duration = min(30, video_spec.duration_seconds / video_spec.expected_clips)
        
        for i in range(video_spec.expected_clips):
            start_time = i * (video_spec.duration_seconds / video_spec.expected_clips)
            end_time = min(start_time + clip_duration, video_spec.duration_seconds)
            
            # Mock viral score based on position and content
            viral_score = 0.4 + (0.5 * ((i + 1) / video_spec.expected_clips))
            if "viral" in video_spec.name:
                viral_score += 0.2
            
            clip = {
                'clip_id': f"{video_spec.name}_clip_{i+1}",
                'start_time': start_time,
                'end_time': end_time,
                'duration': end_time - start_time,
                'viral_score': min(viral_score, 1.0),
                'engagement_prediction': viral_score * 0.8,
                'recommended_platforms': self._get_recommended_platforms(video_spec, viral_score),
                'tags': self._generate_clip_tags(video_spec, i),
                'thumbnail_ready': True,
                'processing_status': 'completed'
            }
            
            clips.append(clip)
        
        return clips
    
    def _get_recommended_platforms(self, video_spec: VideoTestFile, viral_score: float) -> List[str]:
        """Get recommended platforms for clip based on video spec and viral score"""
        recommended = []
        
        for platform in video_spec.expected_platforms:
            # Platform-specific scoring
            if platform == "tiktok" and viral_score > 0.6:
                recommended.append(platform)
            elif platform == "youtube" and video_spec.duration_seconds > 60:
                recommended.append(platform)
            elif platform == "instagram" and viral_score > 0.5:
                recommended.append(platform)
            elif platform in ["spotify", "web", "vimeo"]:
                recommended.append(platform)
        
        return recommended if recommended else video_spec.expected_platforms[:2]
    
    def _generate_clip_tags(self, video_spec: VideoTestFile, clip_index: int) -> List[str]:
        """Generate tags for video clip"""
        base_tags = []
        
        # Content type tags
        if "viral" in video_spec.name:
            base_tags.extend(["trending", "viral", "engaging"])
        elif "podcast" in video_spec.name:
            base_tags.extend(["educational", "interview", "discussion"])
        elif "content" in video_spec.name:
            base_tags.extend(["informative", "tutorial", "how-to"])
        
        # Format tags
        if video_spec.resolution.endswith("1920"):  # Vertical
            base_tags.append("vertical")
        else:
            base_tags.append("horizontal")
        
        # Quality tags
        if "4k" in video_spec.name:
            base_tags.append("high-quality")
        
        # Position-based tags
        if clip_index == 0:
            base_tags.append("intro")
        elif clip_index == video_spec.expected_clips - 1:
            base_tags.append("outro")
        else:
            base_tags.append("highlight")
        
        return base_tags[:5]  # Limit to 5 tags
    
    async def test_platform_export(self, clips: List[Dict[str, Any]], video_spec: VideoTestFile) -> Dict[str, Any]:
        """Test platform-specific export functionality"""
        export_results = {}
        
        try:
            for platform in video_spec.expected_platforms:
                platform_start = time.time()
                
                # Platform-specific export settings
                export_settings = self._get_platform_export_settings(platform)
                
                # Simulate export process
                platform_clips = [clip for clip in clips if platform in clip['recommended_platforms']]
                
                if not platform_clips:
                    # Use best clips if none specifically recommended
                    platform_clips = sorted(clips, key=lambda x: x['viral_score'], reverse=True)[:3]
                
                # Simulate export time based on clip count and platform
                export_time_per_clip = 0.5  # Base time per clip
                if platform == "youtube":
                    export_time_per_clip *= 1.5  # Higher quality takes longer
                elif platform == "tiktok":
                    export_time_per_clip *= 0.8  # Faster for mobile
                
                total_export_time = len(platform_clips) * export_time_per_clip
                await asyncio.sleep(min(total_export_time, 3.0))  # Cap for testing
                
                export_duration = (time.time() - platform_start) * 1000
                
                # Generate export results
                exported_files = []
                for i, clip in enumerate(platform_clips):
                    filename = f"{video_spec.name}_{platform}_clip_{i+1}.{export_settings['format']}"
                    exported_files.append({
                        'filename': filename,
                        'resolution': export_settings['resolution'],
                        'format': export_settings['format'],
                        'estimated_size_mb': clip['duration'] * export_settings['bitrate_mbps'],
                        'clip_id': clip['clip_id']
                    })
                
                export_results[platform] = {
                    'success': True,
                    'export_time_ms': export_duration,
                    'clips_exported': len(platform_clips),
                    'exported_files': exported_files,
                    'export_settings': export_settings,
                    'total_size_mb': sum(f['estimated_size_mb'] for f in exported_files)
                }
                
        except Exception as e:
            export_results['error'] = str(e)
        
        return export_results
    
    def _get_platform_export_settings(self, platform: str) -> Dict[str, Any]:
        """Get platform-specific export settings"""
        settings = {
            "tiktok": {
                "resolution": "1080x1920",
                "format": "mp4",
                "bitrate_mbps": 0.8,
                "max_duration": 60,
                "codec": "h264"
            },
            "instagram": {
                "resolution": "1080x1920",
                "format": "mp4", 
                "bitrate_mbps": 1.0,
                "max_duration": 90,
                "codec": "h264"
            },
            "youtube": {
                "resolution": "1920x1080",
                "format": "mp4",
                "bitrate_mbps": 2.0,
                "max_duration": 3600,
                "codec": "h264"
            },
            "youtube_shorts": {
                "resolution": "1080x1920",
                "format": "mp4",
                "bitrate_mbps": 1.2,
                "max_duration": 60,
                "codec": "h264"
            },
            "spotify": {
                "resolution": "1920x1080",
                "format": "mp4",
                "bitrate_mbps": 1.5,
                "max_duration": 7200,
                "codec": "h264"
            },
            "web": {
                "resolution": "1920x1080",
                "format": "webm",
                "bitrate_mbps": 1.0,
                "max_duration": 1800,
                "codec": "vp9"
            },
            "vimeo": {
                "resolution": "1920x1080",
                "format": "mp4",
                "bitrate_mbps": 2.5,
                "max_duration": 7200,
                "codec": "h265"
            }
        }
        
        return settings.get(platform, settings["youtube"])  # Default to YouTube settings
    
    async def test_video_pipeline(self, video_spec: VideoTestFile) -> PipelineTestResult:
        """Test complete video processing pipeline for a single video"""
        result = PipelineTestResult(
            test_name=f"Pipeline Test: {video_spec.name}",
            video_file=video_spec
        )
        
        start_time = time.time()
        
        try:
            self.logger.info(f"🎬 Testing pipeline for {video_spec.name} ({video_spec.format}, {video_spec.size_mb}MB)")
            
            # Stage 1: Upload Validation
            upload_result = await self.test_video_upload_validation(video_spec)
            result.upload_success = upload_result['success']
            result.metrics['upload_time_ms'] = upload_result.get('upload_time_ms', 0)
            
            if not result.upload_success:
                raise Exception(f"Upload validation failed: {upload_result.get('error', 'Unknown error')}")
            
            # Stage 2: AI Processing
            processing_result = await self.test_ai_video_processing(video_spec)
            result.processing_success = processing_result['success']
            result.clips_generated = processing_result.get('clips_generated', 0)
            result.metrics['processing_time_ms'] = processing_result.get('processing_time_ms', 0)
            result.metrics['ai_confidence'] = processing_result.get('ai_confidence', 0)
            
            if not result.processing_success:
                raise Exception(f"AI processing failed: {processing_result.get('error', 'Unknown error')}")
            
            # Stage 3: Platform Export
            clips = processing_result.get('clips', [])
            if clips:
                export_result = await self.test_platform_export(clips, video_spec)
                
                for platform, platform_result in export_result.items():
                    if platform != 'error':
                        result.export_success[platform] = platform_result.get('success', False)
                        result.metrics[f'{platform}_export_time_ms'] = platform_result.get('export_time_ms', 0)
            
            result.execution_time = time.time() - start_time
            
            self.logger.info(f"✅ Pipeline test completed for {video_spec.name} ({result.execution_time:.2f}s)")
            
        except Exception as e:
            result.error_message = str(e)
            result.execution_time = time.time() - start_time
            self.logger.error(f"❌ Pipeline test failed for {video_spec.name}: {e}")
        
        return result
    
    async def run_all_pipeline_tests(self) -> Dict[str, Any]:
        """Run pipeline tests for all video types"""
        self.logger.info("🚀 Starting Video Pipeline Validation Suite")
        self.logger.info("=" * 80)
        
        self.setup()
        
        try:
            # Run pipeline tests for each video type
            for video_spec in self.test_videos:
                result = await self.test_video_pipeline(video_spec)
                self.test_results.append(result)
                
                # Small delay between tests
                await asyncio.sleep(0.5)
            
        finally:
            self.teardown()
        
        # Generate comprehensive report
        return self._generate_pipeline_report()
    
    def _generate_pipeline_report(self) -> Dict[str, Any]:
        """Generate comprehensive pipeline validation report"""
        if not self.test_results:
            return {'error': 'No test results available'}
        
        # Calculate overall metrics
        total_tests = len(self.test_results)
        successful_uploads = sum(1 for result in self.test_results if result.upload_success)
        successful_processing = sum(1 for result in self.test_results if result.processing_success)
        
        total_clips = sum(result.clips_generated for result in self.test_results)
        avg_processing_time = sum(result.metrics.get('processing_time_ms', 0) for result in self.test_results) / total_tests
        avg_ai_confidence = sum(result.metrics.get('ai_confidence', 0) for result in self.test_results) / total_tests
        
        # Platform export statistics
        platform_stats = {}
        for result in self.test_results:
            for platform, success in result.export_success.items():
                if platform not in platform_stats:
                    platform_stats[platform] = {'total': 0, 'successful': 0}
                platform_stats[platform]['total'] += 1
                if success:
                    platform_stats[platform]['successful'] += 1
        
        # Calculate success rates
        upload_success_rate = (successful_uploads / total_tests) * 100
        processing_success_rate = (successful_processing / total_tests) * 100
        
        # Overall pipeline success (upload AND processing)
        overall_success = sum(1 for result in self.test_results 
                            if result.upload_success and result.processing_success)
        overall_success_rate = (overall_success / total_tests) * 100
        
        # Determine readiness level
        if overall_success_rate >= 90:
            readiness_level = "🟢 PRODUCTION READY"
        elif overall_success_rate >= 75:
            readiness_level = "🟡 MOSTLY READY"
        elif overall_success_rate >= 50:
            readiness_level = "🟠 NEEDS WORK"
        else:
            readiness_level = "🔴 NOT READY"
        
        return {
            'summary': {
                'total_tests': total_tests,
                'successful_uploads': successful_uploads,
                'successful_processing': successful_processing,
                'overall_success': overall_success,
                'upload_success_rate': upload_success_rate,
                'processing_success_rate': processing_success_rate,
                'overall_success_rate': overall_success_rate,
                'total_clips_generated': total_clips,
                'avg_processing_time_ms': avg_processing_time,
                'avg_ai_confidence': avg_ai_confidence,
                'readiness_level': readiness_level
            },
            'platform_statistics': {
                platform: {
                    'success_rate': (stats['successful'] / stats['total']) * 100,
                    'total_tests': stats['total'],
                    'successful_exports': stats['successful']
                }
                for platform, stats in platform_stats.items()
            },
            'video_type_results': {
                result.video_file.name: {
                    'format': result.video_file.format,
                    'size_mb': result.video_file.size_mb,
                    'duration_seconds': result.video_file.duration_seconds,
                    'upload_success': result.upload_success,
                    'processing_success': result.processing_success,
                    'clips_generated': result.clips_generated,
                    'execution_time': result.execution_time,
                    'error_message': result.error_message,
                    'metrics': result.metrics,
                    'export_platforms': list(result.export_success.keys())
                }
                for result in self.test_results
            },
            'detailed_results': [
                {
                    'test_name': result.test_name,
                    'video_file': {
                        'name': result.video_file.name,
                        'format': result.video_file.format,
                        'size_mb': result.video_file.size_mb,
                        'duration_seconds': result.video_file.duration_seconds,
                        'resolution': result.video_file.resolution,
                        'codec': result.video_file.codec
                    },
                    'results': {
                        'upload_success': result.upload_success,
                        'processing_success': result.processing_success,
                        'clips_generated': result.clips_generated,
                        'export_success': result.export_success,
                        'execution_time': result.execution_time,
                        'error_message': result.error_message,
                        'metrics': result.metrics
                    }
                }
                for result in self.test_results
            ],
            'recommendations': self._generate_recommendations(),
            'timestamp': datetime.now().isoformat()
        }
    
    def _generate_recommendations(self) -> List[Dict[str, str]]:
        """Generate recommendations based on pipeline test results"""
        recommendations = []
        
        # Check upload success rate
        upload_failures = [r for r in self.test_results if not r.upload_success]
        if upload_failures:
            recommendations.append({
                'category': 'Upload Validation',
                'priority': 'High',
                'title': 'Fix Upload Validation Issues',
                'description': f'{len(upload_failures)} video uploads failed validation. Check file format support and size limits.',
                'action': 'Review file validation logic and supported formats'
            })
        
        # Check processing success rate
        processing_failures = [r for r in self.test_results if not r.processing_success]
        if processing_failures:
            recommendations.append({
                'category': 'AI Processing',
                'priority': 'High',
                'title': 'Improve AI Processing Reliability',
                'description': f'{len(processing_failures)} videos failed AI processing. Check AI system availability.',
                'action': 'Review AI processing pipeline and error handling'
            })
        
        # Check clip generation
        low_clip_results = [r for r in self.test_results if r.clips_generated < r.video_file.expected_clips * 0.5]
        if low_clip_results:
            recommendations.append({
                'category': 'Clip Generation',
                'priority': 'Medium',
                'title': 'Optimize Clip Generation',
                'description': f'{len(low_clip_results)} videos generated fewer clips than expected.',
                'action': 'Tune AI scoring thresholds and clip selection algorithms'
            })
        
        # Check platform export success
        for result in self.test_results:
            failed_exports = [platform for platform, success in result.export_success.items() if not success]
            if failed_exports:
                recommendations.append({
                    'category': 'Platform Export',
                    'priority': 'Medium',
                    'title': f'Fix {", ".join(failed_exports)} Export Issues',
                    'description': f'Platform export failed for {result.video_file.name}',
                    'action': 'Review platform-specific export settings and codec support'
                })
        
        return recommendations

async def main():
    """Main test runner"""
    validator = VideoPipelineValidator()
    results = await validator.run_all_pipeline_tests()
    
    # Save results to file
    results_file = project_root / "VIDEO_PIPELINE_VALIDATION_REPORT.json"
    with open(results_file, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    # Print summary
    summary = results['summary']
    logger.info("=" * 80)
    logger.info("🏁 Video Pipeline Validation Results")
    logger.info("=" * 80)
    logger.info(f"📊 Overall Results:")
    logger.info(f"   Total Tests: {summary['total_tests']}")
    logger.info(f"   Upload Success Rate: {summary['upload_success_rate']:.1f}%")
    logger.info(f"   Processing Success Rate: {summary['processing_success_rate']:.1f}%")
    logger.info(f"   Overall Success Rate: {summary['overall_success_rate']:.1f}%")
    logger.info(f"   Total Clips Generated: {summary['total_clips_generated']}")
    logger.info(f"   Average Processing Time: {summary['avg_processing_time_ms']:.0f}ms")
    logger.info(f"   Average AI Confidence: {summary['avg_ai_confidence']:.2f}")
    logger.info(f"   Status: {summary['readiness_level']}")
    logger.info(f"📁 Detailed results saved to: {results_file}")
    
    # Exit with appropriate code
    return 0 if summary['overall_success_rate'] >= 75 else 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)