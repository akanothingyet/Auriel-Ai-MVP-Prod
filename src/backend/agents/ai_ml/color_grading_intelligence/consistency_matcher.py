"""
Video Consistency Matching System
=================================

Advanced system for maintaining color consistency across video segments:
- Cross-frame color analysis and matching
- Temporal color coherence optimization
- Scene-based color grading consistency
- Fast image processing with pillow-simd optimization
- Real-time consistency validation

Part of Checkpoint 5.2 Color Grading Intelligence System.
"""

import numpy as np
import cv2
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, field
from datetime import datetime
import logging
from enum import Enum
import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import threading
from collections import defaultdict

# Fast image processing optimization
try:
    from PIL import Image, ImageEnhance, ImageOps, ImageFilter
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

from .color_grading_engine import ColorAnalysis, ColorCorrection, ProfessionalColorCorrector
from .lut_system import LUTDatabase

logger = logging.getLogger(__name__)


class ConsistencyLevel(Enum):
    """Levels of color consistency requirements."""
    STRICT = "strict"         # Perfect color matching
    MODERATE = "moderate"     # Good consistency with some variation
    RELAXED = "relaxed"      # Natural variation allowed
    ADAPTIVE = "adaptive"     # Adapt to scene changes


class SceneType(Enum):
    """Types of video scenes for consistency analysis."""
    STATIC = "static"         # Static camera, minimal changes
    DIALOGUE = "dialogue"     # Dialogue scenes with consistent lighting
    ACTION = "action"         # Action scenes with varying conditions
    TRANSITION = "transition" # Scene transitions
    MONTAGE = "montage"      # Montage sequences
    OUTDOOR = "outdoor"      # Outdoor scenes with natural lighting
    INDOOR = "indoor"        # Indoor controlled lighting


@dataclass
class FrameAnalysis:
    """Comprehensive analysis of a single frame."""
    frame_id: int
    timestamp: float
    color_analysis: ColorAnalysis
    
    # Scene context
    scene_type: Optional[SceneType]
    lighting_conditions: str
    camera_movement: bool
    
    # Consistency metrics
    consistency_score: float
    deviation_from_reference: float
    
    # Color characteristics
    dominant_colors: List[Tuple[int, int, int]]
    color_temperature: float
    exposure_value: float
    
    # Quality metrics
    sharpness: float
    noise_level: float
    motion_blur: float
    
    # Metadata
    analysis_timestamp: datetime


@dataclass
class SceneSegment:
    """Analysis of a coherent video scene segment."""
    scene_id: str
    start_frame: int
    end_frame: int
    duration: float
    scene_type: SceneType
    
    # Frame analyses
    frames: List[FrameAnalysis]
    reference_frame: Optional[FrameAnalysis]
    
    # Scene characteristics
    average_color_analysis: ColorAnalysis
    color_consistency_score: float
    lighting_stability: float
    
    # Recommendations
    correction_strategy: str
    recommended_adjustments: List[ColorCorrection]
    
    # Quality assessment
    overall_quality: float
    needs_correction: bool


@dataclass
class ConsistencyReport:
    """Comprehensive consistency analysis report."""
    video_id: str
    total_frames: int
    total_duration: float
    
    # Scene analysis
    scenes: List[SceneSegment]
    scene_count: int
    
    # Global consistency metrics
    overall_consistency_score: float
    temporal_stability: float
    color_coherence_score: float
    
    # Problem areas
    inconsistent_segments: List[Tuple[int, int, str]]  # (start, end, reason)
    correction_priority_areas: List[Tuple[int, int, float]]  # (start, end, severity)
    
    # Recommendations
    global_corrections: List[ColorCorrection]
    scene_specific_corrections: Dict[str, List[ColorCorrection]]
    
    # Processing info
    analysis_time: float
    processing_method: str
    confidence_score: float


