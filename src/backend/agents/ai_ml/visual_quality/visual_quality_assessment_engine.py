"""
Visual Quality Assessment Engine
===============================

Comprehensive video quality assessment system analyzing technical quality,
aesthetic appeal, composition, and visual engagement factors for viral
content optimization.

Features:
- Technical quality metrics (sharpness, exposure, color balance)
- Aesthetic quality assessment (composition, visual appeal)
- Content quality analysis (engagement factors, visual interest)
- Frame-by-frame quality tracking
- Quality improvement recommendations
- Platform-specific quality optimization
- Visual defect detection and correction suggestions
"""

import cv2
import numpy as np
import torch
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, field
from datetime import datetime
import logging
from pathlib import Path
from collections import defaultdict
import math

from ..core.base_ai_system import BaseAISystem

logger = logging.getLogger(__name__)

@dataclass
class TechnicalQualityMetrics:
    """Technical video quality metrics"""
    sharpness_score: float  # 0-1, based on edge detection
    exposure_score: float   # 0-1, based on histogram analysis
    color_balance_score: float  # 0-1, based on color distribution
    noise_level: float      # 0-1, 0 = no noise, 1 = very noisy
    contrast_score: float   # 0-1, based on dynamic range
    saturation_score: float # 0-1, color saturation analysis
    brightness_consistency: float  # 0-1, consistency across frames
    
@dataclass
class AestheticQualityMetrics:
    """Aesthetic and compositional quality metrics"""
    composition_score: float     # Rule of thirds, golden ratio, etc.
    visual_balance_score: float  # Visual weight distribution
    color_harmony_score: float   # Color scheme analysis
    depth_score: float          # Depth perception and layering
    visual_interest_score: float # Visual complexity and interest
    symmetry_score: float       # Symmetry and balance
    leading_lines_score: float  # Use of leading lines
    
@dataclass
class ContentQualityMetrics:
    """Content-based quality metrics"""
    subject_clarity_score: float    # Clear main subject
    motion_quality_score: float     # Camera movement quality
    stability_score: float          # Camera stability
    framing_quality_score: float    # Subject framing
    lighting_quality_score: float   # Lighting setup quality
    background_quality_score: float # Background appropriateness
    overall_engagement_score: float # Predicted viewer engagement
    
@dataclass
class FrameQualityAssessment:
    """Quality assessment for a single frame"""
    frame_number: int
    timestamp: float
    technical_quality: TechnicalQualityMetrics
    aesthetic_quality: AestheticQualityMetrics
    content_quality: ContentQualityMetrics
    overall_score: float
    quality_issues: List[str]
    
@dataclass
class QualityDefect:
    """Identified quality defect"""
    defect_type: str  # 'blur', 'overexposure', 'underexposure', 'noise', 'color_cast'
    severity: float   # 0-1, severity of the defect
    start_time: float
    end_time: float
    affected_region: Optional[Tuple[int, int, int, int]]  # (x1, y1, x2, y2)
    correction_suggestion: str
    
@dataclass
class QualityRecommendation:
    """Quality improvement recommendation"""
    category: str     # 'technical', 'aesthetic', 'content'
    priority: str     # 'high', 'medium', 'low'
    issue: str
    recommendation: str
    expected_improvement: float  # 0-1, expected score improvement
    
@dataclass
class VisualQualityAssessmentResult:
    """Complete visual quality assessment result"""
    video_id: str
    overall_quality_score: float
    frame_assessments: List[FrameQualityAssessment]
    average_technical_quality: TechnicalQualityMetrics
    average_aesthetic_quality: AestheticQualityMetrics
    average_content_quality: ContentQualityMetrics
    quality_defects: List[QualityDefect]
    recommendations: List[QualityRecommendation]
    platform_suitability: Dict[str, float]
    viral_visual_factors: List[str]
    processing_time: float

