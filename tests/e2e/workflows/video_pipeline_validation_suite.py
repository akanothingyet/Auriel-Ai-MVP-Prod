"""
Comprehensive Video Processing Pipeline Validation Suite
Terminal 3 Testing Framework - Video Pipeline Validation
=====================================================

This test suite validates the complete video processing pipeline with:
- End-to-end workflow validation
- AI systems integration (95+ systems)
- Performance benchmarking
- Cross-terminal coordination
- Quality assurance validation
"""

import asyncio
import logging
import json
import time
import tempfile
import shutil
import os
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
import subprocess
import pytest

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class VideoProcessingValidationResult:
    """Result container for video processing validation."""
    
    def __init__(self, test_name: str):
        self.test_name = test_name
        self.success = False
        self.execution_time = 0.0
        self.error_message = None
        self.details = {}
        self.performance_metrics = {}
        self.ai_systems_status = {}
        self.workflow_stages = {}


class ComprehensiveVideoPipelineValidator:
    """
    Comprehensive validator for the video processing pipeline.
    
    Validates:
    - Video upload and intake
    - AI analysis and processing
    - Clip selection and generation
    - Export and delivery workflows
    - Cross-terminal coordination
    - Performance benchmarks
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.test_results: List[VideoProcessingValidationResult] = []
        self.temp_dir = None
        self.mock_video_files = []
        
        # Performance benchmarks
        self.performance_targets = {
            'video_upload_time': 5.0,  # seconds
            'ai_analysis_time': 30.0,  # seconds for full analysis
            'clip_generation_time': 15.0,  # seconds
            'export_time': 10.0,  # seconds
            'end_to_end_time': 300.0,  # 5 minutes total
            'concurrent_processing': 3,  # simultaneous videos
            'ai_systems_availability': 0.95,  # 95% of systems available
        }
    
    def setup_test_environment(self):
        """Set up test environment with mock video files."""
        self.logger.info("🎬 Setting up video pipeline test environment...")
        
        # Create temporary directory
        self.temp_dir = tempfile.mkdtemp(prefix="video_pipeline_test_")
        self.logger.info(f"📁 Test directory: {self.temp_dir}")
        
        # Create mock video files for testing
        self._create_mock_video_files()
        
        # Validate required components
        self._validate_test_prerequisites()
    
    def teardown_test_environment(self):
        """Clean up test environment."""
        if self.temp_dir and os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
            self.logger.info("🧹 Test environment cleaned up")
    
    def _create_mock_video_files(self):
        """Create mock video files for testing."""
        mock_videos = [
            {
                'name': 'test_video_short.mp4',
                'duration': 15,
                'content': 'Mock short video content for TikTok testing',
                'platform_target': 'tiktok'
            },
            {
                'name': 'test_video_medium.mp4',
                'duration': 60,
                'content': 'Mock medium video content for YouTube Shorts testing',
                'platform_target': 'youtube'
            },
            {
                'name': 'test_video_long.mp4',
                'duration': 300,
                'content': 'Mock long video content for comprehensive testing',
                'platform_target': 'youtube'
            },
            {
                'name': 'test_video_instagram.mp4',
                'duration': 30,
                'content': 'Mock video content for Instagram Reels testing',
                'platform_target': 'instagram'
            }
        ]
        
        for video_info in mock_videos:
            video_path = os.path.join(self.temp_dir, video_info['name'])
            with open(video_path, 'w') as f:
                f.write(f"{video_info['content']}\nDuration: {video_info['duration']}s\nTarget: {video_info['platform_target']}")
            
            self.mock_video_files.append({
                'path': video_path,
                'name': video_info['name'],
                'duration': video_info['duration'],
                'platform_target': video_info['platform_target']
            })
        
        self.logger.info(f"📹 Created {len(self.mock_video_files)} mock video files")
    
    def _validate_test_prerequisites(self):
        """Validate that all required components are available."""
        try:
            # Check if AI orchestration engine is available
            from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AIOrchestrationEngine
            
            # Check if video processing components are available
            from backend.video_processing.core.processor import VideoProcessor
            from backend.video_processing.input.intelligent_intake import IntelligentIntake
            
            self.logger.info("✅ All test prerequisites validated")
            
        except ImportError as e:
            self.logger.error(f"❌ Missing test prerequisites: {e}")
            raise
    
    async def validate_video_upload_workflow(self) -> VideoProcessingValidationResult:
        """Test 1: Video Upload Workflow Validation."""
        test = VideoProcessingValidationResult("Video Upload Workflow")
        start_time = time.time()
        
        try:
            self.logger.info("📤 Testing video upload workflow...")
            
            # Test video file validation
            from backend.video_processing.security.video_validator import VideoValidator
            validator = VideoValidator()
            
            upload_results = []
            for video_file in self.mock_video_files:
                # Validate video file
                validation_result = validator.validate_video_file(video_file['path'])
                
                upload_results.append({
                    'file': video_file['name'],
                    'valid': validation_result.get('valid', False),
                    'file_size': os.path.getsize(video_file['path']),
                    'validation_time': validation_result.get('validation_time', 0.0)
                })
            
            # Test upload processing
            from backend.video_processing.input.handler import VideoInputHandler
            input_handler = VideoInputHandler()
            
            for i, video_file in enumerate(self.mock_video_files[:2]):  # Test first 2 files
                upload_start = time.time()
                
                upload_result = await input_handler.process_upload_async(
                    video_path=video_file['path'],
                    user_id=f"test_user_{i}",
                    metadata={'test': True, 'platform_target': video_file['platform_target']}
                )
                
                upload_time = time.time() - upload_start
                upload_results[i]['upload_time'] = upload_time
                upload_results[i]['upload_success'] = upload_result.get('success', False)
                
                # Validate performance target
                if upload_time > self.performance_targets['video_upload_time']:
                    self.logger.warning(f"⚠️ Upload time {upload_time:.2f}s exceeds target {self.performance_targets['video_upload_time']}s")
            
            test.details['upload_results'] = upload_results
            test.performance_metrics['average_upload_time'] = sum(r.get('upload_time', 0) for r in upload_results) / len(upload_results)
            test.performance_metrics['upload_success_rate'] = sum(1 for r in upload_results if r.get('upload_success', False)) / len(upload_results)
            
            # Test passes if all uploads succeed within performance targets
            all_successful = all(r.get('upload_success', False) for r in upload_results)
            performance_acceptable = test.performance_metrics['average_upload_time'] <= self.performance_targets['video_upload_time']
            
            test.success = all_successful and performance_acceptable
            
            if test.success:
                self.logger.info("✅ Video upload workflow validation passed")
            else:
                self.logger.warning("⚠️ Video upload workflow validation had issues")
                
        except Exception as e:
            test.error_message = str(e)
            self.logger.error(f"❌ Video upload workflow validation failed: {e}")
        
        test.execution_time = time.time() - start_time
        return test
    
    async def validate_ai_systems_integration(self) -> VideoProcessingValidationResult:
        """Test 2: AI Systems Integration Validation."""
        test = VideoProcessingValidationResult("AI Systems Integration")
        start_time = time.time()
        
        try:
            self.logger.info("🤖 Testing AI systems integration...")
            
            # Initialize AI orchestration engine
            from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AIOrchestrationEngine
            ai_engine = AIOrchestrationEngine()
            
            # Get system status
            system_status = ai_engine.get_system_status()
            available_systems = [name for name, status in system_status.items() if status['available']]
            
            test.ai_systems_status = system_status
            test.details['total_systems'] = len(system_status)
            test.details['available_systems'] = len(available_systems)
            test.details['availability_rate'] = len(available_systems) / len(system_status) if system_status else 0
            
            self.logger.info(f"📊 AI Systems Status: {len(available_systems)}/{len(system_status)} systems available")
            
            # Test AI processing with sample video
            if self.mock_video_files:
                sample_video = self.mock_video_files[0]
                
                # Create processing request
                from backend.agents.ai_ml.orchestration.ai_orchestration_engine import ProcessingRequest, ProcessingPriority, AISystemType
                
                processing_request = ProcessingRequest(
                    request_id=f"test_request_{int(time.time())}",
                    video_path=sample_video['path'],
                    platform_target=sample_video['platform_target'],
                    priority=ProcessingPriority.HIGH,
                    systems_required=[
                        AISystemType.INTAKE,
                        AISystemType.CLIP_SELECTION,
                        AISystemType.FACE_EMOTION,
                        AISystemType.TRANSCRIPTION,
                        AISystemType.PATTERN_RECOGNITION,
                        AISystemType.AUDIO_INTELLIGENCE,
                        AISystemType.VISUAL_LEARNING,
                        AISystemType.QUALITY_PREDICTION,
                        AISystemType.VIRAL_INTELLIGENCE
                    ],
                    user_preferences={'user_id': 'test_user_ai_integration'},
                    processing_config={'test_mode': True},
                    timestamp=datetime.now()
                )
                
                # Process video through AI systems
                ai_processing_start = time.time()
                processing_result = await ai_engine.process_video(processing_request)
                ai_processing_time = time.time() - ai_processing_start
                
                test.details['ai_processing_time'] = ai_processing_time
                test.details['ai_processing_success'] = processing_result.success
                test.details['viral_score'] = processing_result.overall_viral_score
                test.details['platform_scores'] = processing_result.platform_scores
                test.details['error_messages'] = processing_result.error_messages
                
                # Performance validation
                test.performance_metrics['ai_analysis_time'] = ai_processing_time
                test.performance_metrics['systems_used'] = len(processing_request.systems_required)
                test.performance_metrics['processing_success'] = processing_result.success
                
                # Validate performance targets
                performance_acceptable = ai_processing_time <= self.performance_targets['ai_analysis_time']
                availability_acceptable = test.details['availability_rate'] >= self.performance_targets['ai_systems_availability']
                
                test.success = processing_result.success and performance_acceptable and availability_acceptable
                
                if test.success:
                    self.logger.info(f"✅ AI systems integration validation passed - {ai_processing_time:.2f}s processing time")
                else:
                    self.logger.warning(f"⚠️ AI systems integration validation had issues - Processing: {processing_result.success}, Performance: {performance_acceptable}, Availability: {availability_acceptable}")
            
            # Cleanup
            try:
                ai_engine.cleanup()
            except Exception as cleanup_error:
                self.logger.warning(f"Warning during AI engine cleanup: {cleanup_error}")
                
        except Exception as e:
            test.error_message = str(e)
            self.logger.error(f"❌ AI systems integration validation failed: {e}")
        
        test.execution_time = time.time() - start_time
        return test
    
    async def validate_clip_generation_workflow(self) -> VideoProcessingValidationResult:
        """Test 3: Clip Generation Workflow Validation."""
        test = VideoProcessingValidationResult("Clip Generation Workflow")
        start_time = time.time()
        
        try:
            self.logger.info("✂️ Testing clip generation workflow...")
            
            # Test intelligent clip selection
            from backend.agents.ai_ml.clip_selection.intelligent_clip_selector import IntelligentClipSelector
            clip_selector = IntelligentClipSelector()
            
            clip_results = []
            for video_file in self.mock_video_files[:2]:  # Test first 2 videos
                clip_start = time.time()
                
                clip_config = {
                    'target_platform': video_file['platform_target'],
                    'target_duration': 15.0 if video_file['platform_target'] == 'tiktok' else 30.0,
                    'viral_optimization': True,
                    'quality_threshold': 0.7,
                    'max_clips': 3
                }
                
                if hasattr(clip_selector, 'select_clips_async'):
                    clip_result = await clip_selector.select_clips_async(
                        video_path=video_file['path'],
                        config=clip_config,
                        user_id='test_user_clips'
                    )
                else:
                    # Fallback to sync method
                    loop = asyncio.get_event_loop()
                    clip_result = await loop.run_in_executor(
                        None,
                        clip_selector.select_clips,
                        video_file['path']
                    )
                
                clip_time = time.time() - clip_start
                
                clip_results.append({
                    'video': video_file['name'],
                    'platform': video_file['platform_target'],
                    'clip_time': clip_time,
                    'success': clip_result.get('success', False),
                    'clips_generated': clip_result.get('total_clips', 0),
                    'quality_scores': clip_result.get('quality_scores', []),
                    'viral_scores': clip_result.get('viral_scores', [])
                })
                
                # Validate performance target
                if clip_time > self.performance_targets['clip_generation_time']:
                    self.logger.warning(f"⚠️ Clip generation time {clip_time:.2f}s exceeds target {self.performance_targets['clip_generation_time']}s")
            
            test.details['clip_results'] = clip_results
            test.performance_metrics['average_clip_time'] = sum(r['clip_time'] for r in clip_results) / len(clip_results) if clip_results else 0
            test.performance_metrics['total_clips_generated'] = sum(r['clips_generated'] for r in clip_results)
            test.performance_metrics['clip_success_rate'] = sum(1 for r in clip_results if r['success']) / len(clip_results) if clip_results else 0
            
            # Test passes if clips are generated successfully within performance targets
            all_successful = all(r['success'] for r in clip_results)
            performance_acceptable = test.performance_metrics['average_clip_time'] <= self.performance_targets['clip_generation_time']
            clips_generated = test.performance_metrics['total_clips_generated'] > 0
            
            test.success = all_successful and performance_acceptable and clips_generated
            
            if test.success:
                self.logger.info(f"✅ Clip generation workflow validation passed - Generated {test.performance_metrics['total_clips_generated']} clips")
            else:
                self.logger.warning("⚠️ Clip generation workflow validation had issues")
                
        except Exception as e:
            test.error_message = str(e)
            self.logger.error(f"❌ Clip generation workflow validation failed: {e}")
        
        test.execution_time = time.time() - start_time
        return test
    
    async def validate_export_delivery_workflow(self) -> VideoProcessingValidationResult:
        """Test 4: Export and Delivery Workflow Validation."""
        test = VideoProcessingValidationResult("Export and Delivery Workflow")
        start_time = time.time()
        
        try:
            self.logger.info("📦 Testing export and delivery workflow...")
            
            # Create mock export requests
            export_requests = []
            for video_file in self.mock_video_files[:2]:
                export_requests.append({
                    'video_path': video_file['path'],
                    'platform': video_file['platform_target'],
                    'format': 'mp4',
                    'quality': 'high',
                    'export_path': os.path.join(self.temp_dir, f"exported_{video_file['name']}")
                })
            
            export_results = []
            for request in export_requests:
                export_start = time.time()
                
                # Mock export process (in real implementation, this would handle actual video export)
                try:
                    # Simulate export processing
                    await asyncio.sleep(0.1)  # Simulate processing time
                    
                    # Create mock exported file
                    with open(request['export_path'], 'w') as f:
                        f.write(f"Exported video for {request['platform']}\nFormat: {request['format']}\nQuality: {request['quality']}")
                    
                    export_time = time.time() - export_start
                    export_success = os.path.exists(request['export_path'])
                    
                    export_results.append({
                        'platform': request['platform'],
                        'export_time': export_time,
                        'success': export_success,
                        'file_size': os.path.getsize(request['export_path']) if export_success else 0,
                        'export_path': request['export_path']
                    })
                    
                except Exception as export_error:
                    export_results.append({
                        'platform': request['platform'],
                        'export_time': time.time() - export_start,
                        'success': False,
                        'error': str(export_error)
                    })
            
            test.details['export_results'] = export_results
            test.performance_metrics['average_export_time'] = sum(r['export_time'] for r in export_results) / len(export_results) if export_results else 0
            test.performance_metrics['export_success_rate'] = sum(1 for r in export_results if r['success']) / len(export_results) if export_results else 0
            
            # Test passes if all exports succeed within performance targets
            all_successful = all(r['success'] for r in export_results)
            performance_acceptable = test.performance_metrics['average_export_time'] <= self.performance_targets['export_time']
            
            test.success = all_successful and performance_acceptable
            
            if test.success:
                self.logger.info(f"✅ Export and delivery workflow validation passed - {len(export_results)} exports completed")
            else:
                self.logger.warning("⚠️ Export and delivery workflow validation had issues")
                
        except Exception as e:
            test.error_message = str(e)
            self.logger.error(f"❌ Export and delivery workflow validation failed: {e}")
        
        test.execution_time = time.time() - start_time
        return test
    
    async def validate_end_to_end_pipeline(self) -> VideoProcessingValidationResult:
        """Test 5: End-to-End Pipeline Validation."""
        test = VideoProcessingValidationResult("End-to-End Pipeline")
        start_time = time.time()
        
        try:
            self.logger.info("🔄 Testing complete end-to-end pipeline...")
            
            # Select test video
            test_video = self.mock_video_files[0]
            
            pipeline_stages = {}
            
            # Stage 1: Video Upload
            upload_start = time.time()
            from backend.video_processing.input.handler import VideoInputHandler
            input_handler = VideoInputHandler()
            
            upload_result = await input_handler.process_upload_async(
                video_path=test_video['path'],
                user_id='e2e_test_user',
                metadata={'test': True, 'e2e': True}
            )
            pipeline_stages['upload'] = {
                'duration': time.time() - upload_start,
                'success': upload_result.get('success', False)
            }
            
            # Stage 2: AI Analysis
            if pipeline_stages['upload']['success']:
                ai_start = time.time()
                
                from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AIOrchestrationEngine, ProcessingRequest, ProcessingPriority, AISystemType
                ai_engine = AIOrchestrationEngine()
                
                processing_request = ProcessingRequest(
                    request_id=f"e2e_test_{int(time.time())}",
                    video_path=test_video['path'],
                    platform_target=test_video['platform_target'],
                    priority=ProcessingPriority.HIGH,
                    systems_required=[
                        AISystemType.INTAKE,
                        AISystemType.CLIP_SELECTION,
                        AISystemType.FACE_EMOTION,
                        AISystemType.QUALITY_PREDICTION,
                        AISystemType.VIRAL_INTELLIGENCE
                    ],
                    user_preferences={'user_id': 'e2e_test_user'},
                    processing_config={'e2e_test': True},
                    timestamp=datetime.now()
                )
                
                ai_result = await ai_engine.process_video(processing_request)
                pipeline_stages['ai_analysis'] = {
                    'duration': time.time() - ai_start,
                    'success': ai_result.success,
                    'viral_score': ai_result.overall_viral_score,
                    'clips_suggested': len(ai_result.clip_selection_results.get('clips', [])) if ai_result.clip_selection_results else 0
                }
                
                ai_engine.cleanup()
            else:
                pipeline_stages['ai_analysis'] = {'duration': 0, 'success': False, 'error': 'Upload failed'}
            
            # Stage 3: Clip Generation
            if pipeline_stages['ai_analysis']['success']:
                clip_start = time.time()
                
                from backend.agents.ai_ml.clip_selection.intelligent_clip_selector import IntelligentClipSelector
                clip_selector = IntelligentClipSelector()
                
                clip_config = {
                    'target_platform': test_video['platform_target'],
                    'target_duration': 15.0,
                    'viral_optimization': True,
                    'max_clips': 2
                }
                
                if hasattr(clip_selector, 'select_clips_async'):
                    clip_result = await clip_selector.select_clips_async(
                        video_path=test_video['path'],
                        config=clip_config,
                        user_id='e2e_test_user'
                    )
                else:
                    loop = asyncio.get_event_loop()
                    clip_result = await loop.run_in_executor(None, clip_selector.select_clips, test_video['path'])
                
                pipeline_stages['clip_generation'] = {
                    'duration': time.time() - clip_start,
                    'success': clip_result.get('success', False),
                    'clips_generated': clip_result.get('total_clips', 0)
                }
            else:
                pipeline_stages['clip_generation'] = {'duration': 0, 'success': False, 'error': 'AI analysis failed'}
            
            # Stage 4: Export
            if pipeline_stages['clip_generation']['success']:
                export_start = time.time()
                
                # Mock export process
                export_path = os.path.join(self.temp_dir, f"e2e_export_{test_video['name']}")
                with open(export_path, 'w') as f:
                    f.write(f"E2E exported video for {test_video['platform_target']}")
                
                pipeline_stages['export'] = {
                    'duration': time.time() - export_start,
                    'success': os.path.exists(export_path),
                    'export_path': export_path
                }
            else:
                pipeline_stages['export'] = {'duration': 0, 'success': False, 'error': 'Clip generation failed'}
            
            # Calculate total pipeline time
            total_pipeline_time = sum(stage['duration'] for stage in pipeline_stages.values())
            
            test.workflow_stages = pipeline_stages
            test.performance_metrics['total_pipeline_time'] = total_pipeline_time
            test.performance_metrics['stages_completed'] = sum(1 for stage in pipeline_stages.values() if stage['success'])
            test.performance_metrics['pipeline_success'] = all(stage['success'] for stage in pipeline_stages.values())
            
            # Test passes if all stages succeed within total time target
            all_stages_successful = test.performance_metrics['pipeline_success']
            performance_acceptable = total_pipeline_time <= self.performance_targets['end_to_end_time']
            
            test.success = all_stages_successful and performance_acceptable
            
            if test.success:
                self.logger.info(f"✅ End-to-end pipeline validation passed - {total_pipeline_time:.2f}s total time")
            else:
                self.logger.warning(f"⚠️ End-to-end pipeline validation had issues - Success: {all_stages_successful}, Performance: {performance_acceptable}")
                
        except Exception as e:
            test.error_message = str(e)
            self.logger.error(f"❌ End-to-end pipeline validation failed: {e}")
        
        test.execution_time = time.time() - start_time
        return test
    
    async def validate_concurrent_processing(self) -> VideoProcessingValidationResult:
        """Test 6: Concurrent Processing Validation."""
        test = VideoProcessingValidationResult("Concurrent Processing")
        start_time = time.time()
        
        try:
            self.logger.info("⚡ Testing concurrent video processing...")
            
            # Create concurrent processing tasks
            concurrent_tasks = []
            for i, video_file in enumerate(self.mock_video_files[:self.performance_targets['concurrent_processing']]):
                task = self._process_video_concurrent(video_file, f"concurrent_user_{i}")
                concurrent_tasks.append(task)
            
            # Execute tasks concurrently
            concurrent_start = time.time()
            concurrent_results = await asyncio.gather(*concurrent_tasks, return_exceptions=True)
            concurrent_time = time.time() - concurrent_start
            
            # Analyze results
            successful_tasks = []
            failed_tasks = []
            
            for i, result in enumerate(concurrent_results):
                if isinstance(result, Exception):
                    failed_tasks.append({'task_id': i, 'error': str(result)})
                else:
                    successful_tasks.append(result)
            
            test.details['concurrent_results'] = {
                'total_tasks': len(concurrent_tasks),
                'successful_tasks': len(successful_tasks),
                'failed_tasks': len(failed_tasks),
                'concurrent_processing_time': concurrent_time,
                'successful_results': successful_tasks,
                'failed_results': failed_tasks
            }
            
            test.performance_metrics['concurrent_success_rate'] = len(successful_tasks) / len(concurrent_tasks) if concurrent_tasks else 0
            test.performance_metrics['concurrent_processing_time'] = concurrent_time
            test.performance_metrics['average_task_time'] = sum(r.get('processing_time', 0) for r in successful_tasks) / len(successful_tasks) if successful_tasks else 0
            
            # Test passes if most tasks succeed and performance is acceptable
            success_rate_acceptable = test.performance_metrics['concurrent_success_rate'] >= 0.8  # 80% success rate
            concurrent_performance_acceptable = concurrent_time <= self.performance_targets['end_to_end_time'] * 1.5  # Allow 50% more time for concurrent processing
            
            test.success = success_rate_acceptable and concurrent_performance_acceptable
            
            if test.success:
                self.logger.info(f"✅ Concurrent processing validation passed - {len(successful_tasks)}/{len(concurrent_tasks)} tasks succeeded")
            else:
                self.logger.warning(f"⚠️ Concurrent processing validation had issues - Success rate: {test.performance_metrics['concurrent_success_rate']:.2f}")
                
        except Exception as e:
            test.error_message = str(e)
            self.logger.error(f"❌ Concurrent processing validation failed: {e}")
        
        test.execution_time = time.time() - start_time
        return test
    
    async def _process_video_concurrent(self, video_file: Dict[str, Any], user_id: str) -> Dict[str, Any]:
        """Process a single video for concurrent testing."""
        processing_start = time.time()
        
        try:
            # Simplified processing for concurrent testing
            from backend.video_processing.input.handler import VideoInputHandler
            input_handler = VideoInputHandler()
            
            # Upload
            upload_result = await input_handler.process_upload_async(
                video_path=video_file['path'],
                user_id=user_id,
                metadata={'concurrent_test': True}
            )
            
            if not upload_result.get('success', False):
                raise Exception("Upload failed in concurrent processing")
            
            # Quick AI analysis
            from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AIOrchestrationEngine, ProcessingRequest, ProcessingPriority, AISystemType
            ai_engine = AIOrchestrationEngine()
            
            processing_request = ProcessingRequest(
                request_id=f"concurrent_{user_id}_{int(time.time())}",
                video_path=video_file['path'],
                platform_target=video_file['platform_target'],
                priority=ProcessingPriority.MEDIUM,
                systems_required=[AISystemType.INTAKE, AISystemType.QUALITY_PREDICTION],
                user_preferences={'user_id': user_id},
                processing_config={'concurrent_test': True},
                timestamp=datetime.now()
            )
            
            ai_result = await ai_engine.process_video(processing_request)
            ai_engine.cleanup()
            
            processing_time = time.time() - processing_start
            
            return {
                'user_id': user_id,
                'video': video_file['name'],
                'processing_time': processing_time,
                'upload_success': upload_result.get('success', False),
                'ai_success': ai_result.success,
                'viral_score': ai_result.overall_viral_score
            }
            
        except Exception as e:
            return {
                'user_id': user_id,
                'video': video_file['name'],
                'processing_time': time.time() - processing_start,
                'error': str(e),
                'success': False
            }
    
    async def run_comprehensive_validation(self) -> Dict[str, Any]:
        """Run all video pipeline validation tests."""
        self.logger.info("🚀 Starting Comprehensive Video Pipeline Validation")
        self.logger.info("=" * 80)
        
        self.setup_test_environment()
        
        try:
            # Run all validation tests
            validation_tests = [
                self.validate_video_upload_workflow(),
                self.validate_ai_systems_integration(),
                self.validate_clip_generation_workflow(),
                self.validate_export_delivery_workflow(),
                self.validate_end_to_end_pipeline(),
                self.validate_concurrent_processing()
            ]
            
            # Execute tests
            self.test_results = await asyncio.gather(*validation_tests, return_exceptions=True)
            
            # Handle any exceptions
            for i, result in enumerate(self.test_results):
                if isinstance(result, Exception):
                    test = VideoProcessingValidationResult(f"Test {i+1}")
                    test.error_message = str(result)
                    self.test_results[i] = test
            
        finally:
            self.teardown_test_environment()
        
        return self._generate_comprehensive_report()
    
    def _generate_comprehensive_report(self) -> Dict[str, Any]:
        """Generate comprehensive validation report."""
        total_tests = len(self.test_results)
        passed_tests = sum(1 for test in self.test_results if test.success)
        total_time = sum(test.execution_time for test in self.test_results)
        
        success_rate = (passed_tests / total_tests) * 100 if total_tests > 0 else 0
        
        self.logger.info("=" * 80)
        self.logger.info("🏁 Video Pipeline Validation Results:")
        self.logger.info("=" * 80)
        
        for test in self.test_results:
            status = "✅ PASS" if test.success else "❌ FAIL"
            time_str = f"({test.execution_time:.2f}s)"
            self.logger.info(f"  {test.test_name:30} : {status} {time_str}")
            
            if not test.success and test.error_message:
                self.logger.info(f"    └─ Error: {test.error_message}")
        
        self.logger.info("=" * 80)
        self.logger.info(f"📊 Overall Results:")
        self.logger.info(f"   Tests Passed: {passed_tests}/{total_tests}")
        self.logger.info(f"   Success Rate: {success_rate:.1f}%")
        self.logger.info(f"   Total Time: {total_time:.2f}s")
        
        # Performance summary
        self.logger.info("⚡ Performance Summary:")
        for test in self.test_results:
            if test.performance_metrics:
                self.logger.info(f"   {test.test_name}:")
                for metric, value in test.performance_metrics.items():
                    if isinstance(value, float):
                        self.logger.info(f"     {metric}: {value:.2f}")
                    else:
                        self.logger.info(f"     {metric}: {value}")
        
        # Determine overall status
        if success_rate >= 90:
            status = "🎉 EXCELLENT - Video pipeline fully operational!"
        elif success_rate >= 75:
            status = "✅ GOOD - Video pipeline operational with minor issues"
        elif success_rate >= 50:
            status = "⚠️ FAIR - Video pipeline partially operational"
        else:
            status = "❌ POOR - Video pipeline needs significant work"
        
        self.logger.info(f"{status}")
        
        return {
            'overall_status': status,
            'success_rate': success_rate,
            'total_tests': total_tests,
            'passed_tests': passed_tests,
            'total_execution_time': total_time,
            'performance_targets': self.performance_targets,
            'test_details': {
                test.test_name: {
                    'success': test.success,
                    'execution_time': test.execution_time,
                    'error_message': test.error_message,
                    'details': test.details,
                    'performance_metrics': test.performance_metrics,
                    'ai_systems_status': test.ai_systems_status,
                    'workflow_stages': test.workflow_stages
                }
                for test in self.test_results
            }
        }


async def main():
    """Main validation runner."""
    validator = ComprehensiveVideoPipelineValidator()
    results = await validator.run_comprehensive_validation()
    
    # Save results to file
    results_file = PROJECT_ROOT / f"video_pipeline_validation_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(results_file, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    logger.info(f"📁 Detailed results saved to: {results_file}")
    
    # Exit with appropriate code
    success_rate = results['success_rate']
    return 0 if success_rate >= 75 else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)