class FrameAnalyzer:
    """Advanced frame-by-frame color analysis system."""
    
    def __init__(self, color_corrector: Optional[ProfessionalColorCorrector] = None):
        self.color_corrector = color_corrector or ProfessionalColorCorrector()
        
        # Analysis parameters
        self.analysis_params = {
            'motion_threshold': 0.1,
            'lighting_change_threshold': 0.15,
            'consistency_threshold': 0.8,
            'sample_regions': 9  # 3x3 grid for analysis
        }
        
        # Performance optimization
        self.use_threading = True
        self.max_workers = 4
        
        logger.info("FrameAnalyzer initialized")
    
    def analyze_frame(self, frame: np.ndarray, frame_id: int, timestamp: float) -> FrameAnalysis:
        """Analyze a single frame for color properties and quality."""
        
        # Basic color analysis
        color_analysis = self.color_corrector.analyze_color_properties(frame)
        
        # Scene type detection
        scene_type = self._detect_scene_type(frame)
        
        # Lighting condition analysis
        lighting_conditions = self._analyze_lighting_conditions(frame)
        
        # Motion and camera movement detection
        camera_movement = self._detect_camera_movement(frame, frame_id)
        
        # Quality metrics
        sharpness = self._calculate_frame_sharpness(frame)
        noise_level = self._estimate_frame_noise(frame)
        motion_blur = self._detect_motion_blur(frame)
        
        # Extract dominant colors (simplified from color_analysis)
        dominant_colors = self._extract_dominant_colors(frame)
        
        return FrameAnalysis(
            frame_id=frame_id,
            timestamp=timestamp,
            color_analysis=color_analysis,
            scene_type=scene_type,
            lighting_conditions=lighting_conditions,
            camera_movement=camera_movement,
            consistency_score=0.0,  # Will be calculated later
            deviation_from_reference=0.0,  # Will be calculated later
            dominant_colors=dominant_colors,
            color_temperature=color_analysis.color_temperature,
            exposure_value=color_analysis.exposure,
            sharpness=sharpness,
            noise_level=noise_level,
            motion_blur=motion_blur,
            analysis_timestamp=datetime.now()
        )
    
    def _detect_scene_type(self, frame: np.ndarray) -> SceneType:
        """Detect the type of scene from frame characteristics."""
        
        # Calculate motion indicators
        gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
        edges = cv2.Canny(gray, 50, 150)
        edge_density = np.sum(edges > 0) / edges.size
        
        # Calculate color distribution
        hsv = cv2.cvtColor(frame, cv2.COLOR_RGB2HSV)
        color_variance = np.var(hsv.reshape(-1, 3), axis=0)
        
        # Brightness analysis
        brightness = np.mean(gray)
        brightness_variance = np.var(gray)
        
        # Scene type classification (simplified rules)
        if edge_density > 0.3 and brightness_variance > 2000:
            return SceneType.ACTION
        elif brightness > 150 and color_variance[1] < 1000:  # Bright and low saturation variance
            return SceneType.OUTDOOR
        elif brightness < 100 and brightness_variance < 1000:
            return SceneType.INDOOR
        elif edge_density < 0.1:
            return SceneType.STATIC
        else:
            return SceneType.DIALOGUE
    
    def _analyze_lighting_conditions(self, frame: np.ndarray) -> str:
        """Analyze lighting conditions in the frame."""
        
        gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
        
        # Calculate lighting metrics
        brightness = np.mean(gray)
        contrast = np.std(gray)
        
        # Analyze shadow and highlight distribution
        shadows = np.sum(gray < 64) / gray.size
        highlights = np.sum(gray > 192) / gray.size
        
        # Color temperature estimation
        r_avg = np.mean(frame[:, :, 0])
        b_avg = np.mean(frame[:, :, 2])
        warmth = (r_avg - b_avg) / 255.0
        
        # Classify lighting conditions
        if brightness < 80:
            return "low_light"
        elif brightness > 200:
            return "overexposed"
        elif highlights > 0.1 and shadows > 0.2:
            return "high_contrast"
        elif contrast < 30:
            return "flat_lighting"
        elif warmth > 0.1:
            return "warm_lighting"
        elif warmth < -0.1:
            return "cool_lighting"
        else:
            return "balanced_lighting"
    
    def _detect_camera_movement(self, frame: np.ndarray, frame_id: int) -> bool:
        """Detect camera movement (simplified placeholder)."""
        # In a real implementation, this would compare with previous frame
        # For now, return False as placeholder
        return False
    
    def _calculate_frame_sharpness(self, frame: np.ndarray) -> float:
        """Calculate frame sharpness score."""
        gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
        
        # Use Laplacian variance for sharpness
        laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
        
        # Normalize to 0-1 range
        sharpness_score = min(1.0, laplacian_var / 1000.0)
        
        return float(sharpness_score)
    
    def _estimate_frame_noise(self, frame: np.ndarray) -> float:
        """Estimate noise level in the frame."""
        gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
        
        # Use high-frequency components to estimate noise
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        noise = cv2.subtract(gray, blurred)
        noise_level = np.std(noise) / 255.0
        
        return float(noise_level)
    
    def _detect_motion_blur(self, frame: np.ndarray) -> float:
        """Detect motion blur in the frame."""
        gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
        
        # Use Sobel gradients to detect blur
        grad_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
        grad_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
        
        gradient_magnitude = np.sqrt(grad_x**2 + grad_y**2)
        blur_score = 1.0 - (np.mean(gradient_magnitude) / 255.0)
        
        return max(0.0, min(1.0, blur_score))
    
    def _extract_dominant_colors(self, frame: np.ndarray, k: int = 5) -> List[Tuple[int, int, int]]:
        """Extract dominant colors from the frame."""
        # Reshape frame to list of pixels
        pixels = frame.reshape(-1, 3)
        
        # Use k-means clustering
        from sklearn.cluster import KMeans
        kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
        kmeans.fit(pixels)
        
        # Get dominant colors
        colors = kmeans.cluster_centers_.astype(int)
        
        return [tuple(color) for color in colors]


