"""
Scene Detection Engine (System 01)
=================================

Advanced scene detection and segmentation for video content analysis.
This engine identifies scene boundaries in video content using multiple
detection methods including histogram analysis, edge density, and motion detection.
"""

import cv2
import numpy as np
import logging
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
import time

logger = logging.getLogger(__name__)

class SceneDetectionEngine:
    """
    Scene Detection Engine for identifying scene boundaries in video content.
    
    This engine uses multiple detection methods:
    - Histogram difference analysis
    - Edge density comparison  
    - Motion-based detection
    - Content-aware scene detection
    """
    
    def __init__(self):
        """Initialize the Scene Detection Engine"""
        # Configuration
        self.threshold = 0.3
        self.min_scene_length = 1.0
        self.frame_skip = 5
        self.target_fps = 3
        
        # Detection methods
        self.methods = {
            'histogram_diff': True,
            'edge_density': True,
            'optical_flow': False,
            'content_aware': True
        }
        
        # Thresholds for different methods
        self.thresholds = {
            'histogram': 0.3,
            'edge_density': 0.4,
            'motion': 0.5,
            'combined': 0.35
        }
        
        # State
        self.is_initialized = False
        self.previous_histogram = None
        self.previous_edges = None
        self.scene_transitions = []
        
        logger.info("Scene Detection Engine initialized")
    
    async def initialize(self) -> bool:
        """Initialize the scene detection engine"""
        try:
            # Test OpenCV availability
            test_frame = np.zeros((100, 100, 3), dtype=np.uint8)
            _ = cv2.calcHist([test_frame], [0, 1, 2], None, [16, 16, 16], [0, 256, 0, 256, 0, 256])
            
            self.is_initialized = True
            logger.info("Scene Detection Engine initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize Scene Detection Engine: {e}")
            return False
    
    async def health_check(self) -> bool:
        """Check if the engine is healthy"""
        return self.is_initialized
    
    def _calculate_histogram_difference(self, frame1: np.ndarray, frame2: np.ndarray) -> float:
        """Calculate histogram difference between two frames"""
        try:
            # Convert to RGB for consistent histogram calculation
            hist1 = cv2.calcHist([frame1], [0, 1, 2], None, [16, 16, 16], [0, 256, 0, 256, 0, 256])
            hist2 = cv2.calcHist([frame2], [0, 1, 2], None, [16, 16, 16], [0, 256, 0, 256, 0, 256])
            
            # Normalize histograms
            cv2.normalize(hist1, hist1, 0, 1, cv2.NORM_MINMAX)
            cv2.normalize(hist2, hist2, 0, 1, cv2.NORM_MINMAX)
            
            # Calculate correlation (higher = more similar)
            correlation = cv2.compareHist(hist1, hist2, cv2.HISTCMP_CORREL)
            
            # Convert to difference (0 = identical, 1 = completely different)
            difference = 1.0 - correlation
            
            return max(0.0, min(1.0, difference))
            
        except Exception as e:
            logger.debug(f"Error calculating histogram difference: {e}")
            return 0.0
    
    def _calculate_edge_density_difference(self, frame1: np.ndarray, frame2: np.ndarray) -> float:
        """Calculate edge density difference between two frames"""
        try:
            # Convert to grayscale
            gray1 = cv2.cvtColor(frame1, cv2.COLOR_BGR2GRAY)
            gray2 = cv2.cvtColor(frame2, cv2.COLOR_BGR2GRAY)
            
            # Calculate edges using Canny
            edges1 = cv2.Canny(gray1, 100, 200)
            edges2 = cv2.Canny(gray2, 100, 200)
            
            # Calculate edge density (percentage of edge pixels)
            density1 = np.sum(edges1 > 0) / edges1.size
            density2 = np.sum(edges2 > 0) / edges2.size
            
            # Calculate absolute difference
            difference = abs(density1 - density2)
            
            return min(1.0, difference * 10)  # Scale for better sensitivity
            
        except Exception as e:
            logger.debug(f"Error calculating edge density difference: {e}")
            return 0.0
    
    def _detect_scene_boundaries(self, frames: List[np.ndarray], timestamps: List[float]) -> List[Dict[str, Any]]:
        """Detect scene boundaries in a list of frames"""
        scene_boundaries = []
        
        if len(frames) < 2:
            return scene_boundaries
        
        # Initialize with first frame
        previous_frame = frames[0]
        current_scene_start = timestamps[0]
        scene_id = 1
        
        for i in range(1, len(frames)):
            current_frame = frames[i]
            current_timestamp = timestamps[i]
            
            # Calculate differences using enabled methods
            differences = {}
            
            if self.methods['histogram_diff']:
                differences['histogram'] = self._calculate_histogram_difference(previous_frame, current_frame)
            
            if self.methods['edge_density']:
                differences['edge_density'] = self._calculate_edge_density_difference(previous_frame, current_frame)
            
            # Calculate combined score
            if differences:
                combined_score = sum(differences.values()) / len(differences)
            else:
                combined_score = 0.0
            
            # Check if this indicates a scene boundary
            is_boundary = combined_score > self.thresholds['combined']
            scene_length = current_timestamp - current_scene_start
            
            # Only create boundary if minimum scene length is met
            if is_boundary and scene_length >= self.min_scene_length:
                # End current scene
                scene_boundaries.append({
                    'scene_id': scene_id,
                    'start_time': current_scene_start,
                    'end_time': current_timestamp,
                    'duration': scene_length,
                    'confidence': min(1.0, combined_score),
                    'detection_scores': differences.copy(),
                    'description': f'Scene {scene_id}'
                })
                
                # Start new scene
                current_scene_start = current_timestamp
                scene_id += 1
            
            previous_frame = current_frame
        
        # Add final scene if we have content
        if len(scene_boundaries) == 0 or current_scene_start < timestamps[-1]:
            final_duration = timestamps[-1] - current_scene_start
            if final_duration >= self.min_scene_length:
                scene_boundaries.append({
                    'scene_id': scene_id,
                    'start_time': current_scene_start,
                    'end_time': timestamps[-1],
                    'duration': final_duration,
                    'confidence': 0.5,  # Default confidence for final scene
                    'detection_scores': {},
                    'description': f'Scene {scene_id} (final)'
                })
        
        return scene_boundaries
    
    async def process_video(self, video_path: str, **kwargs) -> Dict[str, Any]:
        """
        Process video for scene detection
        
        Args:
            video_path: Path to video file
            **kwargs: Additional processing parameters
                - max_frames: Maximum number of frames to process
                - start_time: Start time in seconds (optional)
                - end_time: End time in seconds (optional)
                
        Returns:
            Dict containing scene detection results
        """
        if not self.is_initialized:
            raise RuntimeError("Engine not initialized")
        
        start_time = time.time()
        
        try:
            # Validate video path
            video_path = Path(video_path)
            if not video_path.exists():
                raise FileNotFoundError(f"Video file not found: {video_path}")
            
            # Open video
            cap = cv2.VideoCapture(str(video_path))
            if not cap.isOpened():
                raise RuntimeError(f"Could not open video: {video_path}")
            
            # Get video properties
            fps = cap.get(cv2.CAP_PROP_FPS) or 30
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            duration = total_frames / fps if fps > 0 else 0
            
            logger.info(f"Processing video: {video_path} ({duration:.1f}s, {total_frames} frames, {fps:.1f} fps)")
            
            # Configure processing parameters
            max_frames = kwargs.get('max_frames', 500)
            start_sec = kwargs.get('start_time', 0)
            end_sec = kwargs.get('end_time', duration)
            
            # Calculate frame sampling
            frame_step = max(1, int(fps / self.target_fps)) if fps > 0 else self.frame_skip
            start_frame = int(start_sec * fps) if fps > 0 else 0
            end_frame = min(total_frames, int(end_sec * fps)) if fps > 0 else total_frames
            
            # Extract frames for analysis
            frames = []
            timestamps = []
            frame_count = 0
            
            # Seek to start position
            if start_frame > 0:
                cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame)
            
            current_frame_idx = start_frame
            
            while current_frame_idx < end_frame and frame_count < max_frames:
                ret, frame = cap.read()
                if not ret:
                    break
                
                # Process every Nth frame
                if (current_frame_idx - start_frame) % frame_step == 0:
                    # Resize frame for faster processing
                    height, width = frame.shape[:2]
                    if width > 640:
                        scale = 640 / width
                        new_width = 640
                        new_height = int(height * scale)
                        frame = cv2.resize(frame, (new_width, new_height))
                    
                    frames.append(frame)
                    timestamps.append(current_frame_idx / fps if fps > 0 else frame_count)
                    frame_count += 1
                
                current_frame_idx += 1
            
            cap.release()
            
            if len(frames) < 2:
                raise RuntimeError("Insufficient frames for scene detection")
            
            logger.info(f"Extracted {len(frames)} frames for analysis")
            
            # Detect scene boundaries
            scenes = self._detect_scene_boundaries(frames, timestamps)
            
            # Calculate processing metrics
            processing_time = time.time() - start_time
            
            # Create summary
            summary = {
                'total_scenes': len(scenes),
                'average_scene_length': sum(s['duration'] for s in scenes) / len(scenes) if scenes else 0,
                'shortest_scene': min(s['duration'] for s in scenes) if scenes else 0,
                'longest_scene': max(s['duration'] for s in scenes) if scenes else 0,
                'total_analyzed_duration': timestamps[-1] - timestamps[0] if timestamps else 0
            }
            
            result = {
                'system_id': '01',
                'system_name': 'Scene Detection Engine',
                'video_path': str(video_path),
                'video_info': {
                    'duration': duration,
                    'fps': fps,
                    'total_frames': total_frames,
                    'analyzed_frames': len(frames)
                },
                'processing_info': {
                    'processing_time': processing_time,
                    'frames_per_second': len(frames) / processing_time if processing_time > 0 else 0,
                    'detection_methods': self.methods,
                    'thresholds': self.thresholds
                },
                'scenes': scenes,
                'summary': summary,
                'success': True
            }
            
            logger.info(f"Scene detection complete: {len(scenes)} scenes detected in {processing_time:.2f}s")
            return result
            
        except Exception as e:
            error_msg = f"Scene detection failed: {e}"
            logger.error(error_msg)
            
            return {
                'system_id': '01',
                'system_name': 'Scene Detection Engine',
                'video_path': str(video_path) if 'video_path' in locals() else None,
                'error': error_msg,
                'processing_time': time.time() - start_time,
                'scenes': [],
                'success': False
            }