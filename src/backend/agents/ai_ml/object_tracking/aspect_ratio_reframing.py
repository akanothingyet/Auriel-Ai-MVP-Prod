"""
Aspect Ratio Reframing Module for Object Tracking
Checkpoint 9.2: Automatic reframing for 9:16, 1:1, 16:9 aspect ratios

Features:
- Intelligent crop region calculation for multiple aspect ratios
- Object-aware framing with importance scoring
- Dynamic reframing based on object movement
- Smooth transition between frames
- Platform-specific optimization (TikTok, Instagram, YouTube)
"""

import logging
import time
from typing import List, Dict, Any, Tuple, Optional
import numpy as np
import cv2
from dataclasses import dataclass
from enum import Enum

class AspectRatio(Enum):
    """Supported aspect ratios"""
    VERTICAL = "9:16"    # TikTok, Instagram Reels
    SQUARE = "1:1"       # Instagram Posts  
    HORIZONTAL = "16:9"  # YouTube, Landscape
    STORY = "9:16"       # Instagram/Facebook Stories

@dataclass
class CropRegion:
    """Represents a crop region for reframing"""
    x: int
    y: int
    width: int
    height: int
    confidence: float
    importance_score: float
    aspect_ratio: str
    
@dataclass
class ReframingResult:
    """Result of automatic reframing analysis"""
    crop_regions: Dict[str, CropRegion]
    primary_subjects: List[int]  # Track IDs of primary subjects
    processing_time: float
    frame_stability: float
    transitions: Dict[str, Any]

