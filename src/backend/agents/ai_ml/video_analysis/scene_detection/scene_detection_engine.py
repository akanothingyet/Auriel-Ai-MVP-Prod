"""
Scene Detection Engine (System 01)
===================================

Advanced scene boundary detection system using histogram correlation analysis
with intelligent fallback mechanisms and real-time processing capabilities.
"""

import cv2
import numpy as np
import logging
import time
import json
from typing import List, Dict, Any, Optional, Tuple
import yaml
import os
from pathlib import Path
from datetime import datetime
from sklearn.cluster import KMeans
from collections import deque
import threading
from concurrent.futures import ThreadPoolExecutor

# Import base AI system - will be discovered by orchestrator through duck typing
# The orchestrator looks for classes ending with 'Engine', 'System', 'Processor', or 'Intelligence'
import sys
from pathlib import Path
from abc import ABC, abstractmethod

# Add path for orchestrator imports if needed
src_path = Path(__file__).parent.parent.parent.parent.parent
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

logger = logging.getLogger(__name__)


class SceneDetectionEngine:
    """
    System 01: Scene Detection Engine
    
    Provides automatic scene boundary detection using histogram correlation analysis
    with advanced features including motion detection, color histogram analysis,
    and adaptive thresholding for accurate scene change detection.
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize Scene Detection Engine.
        
        Args:
            config_path: Optional path to custom configuration file
        """
        # Load configuration first
        self._load_config(config_path)
        
        # Initialize orchestrator-compatible state
        self.is_initialized = False
        
        # System identification
        self.system_id = "01"
        self.system_name = "Scene Detection Engine"
        self.version = "1.0.0"
        self.requires_gpu = False
        
        # Processing parameters from config
        self.threshold = self.config['processing']['threshold']
        self.min_scene_length = self.config['processing']['min_scene_length']
        self.histogram_bins = self.config['processing']['histogram_bins']
        self.motion_threshold = self.config['processing'].get('motion_threshold', 0.3)
        self.adaptive_threshold = self.config['processing'].get('adaptive_threshold', True)
        
        # Advanced processing features
        self.use_motion_detection = self.config['processing'].get('use_motion_detection', True)
        self.use_edge_detection = self.config['processing'].get('use_edge_detection', False)
        self.use_color_analysis = self.config['processing'].get('use_color_analysis', True)
        
        # Performance optimization
        self.batch_size = self.config['processing'].get('batch_size', 10)
        self.frame_skip = self.config['processing'].get('frame_skip', 1)
        self.multithread = self.config['processing'].get('multithread', True)
        self.max_workers = self.config['processing'].get('max_workers', 4)
        
        # Processing state
        self.processing_stats = {
            'total_videos_processed': 0,
            'total_scenes_detected': 0,
            'average_processing_time': 0.0,
            'last_processing_time': 0.0
        }
        
        # Adaptive threshold history
        self.threshold_history = deque(maxlen=100)
        self.dynamic_threshold = self.threshold
        
        # Initialize thread pool for parallel processing
        if self.multithread:
            self.executor = ThreadPoolExecutor(max_workers=self.max_workers)
        
        logger.info(f"Initialized {self.system_name} v{self.version} - System ID: {self.system_id}")
    
    def _load_config(self, config_path: Optional[str] = None):
        """Load configuration from YAML file."""
        if config_path is None:
            config_path = Path(__file__).parent / 'config.yaml'
        
        if not Path(config_path).exists():
            # Use default configuration if file doesn't exist
            self.config = self._get_default_scene_config()
            logger.warning(f"Config file not found at {config_path}, using defaults")
        else:
            with open(config_path, 'r') as f:
                self.config = yaml.safe_load(f)
    
    def _get_default_scene_config(self) -> Dict[str, Any]:
        """Get default configuration for scene detection."""
        return {
            'system': {
                'id': '01',
                'name': 'Scene Detection Engine',
                'version': '1.0.0',
                'requires_gpu': False
            },
            'processing': {
                'threshold': 0.7,
                'min_scene_length': 2.0,
                'histogram_bins': 16,
                'motion_threshold': 0.3,
                'adaptive_threshold': True,
                'use_motion_detection': True,
                'use_edge_detection': False,
                'use_color_analysis': True,
                'batch_size': 10,
                'frame_skip': 1,
                'multithread': True,
                'max_workers': 4,
                'timeout': 300,
                'max_retries': 3
            },
            'models': {
                'primary_model': 'histogram_analysis',
                'fallback_model': 'time_based_segmentation'
            },
            'performance': {
                'target_fps': 30,
                'max_memory_mb': 512,
                'target_processing_time': 60
            }
        }
    
    def process_video(self, video_path: str, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Process video to detect scene changes and boundaries.
        
        Args:
            video_path: Path to the video file
            metadata: Optional metadata about the video
            
        Returns:
            Dictionary containing scene detection results
        """
        start_time = time.time()
        
        try:
            # Primary processing with advanced algorithms
            result = self._primary_process(video_path, metadata)
            
            # Update processing statistics
            self._update_processing_stats(time.time() - start_time)
            
            return result
            
        except Exception as e:
            logger.error(f"Primary processing failed: {e}")
            
            # Fallback to simpler processing
            try:
                result = self._fallback_process(video_path, metadata)
                self._update_processing_stats(time.time() - start_time)
                return result
            except Exception as e2:
                logger.error(f"Fallback processing also failed: {e2}")
                return self._error_response(video_path, str(e2))
    
    def _primary_process(self, video_path: str, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Primary scene detection using advanced histogram and motion analysis.
        
        Args:
            video_path: Path to the video file
            metadata: Optional video metadata
            
        Returns:
            Scene detection results
        """
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video file: {video_path}")
        
        # Get video properties
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        logger.info(f"Processing video: {video_path}")
        logger.info(f"Video properties: {width}x{height} @ {fps}fps, {total_frames} frames")
        
        scenes = []
        frame_count = 0
        scene_start = 0
        
        # Processing buffers
        prev_hist = None
        prev_frame_gray = None
        scene_confidences = []
        
        # Adaptive threshold tracking
        correlation_values = []
        
        while True:
            # Skip frames if configured
            for _ in range(self.frame_skip):
                ret, frame = cap.read()
                frame_count += 1
                if not ret:
                    break
            
            if not ret:
                break
            
            # Process frame
            scene_change_detected, confidence, analysis_data = self._analyze_frame(
                frame, prev_hist, prev_frame_gray
            )
            
            # Track correlation values for adaptive thresholding
            if 'correlation' in analysis_data:
                correlation_values.append(analysis_data['correlation'])
            
            # Update adaptive threshold if enabled
            if self.adaptive_threshold and len(correlation_values) > 10:
                self._update_adaptive_threshold(correlation_values)
            
            # Detect scene change
            if scene_change_detected:
                scene_duration = (frame_count - scene_start) / fps
                
                if scene_duration >= self.min_scene_length:
                    # Calculate average confidence for the scene
                    avg_confidence = np.mean(scene_confidences) if scene_confidences else confidence
                    
                    scenes.append({
                        'scene_id': len(scenes) + 1,
                        'start_time': scene_start / fps,
                        'end_time': frame_count / fps,
                        'duration': scene_duration,
                        'start_frame': scene_start,
                        'end_frame': frame_count,
                        'confidence': float(confidence),
                        'avg_confidence': float(avg_confidence),
                        'detection_method': analysis_data.get('method', 'histogram'),
                        'metadata': {
                            'motion_score': analysis_data.get('motion_score', 0),
                            'color_variance': analysis_data.get('color_variance', 0),
                            'edge_difference': analysis_data.get('edge_difference', 0)
                        }
                    })
                    
                    logger.debug(f"Scene detected: {scenes[-1]}")
                
                scene_start = frame_count
                scene_confidences = []
            
            # Store confidence for current frame
            scene_confidences.append(confidence)
            
            # Update previous frame data
            prev_hist = analysis_data.get('histogram')
            prev_frame_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Add final scene
        final_duration = (frame_count - scene_start) / fps
        if final_duration >= self.min_scene_length:
            avg_confidence = np.mean(scene_confidences) if scene_confidences else 0.8
            
            scenes.append({
                'scene_id': len(scenes) + 1,
                'start_time': scene_start / fps,
                'end_time': frame_count / fps,
                'duration': final_duration,
                'start_frame': scene_start,
                'end_frame': frame_count,
                'confidence': 0.8,
                'avg_confidence': float(avg_confidence),
                'detection_method': 'final_scene',
                'metadata': {}
            })
        
        cap.release()
        
        # Post-process scenes
        scenes = self._post_process_scenes(scenes, fps)
        
        processing_time = time.time() - self.processing_stats.get('last_start_time', time.time())
        
        result = {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'video_path': video_path,
            'video_properties': {
                'width': width,
                'height': height,
                'fps': fps,
                'total_frames': total_frames,
                'duration': total_frames / fps
            },
            'total_scenes': len(scenes),
            'scenes': scenes,
            'processing_time': processing_time,
            'processing_method': 'primary',
            'adaptive_threshold_used': self.adaptive_threshold,
            'final_threshold': self.dynamic_threshold,
            'timestamp': datetime.now().isoformat()
        }
        
        logger.info(f"Detected {len(scenes)} scenes in {video_path} ({processing_time:.2f}s)")
        
        self.processing_stats['total_videos_processed'] += 1
        self.processing_stats['total_scenes_detected'] += len(scenes)
        
        return result
    
    def _analyze_frame(self, frame: np.ndarray, prev_hist: Optional[np.ndarray], 
                       prev_frame_gray: Optional[np.ndarray]) -> Tuple[bool, float, Dict]:
        """
        Analyze a frame for scene change detection.
        
        Args:
            frame: Current frame
            prev_hist: Previous frame histogram
            prev_frame_gray: Previous frame in grayscale
            
        Returns:
            Tuple of (scene_change_detected, confidence, analysis_data)
        """
        analysis_data = {}
        confidence_scores = []
        
        # Calculate histogram for current frame
        hist = cv2.calcHist([frame], [0, 1, 2], None, 
                           [self.histogram_bins] * 3, 
                           [0, 256] * 3)
        hist = cv2.normalize(hist, hist).flatten()
        analysis_data['histogram'] = hist
        
        if prev_hist is None:
            return False, 0.0, analysis_data
        
        # Histogram correlation analysis
        correlation = cv2.compareHist(prev_hist, hist, cv2.HISTCMP_CORREL)
        analysis_data['correlation'] = correlation
        hist_confidence = 1.0 - correlation
        confidence_scores.append(hist_confidence)
        
        # Motion detection if enabled
        if self.use_motion_detection and prev_frame_gray is not None:
            frame_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            flow = cv2.calcOpticalFlowFarneback(
                prev_frame_gray, frame_gray, None, 
                0.5, 3, 15, 3, 5, 1.2, 0
            )
            magnitude = np.sqrt(flow[..., 0]**2 + flow[..., 1]**2)
            motion_score = np.mean(magnitude)
            analysis_data['motion_score'] = float(motion_score)
            
            if motion_score > self.motion_threshold:
                confidence_scores.append(min(motion_score / self.motion_threshold, 1.0))
        
        # Color variance analysis if enabled
        if self.use_color_analysis:
            lab_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
            color_variance = np.std(lab_frame)
            analysis_data['color_variance'] = float(color_variance)
        
        # Edge detection if enabled
        if self.use_edge_detection and prev_frame_gray is not None:
            frame_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            edges_current = cv2.Canny(frame_gray, 50, 150)
            edges_prev = cv2.Canny(prev_frame_gray, 50, 150)
            edge_diff = np.mean(np.abs(edges_current - edges_prev))
            analysis_data['edge_difference'] = float(edge_diff)
            
            if edge_diff > 30:  # Threshold for edge difference
                confidence_scores.append(min(edge_diff / 50, 1.0))
        
        # Calculate final confidence
        confidence = np.mean(confidence_scores) if confidence_scores else 0.0
        
        # Determine if scene change detected
        threshold = self.dynamic_threshold if self.adaptive_threshold else self.threshold
        scene_change = correlation < threshold
        
        # Set detection method
        if scene_change:
            if self.use_motion_detection and analysis_data.get('motion_score', 0) > self.motion_threshold:
                analysis_data['method'] = 'motion'
            elif self.use_edge_detection and analysis_data.get('edge_difference', 0) > 30:
                analysis_data['method'] = 'edge'
            else:
                analysis_data['method'] = 'histogram'
        
        return scene_change, confidence, analysis_data
    
    def _update_adaptive_threshold(self, correlation_values: List[float]):
        """Update adaptive threshold based on recent correlation values."""
        if len(correlation_values) < 10:
            return
        
        # Calculate statistics
        mean_corr = np.mean(correlation_values[-50:])  # Last 50 values
        std_corr = np.std(correlation_values[-50:])
        
        # Update threshold (lower correlation = scene change)
        # Set threshold to mean - 2*std for detecting outliers
        new_threshold = max(mean_corr - 2 * std_corr, 0.5)
        new_threshold = min(new_threshold, 0.9)  # Cap at 0.9
        
        # Smooth threshold updates
        self.dynamic_threshold = 0.9 * self.dynamic_threshold + 0.1 * new_threshold
        
        self.threshold_history.append(self.dynamic_threshold)
    
    def _post_process_scenes(self, scenes: List[Dict], fps: float) -> List[Dict]:
        """
        Post-process detected scenes to merge or split as needed.
        
        Args:
            scenes: List of detected scenes
            fps: Video frame rate
            
        Returns:
            Post-processed scenes list
        """
        if not scenes:
            return scenes
        
        processed_scenes = []
        i = 0
        
        while i < len(scenes):
            current_scene = scenes[i].copy()
            
            # Check if next scene should be merged (very short gap)
            if i < len(scenes) - 1:
                next_scene = scenes[i + 1]
                gap_duration = next_scene['start_time'] - current_scene['end_time']
                
                # Merge if gap is very small (< 0.5 seconds)
                if gap_duration < 0.5:
                    current_scene['end_time'] = next_scene['end_time']
                    current_scene['end_frame'] = next_scene['end_frame']
                    current_scene['duration'] = current_scene['end_time'] - current_scene['start_time']
                    current_scene['confidence'] = (current_scene['confidence'] + next_scene['confidence']) / 2
                    i += 1  # Skip next scene as it's merged
            
            processed_scenes.append(current_scene)
            i += 1
        
        # Renumber scenes
        for i, scene in enumerate(processed_scenes):
            scene['scene_id'] = i + 1
        
        return processed_scenes
    
    def _fallback_process(self, video_path: str, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Fallback processing using simple time-based segmentation.
        
        Args:
            video_path: Path to the video file
            metadata: Optional video metadata
            
        Returns:
            Scene detection results
        """
        logger.warning(f"Using fallback processing for {video_path}")
        
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return self._error_response(video_path, "Cannot open video file")
        
        # Get video properties
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = frame_count / fps if fps > 0 else 0
        
        cap.release()
        
        # Create scenes every 30 seconds
        scenes = []
        scene_length = 30  # seconds
        current_time = 0
        scene_id = 1
        
        while current_time < duration:
            end_time = min(current_time + scene_length, duration)
            scenes.append({
                'scene_id': scene_id,
                'start_time': current_time,
                'end_time': end_time,
                'duration': end_time - current_time,
                'start_frame': int(current_time * fps),
                'end_frame': int(end_time * fps),
                'confidence': 0.5,  # Lower confidence for fallback
                'avg_confidence': 0.5,
                'detection_method': 'time_based',
                'metadata': {}
            })
            current_time = end_time
            scene_id += 1
        
        return {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'video_path': video_path,
            'video_properties': {
                'fps': fps,
                'total_frames': frame_count,
                'duration': duration
            },
            'total_scenes': len(scenes),
            'scenes': scenes,
            'processing_method': 'fallback',
            'processing_time': 0.0,
            'timestamp': datetime.now().isoformat()
        }
    
    def _error_response(self, video_path: str, error_message: str) -> Dict[str, Any]:
        """Generate error response."""
        return {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'video_path': video_path,
            'error': error_message,
            'scenes': [],
            'total_scenes': 0,
            'processing_method': 'error',
            'timestamp': datetime.now().isoformat()
        }
    
    def _update_processing_stats(self, processing_time: float):
        """Update processing statistics."""
        self.processing_stats['last_processing_time'] = processing_time
        
        # Update average processing time
        total = self.processing_stats['total_videos_processed']
        if total > 0:
            avg = self.processing_stats['average_processing_time']
            self.processing_stats['average_processing_time'] = (avg * total + processing_time) / (total + 1)
    
    def _get_processing_time(self) -> float:
        """Get last processing time."""
        return self.processing_stats.get('last_processing_time', 0.0)
    
    def health_check(self) -> Dict[str, Any]:
        """
        Perform health check on the scene detection system.
        
        Returns:
            Health check results
        """
        # Base health check data
        health_data = {
            'healthy': self.is_initialized,
            'message': 'Scene Detection Engine operational' if self.is_initialized else 'System offline',
            'last_check': datetime.now().isoformat()
        }
        
        # Add system-specific health information
        health_data.update({
            'status': 'ready',
            'system_version': self.version,
            'dependencies': self._check_dependencies(),
            'gpu_available': False,
            'config_loaded': hasattr(self, 'config'),
            'processing_stats': self.processing_stats,
            'adaptive_threshold': {
                'enabled': self.adaptive_threshold,
                'current_value': self.dynamic_threshold,
                'history_size': len(self.threshold_history)
            },
            'features': {
                'motion_detection': self.use_motion_detection,
                'edge_detection': self.use_edge_detection,
                'color_analysis': self.use_color_analysis,
                'multithread': self.multithread
            }
        })
        
        return health_data
    
    def _check_dependencies(self) -> Dict[str, bool]:
        """Check if all required dependencies are available."""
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
            dependencies['numpy_version'] = numpy.__version__
        except ImportError:
            dependencies['numpy'] = False
        
        try:
            import sklearn
            dependencies['sklearn'] = True
            dependencies['sklearn_version'] = sklearn.__version__
        except ImportError:
            dependencies['sklearn'] = False
        
        try:
            import yaml
            dependencies['yaml'] = True
        except ImportError:
            dependencies['yaml'] = False
        
        return dependencies
    
    def get_configuration(self) -> Dict[str, Any]:
        """Get current system configuration."""
        return {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'config': self.config,
            'current_threshold': self.dynamic_threshold if self.adaptive_threshold else self.threshold,
            'features_enabled': {
                'motion_detection': self.use_motion_detection,
                'edge_detection': self.use_edge_detection,
                'color_analysis': self.use_color_analysis,
                'adaptive_threshold': self.adaptive_threshold,
                'multithread': self.multithread
            }
        }
    
    def update_configuration(self, new_config: Dict[str, Any]) -> bool:
        """
        Update system configuration dynamically.
        
        Args:
            new_config: New configuration parameters
            
        Returns:
            True if update successful
        """
        try:
            # Update processing parameters
            if 'processing' in new_config:
                for key, value in new_config['processing'].items():
                    if key in self.config['processing']:
                        self.config['processing'][key] = value
                        
                        # Update instance variables
                        if key == 'threshold':
                            self.threshold = value
                            self.dynamic_threshold = value
                        elif key == 'min_scene_length':
                            self.min_scene_length = value
                        elif key == 'histogram_bins':
                            self.histogram_bins = value
                        elif key == 'motion_threshold':
                            self.motion_threshold = value
                        elif key == 'adaptive_threshold':
                            self.adaptive_threshold = value
            
            logger.info(f"Configuration updated for {self.system_name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to update configuration: {e}")
            return False
    
    # ==========================================
    # Orchestrator Interface Methods (Required)
    # ==========================================
    
    def get_info(self):
        """Get system information for orchestrator registration."""
        try:
            from ai_core.orchestrator import SystemInfo, SystemTier
            return SystemInfo(
                name="Scene Detection Engine",
                description="Advanced scene boundary detection using histogram correlation analysis",
                version="1.0.0",
                tier=SystemTier.TIER_1,
                capabilities=[
                    "scene_detection", 
                    "histogram_analysis", 
                    "motion_detection", 
                    "adaptive_threshold",
                    "batch_processing"
                ],
                requires_gpu=False,
                memory_usage="medium",
                processing_time="fast",
                status_endpoint="/api/v1/ai/systems/01/health"
            )
        except ImportError:
            # Fallback if imports fail
            return {
                "name": "Scene Detection Engine",
                "version": "1.0.0",
                "system_id": "01",
                "capabilities": ["scene_detection", "histogram_analysis", "motion_detection"]
            }
    
    async def initialize(self) -> bool:
        """Initialize the AI system for orchestrator."""
        try:
            # Ensure configuration is loaded
            if not hasattr(self, 'config'):
                self._load_config()
            
            # Verify dependencies
            dependencies = self._check_dependencies()
            if not all(dependencies.values()):
                logger.error(f"Scene Detection Engine: Missing dependencies: {dependencies}")
                return False
            
            # Initialize thread pool if multithread enabled
            if self.multithread and not hasattr(self, 'executor'):
                self.executor = ThreadPoolExecutor(max_workers=self.max_workers)
                logger.info(f"Scene Detection Engine: Thread pool initialized with {self.max_workers} workers")
            
            self.is_initialized = True
            logger.info("Scene Detection Engine: Successfully initialized")
            return True
            
        except Exception as e:
            logger.error(f"Scene Detection Engine: Initialization failed: {e}")
            self.is_initialized = False
            return False
    
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process input data through the AI system (orchestrator interface)."""
        try:
            if not self.is_initialized:
                await self.initialize()
            
            # Extract video path from input data
            video_path = input_data.get('video_path') or input_data.get('path')
            if not video_path:
                raise ValueError("No video_path provided in input_data")
            
            # Extract optional metadata
            metadata = input_data.get('metadata', {})
            
            # Process the video
            logger.info(f"Scene Detection Engine: Processing video: {video_path}")
            result = self.process_video(video_path, metadata)
            
            # Ensure result includes system metadata for orchestrator
            result['system_info'] = {
                'system_id': self.system_id,
                'system_name': self.system_name,
                'version': self.version,
                'processed_at': datetime.now().isoformat()
            }
            
            return result
            
        except Exception as e:
            logger.error(f"Scene Detection Engine: Processing failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'system_info': {
                    'system_id': self.system_id,
                    'system_name': self.system_name,
                    'version': self.version
                }
            }
    
    async def shutdown(self):
        """Gracefully shutdown the system (orchestrator interface)."""
        try:
            self.is_initialized = False
            
            # Shutdown thread pool if exists
            if hasattr(self, 'executor'):
                self.executor.shutdown(wait=True)
                logger.info("Scene Detection Engine: Thread pool shutdown complete")
            
            logger.info("Scene Detection Engine: Shutdown complete")
            
        except Exception as e:
            logger.error(f"Scene Detection Engine: Shutdown error: {e}")
    
    def get_capabilities(self) -> List[str]:
        """Get system capabilities (orchestrator interface)."""
        return [
            "scene_detection", 
            "histogram_analysis", 
            "motion_detection", 
            "adaptive_threshold",
            "batch_processing",
            "real_time_processing"
        ]
    
    def __del__(self):
        """Cleanup resources."""
        if hasattr(self, 'executor'):
            self.executor.shutdown(wait=False)


# Standalone testing function
def test_scene_detection():
    """Test the scene detection engine."""
    engine = SceneDetectionEngine()
    
    # Health check
    health = engine.health_check()
    print(f"Health Check: {json.dumps(health, indent=2)}")
    
    # Test with a sample video (if available)
    test_video = "test_video.mp4"
    if os.path.exists(test_video):
        result = engine.process_video(test_video)
        print(f"Processing Result: {json.dumps(result, indent=2)}")
    else:
        print(f"Test video '{test_video}' not found")
    
    return engine


if __name__ == "__main__":
    test_scene_detection()