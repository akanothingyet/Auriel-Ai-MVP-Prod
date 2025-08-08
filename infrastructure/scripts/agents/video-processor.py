#!/usr/bin/env python3
"""
Video Processor Agent - Terminal 7
Responsible for video pipeline, clip generation, and export optimization
"""

import asyncio
import logging
import time
import json
import os
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from backend.video_processing.core.processor import VideoProcessor, ProcessingOptions, VideoFormat, CompressionPreset
from backend.video_processing.input.handler import VideoInputHandler
from backend.core.platform.detector import PlatformDetector

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/tmp/auriel-ai-status-aiml.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger('video-processor')

@dataclass
class ProcessingTask:
    """Video processing task"""
    task_id: str
    video_path: str
    output_path: str
    operation: str
    parameters: Dict[str, Any]
    priority: int
    created_at: datetime
    status: str

class VideoProcessorAgent:
    """Video Processor Agent for Terminal 7"""
    
    def __init__(self):
        self.agent_id = "video-processor-t7"
        self.status = "initializing"
        self.tasks_completed = 0
        self.errors_count = 0
        
        # Initialize core components  
        self.platform_detector = PlatformDetector()
        self.video_processor = None
        self.input_handler = None
        
        # Processing queue
        self.processing_queue = asyncio.Queue()
        self.active_tasks = {}
        
        # Performance metrics
        self.processing_times = []
        self.success_rate = 1.0
        
        # Supported operations
        self.supported_operations = [
            "extract_frames",
            "scale_video", 
            "convert_format",
            "compress_video",
            "extract_segment",
            "merge_videos",
            "generate_clips",
            "optimize_for_platform"
        ]
        
        logger.info(f"Video Processor Agent {self.agent_id} initialized")
    
    async def initialize(self):
        """Initialize the agent and its systems"""
        try:
            self.status = "initializing"
            logger.info("Initializing Video Processor Agent...")
            
            # Initialize video processor
            self.video_processor = VideoProcessor()
            logger.info("Video processor core initialized")
            
            # Initialize input handler
            self.input_handler = VideoInputHandler()
            logger.info("Video input handler initialized")
            
            # Test video processing capabilities
            logger.info("Testing video processing capabilities...")
            test_result = await self._test_capabilities()
            
            if test_result:
                self.status = "ready"
                logger.info("Video Processor Agent initialization completed")
                return True
            else:
                self.status = "error"
                logger.error("Video processing capabilities test failed")
                return False
                
        except Exception as e:
            logger.error(f"Agent initialization failed: {e}")
            self.status = "error"
            self.errors_count += 1
            return False
    
    async def _test_capabilities(self):
        """Test video processing capabilities"""
        try:
            # Test basic operations (mocked for now)
            logger.info("Testing video format support...")
            
            # Check if required tools are available
            import subprocess
            
            # Test ffmpeg
            try:
                result = subprocess.run(['ffmpeg', '-version'], 
                                      capture_output=True, timeout=5)
                if result.returncode == 0:
                    logger.info("✓ FFmpeg available")
                else:
                    logger.warning("✗ FFmpeg not available")
                    return False
            except Exception:
                logger.warning("✗ FFmpeg not available")
                return False
            
            # Test OpenCV
            try:
                import cv2
                logger.info(f"✓ OpenCV available (version: {cv2.__version__})")
            except ImportError:
                logger.warning("✗ OpenCV not available")
                    
            return True
            
        except Exception as e:
            logger.error(f"Capabilities test error: {e}")
            return False
    
    async def run(self):
        """Main agent execution loop"""
        logger.info("Starting Video Processor Agent main loop...")
        
        # Start background tasks
        tasks = [
            asyncio.create_task(self._process_tasks()),
            asyncio.create_task(self._monitor_performance()),
            asyncio.create_task(self._report_status()),
            asyncio.create_task(self._cleanup_old_files())
        ]
        
        try:
            await asyncio.gather(*tasks)
        except Exception as e:
            logger.error(f"Agent execution error: {e}")
            self.errors_count += 1
    
    async def _process_tasks(self):
        """Process video processing tasks"""
        logger.info("Starting video task processing...")
        
        while True:
            try:
                # Wait for tasks
                task = await self.processing_queue.get()
                task_start_time = time.time()
                
                logger.info(f"Processing task {task.task_id}: {task.operation}")
                
                # Mark task as active
                self.active_tasks[task.task_id] = task
                task.status = "processing"
                
                # Process based on operation type
                success = await self._execute_task(task)
                
                # Calculate processing time
                processing_time = time.time() - task_start_time
                self.processing_times.append(processing_time)
                
                # Update metrics
                if success:
                    task.status = "completed"
                    self.tasks_completed += 1
                    logger.info(f"Task {task.task_id} completed in {processing_time:.2f}s")
                else:
                    task.status = "failed"
                    self.errors_count += 1
                    logger.error(f"Task {task.task_id} failed after {processing_time:.2f}s")
                
                # Remove from active tasks
                del self.active_tasks[task.task_id]
                
                # Update success rate
                total_tasks = self.tasks_completed + self.errors_count
                self.success_rate = self.tasks_completed / total_tasks if total_tasks > 0 else 1.0
                
            except Exception as e:
                logger.error(f"Task processing error: {e}")
                self.errors_count += 1
                await asyncio.sleep(5)
    
    async def _execute_task(self, task: ProcessingTask) -> bool:
        """Execute a specific video processing task"""
        try:
            operation = task.operation
            video_path = task.video_path
            output_path = task.output_path
            params = task.parameters
            
            if operation == "extract_frames":
                return await self._extract_frames(video_path, output_path, params)
            elif operation == "scale_video":
                return await self._scale_video(video_path, output_path, params)  
            elif operation == "convert_format":
                return await self._convert_format(video_path, output_path, params)
            elif operation == "compress_video":
                return await self._compress_video(video_path, output_path, params)
            elif operation == "extract_segment":
                return await self._extract_segment(video_path, output_path, params)
            elif operation == "merge_videos":
                return await self._merge_videos(params.get('video_paths', []), output_path)
            elif operation == "generate_clips":
                return await self._generate_clips(video_path, output_path, params)
            elif operation == "optimize_for_platform":
                return await self._optimize_for_platform(video_path, output_path, params)
            else:
                logger.error(f"Unknown operation: {operation}")
                return False
                
        except Exception as e:
            logger.error(f"Task execution error: {e}")
            return False
    
    async def _extract_frames(self, video_path: str, output_path: str, params: Dict) -> bool:
        """Extract frames from video"""
        try:
            options = ProcessingOptions(
                target_resolution=params.get('resolution'),
                frame_skip=params.get('frame_skip', 1),
                extract_keyframes_only=params.get('keyframes_only', False)
            )
            
            # Run in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None, 
                self._extract_frames_sync,
                video_path, output_path, options
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Frame extraction error: {e}")
            return False
    
    def _extract_frames_sync(self, video_path: str, output_path: str, options: ProcessingOptions) -> bool:
        """Synchronous frame extraction"""
        try:
            output_dir = Path(output_path)
            output_dir.mkdir(parents=True, exist_ok=True)
            
            frame_count = 0
            for frame in self.video_processor.extract_frames(video_path, options):
                frame_path = output_dir / f"frame_{frame_count:06d}.jpg"
                import cv2
                cv2.imwrite(str(frame_path), frame)
                frame_count += 1
                
                if frame_count % 100 == 0:
                    logger.info(f"Extracted {frame_count} frames")
            
            logger.info(f"Extracted {frame_count} frames total")
            return True
            
        except Exception as e:
            logger.error(f"Sync frame extraction error: {e}")
            return False
    
    async def _scale_video(self, video_path: str, output_path: str, params: Dict) -> bool:
        """Scale video to target resolution"""
        try:
            target_resolution = params.get('resolution', (1920, 1080))
            maintain_aspect = params.get('maintain_aspect_ratio', True)
            
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,
                self.video_processor.scale_video,
                video_path, output_path, target_resolution, maintain_aspect
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Video scaling error: {e}")
            return False
    
    async def _convert_format(self, video_path: str, output_path: str, params: Dict) -> bool:
        """Convert video format"""
        try:
            target_format = VideoFormat(params.get('format', 'mp4'))
            options = ProcessingOptions(
                compression_preset=CompressionPreset(params.get('preset', 'medium')),
                bitrate=params.get('bitrate')
            )
            
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,
                self.video_processor.convert_format,
                video_path, output_path, target_format, options
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Format conversion error: {e}")
            return False
    
    async def _compress_video(self, video_path: str, output_path: str, params: Dict) -> bool:
        """Compress video"""
        try:
            target_size_mb = params.get('target_size_mb')
            quality_preset = CompressionPreset(params.get('quality_preset', 'medium'))
            
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,
                self.video_processor.compress_video,
                video_path, output_path, target_size_mb, quality_preset
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Video compression error: {e}")
            return False
    
    async def _extract_segment(self, video_path: str, output_path: str, params: Dict) -> bool:
        """Extract video segment"""
        try:
            start_time = params.get('start_time', 0.0)
            duration = params.get('duration', 10.0)
            
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,
                self.video_processor.extract_segment,
                video_path, output_path, start_time, duration
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Segment extraction error: {e}")
            return False
    
    async def _merge_videos(self, video_paths: List[str], output_path: str) -> bool:
        """Merge multiple videos"""
        try:
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,
                self.video_processor.merge_videos,
                video_paths, output_path
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Video merge error: {e}")
            return False
    
    async def _generate_clips(self, video_path: str, output_path: str, params: Dict) -> bool:
        """Generate clips from video"""
        try:
            clip_duration = params.get('clip_duration', 30.0)
            max_clips = params.get('max_clips', 5)
            platform = params.get('platform', 'youtube')
            
            # Get video info
            video_info = self.video_processor.get_video_info(video_path)
            total_duration = video_info.get('duration', 0)
            
            if total_duration <= 0:
                logger.error("Could not determine video duration")
                return False
            
            # Generate clips at intervals
            output_dir = Path(output_path)
            output_dir.mkdir(parents=True, exist_ok=True)
            
            clips_generated = 0
            interval = max(total_duration / max_clips, clip_duration)
            
            for i in range(max_clips):
                start_time = i * interval
                if start_time + clip_duration > total_duration:
                    break
                
                clip_path = output_dir / f"clip_{i+1:02d}_{platform}.mp4"
                
                success = await self._extract_segment(
                    video_path, 
                    str(clip_path),
                    {'start_time': start_time, 'duration': clip_duration}
                )
                
                if success:
                    clips_generated += 1
                    logger.info(f"Generated clip {clips_generated}: {clip_path.name}")
            
            logger.info(f"Generated {clips_generated} clips total")
            return clips_generated > 0
            
        except Exception as e:
            logger.error(f"Clip generation error: {e}")
            return False
    
    async def _optimize_for_platform(self, video_path: str, output_path: str, params: Dict) -> bool:
        """Optimize video for specific platform"""
        try:
            platform = params.get('platform', 'youtube').lower()
            
            # Platform-specific optimization settings
            optimization_settings = {
                'youtube': {
                    'resolution': (1920, 1080),
                    'format': 'mp4',
                    'bitrate': '5M',
                    'preset': 'slow'
                },
                'tiktok': {
                    'resolution': (1080, 1920),
                    'format': 'mp4', 
                    'bitrate': '3M',
                    'preset': 'fast'
                },
                'instagram': {
                    'resolution': (1080, 1080),
                    'format': 'mp4',
                    'bitrate': '3.5M', 
                    'preset': 'medium'
                }
            }
            
            settings = optimization_settings.get(platform, optimization_settings['youtube'])
            
            # Apply optimizations
            temp_path = f"{output_path}.temp"
            
            # Scale to target resolution
            scale_success = await self._scale_video(
                video_path, temp_path, 
                {'resolution': settings['resolution']}
            )
            
            if not scale_success:
                return False
            
            # Convert format with optimization
            convert_success = await self._convert_format(
                temp_path, output_path,
                {
                    'format': settings['format'],
                    'bitrate': settings['bitrate'],
                    'preset': settings['preset']
                }
            )
            
            # Cleanup temp file
            Path(temp_path).unlink(missing_ok=True)
            
            return convert_success
            
        except Exception as e:
            logger.error(f"Platform optimization error: {e}")
            return False
    
    async def _monitor_performance(self):
        """Monitor processing performance"""
        while True:
            try:
                if self.processing_times:
                    avg_time = sum(self.processing_times[-10:]) / min(len(self.processing_times), 10)
                    logger.info(f"Average processing time (last 10): {avg_time:.2f}s")
                    logger.info(f"Success rate: {self.success_rate:.2%}")
                    logger.info(f"Active tasks: {len(self.active_tasks)}")
                
                await asyncio.sleep(120)  # Monitor every 2 minutes
                
            except Exception as e:
                logger.error(f"Performance monitoring error: {e}")
                await asyncio.sleep(120)
    
    async def _report_status(self):
        """Report agent status periodically"""
        while True:
            try:
                status_report = {
                    'agent_id': self.agent_id,
                    'status': self.status,
                    'tasks_completed': self.tasks_completed,
                    'errors_count': self.errors_count,
                    'success_rate': self.success_rate,
                    'active_tasks': len(self.active_tasks),
                    'queue_size': self.processing_queue.qsize(),
                    'supported_operations': self.supported_operations,
                    'avg_processing_time': sum(self.processing_times[-10:]) / min(len(self.processing_times), 10) if self.processing_times else 0,
                    'timestamp': datetime.now().isoformat()
                }
                
                logger.info(f"Video Processor Status: Tasks: {self.tasks_completed}, "
                          f"Errors: {self.errors_count}, Success Rate: {self.success_rate:.2%}")
                
                # Write status to file
                status_file = Path('/tmp/auriel-agent-status-video.json')
                with open(status_file, 'w') as f:
                    json.dump(status_report, f, indent=2)
                
                await asyncio.sleep(60)  # Report every minute
                
            except Exception as e:
                logger.error(f"Status reporting error: {e}")
                await asyncio.sleep(60)
    
    async def _cleanup_old_files(self):
        """Cleanup old temporary files"""
        while True:
            try:
                # Cleanup logic here
                await asyncio.sleep(3600)  # Cleanup every hour
                
            except Exception as e:
                logger.error(f"Cleanup error: {e}")
                await asyncio.sleep(3600)
    
    async def add_task(self, task_data: Dict[str, Any]) -> str:
        """Add video processing task"""
        task_id = f"video-{int(time.time())}-{len(self.active_tasks)}"
        
        task = ProcessingTask(
            task_id=task_id,
            video_path=task_data['video_path'],
            output_path=task_data['output_path'],
            operation=task_data['operation'],
            parameters=task_data.get('parameters', {}),
            priority=task_data.get('priority', 1),
            created_at=datetime.now(),
            status="queued"
        )
        
        await self.processing_queue.put(task)
        logger.info(f"Added video processing task: {task_id} ({task.operation})")
        
        return task_id
    
    def get_status(self) -> Dict[str, Any]:
        """Get current agent status"""
        return {
            'agent_id': self.agent_id,
            'status': self.status,
            'tasks_completed': self.tasks_completed,
            'errors_count': self.errors_count,
            'success_rate': self.success_rate,
            'active_tasks': len(self.active_tasks),
            'queue_size': self.processing_queue.qsize(),
            'supported_operations': self.supported_operations
        }
    
    async def shutdown(self):
        """Graceful shutdown"""
        logger.info("Shutting down Video Processor Agent...")
        
        self.status = "shutting_down"
        
        # Wait for active tasks to complete (with timeout)
        timeout = 30
        while self.active_tasks and timeout > 0:
            logger.info(f"Waiting for {len(self.active_tasks)} active tasks to complete...")
            await asyncio.sleep(1)
            timeout -= 1
        
        logger.info("Video Processor Agent shutdown completed")

async def main():
    """Main execution function"""
    logger.info("Starting Video Processor Agent...")
    
    agent = VideoProcessorAgent()
    
    try:
        # Initialize agent
        if await agent.initialize():
            logger.info("Agent initialized successfully")
            
            # Add some sample tasks for testing
            await agent.add_task({
                'operation': 'generate_clips',
                'video_path': '/path/to/test/video.mp4',
                'output_path': '/tmp/test_clips',
                'parameters': {
                    'clip_duration': 30.0,
                    'max_clips': 3,
                    'platform': 'youtube'
                }
            })
            
            # Run agent
            await agent.run()
        else:
            logger.error("Agent initialization failed")
            sys.exit(1)
            
    except KeyboardInterrupt:
        logger.info("Shutdown requested...")
    except Exception as e:
        logger.error(f"Agent execution failed: {e}")
        sys.exit(1)
    finally:
        await agent.shutdown()

if __name__ == "__main__":
    asyncio.run(main())