class AspectRatioReframer:
    """
    Advanced automatic reframing system for multiple aspect ratios
    
    Intelligently crops video content to optimal viewing regions
    for different social media platforms while maintaining subject focus.
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # Aspect ratio configurations
        self.aspect_ratios = {
            "9:16": 9/16,    # 0.5625 - Vertical
            "1:1": 1.0,      # 1.0 - Square  
            "16:9": 16/9,    # 1.7778 - Horizontal
            "4:5": 4/5,      # 0.8 - Instagram portrait
            "21:9": 21/9     # 2.3333 - Ultra-wide
        }
        
        # Previous crop regions for smooth transitions
        self.prev_crops: Dict[str, CropRegion] = {}
        
        # Subject tracking history
        self.subject_history: Dict[int, List[Tuple[float, float]]] = {}
        self.history_length = 30
        
        # Importance scoring weights
        self.importance_weights = {
            'face_detection': 0.4,
            'center_distance': 0.2,
            'object_size': 0.2,
            'motion_activity': 0.1,
            'edge_distance': 0.1
        }
        
        # Platform-specific preferences
        self.platform_preferences = {
            "tiktok": {"aspect": "9:16", "face_emphasis": 0.8, "motion_weight": 0.6},
            "instagram_reel": {"aspect": "9:16", "face_emphasis": 0.7, "motion_weight": 0.5},
            "instagram_post": {"aspect": "1:1", "face_emphasis": 0.6, "motion_weight": 0.3},
            "youtube": {"aspect": "16:9", "face_emphasis": 0.5, "motion_weight": 0.4},
            "youtube_shorts": {"aspect": "9:16", "face_emphasis": 0.7, "motion_weight": 0.7}
        }

    def generate_reframing_recommendations(
        self,
        objects: List[Any],  # TrackedObject list
        frame_width: int,
        frame_height: int,
        frame_number: int,
        target_platforms: Optional[List[str]] = None
    ) -> ReframingResult:
        """
        Generate optimal crop regions for different aspect ratios
        
        Args:
            objects: List of tracked objects in frame
            frame_width: Original frame width
            frame_height: Original frame height  
            frame_number: Current frame number
            target_platforms: List of target platforms for optimization
            
        Returns:
            ReframingResult with crop recommendations
        """
        start_time = time.time()
        
        if target_platforms is None:
            target_platforms = ["tiktok", "instagram_post", "youtube"]
        
        try:
            # Update subject tracking history
            self._update_subject_history(objects, frame_number)
            
            # Calculate importance scores for objects
            object_importance = self._calculate_object_importance(
                objects, frame_width, frame_height
            )
            
            # Identify primary subjects
            primary_subjects = self._identify_primary_subjects(object_importance)
            
            # Generate crop regions for each target platform
            crop_regions = {}
            for platform in target_platforms:
                if platform in self.platform_preferences:
                    pref = self.platform_preferences[platform]
                    aspect_ratio = pref["aspect"]
                    
                    crop_region = self._calculate_optimal_crop(
                        objects, object_importance, frame_width, frame_height,
                        aspect_ratio, pref
                    )
                    
                    crop_regions[platform] = crop_region
            
            # Add generic aspect ratios
            for aspect_name, aspect_value in self.aspect_ratios.items():
                if aspect_name not in [cr.aspect_ratio for cr in crop_regions.values()]:
                    crop_region = self._calculate_optimal_crop(
                        objects, object_importance, frame_width, frame_height,
                        aspect_name, {"face_emphasis": 0.6, "motion_weight": 0.4}
                    )
                    crop_regions[aspect_name] = crop_region
            
            # Apply temporal smoothing
            smoothed_crops = self._apply_temporal_smoothing(crop_regions)
            
            # Calculate frame stability
            frame_stability = self._calculate_frame_stability(smoothed_crops)
            
            # Generate transition recommendations
            transitions = self._generate_transition_recommendations(smoothed_crops)
            
            processing_time = time.time() - start_time
            
            return ReframingResult(
                crop_regions=smoothed_crops,
                primary_subjects=primary_subjects,
                processing_time=processing_time,
                frame_stability=frame_stability,
                transitions=transitions
            )
            
        except Exception as e:
            self.logger.error(f"Error in reframing recommendation: {e}")
            
            # Return safe fallback
            fallback_crops = {}
            for aspect_name in self.aspect_ratios:
                fallback_crops[aspect_name] = self._create_centered_crop(
                    frame_width, frame_height, aspect_name
                )
            
            return ReframingResult(
                crop_regions=fallback_crops,
                primary_subjects=[],
                processing_time=time.time() - start_time,
                frame_stability=0.5,
                transitions={}
            )

    def _update_subject_history(self, objects: List[Any], frame_number: int):
        """Update tracking history for smooth motion prediction"""
        current_positions = {}
        
        for obj in objects:
            track_id = obj.track_id
            center_x = (obj.bbox.x1 + obj.bbox.x2) / 2
            center_y = (obj.bbox.y1 + obj.bbox.y2) / 2
            
            if track_id not in self.subject_history:
                self.subject_history[track_id] = []
            
            self.subject_history[track_id].append((center_x, center_y))
            
            # Limit history length
            if len(self.subject_history[track_id]) > self.history_length:
                self.subject_history[track_id].pop(0)
            
            current_positions[track_id] = (center_x, center_y)
        
        # Clean up old tracks
        active_track_ids = {obj.track_id for obj in objects}
        tracks_to_remove = [tid for tid in self.subject_history.keys() 
                           if tid not in active_track_ids]
        
        for tid in tracks_to_remove:
            del self.subject_history[tid]

    def _calculate_object_importance(
        self,
        objects: List[Any],
        frame_width: int,
        frame_height: int
    ) -> Dict[int, float]:
        """Calculate importance scores for each tracked object"""
        importance_scores = {}
        
        frame_center_x = frame_width / 2
        frame_center_y = frame_height / 2
        
        for obj in objects:
            track_id = obj.track_id
            
            # Object center and size
            center_x = (obj.bbox.x1 + obj.bbox.x2) / 2
            center_y = (obj.bbox.y1 + obj.bbox.y2) / 2
            obj_width = obj.bbox.x2 - obj.bbox.x1
            obj_height = obj.bbox.y2 - obj.bbox.y1
            
            # Distance from frame center (normalized)
            center_distance = np.sqrt(
                ((center_x - frame_center_x) / frame_width)**2 + 
                ((center_y - frame_center_y) / frame_height)**2
            )
            center_score = 1.0 - min(1.0, center_distance)
            
            # Object size score (normalized by frame size)
            size_score = min(1.0, (obj_width * obj_height) / (frame_width * frame_height * 0.1))
            
            # Edge distance penalty (objects near edges are less important)
            edge_distance_x = min(obj.bbox.x1, frame_width - obj.bbox.x2) / frame_width
            edge_distance_y = min(obj.bbox.y1, frame_height - obj.bbox.y2) / frame_height
            edge_score = min(edge_distance_x, edge_distance_y) * 2  # Scale to 0-1
            
            # Motion activity score
            motion_score = self._calculate_motion_score(track_id)
            
            # Face detection bonus (assume higher confidence indicates faces)
            face_score = min(1.0, obj.confidence * 1.5) if obj.confidence > 0.7 else obj.confidence
            
            # Weighted importance score
            importance = (
                self.importance_weights['face_detection'] * face_score +
                self.importance_weights['center_distance'] * center_score +
                self.importance_weights['object_size'] * size_score +
                self.importance_weights['motion_activity'] * motion_score +
                self.importance_weights['edge_distance'] * edge_score
            )
            
            importance_scores[track_id] = max(0.0, min(1.0, importance))
        
        return importance_scores

    def _calculate_motion_score(self, track_id: int) -> float:
        """Calculate motion activity score for a tracked object"""
        if track_id not in self.subject_history or len(self.subject_history[track_id]) < 3:
            return 0.3  # Default moderate motion score
        
        positions = self.subject_history[track_id][-10:]  # Last 10 positions
        
        if len(positions) < 2:
            return 0.3
        
        # Calculate motion magnitude
        total_motion = 0.0
        for i in range(1, len(positions)):
            dx = positions[i][0] - positions[i-1][0]
            dy = positions[i][1] - positions[i-1][1]
            motion = np.sqrt(dx**2 + dy**2)
            total_motion += motion
        
        # Normalize motion score (higher motion = more interesting)
        avg_motion = total_motion / (len(positions) - 1)
        motion_score = min(1.0, avg_motion / 50.0)  # Scale factor
        
        return motion_score

    def _identify_primary_subjects(self, importance_scores: Dict[int, float]) -> List[int]:
        """Identify most important subjects for framing focus"""
        if not importance_scores:
            return []
        
        # Sort by importance score
        sorted_subjects = sorted(importance_scores.items(), 
                               key=lambda x: x[1], reverse=True)
        
        # Take top subjects that are above threshold
        threshold = 0.5
        primary_subjects = [track_id for track_id, score in sorted_subjects 
                          if score >= threshold]
        
        # Limit to top 3 subjects
        return primary_subjects[:3]

    def _calculate_optimal_crop(
        self,
        objects: List[Any],
        importance_scores: Dict[int, float],
        frame_width: int,
        frame_height: int,
        aspect_ratio: str,
        preferences: Dict[str, float]
    ) -> CropRegion:
        """Calculate optimal crop region for given aspect ratio"""
        
        if not objects:
            return self._create_centered_crop(frame_width, frame_height, aspect_ratio)
        
        # Get target aspect ratio value
        target_ratio = self.aspect_ratios.get(aspect_ratio, 1.0)
        
        # Weight objects by importance
        weighted_centers = []
        total_weight = 0.0
        
        for obj in objects:
            track_id = obj.track_id
            importance = importance_scores.get(track_id, 0.5)
            
            # Apply face emphasis from platform preferences
            if obj.confidence > 0.7:  # Likely a face
                importance *= preferences.get('face_emphasis', 1.0)
            
            center_x = (obj.bbox.x1 + obj.bbox.x2) / 2
            center_y = (obj.bbox.y1 + obj.bbox.y2) / 2
            
            weighted_centers.append((center_x, center_y, importance))
            total_weight += importance
        
        if total_weight == 0:
            return self._create_centered_crop(frame_width, frame_height, aspect_ratio)
        
        # Calculate weighted center of interest
        weighted_center_x = sum(x * w for x, y, w in weighted_centers) / total_weight
        weighted_center_y = sum(y * w for x, y, w in weighted_centers) / total_weight
        
        # Find bounding box of important objects
        important_objects = [obj for obj in objects 
                           if importance_scores.get(obj.track_id, 0) > 0.3]
        
        if important_objects:
            min_x = min(obj.bbox.x1 for obj in important_objects)
            min_y = min(obj.bbox.y1 for obj in important_objects) 
            max_x = max(obj.bbox.x2 for obj in important_objects)
            max_y = max(obj.bbox.y2 for obj in important_objects)
            
            # Add padding
            padding_x = (max_x - min_x) * 0.2
            padding_y = (max_y - min_y) * 0.2
            
            content_x = max(0, min_x - padding_x)
            content_y = max(0, min_y - padding_y)
            content_width = min(frame_width - content_x, max_x - content_x + 2*padding_x)
            content_height = min(frame_height - content_y, max_y - content_y + 2*padding_y)
        else:
            # Fallback to frame center
            content_width = frame_width * 0.8
            content_height = frame_height * 0.8
            content_x = (frame_width - content_width) / 2
            content_y = (frame_height - content_height) / 2
        
        # Adjust to target aspect ratio
        content_ratio = content_width / content_height
        
        if content_ratio > target_ratio:
            # Content is wider, adjust height
            new_height = content_width / target_ratio
            height_diff = new_height - content_height
            content_y = max(0, content_y - height_diff / 2)
            content_height = min(frame_height - content_y, new_height)
            content_width = content_height * target_ratio
        else:
            # Content is taller, adjust width  
            new_width = content_height * target_ratio
            width_diff = new_width - content_width
            content_x = max(0, content_x - width_diff / 2)
            content_width = min(frame_width - content_x, new_width)
            content_height = content_width / target_ratio
        
        # Ensure crop region is within frame bounds
        content_x = max(0, min(content_x, frame_width - content_width))
        content_y = max(0, min(content_y, frame_height - content_height))
        content_width = min(content_width, frame_width - content_x)
        content_height = min(content_height, frame_height - content_y)
        
        # Calculate confidence based on object coverage
        confidence = min(1.0, len(important_objects) / max(1, len(objects)))
        
        return CropRegion(
            x=int(content_x),
            y=int(content_y),
            width=int(content_width),
            height=int(content_height),
            confidence=confidence,
            importance_score=total_weight / len(objects) if objects else 0.5,
            aspect_ratio=aspect_ratio
        )

    def _create_centered_crop(
        self,
        frame_width: int,
        frame_height: int,
        aspect_ratio: str
    ) -> CropRegion:
        """Create a centered crop region for given aspect ratio"""
        target_ratio = self.aspect_ratios.get(aspect_ratio, 1.0)
        frame_ratio = frame_width / frame_height
        
        if frame_ratio > target_ratio:
            # Frame is wider, crop width
            crop_width = int(frame_height * target_ratio)
            crop_height = frame_height
            crop_x = (frame_width - crop_width) // 2
            crop_y = 0
        else:
            # Frame is taller, crop height
            crop_width = frame_width
            crop_height = int(frame_width / target_ratio)
            crop_x = 0
            crop_y = (frame_height - crop_height) // 2
        
        return CropRegion(
            x=crop_x,
            y=crop_y,
            width=crop_width,
            height=crop_height,
            confidence=0.8,
            importance_score=0.5,
            aspect_ratio=aspect_ratio
        )

    def _apply_temporal_smoothing(
        self,
        crop_regions: Dict[str, CropRegion]
    ) -> Dict[str, CropRegion]:
        """Apply temporal smoothing to reduce crop region jitter"""
        smoothed_crops = {}
        smoothing_factor = 0.2  # How much to blend with previous frame
        
        for aspect_ratio, current_crop in crop_regions.items():
            if aspect_ratio in self.prev_crops:
                prev_crop = self.prev_crops[aspect_ratio]
                
                # Smooth position and size
                smoothed_x = prev_crop.x * (1 - smoothing_factor) + current_crop.x * smoothing_factor
                smoothed_y = prev_crop.y * (1 - smoothing_factor) + current_crop.y * smoothing_factor
                smoothed_width = prev_crop.width * (1 - smoothing_factor) + current_crop.width * smoothing_factor
                smoothed_height = prev_crop.height * (1 - smoothing_factor) + current_crop.height * smoothing_factor
                
                smoothed_crop = CropRegion(
                    x=int(smoothed_x),
                    y=int(smoothed_y),
                    width=int(smoothed_width),
                    height=int(smoothed_height),
                    confidence=current_crop.confidence,
                    importance_score=current_crop.importance_score,
                    aspect_ratio=aspect_ratio
                )
                
                smoothed_crops[aspect_ratio] = smoothed_crop
            else:
                smoothed_crops[aspect_ratio] = current_crop
        
        # Update previous crops
        self.prev_crops = smoothed_crops.copy()
        
        return smoothed_crops

    def _calculate_frame_stability(self, crop_regions: Dict[str, CropRegion]) -> float:
        """Calculate stability score based on crop region consistency"""
        if not self.prev_crops:
            return 1.0
        
        stability_scores = []
        
        for aspect_ratio, current_crop in crop_regions.items():
            if aspect_ratio in self.prev_crops:
                prev_crop = self.prev_crops[aspect_ratio]
                
                # Calculate position difference
                pos_diff = np.sqrt((current_crop.x - prev_crop.x)**2 + 
                                 (current_crop.y - prev_crop.y)**2)
                
                # Calculate size difference
                size_diff = abs((current_crop.width * current_crop.height) - 
                              (prev_crop.width * prev_crop.height))
                
                # Normalize and calculate stability (lower difference = higher stability)
                pos_stability = max(0, 1.0 - pos_diff / 100.0)  # Assume 100px is high movement
                size_stability = max(0, 1.0 - size_diff / (current_crop.width * current_crop.height))
                
                stability_scores.append((pos_stability + size_stability) / 2)
        
        return np.mean(stability_scores) if stability_scores else 1.0

    def _generate_transition_recommendations(
        self,
        crop_regions: Dict[str, CropRegion]
    ) -> Dict[str, Any]:
        """Generate smooth transition recommendations between crop regions"""
        transitions = {}
        
        for aspect_ratio, crop in crop_regions.items():
            if aspect_ratio in self.prev_crops:
                prev_crop = self.prev_crops[aspect_ratio]
                
                # Calculate transition parameters
                x_velocity = crop.x - prev_crop.x
                y_velocity = crop.y - prev_crop.y
                
                transitions[aspect_ratio] = {
                    "velocity": {"x": x_velocity, "y": y_velocity},
                    "ease_type": "ease_out" if abs(x_velocity) + abs(y_velocity) > 10 else "linear",
                    "duration_ms": 150,
                    "confidence": crop.confidence
                }
        
        return transitions