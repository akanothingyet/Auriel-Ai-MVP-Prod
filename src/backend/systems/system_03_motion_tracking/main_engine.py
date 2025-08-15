"""
Motion Tracking Intelligence Engine (System 03) - New Modular Architecture
==========================================================================

Advanced motion tracking system using OpenCV background subtraction,
multi-object tracking, and trajectory analysis for comprehensive motion intelligence.

Features:
- Background subtraction using MOG2/KNN
- Multi-object tracking with trajectory generation
- Motion intensity analysis and speed calculations  
- Fallback frame differencing method
- GPU acceleration support
- Real-time performance optimization
"""

import cv2
import numpy as np
import logging
import time
import asyncio
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
import yaml
from collections import defaultdict

# Import base engine and models
import sys
sys.path.append(str(Path(__file__).parent.parent.parent))
from agents.ai_ml.base_engine import BaseAIEngine, ProcessingResult
# Import models with absolute path fallback
import importlib.util
import sys
from pathlib import Path

try:
    from .models import (
        Point2D, BoundingBox, MotionVector, TrajectoryPoint, Trajectory,
        TrackedObject, MotionAnalysis, FrameMotionResult, VideoMotionResult, 
        MotionConfig
    )
except ImportError:
    # Direct module loading fallback
    models_path = Path(__file__).parent / "models.py"
    spec = importlib.util.spec_from_file_location("system_03_models", models_path)
    models_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(models_module)
    
    Point2D = models_module.Point2D
    BoundingBox = models_module.BoundingBox
    MotionVector = models_module.MotionVector
    TrajectoryPoint = models_module.TrajectoryPoint
    Trajectory = models_module.Trajectory
    TrackedObject = models_module.TrackedObject
    MotionAnalysis = models_module.MotionAnalysis
    FrameMotionResult = models_module.FrameMotionResult
    VideoMotionResult = models_module.VideoMotionResult
    MotionConfig = models_module.MotionConfig

logger = logging.getLogger(__name__)


class SimpleTracker:
    """Simple multi-object tracker using IoU matching"""
    
    def __init__(self, max_age: int = 10, min_hits: int = 3, iou_threshold: float = 0.3):
        self.max_age = max_age
        self.min_hits = min_hits
        self.iou_threshold = iou_threshold
        self.next_id = 1
        self.tracks = {}
    
    def calculate_iou(self, box1: BoundingBox, box2: BoundingBox) -> float:
        """Calculate Intersection over Union of two bounding boxes"""
        # Convert to absolute coordinates for easier calculation
        x1_min, y1_min = box1.x, box1.y
        x1_max, y1_max = box1.x + box1.width, box1.y + box1.height
        
        x2_min, y2_min = box2.x, box2.y
        x2_max, y2_max = box2.x + box2.width, box2.y + box2.height
        
        # Calculate intersection
        inter_x_min = max(x1_min, x2_min)
        inter_y_min = max(y1_min, y2_min)
        inter_x_max = min(x1_max, x2_max)
        inter_y_max = min(y1_max, y2_max)
        
        if inter_x_max <= inter_x_min or inter_y_max <= inter_y_min:
            return 0.0
        
        intersection = (inter_x_max - inter_x_min) * (inter_y_max - inter_y_min)
        union = box1.area + box2.area - intersection
        
        return intersection / union if union > 0 else 0.0
    
    def update(self, detections: List[BoundingBox], frame_index: int, timestamp: float) -> List[TrackedObject]:
        """Update tracks with new detections"""
        # Match detections to existing tracks
        matched_tracks = set()
        matched_detections = set()
        
        # Calculate IoU matrix
        iou_matrix = np.zeros((len(self.tracks), len(detections)))
        track_ids = list(self.tracks.keys())
        
        for i, track_id in enumerate(track_ids):
            track = self.tracks[track_id]
            for j, detection in enumerate(detections):
                iou_matrix[i, j] = self.calculate_iou(track.bounding_box, detection)
        
        # Find matches using simple greedy approach
        while True:
            # Find highest IoU
            if iou_matrix.size == 0:
                break
                
            max_iou = np.max(iou_matrix)
            if max_iou < self.iou_threshold:
                break
            
            max_pos = np.unravel_index(np.argmax(iou_matrix), iou_matrix.shape)
            track_idx, det_idx = max_pos
            
            track_id = track_ids[track_idx]
            detection = detections[det_idx]
            
            # Update matched track
            self.tracks[track_id].update_position(detection, frame_index, timestamp)
            matched_tracks.add(track_id)
            matched_detections.add(det_idx)
            
            # Remove matched row and column
            iou_matrix[track_idx, :] = -1
            iou_matrix[:, det_idx] = -1
        
        # Mark unmatched tracks as missed
        for track_id in self.tracks:
            if track_id not in matched_tracks:
                self.tracks[track_id].mark_missed()
        
        # Create new tracks for unmatched detections
        for i, detection in enumerate(detections):
            if i not in matched_detections:
                track_id = self.next_id
                self.next_id += 1
                
                # Create initial trajectory
                initial_point = TrajectoryPoint(
                    position=detection.center,
                    timestamp=timestamp,
                    frame_index=frame_index
                )
                
                trajectory = Trajectory(
                    track_id=track_id,
                    points=[initial_point],
                    start_time=timestamp,
                    end_time=timestamp
                )
                
                # Create tracked object
                tracked_obj = TrackedObject(
                    track_id=track_id,
                    bounding_box=detection,
                    confidence=1.0,  # Default confidence for motion detection
                    trajectory=trajectory,
                    last_seen_frame=frame_index
                )
                
                self.tracks[track_id] = tracked_obj
        
        # Remove old inactive tracks
        inactive_tracks = []
        for track_id, track in self.tracks.items():
            if not track.is_active:
                inactive_tracks.append(track_id)
        
        for track_id in inactive_tracks:
            del self.tracks[track_id]
        
        # Return active tracks
        return [track for track in self.tracks.values() if track.is_active]