class VisualQualityAssessmentEngine(BaseAISystem):
    """Advanced visual quality assessment system"""
    
    # Platform quality requirements
    PLATFORM_REQUIREMENTS = {
        'tiktok': {
            'min_resolution': (720, 1280),  # 720p vertical
            'aspect_ratio': (9, 16),
            'min_sharpness': 0.6,
            'min_brightness': 0.4,
            'max_noise': 0.3
        },
        'instagram': {
            'min_resolution': (720, 720),   # 720p square or vertical
            'aspect_ratio': [(1, 1), (9, 16)],
            'min_sharpness': 0.7,
            'min_brightness': 0.5,
            'max_noise': 0.2
        },
        'youtube': {
            'min_resolution': (1080, 1920),  # 1080p
            'aspect_ratio': (16, 9),
            'min_sharpness': 0.8,
            'min_brightness': 0.4,
            'max_noise': 0.15
        }
    }
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.config = config or {}
        
        # Assessment parameters
        self.sample_interval = self.config.get('sample_interval', 30)  # frames
        self.quality_threshold = self.config.get('quality_threshold', 0.5)
        self.enable_detailed_analysis = self.config.get('enable_detailed_analysis', True)
        
        # Initialize quality assessment components
        self._initialize_quality_detectors()
        
    def _initialize_quality_detectors(self):
        """Initialize quality detection components"""
        # Edge detection kernel for sharpness
        self.sharpness_kernel = np.array([[-1, -1, -1], [-1, 8, -1], [-1, -1, -1]])
        
        # Sobel kernels for edge detection
        self.sobel_x = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]])
        self.sobel_y = np.array([[-1, -2, -1], [0, 0, 0], [1, 2, 1]])
        
    def assess_video_quality(self, video_path: str) -> VisualQualityAssessmentResult:
        """
        Comprehensive visual quality assessment of video
        
        Args:
            video_path: Path to video file
            
        Returns:
            Complete visual quality assessment result
        """
        start_time = datetime.now()
        video_id = Path(video_path).stem
        
        try:
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                raise ValueError(f"Cannot open video: {video_path}")
                
            fps = cap.get(cv2.CAP_PROP_FPS)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            
            logger.info(f"Assessing video quality: {video_id} - {width}x{height}, {total_frames} frames")
            
            frame_assessments = []
            technical_metrics = []
            aesthetic_metrics = []
            content_metrics = []
            quality_defects = []
            
            frame_number = 0
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                    
                # Sample frames for assessment
                if frame_number % self.sample_interval == 0:
                    timestamp = frame_number / fps
                    
                    # Assess frame quality
                    frame_assessment = self._assess_frame_quality(frame, frame_number, timestamp)
                    frame_assessments.append(frame_assessment)
                    
                    technical_metrics.append(frame_assessment.technical_quality)
                    aesthetic_metrics.append(frame_assessment.aesthetic_quality)
                    content_metrics.append(frame_assessment.content_quality)
                    
                    # Detect quality defects
                    frame_defects = self._detect_quality_defects(frame, timestamp)
                    quality_defects.extend(frame_defects)
                    
                frame_number += 1
                
            cap.release()
            
            # Calculate averages
            avg_technical = self._average_technical_metrics(technical_metrics)
            avg_aesthetic = self._average_aesthetic_metrics(aesthetic_metrics)
            avg_content = self._average_content_metrics(content_metrics)
            
            # Calculate overall quality score
            overall_score = self._calculate_overall_quality_score(
                avg_technical, avg_aesthetic, avg_content
            )
            
            # Generate recommendations
            recommendations = self._generate_quality_recommendations(
                avg_technical, avg_aesthetic, avg_content, quality_defects
            )
            
            # Assess platform suitability
            platform_suitability = self._assess_platform_suitability(
                (width, height), avg_technical, avg_aesthetic, avg_content
            )
            
            # Identify viral visual factors
            viral_factors = self._identify_viral_visual_factors(
                avg_technical, avg_aesthetic, avg_content, frame_assessments
            )
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            result = VisualQualityAssessmentResult(
                video_id=video_id,
                overall_quality_score=overall_score,
                frame_assessments=frame_assessments,
                average_technical_quality=avg_technical,
                average_aesthetic_quality=avg_aesthetic,
                average_content_quality=avg_content,
                quality_defects=quality_defects,
                recommendations=recommendations,
                platform_suitability=platform_suitability,
                viral_visual_factors=viral_factors,
                processing_time=processing_time
            )
            
            logger.info(f"Quality assessment complete: {overall_score:.2f} overall score")
            return result
            
        except Exception as e:
            logger.error(f"Error in quality assessment: {e}")
            return self._create_empty_result(video_id, (datetime.now() - start_time).total_seconds())
    
    def _assess_frame_quality(self, frame: np.ndarray, frame_number: int, timestamp: float) -> FrameQualityAssessment:
        """Assess quality of a single frame"""
        # Technical quality assessment
        technical_quality = self._assess_technical_quality(frame)
        
        # Aesthetic quality assessment
        aesthetic_quality = self._assess_aesthetic_quality(frame)
        
        # Content quality assessment
        content_quality = self._assess_content_quality(frame)
        
        # Calculate overall frame score
        overall_score = (
            technical_quality.sharpness_score * 0.2 +
            technical_quality.exposure_score * 0.15 +
            technical_quality.color_balance_score * 0.1 +
            aesthetic_quality.composition_score * 0.2 +
            aesthetic_quality.visual_interest_score * 0.15 +
            content_quality.subject_clarity_score * 0.2
        )
        
        # Identify quality issues
        quality_issues = []
        if technical_quality.sharpness_score < 0.5:
            quality_issues.append("low_sharpness")
        if technical_quality.exposure_score < 0.4:
            quality_issues.append("poor_exposure")
        if technical_quality.noise_level > 0.6:
            quality_issues.append("high_noise")
        if aesthetic_quality.composition_score < 0.4:
            quality_issues.append("poor_composition")
        
        return FrameQualityAssessment(
            frame_number=frame_number,
            timestamp=timestamp,
            technical_quality=technical_quality,
            aesthetic_quality=aesthetic_quality,
            content_quality=content_quality,
            overall_score=overall_score,
            quality_issues=quality_issues
        )
    
    def _assess_technical_quality(self, frame: np.ndarray) -> TechnicalQualityMetrics:
        """Assess technical quality metrics"""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Sharpness assessment using Laplacian variance
        laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
        sharpness_score = min(1.0, laplacian_var / 1000.0)  # Normalize
        
        # Exposure assessment using histogram
        hist = cv2.calcHist([gray], [0], None, [256], [0, 256])
        
        # Check for proper exposure (avoid pure black/white peaks)
        underexposed = np.sum(hist[:20]) / np.sum(hist)  # Bottom 8% of histogram
        overexposed = np.sum(hist[236:]) / np.sum(hist)   # Top 8% of histogram
        exposure_score = max(0.0, 1.0 - (underexposed + overexposed) * 2)
        
        # Color balance assessment
        b, g, r = cv2.split(frame)
        color_means = [np.mean(b), np.mean(g), np.mean(r)]
        color_balance_score = 1.0 - (np.std(color_means) / np.mean(color_means) if np.mean(color_means) > 0 else 1.0)
        
        # Noise assessment using local standard deviation
        noise_kernel = np.ones((3, 3)) / 9
        smoothed = cv2.filter2D(gray.astype(np.float32), -1, noise_kernel)
        noise_map = np.abs(gray.astype(np.float32) - smoothed)
        noise_level = np.mean(noise_map) / 255.0
        
        # Contrast assessment
        contrast_score = np.std(gray) / 255.0
        
        # Saturation assessment
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        saturation_score = np.mean(hsv[:, :, 1]) / 255.0
        
        # Brightness consistency (simplified)
        brightness_consistency = 1.0 - (np.std(gray) / np.mean(gray) if np.mean(gray) > 0 else 0)
        brightness_consistency = max(0.0, min(1.0, brightness_consistency))
        
        return TechnicalQualityMetrics(
            sharpness_score=sharpness_score,
            exposure_score=exposure_score,
            color_balance_score=color_balance_score,
            noise_level=noise_level,
            contrast_score=contrast_score,
            saturation_score=saturation_score,
            brightness_consistency=brightness_consistency
        )
    
    def _assess_aesthetic_quality(self, frame: np.ndarray) -> AestheticQualityMetrics:
        """Assess aesthetic and compositional quality"""
        h, w = frame.shape[:2]
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Rule of thirds composition score
        composition_score = self._assess_rule_of_thirds(gray)
        
        # Visual balance assessment
        visual_balance_score = self._assess_visual_balance(gray)
        
        # Color harmony assessment
        color_harmony_score = self._assess_color_harmony(frame)
        
        # Depth score (based on edge gradients)
        edges = cv2.Canny(gray, 50, 150)
        depth_score = min(1.0, np.sum(edges) / (h * w * 255) * 10)  # Normalize
        
        # Visual interest score (complexity)
        visual_interest_score = self._assess_visual_interest(gray)
        
        # Symmetry score
        symmetry_score = self._assess_symmetry(gray)
        
        # Leading lines score (simplified)
        leading_lines_score = self._assess_leading_lines(edges)
        
        return AestheticQualityMetrics(
            composition_score=composition_score,
            visual_balance_score=visual_balance_score,
            color_harmony_score=color_harmony_score,
            depth_score=depth_score,
            visual_interest_score=visual_interest_score,
            symmetry_score=symmetry_score,
            leading_lines_score=leading_lines_score
        )
    
    def _assess_content_quality(self, frame: np.ndarray) -> ContentQualityMetrics:
        """Assess content-based quality metrics"""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        h, w = frame.shape[:2]
        
        # Subject clarity (central region focus)
        center_region = gray[h//4:3*h//4, w//4:3*w//4]
        edge_region = np.concatenate([
            gray[:h//4, :].flatten(),
            gray[3*h//4:, :].flatten(),
            gray[:, :w//4].flatten(),
            gray[:, 3*w//4:].flatten()
        ])
        
        center_sharpness = cv2.Laplacian(center_region, cv2.CV_64F).var()
        edge_sharpness = cv2.Laplacian(edge_region.reshape(-1, 1), cv2.CV_64F).var()
        subject_clarity_score = min(1.0, center_sharpness / (edge_sharpness + 1))
        
        # Motion quality (simplified - would need multiple frames)
        motion_quality_score = 0.7  # Default assumption
        
        # Stability score (simplified - would need multiple frames)
        stability_score = 0.8  # Default assumption
        
        # Framing quality (based on edge distribution)
        framing_quality_score = self._assess_framing_quality(gray)
        
        # Lighting quality
        lighting_quality_score = self._assess_lighting_quality(gray)
        
        # Background quality
        background_quality_score = self._assess_background_quality(gray)
        
        # Overall engagement score
        overall_engagement_score = (
            subject_clarity_score * 0.3 +
            framing_quality_score * 0.2 +
            lighting_quality_score * 0.2 +
            background_quality_score * 0.15 +
            motion_quality_score * 0.15
        )
        
        return ContentQualityMetrics(
            subject_clarity_score=subject_clarity_score,
            motion_quality_score=motion_quality_score,
            stability_score=stability_score,
            framing_quality_score=framing_quality_score,
            lighting_quality_score=lighting_quality_score,
            background_quality_score=background_quality_score,
            overall_engagement_score=overall_engagement_score
        )
    
    def _assess_rule_of_thirds(self, gray: np.ndarray) -> float:
        """Assess adherence to rule of thirds"""
        h, w = gray.shape
        
        # Define rule of thirds lines
        third_h, third_w = h // 3, w // 3
        
        # Calculate edge strength at rule of thirds intersections
        intersections = [
            (third_h, third_w), (third_h, 2 * third_w),
            (2 * third_h, third_w), (2 * third_h, 2 * third_w)
        ]
        
        edges = cv2.Canny(gray, 50, 150)
        
        intersection_scores = []
        for y, x in intersections:
            if 0 <= y < h and 0 <= x < w:
                # Check 5x5 region around intersection
                region = edges[max(0, y-2):min(h, y+3), max(0, x-2):min(w, x+3)]
                score = np.sum(region) / (25 * 255)  # Normalize
                intersection_scores.append(score)
        
        return np.mean(intersection_scores) if intersection_scores else 0.5
    
    def _assess_visual_balance(self, gray: np.ndarray) -> float:
        """Assess visual balance of the frame"""
        h, w = gray.shape
        
        # Calculate visual weight (based on brightness and contrast)
        weights = gray.astype(np.float32) / 255.0
        
        # Calculate center of mass
        y_coords, x_coords = np.meshgrid(np.arange(h), np.arange(w), indexing='ij')
        
        total_weight = np.sum(weights)
        if total_weight == 0:
            return 0.5
        
        center_of_mass_y = np.sum(y_coords * weights) / total_weight
        center_of_mass_x = np.sum(x_coords * weights) / total_weight
        
        # Distance from frame center
        frame_center_y, frame_center_x = h / 2, w / 2
        distance = np.sqrt((center_of_mass_y - frame_center_y)**2 + (center_of_mass_x - frame_center_x)**2)
        
        # Normalize distance (closer to center is better balance)
        max_distance = np.sqrt((h/2)**2 + (w/2)**2)
        balance_score = 1.0 - (distance / max_distance)
        
        return max(0.0, min(1.0, balance_score))
    
    def _assess_color_harmony(self, frame: np.ndarray) -> float:
        """Assess color harmony in the frame"""
        # Convert to HSV for color analysis
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        hue_channel = hsv[:, :, 0]
        
        # Calculate hue distribution
        hue_hist = cv2.calcHist([hue_channel], [0], None, [180], [0, 180])
        hue_hist = hue_hist.flatten() / np.sum(hue_hist)
        
        # Find dominant hues
        dominant_hues = np.argsort(hue_hist)[-3:]  # Top 3 hues
        
        # Check for complementary/analogous color schemes
        harmony_score = 0.5  # Default
        
        if len(dominant_hues) >= 2:
            hue_diff = abs(dominant_hues[0] - dominant_hues[1])
            
            # Complementary colors (opposite hues)
            if 80 <= hue_diff <= 100:
                harmony_score = 0.8
            # Analogous colors (adjacent hues)
            elif hue_diff <= 30:
                harmony_score = 0.7
            # Triadic colors
            elif len(dominant_hues) >= 3:
                diffs = [abs(dominant_hues[i] - dominant_hues[(i+1)%3]) for i in range(3)]
                if all(50 <= diff <= 70 for diff in diffs):
                    harmony_score = 0.9
        
        return harmony_score
    
    def _assess_visual_interest(self, gray: np.ndarray) -> float:
        """Assess visual interest and complexity"""
        # Edge density
        edges = cv2.Canny(gray, 50, 150)
        edge_density = np.sum(edges) / (gray.shape[0] * gray.shape[1] * 255)
        
        # Texture analysis using local binary patterns (simplified)
        texture_score = np.std(gray) / 255.0
        
        # Combine edge density and texture
        visual_interest = (edge_density * 0.6 + texture_score * 0.4)
        
        # Normalize to reasonable range
        return min(1.0, visual_interest * 5)  # Scale factor
    
    def _assess_symmetry(self, gray: np.ndarray) -> float:
        """Assess symmetry in the frame"""
        h, w = gray.shape
        
        # Vertical symmetry
        left_half = gray[:, :w//2]
        right_half = cv2.flip(gray[:, w//2:], 1)
        
        # Resize to match dimensions
        min_width = min(left_half.shape[1], right_half.shape[1])
        left_half = left_half[:, :min_width]
        right_half = right_half[:, :min_width]
        
        # Calculate symmetry score
        diff = np.abs(left_half.astype(np.float32) - right_half.astype(np.float32))
        symmetry_score = 1.0 - (np.mean(diff) / 255.0)
        
        return max(0.0, min(1.0, symmetry_score))
    
    def _assess_leading_lines(self, edges: np.ndarray) -> float:
        """Assess presence of leading lines"""
        # Use Hough line transform to detect lines
        lines = cv2.HoughLines(edges, 1, np.pi/180, threshold=50)
        
        if lines is None:
            return 0.3
        
        # Score based on number and strength of lines
        line_score = min(1.0, len(lines) / 20.0)  # Normalize to 20 lines max
        
        return line_score
    
    def _assess_framing_quality(self, gray: np.ndarray) -> float:
        """Assess quality of subject framing"""
        h, w = gray.shape
        
        # Check if there's a clear subject in the center region
        center_region = gray[h//4:3*h//4, w//4:3*w//4]
        border_regions = [
            gray[:h//4, :],      # Top
            gray[3*h//4:, :],    # Bottom
            gray[:, :w//4],      # Left  
            gray[:, 3*w//4:]     # Right
        ]
        
        center_variance = np.var(center_region)
        border_variance = np.mean([np.var(region) for region in border_regions if region.size > 0])
        
        # Good framing has higher variance in center (subject) than borders
        if border_variance > 0:
            framing_score = min(1.0, center_variance / border_variance)
        else:
            framing_score = 0.5
        
        return framing_score
    
    def _assess_lighting_quality(self, gray: np.ndarray) -> float:
        """Assess lighting quality"""
        # Even lighting should have moderate, well-distributed brightness
        mean_brightness = np.mean(gray) / 255.0
        brightness_std = np.std(gray) / 255.0
        
        # Optimal brightness around 0.4-0.7
        brightness_score = 1.0 - abs(mean_brightness - 0.55) / 0.55
        
        # Good lighting has moderate contrast (not too flat, not too harsh)
        contrast_score = 1.0 - abs(brightness_std - 0.2) / 0.2
        
        lighting_score = (brightness_score * 0.6 + contrast_score * 0.4)
        return max(0.0, min(1.0, lighting_score))
    
    def _assess_background_quality(self, gray: np.ndarray) -> float:
        """Assess background quality (should not be distracting)"""
        h, w = gray.shape
        
        # Background is typically the border regions
        background_mask = np.ones((h, w), dtype=bool)
        background_mask[h//4:3*h//4, w//4:3*w//4] = False  # Exclude center
        
        background_pixels = gray[background_mask]
        
        if len(background_pixels) == 0:
            return 0.5
        
        # Good background is relatively uniform (low variance)
        background_variance = np.var(background_pixels)
        background_score = max(0.0, 1.0 - background_variance / 10000.0)  # Normalize
        
        return min(1.0, background_score)
    
    def _detect_quality_defects(self, frame: np.ndarray, timestamp: float) -> List[QualityDefect]:
        """Detect specific quality defects in frame"""
        defects = []
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Blur detection
        blur_score = cv2.Laplacian(gray, cv2.CV_64F).var()
        if blur_score < 100:  # Threshold for blur
            defects.append(QualityDefect(
                defect_type='blur',
                severity=max(0.0, 1.0 - blur_score / 100.0),
                start_time=timestamp,
                end_time=timestamp + 1/30,  # Assume 30fps
                affected_region=None,
                correction_suggestion="Apply sharpening filter or increase camera focus"
            ))
        
        # Exposure defects
        hist = cv2.calcHist([gray], [0], None, [256], [0, 256])
        underexposed = np.sum(hist[:20]) / np.sum(hist)
        overexposed = np.sum(hist[236:]) / np.sum(hist)
        
        if underexposed > 0.3:
            defects.append(QualityDefect(
                defect_type='underexposure',
                severity=underexposed,
                start_time=timestamp,
                end_time=timestamp + 1/30,
                affected_region=None,
                correction_suggestion="Increase brightness or improve lighting"
            ))
        
        if overexposed > 0.3:
            defects.append(QualityDefect(
                defect_type='overexposure', 
                severity=overexposed,
                start_time=timestamp,
                end_time=timestamp + 1/30,
                affected_region=None,
                correction_suggestion="Decrease brightness or reduce lighting intensity"
            ))
        
        return defects
    
    def _average_technical_metrics(self, metrics_list: List[TechnicalQualityMetrics]) -> TechnicalQualityMetrics:
        """Average technical quality metrics across frames"""
        if not metrics_list:
            return TechnicalQualityMetrics(0, 0, 0, 1, 0, 0, 0)
        
        return TechnicalQualityMetrics(
            sharpness_score=np.mean([m.sharpness_score for m in metrics_list]),
            exposure_score=np.mean([m.exposure_score for m in metrics_list]),
            color_balance_score=np.mean([m.color_balance_score for m in metrics_list]),
            noise_level=np.mean([m.noise_level for m in metrics_list]),
            contrast_score=np.mean([m.contrast_score for m in metrics_list]),
            saturation_score=np.mean([m.saturation_score for m in metrics_list]),
            brightness_consistency=np.mean([m.brightness_consistency for m in metrics_list])
        )
    
    def _average_aesthetic_metrics(self, metrics_list: List[AestheticQualityMetrics]) -> AestheticQualityMetrics:
        """Average aesthetic quality metrics across frames"""
        if not metrics_list:
            return AestheticQualityMetrics(0, 0, 0, 0, 0, 0, 0)
        
        return AestheticQualityMetrics(
            composition_score=np.mean([m.composition_score for m in metrics_list]),
            visual_balance_score=np.mean([m.visual_balance_score for m in metrics_list]),
            color_harmony_score=np.mean([m.color_harmony_score for m in metrics_list]),
            depth_score=np.mean([m.depth_score for m in metrics_list]),
            visual_interest_score=np.mean([m.visual_interest_score for m in metrics_list]),
            symmetry_score=np.mean([m.symmetry_score for m in metrics_list]),
            leading_lines_score=np.mean([m.leading_lines_score for m in metrics_list])
        )
    
    def _average_content_metrics(self, metrics_list: List[ContentQualityMetrics]) -> ContentQualityMetrics:
        """Average content quality metrics across frames"""
        if not metrics_list:
            return ContentQualityMetrics(0, 0, 0, 0, 0, 0, 0)
        
        return ContentQualityMetrics(
            subject_clarity_score=np.mean([m.subject_clarity_score for m in metrics_list]),
            motion_quality_score=np.mean([m.motion_quality_score for m in metrics_list]),
            stability_score=np.mean([m.stability_score for m in metrics_list]),
            framing_quality_score=np.mean([m.framing_quality_score for m in metrics_list]),
            lighting_quality_score=np.mean([m.lighting_quality_score for m in metrics_list]),
            background_quality_score=np.mean([m.background_quality_score for m in metrics_list]),
            overall_engagement_score=np.mean([m.overall_engagement_score for m in metrics_list])
        )
    
    def _calculate_overall_quality_score(self, technical: TechnicalQualityMetrics, 
                                       aesthetic: AestheticQualityMetrics,
                                       content: ContentQualityMetrics) -> float:
        """Calculate overall quality score"""
        # Weighted average of all quality components
        technical_score = (
            technical.sharpness_score * 0.25 +
            technical.exposure_score * 0.2 +
            technical.color_balance_score * 0.15 +
            technical.contrast_score * 0.15 +
            (1.0 - technical.noise_level) * 0.25  # Invert noise level
        )
        
        aesthetic_score = (
            aesthetic.composition_score * 0.25 +
            aesthetic.visual_interest_score * 0.2 +
            aesthetic.color_harmony_score * 0.15 +
            aesthetic.visual_balance_score * 0.15 +
            aesthetic.depth_score * 0.25
        )
        
        content_score = (
            content.subject_clarity_score * 0.3 +
            content.lighting_quality_score * 0.2 +
            content.framing_quality_score * 0.2 +
            content.overall_engagement_score * 0.3
        )
        
        # Weighted overall score
        overall_score = (technical_score * 0.4 + aesthetic_score * 0.3 + content_score * 0.3)
        
        return max(0.0, min(1.0, overall_score))
    
    def _generate_quality_recommendations(self, technical: TechnicalQualityMetrics,
                                        aesthetic: AestheticQualityMetrics,
                                        content: ContentQualityMetrics,
                                        defects: List[QualityDefect]) -> List[QualityRecommendation]:
        """Generate quality improvement recommendations"""
        recommendations = []
        
        # Technical recommendations
        if technical.sharpness_score < 0.6:
            recommendations.append(QualityRecommendation(
                category='technical',
                priority='high',
                issue='Low sharpness detected',
                recommendation='Use manual focus, ensure stable camera, or apply sharpening filter',
                expected_improvement=0.2
            ))
        
        if technical.exposure_score < 0.5:
            recommendations.append(QualityRecommendation(
                category='technical',
                priority='high',
                issue='Poor exposure balance',
                recommendation='Adjust camera exposure settings or improve lighting setup',
                expected_improvement=0.25
            ))
        
        if technical.noise_level > 0.4:
            recommendations.append(QualityRecommendation(
                category='technical',
                priority='medium',
                issue='High noise levels detected',
                recommendation='Improve lighting conditions, use lower ISO, or apply noise reduction',
                expected_improvement=0.15
            ))
        
        # Aesthetic recommendations
        if aesthetic.composition_score < 0.5:
            recommendations.append(QualityRecommendation(
                category='aesthetic',
                priority='medium',
                issue='Poor composition detected',
                recommendation='Apply rule of thirds, improve subject placement, or adjust framing',
                expected_improvement=0.2
            ))
        
        if aesthetic.visual_interest_score < 0.4:
            recommendations.append(QualityRecommendation(
                category='aesthetic',
                priority='low',
                issue='Low visual interest',
                recommendation='Add visual elements, improve background, or enhance color contrast',
                expected_improvement=0.15
            ))
        
        # Content recommendations
        if content.subject_clarity_score < 0.5:
            recommendations.append(QualityRecommendation(
                category='content',
                priority='high',
                issue='Unclear main subject',
                recommendation='Improve subject focus, adjust depth of field, or change camera angle',
                expected_improvement=0.3
            ))
        
        if content.lighting_quality_score < 0.5:
            recommendations.append(QualityRecommendation(
                category='content',
                priority='medium',
                issue='Poor lighting quality',
                recommendation='Add fill lighting, adjust key light position, or use diffusers',
                expected_improvement=0.2
            ))
        
        return recommendations
    
    def _assess_platform_suitability(self, resolution: Tuple[int, int],
                                   technical: TechnicalQualityMetrics,
                                   aesthetic: AestheticQualityMetrics, 
                                   content: ContentQualityMetrics) -> Dict[str, float]:
        """Assess suitability for different platforms"""
        suitability = {}
        width, height = resolution
        
        for platform, reqs in self.PLATFORM_REQUIREMENTS.items():
            score = 0.0
            
            # Resolution check
            min_width, min_height = reqs['min_resolution']
            if width >= min_width and height >= min_height:
                score += 0.3
            else:
                score += max(0, 0.3 * min(width/min_width, height/min_height))
            
            # Aspect ratio check
            aspect_ratio = width / height
            target_ratios = reqs['aspect_ratio']
            if not isinstance(target_ratios, list):
                target_ratios = [target_ratios]
            
            best_ratio_match = 0
            for target_w, target_h in target_ratios:
                target_ratio = target_w / target_h
                ratio_match = 1.0 - min(1.0, abs(aspect_ratio - target_ratio) / target_ratio)
                best_ratio_match = max(best_ratio_match, ratio_match)
            
            score += 0.2 * best_ratio_match
            
            # Quality requirements
            if technical.sharpness_score >= reqs['min_sharpness']:
                score += 0.2
            else:
                score += 0.2 * (technical.sharpness_score / reqs['min_sharpness'])
            
            # Additional quality factors
            if technical.noise_level <= reqs['max_noise']:
                score += 0.15
            else:
                score += 0.15 * (1.0 - technical.noise_level / reqs['max_noise'])
            
            # Content quality bonus
            score += 0.15 * content.overall_engagement_score
            
            suitability[platform] = min(1.0, score)
        
        return suitability
    
    def _identify_viral_visual_factors(self, technical: TechnicalQualityMetrics,
                                     aesthetic: AestheticQualityMetrics,
                                     content: ContentQualityMetrics,
                                     frame_assessments: List[FrameQualityAssessment]) -> List[str]:
        """Identify visual factors that contribute to viral potential"""
        factors = []
        
        # High visual quality
        if technical.sharpness_score > 0.8 and technical.exposure_score > 0.7:
            factors.append('high_technical_quality')
        
        # Strong composition
        if aesthetic.composition_score > 0.7:
            factors.append('strong_composition')
        
        # High visual interest
        if aesthetic.visual_interest_score > 0.7:
            factors.append('visually_engaging')
        
        # Good color harmony
        if aesthetic.color_harmony_score > 0.7:
            factors.append('appealing_colors')
        
        # Clear subject
        if content.subject_clarity_score > 0.8:
            factors.append('clear_main_subject')
        
        # Professional lighting
        if content.lighting_quality_score > 0.8:
            factors.append('professional_lighting')
        
        # Consistent quality across frames
        if frame_assessments:
            quality_consistency = 1.0 - np.std([f.overall_score for f in frame_assessments])
            if quality_consistency > 0.8:
                factors.append('consistent_quality')
        
        # High engagement potential
        if content.overall_engagement_score > 0.7:
            factors.append('high_engagement_potential')
        
        return factors
    
    def _create_empty_result(self, video_id: str, processing_time: float) -> VisualQualityAssessmentResult:
        """Create empty result for error cases"""
        return VisualQualityAssessmentResult(
            video_id=video_id,
            overall_quality_score=0.0,
            frame_assessments=[],
            average_technical_quality=TechnicalQualityMetrics(0, 0, 0, 1, 0, 0, 0),
            average_aesthetic_quality=AestheticQualityMetrics(0, 0, 0, 0, 0, 0, 0),
            average_content_quality=ContentQualityMetrics(0, 0, 0, 0, 0, 0, 0),
            quality_defects=[],
            recommendations=[],
            platform_suitability={},
            viral_visual_factors=[],
            processing_time=processing_time
        )
    
    def _process_request(self, request_data: Any) -> Any:
        """Process visual quality assessment request"""
        if isinstance(request_data, dict):
            video_path = request_data.get('video_path')
            
            if video_path:
                result = self.assess_video_quality(video_path)
                return {
                    'success': True,
                    'assessment': result,
                    'overall_score': result.overall_quality_score,
                    'defects_count': len(result.quality_defects),
                    'recommendations_count': len(result.recommendations),
                    'processing_time': result.processing_time
                }
        
        return {'success': False, 'error': 'Invalid request data'}

# Export for system registry
VisualQualityAssessmentSystem = VisualQualityAssessmentEngine