class SceneSegmenter:
    """Intelligent video scene segmentation system."""
    
    def __init__(self):
        self.segmentation_params = {
            'color_change_threshold': 0.2,
            'lighting_change_threshold': 0.3,
            'min_scene_duration': 2.0,  # seconds
            'max_scene_duration': 300.0  # seconds
        }
        
        logger.info("SceneSegmenter initialized")
    
    def segment_scenes(self, frame_analyses: List[FrameAnalysis], fps: float = 30.0) -> List[SceneSegment]:
        """Segment video into coherent scenes based on frame analyses."""
        
        if not frame_analyses:
            return []
        
        scenes = []
        current_scene_start = 0
        reference_analysis = frame_analyses[0]
        
        for i, analysis in enumerate(frame_analyses[1:], 1):
            # Check if we should start a new scene
            should_segment = self._should_segment_at_frame(reference_analysis, analysis, i, fps)
            
            if should_segment:
                # Create scene segment
                scene = self._create_scene_segment(
                    frame_analyses[current_scene_start:i],
                    current_scene_start,
                    i - 1,
                    fps
                )
                scenes.append(scene)
                
                # Start new scene
                current_scene_start = i
                reference_analysis = analysis
        
        # Create final scene segment
        if current_scene_start < len(frame_analyses):
            scene = self._create_scene_segment(
                frame_analyses[current_scene_start:],
                current_scene_start,
                len(frame_analyses) - 1,
                fps
            )
            scenes.append(scene)
        
        return scenes
    
    def _should_segment_at_frame(self, reference: FrameAnalysis, current: FrameAnalysis, 
                               frame_index: int, fps: float) -> bool:
        """Determine if we should segment at this frame."""
        
        # Check minimum scene duration
        duration_since_start = (current.timestamp - reference.timestamp)
        if duration_since_start < self.segmentation_params['min_scene_duration']:
            return False
        
        # Check for lighting changes
        lighting_change = reference.lighting_conditions != current.lighting_conditions
        
        # Check for significant color changes
        color_change = self._calculate_color_change(reference.color_analysis, current.color_analysis)
        
        # Check for scene type changes
        scene_change = reference.scene_type != current.scene_type
        
        # Decision logic
        if (color_change > self.segmentation_params['color_change_threshold'] or
            lighting_change or
            scene_change):
            return True
        
        # Force segmentation for very long scenes
        if duration_since_start > self.segmentation_params['max_scene_duration']:
            return True
        
        return False
    
    def _calculate_color_change(self, ref_analysis: ColorAnalysis, curr_analysis: ColorAnalysis) -> float:
        """Calculate the magnitude of color change between two analyses."""
        
        # Compare key color metrics
        brightness_change = abs(ref_analysis.brightness - curr_analysis.brightness) / 255.0
        saturation_change = abs(ref_analysis.saturation - curr_analysis.saturation) / 255.0
        temp_change = abs(ref_analysis.color_temperature - curr_analysis.color_temperature) / 6500.0
        
        # Weighted average of changes
        color_change = (brightness_change * 0.4 + 
                       saturation_change * 0.3 + 
                       temp_change * 0.3)
        
        return color_change
    
    def _create_scene_segment(self, frames: List[FrameAnalysis], 
                            start_frame: int, end_frame: int, fps: float) -> SceneSegment:
        """Create a scene segment from frame analyses."""
        
        if not frames:
            raise ValueError("Cannot create scene segment from empty frame list")
        
        scene_id = f"scene_{start_frame:06d}_{end_frame:06d}"
        duration = (end_frame - start_frame + 1) / fps
        
        # Determine scene type (most common among frames)
        scene_types = [frame.scene_type for frame in frames if frame.scene_type]
        if scene_types:
            scene_type = max(set(scene_types), key=scene_types.count)
        else:
            scene_type = SceneType.DIALOGUE  # Default
        
        # Calculate reference frame (usually the first stable frame)
        reference_frame = self._select_reference_frame(frames)
        
        # Calculate average color analysis
        avg_analysis = self._calculate_average_analysis(frames)
        
        # Calculate consistency scores
        consistency_score = self._calculate_scene_consistency(frames)
        lighting_stability = self._calculate_lighting_stability(frames)
        
        # Generate correction strategy
        correction_strategy = self._determine_correction_strategy(frames, consistency_score)
        
        # Generate recommended adjustments
        recommended_adjustments = self._generate_scene_corrections(frames, avg_analysis)
        
        # Assess overall quality
        overall_quality = self._assess_scene_quality(frames, consistency_score)
        needs_correction = overall_quality < 0.7 or consistency_score < 0.6
        
        return SceneSegment(
            scene_id=scene_id,
            start_frame=start_frame,
            end_frame=end_frame,
            duration=duration,
            scene_type=scene_type,
            frames=frames,
            reference_frame=reference_frame,
            average_color_analysis=avg_analysis,
            color_consistency_score=consistency_score,
            lighting_stability=lighting_stability,
            correction_strategy=correction_strategy,
            recommended_adjustments=recommended_adjustments,
            overall_quality=overall_quality,
            needs_correction=needs_correction
        )
    
    def _select_reference_frame(self, frames: List[FrameAnalysis]) -> Optional[FrameAnalysis]:
        """Select the best reference frame for the scene."""
        
        if not frames:
            return None
        
        # Score frames based on quality metrics
        scored_frames = []
        
        for frame in frames:
            # Quality score based on sharpness, noise, and stability
            quality_score = (
                frame.sharpness * 0.4 +
                (1.0 - frame.noise_level) * 0.3 +
                (1.0 - frame.motion_blur) * 0.3
            )
            scored_frames.append((frame, quality_score))
        
        # Return frame with highest quality score
        best_frame, _ = max(scored_frames, key=lambda x: x[1])
        return best_frame
    
    def _calculate_average_analysis(self, frames: List[FrameAnalysis]) -> ColorAnalysis:
        """Calculate average color analysis across frames."""
        
        if not frames:
            raise ValueError("Cannot calculate average from empty frame list")
        
        # Extract color analyses
        analyses = [frame.color_analysis for frame in frames]
        
        # Calculate averages
        avg_brightness = np.mean([a.brightness for a in analyses])
        avg_contrast = np.mean([a.contrast for a in analyses])
        avg_saturation = np.mean([a.saturation for a in analyses])
        avg_exposure = np.mean([a.exposure for a in analyses])
        avg_temp = np.mean([a.color_temperature for a in analyses])
        
        # Use first frame's analysis as template and update averages
        base_analysis = analyses[0]
        
        return ColorAnalysis(
            dominant_colors=base_analysis.dominant_colors,
            color_histogram=base_analysis.color_histogram,
            color_temperature=avg_temp,
            color_balance=base_analysis.color_balance,
            brightness=avg_brightness,
            contrast=avg_contrast,
            saturation=avg_saturation,
            exposure=avg_exposure,
            shadows=base_analysis.shadows,
            highlights=base_analysis.highlights,
            color_space=base_analysis.color_space,
            gamut_coverage=base_analysis.gamut_coverage,
            out_of_gamut_pixels=base_analysis.out_of_gamut_pixels,
            detected_style=base_analysis.detected_style,
            mood_scores=base_analysis.mood_scores,
            noise_level=np.mean([a.noise_level for a in analyses]),
            sharpness=np.mean([frame.sharpness for frame in frames]),
            color_cast=base_analysis.color_cast,
            white_balance_accuracy=base_analysis.white_balance_accuracy,
            analysis_timestamp=datetime.now(),
            confidence_score=base_analysis.confidence_score
        )
    
    def _calculate_scene_consistency(self, frames: List[FrameAnalysis]) -> float:
        """Calculate color consistency score for the scene."""
        
        if len(frames) < 2:
            return 1.0
        
        # Calculate frame-to-frame variations
        variations = []
        
        for i in range(1, len(frames)):
            prev_frame = frames[i-1]
            curr_frame = frames[i]
            
            # Calculate color distance
            brightness_var = abs(curr_frame.color_analysis.brightness - prev_frame.color_analysis.brightness) / 255.0
            saturation_var = abs(curr_frame.color_analysis.saturation - prev_frame.color_analysis.saturation) / 255.0
            temp_var = abs(curr_frame.color_temperature - prev_frame.color_temperature) / 6500.0
            
            # Combined variation
            total_var = (brightness_var + saturation_var + temp_var) / 3.0
            variations.append(total_var)
        
        # Consistency is inverse of average variation
        avg_variation = np.mean(variations)
        consistency_score = max(0.0, 1.0 - (avg_variation * 5.0))  # Scale factor
        
        return consistency_score
    
    def _calculate_lighting_stability(self, frames: List[FrameAnalysis]) -> float:
        """Calculate lighting stability across the scene."""
        
        if len(frames) < 2:
            return 1.0
        
        # Count lighting condition changes
        changes = 0
        for i in range(1, len(frames)):
            if frames[i].lighting_conditions != frames[i-1].lighting_conditions:
                changes += 1
        
        # Stability is inverse of change rate
        change_rate = changes / len(frames)
        stability = max(0.0, 1.0 - change_rate)
        
        return stability
    
    def _determine_correction_strategy(self, frames: List[FrameAnalysis], consistency_score: float) -> str:
        """Determine the best correction strategy for the scene."""
        
        if consistency_score > 0.8:
            return "minimal_adjustment"
        elif consistency_score > 0.6:
            return "gradual_smoothing"
        elif len(frames) < 30:  # Short scene
            return "reference_matching"
        else:
            return "temporal_stabilization"
    
    def _generate_scene_corrections(self, frames: List[FrameAnalysis], 
                                  avg_analysis: ColorAnalysis) -> List[ColorCorrection]:
        """Generate color corrections for scene consistency."""
        
        corrections = []
        
        # If scene is already consistent, minimal corrections needed
        consistency = self._calculate_scene_consistency(frames)
        if consistency > 0.8:
            return corrections
        
        # Generate correction based on average deviation
        brightness_dev = self._calculate_brightness_deviation(frames)
        if abs(brightness_dev) > 20:  # Significant brightness variation
            correction = ColorCorrection(
                exposure_adjustment=0.0,
                brightness_adjustment=-brightness_dev / 2.55,  # Scale to -100/+100
                contrast_adjustment=0.0,
                highlights_adjustment=0.0,
                shadows_adjustment=0.0,
                temperature_adjustment=0.0,
                tint_adjustment=0.0,
                saturation_adjustment=0.0,
                vibrance_adjustment=0.0,
                red_adjustment=0.0,
                green_adjustment=0.0,
                blue_adjustment=0.0,
                gamma_adjustment=1.0,
                lift_adjustment=(0.0, 0.0, 0.0),
                gain_adjustment=(1.0, 1.0, 1.0),
                lut_file=None,
                lut_strength=0.0,
                correction_reason=f"Brightness consistency correction",
                confidence_score=0.8
            )
            corrections.append(correction)
        
        return corrections
    
    def _calculate_brightness_deviation(self, frames: List[FrameAnalysis]) -> float:
        """Calculate brightness deviation across frames."""
        brightness_values = [frame.color_analysis.brightness for frame in frames]
        return float(np.std(brightness_values))
    
    def _assess_scene_quality(self, frames: List[FrameAnalysis], consistency_score: float) -> float:
        """Assess overall scene quality."""
        
        # Average frame quality metrics
        avg_sharpness = np.mean([frame.sharpness for frame in frames])
        avg_noise = np.mean([frame.noise_level for frame in frames])
        avg_motion_blur = np.mean([frame.motion_blur for frame in frames])
        
        # Technical quality score
        technical_quality = (
            avg_sharpness * 0.4 +
            (1.0 - avg_noise) * 0.3 +
            (1.0 - avg_motion_blur) * 0.3
        )
        
        # Overall quality combines technical and consistency
        overall_quality = (technical_quality * 0.6 + consistency_score * 0.4)
        
        return overall_quality