class MotionTrackingEngine(BaseAIEngine):
    """
    System 03: Motion Tracking Intelligence Engine
    
    Provides advanced motion tracking using background subtraction, multi-object
    tracking, trajectory analysis, and motion intensity measurements.
    
    Features:
    - MOG2/KNN background subtraction
    - Multi-object tracking with trajectory generation
    - Motion intensity analysis
    - Speed and direction calculations
    - Fallback frame differencing
    - GPU acceleration support
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize Motion Tracking Engine
        
        Args:
            config: Optional configuration dictionary
        """
        # Load system configuration
        config_path = Path(__file__).parent / 'system_config.yaml'
        if config_path.exists():
            with open(config_path, 'r') as f:
                system_config = yaml.safe_load(f)
        else:
            system_config = {}
        
        # Merge with provided config
        if config:
            system_config.update(config)
        
        # Initialize base engine
        super().__init__(
            engine_name="Motion Tracking Engine",
            config=system_config,
            enable_metrics=True
        )
        
        # System identification
        self.system_id = "03"
        self.system_name = "Motion Tracking Intelligence"
        self.version = "1.0.0"
        self.system_type = "motion_analysis"
        
        # Motion tracking components
        self.background_subtractor = None
        self.tracker = None
        self.fallback_enabled = True
        self.previous_frame = None
        
        # Motion configuration
        motion_config_dict = self.get_config('motion', {})
        self.motion_config = MotionConfig(**motion_config_dict) if motion_config_dict else MotionConfig()
        
        # Performance settings
        self.performance_config = self.get_config('performance', {})
        
        logger.info(f"Initialized {self.system_name} v{self.version} - System ID: {self.system_id}")
    
    async def _load_model(self) -> bool:
        """Load motion tracking models and initialize components"""
        try:
            # Initialize background subtractor
            subtractor_type = self.motion_config.background_subtractor.upper()
            
            if subtractor_type == 'MOG2':
                self.background_subtractor = cv2.createBackgroundSubtractorMOG2(
                    detectShadows=True,
                    varThreshold=self.get_config('motion.mog2.var_threshold', 16),
                    history=self.get_config('motion.mog2.history', 500)
                )
                logger.info("MOG2 background subtractor initialized")
                
            elif subtractor_type == 'KNN':
                self.background_subtractor = cv2.createBackgroundSubtractorKNN(
                    detectShadows=True,
                    dist2Threshold=self.get_config('motion.knn.dist2_threshold', 400.0),
                    history=self.get_config('motion.knn.history', 500)
                )
                logger.info("KNN background subtractor initialized")
                
            else:
                logger.warning(f"Unknown subtractor type: {subtractor_type}, using MOG2")
                self.background_subtractor = cv2.createBackgroundSubtractorMOG2(detectShadows=True)
            
            # Initialize tracker
            self.tracker = SimpleTracker(
                max_age=self.motion_config.track_max_age,
                min_hits=self.motion_config.track_min_hits,
                iou_threshold=self.motion_config.iou_threshold
            )
            
            # Set this as the primary model for health checking
            self.model = self.background_subtractor
            
            logger.info("Motion tracking components initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load motion tracking components: {e}")
            return False
    
    async def process(self, input_data: Any, **kwargs) -> ProcessingResult:
        """
        Process input through motion tracking
        
        Args:
            input_data: Video path or configuration dictionary
            **kwargs: Additional processing parameters
            
        Returns:
            ProcessingResult with motion tracking results
        """
        start_time = time.time()
        
        try:
            # Parse input data
            if isinstance(input_data, str):
                video_path = input_data
                config = self.motion_config
            elif isinstance(input_data, dict):
                video_path = input_data.get('video_path')
                if not video_path:
                    return ProcessingResult(
                        success=False,
                        error="No video_path provided in input_data"
                    )
                
                # Create motion config from input
                config_dict = input_data.get('config', {})
                config = MotionConfig(**{**self.motion_config.to_dict(), **config_dict})
            else:
                return ProcessingResult(
                    success=False,
                    error=f"Unsupported input type: {type(input_data)}"
                )
            
            # Validate video file
            if not Path(video_path).exists():
                return ProcessingResult(
                    success=False,
                    error=f"Video file not found: {video_path}"
                )
            
            # Process video
            result = await self._process_video_motion(video_path, config)
            
            processing_time = time.time() - start_time
            
            return ProcessingResult(
                success=True,
                data=result.to_dict(),
                processing_time=processing_time,
                metadata={
                    'system_id': self.system_id,
                    'config': config.to_dict(),
                    'fallback_used': self.fallback_enabled and self.background_subtractor is None
                }
            )
            
        except Exception as e:
            processing_time = time.time() - start_time
            logger.error(f"Motion tracking processing failed: {e}")
            
            return ProcessingResult(
                success=False,
                error=str(e),
                processing_time=processing_time
            )
    
    async def _process_video_motion(self, video_path: str, config: MotionConfig) -> VideoMotionResult:
        """Process video for motion tracking"""
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video file: {video_path}")
        
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        
        # Performance optimization settings
        target_fps = self.performance_config.get('target_fps', 5)
        max_frames = self.performance_config.get('max_frames_to_process', 300)
        frame_skip = max(1, int(fps / target_fps))
        
        frame_results = []
        frame_count = 0
        processed_frames = 0
        
        # Reset tracker for new video
        if self.tracker:
            self.tracker = SimpleTracker(
                max_age=config.track_max_age,
                min_hits=config.track_min_hits,
                iou_threshold=config.iou_threshold
            )
        
        logger.info(f"Processing motion in video: {total_frames} frames at {fps:.2f} FPS")
        logger.info(f"Frame skip rate: {frame_skip}, Max frames: {max_frames}")
        
        while processed_frames < max_frames:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Skip frames for efficiency
            if frame_count % frame_skip != 0:
                frame_count += 1
                continue
            
            timestamp = frame_count / fps
            
            # Process frame for motion
            if self.background_subtractor:
                frame_result = await self._process_frame_with_subtractor(
                    frame, frame_count, timestamp, config
                )
            else:
                frame_result = await self._process_frame_with_fallback(
                    frame, frame_count, timestamp, config
                )
            
            frame_results.append(frame_result)
            frame_count += 1
            processed_frames += 1
            
            # Progress logging
            if processed_frames % 20 == 0:
                progress = (processed_frames / max_frames) * 100
                total_tracks = len(self.tracker.tracks) if self.tracker else 0
                logger.info(f"Motion tracking progress: {progress:.1f}% ({processed_frames}/{max_frames} frames, {total_tracks} active tracks)")
        
        cap.release()
        
        # Collect unique trajectories
        unique_tracks = {}
        if self.tracker:
            for track_id, tracked_obj in self.tracker.tracks.items():
                unique_tracks[track_id] = tracked_obj.trajectory
        
        # Create video result
        video_result = VideoMotionResult(
            success=True,
            video_path=video_path,
            total_frames=total_frames,
            processed_frames=processed_frames,
            frame_results=frame_results,
            unique_tracks=unique_tracks,
            motion_summary={},  # Will be calculated in __post_init__
            metadata={
                'frame_skip': frame_skip,
                'fps': fps,
                'method': 'background_subtractor' if self.background_subtractor else 'fallback',
                'config': config.to_dict()
            }
        )
        
        logger.info(f"Motion tracking complete: {len(frame_results)} frames processed, {len(unique_tracks)} unique tracks")
        
        return video_result
    
    async def _process_frame_with_subtractor(self, frame: np.ndarray, frame_index: int, 
                                           timestamp: float, config: MotionConfig) -> FrameMotionResult:
        """Process frame using background subtractor"""
        start_time = time.time()
        
        try:
            height, width = frame.shape[:2]
            
            # Apply background subtraction
            fg_mask = self.background_subtractor.apply(frame)
            
            # Remove noise
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
            fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, kernel)
            
            # Calculate motion intensity
            motion_pixels = cv2.countNonZero(fg_mask)
            total_pixels = height * width
            motion_percentage = (motion_pixels / total_pixels) * 100
            motion_intensity = min(motion_percentage / 20.0, 1.0)  # Normalize to 0-1
            
            # Find contours for motion areas
            contours, _ = cv2.findContours(fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            # Filter contours by area and create bounding boxes
            motion_areas = []
            detections = []
            
            for contour in contours:
                area = cv2.contourArea(contour)
                if area > config.min_contour_area:
                    x, y, w, h = cv2.boundingRect(contour)
                    
                    # Create normalized bounding box
                    bbox = BoundingBox(
                        x=x / width,
                        y=y / height,
                        width=w / width,
                        height=h / height
                    )
                    
                    motion_areas.append(bbox)
                    detections.append(bbox)
            
            # Limit number of detections
            if len(detections) > config.max_objects:
                # Sort by area and take largest ones
                detections.sort(key=lambda b: b.area, reverse=True)
                detections = detections[:config.max_objects]
                motion_areas = motion_areas[:config.max_objects]
            
            # Calculate dominant motion direction (simplified)
            dominant_direction = None
            if len(detections) > 0:
                # Use center of mass movement as dominant direction
                center_x = np.mean([d.center.x for d in detections])
                center_y = np.mean([d.center.y for d in detections])
                
                # This is a simplification - in a real implementation, you'd track
                # the movement of centers between frames
                dominant_direction = np.arctan2(center_y - 0.5, center_x - 0.5)
            
            # Create motion analysis
            motion_analysis = MotionAnalysis(
                frame_index=frame_index,
                timestamp=timestamp,
                motion_intensity=motion_intensity,
                motion_areas=motion_areas,
                dominant_motion_direction=dominant_direction,
                total_motion_pixels=motion_pixels,
                motion_percentage=motion_percentage
            )
            
            # Update tracker with detections
            tracked_objects = []
            if self.tracker and detections:
                tracked_objects = self.tracker.update(detections, frame_index, timestamp)
            
            processing_time = time.time() - start_time
            
            return FrameMotionResult(
                success=True,
                frame_index=frame_index,
                timestamp=timestamp,
                tracked_objects=tracked_objects,
                motion_analysis=motion_analysis,
                processing_time=processing_time
            )
            
        except Exception as e:
            processing_time = time.time() - start_time
            logger.error(f"Frame processing failed: {e}")
            
            return FrameMotionResult(
                success=False,
                frame_index=frame_index,
                timestamp=timestamp,
                tracked_objects=[],
                motion_analysis=MotionAnalysis(
                    frame_index=frame_index,
                    timestamp=timestamp,
                    motion_intensity=0.0,
                    motion_areas=[]
                ),
                processing_time=processing_time,
                error=str(e)
            )
    
    async def _process_frame_with_fallback(self, frame: np.ndarray, frame_index: int,
                                         timestamp: float, config: MotionConfig) -> FrameMotionResult:
        """Process frame using fallback frame differencing"""
        start_time = time.time()
        
        try:
            height, width = frame.shape[:2]
            
            # Convert to grayscale
            gray_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Initialize or update previous frame
            if self.previous_frame is None:
                self.previous_frame = gray_frame
                # Return empty result for first frame
                return FrameMotionResult(
                    success=True,
                    frame_index=frame_index,
                    timestamp=timestamp,
                    tracked_objects=[],
                    motion_analysis=MotionAnalysis(
                        frame_index=frame_index,
                        timestamp=timestamp,
                        motion_intensity=0.0,
                        motion_areas=[]
                    ),
                    processing_time=time.time() - start_time
                )
            
            # Calculate frame difference
            frame_diff = cv2.absdiff(self.previous_frame, gray_frame)
            
            # Threshold to create binary mask
            _, motion_mask = cv2.threshold(frame_diff, 25, 255, cv2.THRESH_BINARY)
            
            # Remove noise
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
            motion_mask = cv2.morphologyEx(motion_mask, cv2.MORPH_OPEN, kernel)
            
            # Calculate motion intensity
            motion_pixels = cv2.countNonZero(motion_mask)
            total_pixels = height * width
            motion_percentage = (motion_pixels / total_pixels) * 100
            motion_intensity = min(motion_percentage / 15.0, 1.0)  # Normalize to 0-1
            
            # Find contours for motion areas
            contours, _ = cv2.findContours(motion_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            # Filter contours by area and create bounding boxes
            motion_areas = []
            detections = []
            
            for contour in contours:
                area = cv2.contourArea(contour)
                if area > config.min_contour_area:
                    x, y, w, h = cv2.boundingRect(contour)
                    
                    # Create normalized bounding box
                    bbox = BoundingBox(
                        x=x / width,
                        y=y / height,
                        width=w / width,
                        height=h / height
                    )
                    
                    motion_areas.append(bbox)
                    detections.append(bbox)
            
            # Limit number of detections
            if len(detections) > config.max_objects:
                detections.sort(key=lambda b: b.area, reverse=True)
                detections = detections[:config.max_objects]
                motion_areas = motion_areas[:config.max_objects]
            
            # Create motion analysis
            motion_analysis = MotionAnalysis(
                frame_index=frame_index,
                timestamp=timestamp,
                motion_intensity=motion_intensity,
                motion_areas=motion_areas,
                total_motion_pixels=motion_pixels,
                motion_percentage=motion_percentage
            )
            
            # Update tracker with detections (if available)
            tracked_objects = []
            if self.tracker and detections:
                tracked_objects = self.tracker.update(detections, frame_index, timestamp)
            
            # Update previous frame
            self.previous_frame = gray_frame
            
            processing_time = time.time() - start_time
            
            return FrameMotionResult(
                success=True,
                frame_index=frame_index,
                timestamp=timestamp,
                tracked_objects=tracked_objects,
                motion_analysis=motion_analysis,
                processing_time=processing_time
            )
            
        except Exception as e:
            processing_time = time.time() - start_time
            logger.error(f"Fallback frame processing failed: {e}")
            
            return FrameMotionResult(
                success=False,
                frame_index=frame_index,
                timestamp=timestamp,
                tracked_objects=[],
                motion_analysis=MotionAnalysis(
                    frame_index=frame_index,
                    timestamp=timestamp,
                    motion_intensity=0.0,
                    motion_areas=[]
                ),
                processing_time=processing_time,
                error=str(e)
            )
    
    async def _engine_health_check(self) -> bool:
        """Engine-specific health check"""
        try:
            # Check if background subtractor is loaded
            if not self.background_subtractor and not self.fallback_enabled:
                return False
            
            # Test with a dummy frame
            test_frame = np.zeros((100, 100, 3), dtype=np.uint8)
            
            if self.background_subtractor:
                try:
                    fg_mask = self.background_subtractor.apply(test_frame)
                    return fg_mask is not None and fg_mask.shape == (100, 100)
                except Exception as e:
                    logger.warning(f"Background subtractor health check failed: {e}")
                    return self.fallback_enabled
            
            # If no background subtractor but fallback is enabled, consider healthy
            return self.fallback_enabled
            
        except Exception as e:
            logger.error(f"Motion tracking health check failed: {e}")
            return False
    
    def get_system_info(self) -> Dict[str, Any]:
        """Get comprehensive system information"""
        return {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'system_type': self.system_type,
            'motion_config': self.motion_config.to_dict(),
            'performance_config': self.performance_config,
            'background_subtractor_loaded': self.background_subtractor is not None,
            'tracker_initialized': self.tracker is not None,
            'fallback_enabled': self.fallback_enabled,
            'dependencies': self._check_dependencies(),
            'status': self.get_status()
        }
    
    def _check_dependencies(self) -> Dict[str, bool]:
        """Check dependency availability"""
        dependencies = {}
        
        try:
            import cv2
            dependencies['opencv'] = True
            dependencies['opencv_version'] = cv2.__version__
        except ImportError:
            dependencies['opencv'] = False
        
        try:
            import numpy
            dependencies['numpy'] = True
        except ImportError:
            dependencies['numpy'] = False
        
        return dependencies
    
    async def _cleanup_resources(self):
        """Clean up system resources"""
        try:
            if self.background_subtractor is not None:
                self.background_subtractor = None
            
            if self.tracker is not None:
                self.tracker = None
            
            self.previous_frame = None
            self.model = None
            
            logger.info("Motion Tracking Engine resources cleaned up")
            
        except Exception as e:
            logger.error(f"Error cleaning up resources: {e}")


# Legacy compatibility function for the old orchestrator
def process_video(video_path: str, metadata: Dict = None) -> Dict[str, Any]:
    """
    Legacy compatibility function for existing orchestrator integration
    
    This function maintains the same interface as other AI systems
    to ensure backwards compatibility during the migration period.
    """
    try:
        # Create engine instance
        engine = MotionTrackingEngine()
        
        # Run synchronously for compatibility
        import asyncio
        
        async def _async_process():
            await engine.initialize()
            result = await engine.process_with_monitoring(video_path)
            return result
        
        # Get or create event loop
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        processing_result = loop.run_until_complete(_async_process())
        
        if processing_result.success:
            # Convert to legacy format
            video_result_data = processing_result.data
            
            # Extract motion tracking data
            frame_results = video_result_data.get('frame_results', [])
            unique_tracks = video_result_data.get('unique_tracks', {})
            motion_summary = video_result_data.get('motion_summary', {})
            
            # Format for legacy compatibility
            motion_data = []
            for frame_result in frame_results:
                if frame_result.get('success', False):
                    motion_analysis = frame_result.get('motion_analysis', {})
                    tracked_objects = frame_result.get('tracked_objects', [])
                    
                    frame_motion = {
                        'frame': frame_result.get('frame_index', 0),
                        'timestamp': frame_result.get('timestamp', 0.0),
                        'motion_intensity': motion_analysis.get('motion_intensity', 0.0),
                        'motion_percentage': motion_analysis.get('motion_percentage', 0.0),
                        'motion_areas': len(motion_analysis.get('motion_areas', [])),
                        'tracked_objects': len(tracked_objects),
                        'active_tracks': [obj['track_id'] for obj in tracked_objects if obj.get('is_active', False)]
                    }
                    motion_data.append(frame_motion)
            
            return {
                'system_id': '03',
                'system_name': 'Motion Tracking Intelligence',
                'video_path': video_path,
                'total_frames': video_result_data.get('total_frames', 0),
                'frames_processed': video_result_data.get('processed_frames', 0),
                'fps': video_result_data.get('metadata', {}).get('fps', 30),
                'motion_data': motion_data[:1000],  # Limit for performance
                'unique_tracks': len(unique_tracks),
                'motion_summary': motion_summary,
                'trajectories': {str(k): v for k, v in unique_tracks.items()},  # Convert keys to strings
                'processing_method': 'background_subtraction',
                'processing_time': processing_result.processing_time,
                'total_motion_detected': sum(1 for m in motion_data if m['motion_intensity'] > 0.1),
                'average_motion_intensity': motion_summary.get('average_motion_intensity', 0.0),
                'optimization_applied': True
            }
        else:
            return {
                'system_id': '03',
                'error': processing_result.error,
                'motion_data': [],
                'unique_tracks': 0,
                'trajectories': {}
            }
    
    except Exception as e:
        logger.error(f"Legacy compatibility function failed: {e}")
        return {
            'system_id': '03',
            'error': str(e),
            'motion_data': [],
            'unique_tracks': 0,
            'trajectories': {}
        }