class ConsistencyMatcher:
    """Main consistency matching and correction system."""
    
    def __init__(self, lut_database: Optional[LUTDatabase] = None):
        self.frame_analyzer = FrameAnalyzer()
        self.scene_segmenter = SceneSegmenter()
        self.color_corrector = ProfessionalColorCorrector()
        self.lut_database = lut_database
        
        # Processing parameters
        self.consistency_params = {
            'target_consistency': ConsistencyLevel.MODERATE,
            'temporal_window': 5,  # frames
            'smoothing_factor': 0.5
        }
        
        logger.info("ConsistencyMatcher initialized")
    
    def analyze_video_consistency(self, frames: List[np.ndarray], fps: float = 30.0,
                                video_id: str = "unknown") -> ConsistencyReport:
        """Analyze color consistency across video frames."""
        
        start_time = datetime.now()
        
        # Analyze individual frames
        logger.info(f"Analyzing {len(frames)} frames...")
        frame_analyses = []
        
        for i, frame in enumerate(frames):
            timestamp = i / fps
            analysis = self.frame_analyzer.analyze_frame(frame, i, timestamp)
            frame_analyses.append(analysis)
        
        # Segment into scenes
        logger.info("Segmenting video into scenes...")
        scenes = self.scene_segmenter.segment_scenes(frame_analyses, fps)
        
        # Calculate consistency scores
        logger.info("Calculating consistency metrics...")
        consistency_metrics = self._calculate_global_consistency(frame_analyses, scenes)
        
        # Identify problem areas
        inconsistent_segments = self._identify_inconsistent_segments(scenes)
        priority_areas = self._prioritize_corrections(inconsistent_segments)
        
        # Generate global corrections
        global_corrections = self._generate_global_corrections(frame_analyses)
        
        # Generate scene-specific corrections
        scene_corrections = {}
        for scene in scenes:
            if scene.needs_correction:
                scene_corrections[scene.scene_id] = scene.recommended_adjustments
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return ConsistencyReport(
            video_id=video_id,
            total_frames=len(frames),
            total_duration=len(frames) / fps,
            scenes=scenes,
            scene_count=len(scenes),
            overall_consistency_score=consistency_metrics['overall'],
            temporal_stability=consistency_metrics['temporal'],
            color_coherence_score=consistency_metrics['color_coherence'],
            inconsistent_segments=inconsistent_segments,
            correction_priority_areas=priority_areas,
            global_corrections=global_corrections,
            scene_specific_corrections=scene_corrections,
            analysis_time=processing_time,
            processing_method="full_analysis",
            confidence_score=consistency_metrics['confidence']
        )
    
    def _calculate_global_consistency(self, frame_analyses: List[FrameAnalysis], 
                                    scenes: List[SceneSegment]) -> Dict[str, float]:
        """Calculate global consistency metrics."""
        
        # Overall consistency (average of scene consistencies)
        scene_consistencies = [scene.color_consistency_score for scene in scenes]
        overall_consistency = np.mean(scene_consistencies) if scene_consistencies else 0.0
        
        # Temporal stability (frame-to-frame changes)
        temporal_stability = self._calculate_temporal_stability(frame_analyses)
        
        # Color coherence (global color distribution consistency)
        color_coherence = self._calculate_color_coherence(frame_analyses)
        
        # Confidence based on analysis quality
        avg_confidence = np.mean([frame.color_analysis.confidence_score for frame in frame_analyses])
        
        return {
            'overall': overall_consistency,
            'temporal': temporal_stability,
            'color_coherence': color_coherence,
            'confidence': avg_confidence
        }
    
    def _calculate_temporal_stability(self, frame_analyses: List[FrameAnalysis]) -> float:
        """Calculate temporal stability across all frames."""
        
        if len(frame_analyses) < 2:
            return 1.0
        
        stability_scores = []
        
        for i in range(1, len(frame_analyses)):
            prev = frame_analyses[i-1]
            curr = frame_analyses[i]
            
            # Calculate stability based on color changes
            brightness_change = abs(curr.color_analysis.brightness - prev.color_analysis.brightness)
            temp_change = abs(curr.color_temperature - prev.color_temperature)
            
            # Normalize changes
            brightness_stability = max(0.0, 1.0 - (brightness_change / 128.0))
            temp_stability = max(0.0, 1.0 - (temp_change / 3000.0))
            
            frame_stability = (brightness_stability + temp_stability) / 2.0
            stability_scores.append(frame_stability)
        
        return np.mean(stability_scores)
    
    def _calculate_color_coherence(self, frame_analyses: List[FrameAnalysis]) -> float:
        """Calculate color coherence across the entire video."""
        
        # Extract all dominant colors
        all_dominant_colors = []
        for frame in frame_analyses:
            all_dominant_colors.extend(frame.dominant_colors)
        
        if not all_dominant_colors:
            return 0.5
        
        # Calculate color distribution coherence
        # This is a simplified metric - in practice, would use more sophisticated analysis
        color_array = np.array(all_dominant_colors)
        color_std = np.std(color_array, axis=0)
        
        # Coherence is inverse of color variation
        coherence = 1.0 - (np.mean(color_std) / 255.0)
        
        return max(0.0, min(1.0, coherence))
    
    def _identify_inconsistent_segments(self, scenes: List[SceneSegment]) -> List[Tuple[int, int, str]]:
        """Identify video segments that need consistency correction."""
        
        inconsistent_segments = []
        
        for scene in scenes:
            if scene.color_consistency_score < 0.6:
                reason = f"Low consistency score: {scene.color_consistency_score:.2f}"
                inconsistent_segments.append((scene.start_frame, scene.end_frame, reason))
            
            if scene.lighting_stability < 0.5:
                reason = f"Unstable lighting: {scene.lighting_stability:.2f}"
                inconsistent_segments.append((scene.start_frame, scene.end_frame, reason))
        
        return inconsistent_segments
    
    def _prioritize_corrections(self, inconsistent_segments: List[Tuple[int, int, str]]) -> List[Tuple[int, int, float]]:
        """Prioritize correction areas by severity."""
        
        priority_areas = []
        
        for start, end, reason in inconsistent_segments:
            # Calculate severity based on reason
            if "Low consistency" in reason:
                score = float(reason.split(": ")[1])
                severity = 1.0 - score  # Lower score = higher severity
            elif "Unstable lighting" in reason:
                score = float(reason.split(": ")[1])
                severity = (1.0 - score) * 0.8  # Slightly lower priority
            else:
                severity = 0.5  # Default severity
            
            priority_areas.append((start, end, severity))
        
        # Sort by severity (highest first)
        priority_areas.sort(key=lambda x: x[2], reverse=True)
        
        return priority_areas
    
    def _generate_global_corrections(self, frame_analyses: List[FrameAnalysis]) -> List[ColorCorrection]:
        """Generate global color corrections for the entire video."""
        
        corrections = []
        
        # Calculate global statistics
        all_brightness = [frame.color_analysis.brightness for frame in frame_analyses]
        all_temperatures = [frame.color_temperature for frame in frame_analyses]
        
        # Check for global brightness drift
        brightness_trend = self._calculate_trend(all_brightness)
        if abs(brightness_trend) > 0.5:  # Significant trend
            correction = ColorCorrection(
                exposure_adjustment=0.0,
                brightness_adjustment=-brightness_trend / 2.55,
                contrast_adjustment=0.0,
                highlights_adjustment=0.0,
                shadows_adjustment=0.0,
                temperature_adjustment=0.0,
                tint_adjustment=0.0,
                saturation_adjustment=0.0,
                vibrance_adjustment=0.0,
                red_adjustment=0.0,
                green_adjustment=0.0,
                blue_adjustment=0.0,
                gamma_adjustment=1.0,
                lift_adjustment=(0.0, 0.0, 0.0),
                gain_adjustment=(1.0, 1.0, 1.0),
                lut_file=None,
                lut_strength=0.0,
                correction_reason=f"Global brightness drift correction: {brightness_trend:.1f}",
                confidence_score=0.7
            )
            corrections.append(correction)
        
        # Check for global color temperature drift
        temp_trend = self._calculate_trend(all_temperatures)
        if abs(temp_trend) > 200:  # Significant temperature drift
            correction = ColorCorrection(
                exposure_adjustment=0.0,
                brightness_adjustment=0.0,
                contrast_adjustment=0.0,
                highlights_adjustment=0.0,
                shadows_adjustment=0.0,
                temperature_adjustment=-temp_trend,
                tint_adjustment=0.0,
                saturation_adjustment=0.0,
                vibrance_adjustment=0.0,
                red_adjustment=0.0,
                green_adjustment=0.0,
                blue_adjustment=0.0,
                gamma_adjustment=1.0,
                lift_adjustment=(0.0, 0.0, 0.0),
                gain_adjustment=(1.0, 1.0, 1.0),
                lut_file=None,
                lut_strength=0.0,
                correction_reason=f"Global color temperature drift correction: {temp_trend:.0f}K",
                confidence_score=0.7
            )
            corrections.append(correction)
        
        return corrections
    
    def _calculate_trend(self, values: List[float]) -> float:
        """Calculate linear trend in a series of values."""
        if len(values) < 2:
            return 0.0
        
        x = np.arange(len(values))
        y = np.array(values)
        
        # Simple linear regression
        slope = np.corrcoef(x, y)[0, 1] * (np.std(y) / np.std(x))
        
        return slope
    
    def apply_consistency_corrections(self, frames: List[np.ndarray], 
                                    report: ConsistencyReport,
                                    target_level: ConsistencyLevel = ConsistencyLevel.MODERATE) -> List[np.ndarray]:
        """Apply consistency corrections to video frames."""
        
        corrected_frames = []
        
        # Apply global corrections to all frames
        for i, frame in enumerate(frames):
            corrected_frame = frame.copy()
            
            # Apply global corrections
            for correction in report.global_corrections:
                corrected_frame = self.color_corrector.apply_correction(corrected_frame, correction)
            
            # Apply scene-specific corrections
            for scene in report.scenes:
                if scene.start_frame <= i <= scene.end_frame:
                    if scene.scene_id in report.scene_specific_corrections:
                        for correction in report.scene_specific_corrections[scene.scene_id]:
                            corrected_frame = self.color_corrector.apply_correction(corrected_frame, correction)
                    break
            
            corrected_frames.append(corrected_frame)
        
        return corrected_frames


# Global instances
global_consistency_matcher = ConsistencyMatcher()