"""
System 34: Thumbnail Intelligence
Optimal frame selection, thumbnail composition analysis, and CTR prediction for viral content
"""

import os
import sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from typing import Dict, Any, List, Optional, Tuple
import json
import traceback
from pathlib import Path
import hashlib
import time
from dataclasses import dataclass
from enum import Enum
import logging

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent.parent))

# Import or define BaseEngine
try:
    from src.backend.core.base_engine import BaseEngine
except ImportError:
    # Fallback to direct BaseEngine definition
    class BaseEngine:
        """Base engine class for AI systems."""
        def __init__(self, name: str, system_id: int, version: str, capabilities: list):
            self.name = name
            self.system_id = system_id
            self.version = version
            self.capabilities = capabilities
            self.logger = logging.getLogger(self.__class__.__name__)

class CompositionRule(Enum):
    """Composition rules for thumbnail analysis"""
    RULE_OF_THIRDS = "rule_of_thirds"
    CENTER_WEIGHTED = "center_weighted"
    GOLDEN_RATIO = "golden_ratio"
    DIAGONAL_BALANCE = "diagonal_balance"
    SYMMETRICAL = "symmetrical"

@dataclass
class ThumbnailCandidate:
    """Represents a thumbnail candidate with metrics"""
    frame_index: int
    timestamp: float
    visual_score: float
    composition_score: float
    face_score: float
    text_score: float
    motion_score: float
    ctr_prediction: float
    frame_data: np.ndarray
    metadata: Dict[str, Any]

class ThumbnailIntelligenceEngine(BaseEngine):
    """
    Thumbnail Intelligence Engine for Auriel AI
    
    Features:
    - Optimal frame selection from video
    - Composition analysis using rule of thirds, golden ratio
    - Face detection priority for engagement
    - Click-through rate (CTR) prediction
    - A/B testing framework for thumbnails
    - Platform-specific thumbnail optimization
    """
    
    def __init__(self):
        super().__init__(
            name="Thumbnail Intelligence",
            system_id=34,
            version="1.0.0",
            capabilities=[
                "frame_selection",
                "composition_analysis",
                "ctr_prediction",
                "ab_testing",
                "face_detection",
                "text_overlay_optimization"
            ]
        )
        
        # Initialize OpenCV face detector
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )
        
        # Platform specifications
        self.platform_specs = {
            "youtube": {"width": 1280, "height": 720, "aspect_ratio": 16/9},
            "tiktok": {"width": 720, "height": 1280, "aspect_ratio": 9/16},
            "instagram": {"width": 1080, "height": 1080, "aspect_ratio": 1/1},
            "twitter": {"width": 1200, "height": 675, "aspect_ratio": 16/9},
            "linkedin": {"width": 1200, "height": 627, "aspect_ratio": 1.91/1}
        }
        
        # CTR prediction weights (learned from hypothetical training data)
        self.ctr_weights = {
            "face_presence": 0.25,
            "composition_quality": 0.20,
            "color_vibrancy": 0.15,
            "text_readability": 0.15,
            "emotional_appeal": 0.15,
            "brand_consistency": 0.10
        }
        
    def process(self, video_path: str, **kwargs) -> Dict[str, Any]:
        """
        Process video to generate optimal thumbnails
        
        Args:
            video_path: Path to input video
            **kwargs: Additional parameters
                - platform: Target platform (youtube, tiktok, etc.)
                - num_candidates: Number of thumbnail candidates to generate
                - include_text: Whether to analyze for text overlay
                - ab_test: Enable A/B testing mode
        
        Returns:
            Dictionary containing thumbnail candidates and analytics
        """
        try:
            self.logger.info(f"Starting thumbnail intelligence processing for: {video_path}")
            
            # Extract parameters
            platform = kwargs.get('platform', 'youtube')
            num_candidates = kwargs.get('num_candidates', 5)
            include_text = kwargs.get('include_text', True)
            ab_test = kwargs.get('ab_test', False)
            
            # Validate video exists
            if not os.path.exists(video_path):
                raise FileNotFoundError(f"Video not found: {video_path}")
            
            # Extract key frames
            candidates = self._extract_thumbnail_candidates(
                video_path, 
                num_candidates * 3  # Extract more frames for better selection
            )
            
            # Analyze each candidate
            analyzed_candidates = []
            for candidate in candidates:
                analyzed = self._analyze_thumbnail(candidate, platform)
                analyzed_candidates.append(analyzed)
            
            # Sort by CTR prediction
            analyzed_candidates.sort(key=lambda x: x.ctr_prediction, reverse=True)
            
            # Select top candidates
            top_candidates = analyzed_candidates[:num_candidates]
            
            # Generate optimized thumbnails
            thumbnails = []
            for i, candidate in enumerate(top_candidates):
                thumbnail = self._generate_optimized_thumbnail(
                    candidate, 
                    platform,
                    include_text=include_text
                )
                thumbnails.append(thumbnail)
            
            # Prepare A/B testing if requested
            ab_test_data = None
            if ab_test:
                ab_test_data = self._prepare_ab_test(top_candidates[:2])
            
            # Compile results
            result = {
                "status": "success",
                "thumbnails": thumbnails,
                "platform": platform,
                "num_candidates": len(thumbnails),
                "ab_test_enabled": ab_test,
                "ab_test_data": ab_test_data,
                "analytics": self._generate_analytics(analyzed_candidates),
                "recommendations": self._generate_recommendations(top_candidates),
                "processing_time": time.time(),
                "system_id": self.system_id
            }
            
            self.logger.info(f"Thumbnail intelligence processing complete. Generated {len(thumbnails)} thumbnails")
            return result
            
        except Exception as e:
            self.logger.error(f"Error in thumbnail intelligence processing: {str(e)}")
            self.logger.error(traceback.format_exc())
            return self._create_error_response(str(e))
    
    def _extract_thumbnail_candidates(self, video_path: str, num_frames: int) -> List[ThumbnailCandidate]:
        """Extract potential thumbnail frames from video"""
        candidates = []
        cap = cv2.VideoCapture(video_path)
        
        try:
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            
            # Calculate frame intervals
            interval = max(1, total_frames // num_frames)
            
            for i in range(0, total_frames, interval):
                cap.set(cv2.CAP_PROP_POS_FRAMES, i)
                ret, frame = cap.read()
                
                if not ret:
                    continue
                
                # Calculate basic scores
                visual_score = self._calculate_visual_score(frame)
                motion_score = self._calculate_motion_score(frame, cap, i)
                
                candidate = ThumbnailCandidate(
                    frame_index=i,
                    timestamp=i / fps if fps > 0 else 0,
                    visual_score=visual_score,
                    composition_score=0,  # Will be calculated in analyze
                    face_score=0,
                    text_score=0,
                    motion_score=motion_score,
                    ctr_prediction=0,
                    frame_data=frame,
                    metadata={"fps": fps, "total_frames": total_frames}
                )
                candidates.append(candidate)
                
        finally:
            cap.release()
        
        return candidates
    
    def _analyze_thumbnail(self, candidate: ThumbnailCandidate, platform: str) -> ThumbnailCandidate:
        """Analyze thumbnail candidate for quality metrics"""
        frame = candidate.frame_data
        
        # Composition analysis
        candidate.composition_score = self._analyze_composition(frame)
        
        # Face detection and scoring
        candidate.face_score = self._detect_and_score_faces(frame)
        
        # Text area analysis
        candidate.text_score = self._analyze_text_areas(frame)
        
        # Calculate CTR prediction
        candidate.ctr_prediction = self._predict_ctr(candidate, platform)
        
        return candidate
    
    def _calculate_visual_score(self, frame: np.ndarray) -> float:
        """Calculate visual quality score of frame"""
        score = 0.0
        
        # Sharpness (using Laplacian variance)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
        sharpness_score = min(1.0, laplacian_var / 1000)
        score += sharpness_score * 0.3
        
        # Color vibrancy
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        saturation_mean = np.mean(hsv[:, :, 1]) / 255
        score += saturation_mean * 0.3
        
        # Contrast
        contrast = gray.std() / 128
        score += min(1.0, contrast) * 0.2
        
        # Brightness balance
        brightness = np.mean(gray) / 255
        brightness_score = 1.0 - abs(brightness - 0.5) * 2
        score += brightness_score * 0.2
        
        return score
    
    def _calculate_motion_score(self, frame: np.ndarray, cap: cv2.VideoCapture, frame_idx: int) -> float:
        """Calculate motion score to avoid blurry frames"""
        score = 1.0
        
        # Get adjacent frames if possible
        if frame_idx > 0:
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx - 1)
            ret_prev, frame_prev = cap.read()
            
            if ret_prev:
                # Calculate optical flow magnitude
                gray_curr = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                gray_prev = cv2.cvtColor(frame_prev, cv2.COLOR_BGR2GRAY)
                
                flow = cv2.calcOpticalFlowFarneback(
                    gray_prev, gray_curr, None, 0.5, 3, 15, 3, 5, 1.2, 0
                )
                magnitude = np.sqrt(flow[:, :, 0]**2 + flow[:, :, 1]**2)
                motion = np.mean(magnitude)
                
                # Lower score for high motion (likely blurry)
                score = max(0, 1.0 - (motion / 10))
        
        return score
    
    def _analyze_composition(self, frame: np.ndarray) -> float:
        """Analyze frame composition using various rules"""
        h, w = frame.shape[:2]
        score = 0.0
        
        # Rule of thirds analysis
        thirds_score = self._check_rule_of_thirds(frame)
        score += thirds_score * 0.4
        
        # Golden ratio check
        golden_score = self._check_golden_ratio(frame)
        score += golden_score * 0.3
        
        # Balance check
        balance_score = self._check_balance(frame)
        score += balance_score * 0.3
        
        return score
    
    def _check_rule_of_thirds(self, frame: np.ndarray) -> float:
        """Check if important elements align with rule of thirds"""
        h, w = frame.shape[:2]
        
        # Define rule of thirds lines
        v_lines = [w // 3, 2 * w // 3]
        h_lines = [h // 3, 2 * h // 3]
        
        # Detect edges
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 50, 150)
        
        # Check edge density near thirds lines
        score = 0.0
        for v_line in v_lines:
            line_region = edges[:, max(0, v_line-10):min(w, v_line+10)]
            score += np.sum(line_region) / (h * 20 * 255)
        
        for h_line in h_lines:
            line_region = edges[max(0, h_line-10):min(h, h_line+10), :]
            score += np.sum(line_region) / (w * 20 * 255)
        
        return min(1.0, score / 4)
    
    def _check_golden_ratio(self, frame: np.ndarray) -> float:
        """Check if composition follows golden ratio"""
        h, w = frame.shape[:2]
        phi = 1.618
        
        # Golden ratio points
        golden_points = [
            (int(w / phi), int(h / phi)),
            (int(w - w / phi), int(h / phi)),
            (int(w / phi), int(h - h / phi)),
            (int(w - w / phi), int(h - h / phi))
        ]
        
        # Check for interesting features near golden points
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        score = 0.0
        
        for point in golden_points:
            x, y = point
            region = gray[max(0, y-20):min(h, y+20), max(0, x-20):min(w, x+20)]
            if region.size > 0:
                variance = np.var(region)
                score += min(1.0, variance / 1000)
        
        return score / len(golden_points)
    
    def _check_balance(self, frame: np.ndarray) -> float:
        """Check visual balance of the frame"""
        h, w = frame.shape[:2]
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Split frame into quadrants
        top_left = gray[:h//2, :w//2]
        top_right = gray[:h//2, w//2:]
        bottom_left = gray[h//2:, :w//2]
        bottom_right = gray[h//2:, w//2:]
        
        # Calculate visual weight of each quadrant
        weights = [
            np.mean(top_left),
            np.mean(top_right),
            np.mean(bottom_left),
            np.mean(bottom_right)
        ]
        
        # Good balance means relatively even distribution
        weight_std = np.std(weights)
        balance_score = 1.0 - min(1.0, weight_std / 50)
        
        return balance_score
    
    def _detect_and_score_faces(self, frame: np.ndarray) -> float:
        """Detect faces and score their quality for thumbnails"""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(gray, 1.1, 4)
        
        if len(faces) == 0:
            return 0.0
        
        h, w = frame.shape[:2]
        score = 0.0
        
        for (x, y, face_w, face_h) in faces:
            # Size score (bigger faces are better)
            size_ratio = (face_w * face_h) / (w * h)
            size_score = min(1.0, size_ratio * 10)
            
            # Position score (faces near golden ratio points are better)
            center_x = x + face_w // 2
            center_y = y + face_h // 2
            
            # Check distance from ideal positions
            ideal_positions = [
                (w // 3, h // 2),
                (2 * w // 3, h // 2),
                (w // 2, h // 3)
            ]
            
            min_distance = float('inf')
            for ideal_x, ideal_y in ideal_positions:
                distance = np.sqrt((center_x - ideal_x)**2 + (center_y - ideal_y)**2)
                min_distance = min(min_distance, distance)
            
            position_score = 1.0 - min(1.0, min_distance / (w // 2))
            
            # Combine scores
            face_score = (size_score * 0.6 + position_score * 0.4)
            score = max(score, face_score)  # Take best face
        
        return score
    
    def _analyze_text_areas(self, frame: np.ndarray) -> float:
        """Analyze areas suitable for text overlay"""
        h, w = frame.shape[:2]
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Find areas with low texture (good for text overlay)
        # Calculate local standard deviation
        kernel_size = 15
        kernel = np.ones((kernel_size, kernel_size)) / (kernel_size ** 2)
        
        # Local mean
        mean = cv2.filter2D(gray.astype(np.float32), -1, kernel)
        
        # Local variance
        sqr_mean = cv2.filter2D((gray.astype(np.float32) ** 2), -1, kernel)
        variance = sqr_mean - mean ** 2
        std_dev = np.sqrt(np.maximum(variance, 0))
        
        # Find low variance areas (smooth regions)
        smooth_areas = std_dev < 20
        smooth_ratio = np.sum(smooth_areas) / (h * w)
        
        # Ideal is to have some smooth areas but not too much
        if smooth_ratio < 0.1:
            score = smooth_ratio * 10
        elif smooth_ratio < 0.3:
            score = 1.0
        else:
            score = 1.0 - (smooth_ratio - 0.3) * 2
        
        return max(0, min(1.0, score))
    
    def _predict_ctr(self, candidate: ThumbnailCandidate, platform: str) -> float:
        """Predict click-through rate for thumbnail"""
        # Base CTR from individual scores
        ctr = 0.0
        
        # Face presence is highly important
        ctr += candidate.face_score * self.ctr_weights["face_presence"]
        
        # Composition quality
        ctr += candidate.composition_score * self.ctr_weights["composition_quality"]
        
        # Visual appeal (color vibrancy)
        ctr += candidate.visual_score * self.ctr_weights["color_vibrancy"]
        
        # Text readability areas
        ctr += candidate.text_score * self.ctr_weights["text_readability"]
        
        # Emotional appeal (simplified - based on face presence and composition)
        emotional_score = (candidate.face_score * 0.7 + candidate.composition_score * 0.3)
        ctr += emotional_score * self.ctr_weights["emotional_appeal"]
        
        # Platform-specific adjustments
        platform_multipliers = {
            "youtube": 1.0,
            "tiktok": 1.2,  # TikTok favors dynamic thumbnails
            "instagram": 1.1,  # Instagram favors aesthetic thumbnails
            "twitter": 0.9,
            "linkedin": 0.8
        }
        
        ctr *= platform_multipliers.get(platform, 1.0)
        
        # Ensure CTR is between 0 and 1
        return max(0, min(1.0, ctr))
    
    def _generate_optimized_thumbnail(
        self, 
        candidate: ThumbnailCandidate, 
        platform: str,
        include_text: bool = True
    ) -> Dict[str, Any]:
        """Generate optimized thumbnail for platform"""
        spec = self.platform_specs.get(platform, self.platform_specs["youtube"])
        
        # Resize frame to platform specifications
        frame = cv2.resize(candidate.frame_data, (spec["width"], spec["height"]))
        
        # Apply enhancements
        enhanced = self._enhance_thumbnail(frame)
        
        # Convert to PIL for potential text overlay
        pil_image = Image.fromarray(cv2.cvtColor(enhanced, cv2.COLOR_BGR2RGB))
        
        # Generate text overlay suggestions if requested
        text_suggestions = []
        if include_text:
            text_suggestions = self._generate_text_overlay_suggestions(
                pil_image, 
                candidate.text_score
            )
        
        # Save thumbnail
        thumbnail_id = hashlib.md5(
            f"{candidate.frame_index}_{platform}_{time.time()}".encode()
        ).hexdigest()[:8]
        
        return {
            "id": thumbnail_id,
            "frame_index": candidate.frame_index,
            "timestamp": candidate.timestamp,
            "platform": platform,
            "dimensions": {"width": spec["width"], "height": spec["height"]},
            "ctr_prediction": candidate.ctr_prediction,
            "scores": {
                "visual": candidate.visual_score,
                "composition": candidate.composition_score,
                "face": candidate.face_score,
                "text": candidate.text_score,
                "motion": candidate.motion_score
            },
            "text_overlay_suggestions": text_suggestions,
            "image_data": enhanced.tolist(),  # Convert to list for JSON serialization
            "enhancement_applied": True
        }
    
    def _enhance_thumbnail(self, frame: np.ndarray) -> np.ndarray:
        """Apply visual enhancements to thumbnail"""
        enhanced = frame.copy()
        
        # Increase contrast
        lab = cv2.cvtColor(enhanced, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        
        # Apply CLAHE to L channel
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        l = clahe.apply(l)
        
        enhanced = cv2.merge([l, a, b])
        enhanced = cv2.cvtColor(enhanced, cv2.COLOR_LAB2BGR)
        
        # Slight saturation boost
        hsv = cv2.cvtColor(enhanced, cv2.COLOR_BGR2HSV).astype(np.float32)
        hsv[:, :, 1] = hsv[:, :, 1] * 1.2  # Increase saturation by 20%
        hsv[:, :, 1][hsv[:, :, 1] > 255] = 255
        enhanced = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
        
        # Slight sharpening
        kernel = np.array([[-1, -1, -1],
                          [-1, 9, -1],
                          [-1, -1, -1]])
        enhanced = cv2.filter2D(enhanced, -1, kernel * 0.1)
        
        return enhanced
    
    def _generate_text_overlay_suggestions(
        self, 
        image: Image.Image, 
        text_score: float
    ) -> List[Dict[str, Any]]:
        """Generate suggestions for text overlay placement"""
        suggestions = []
        width, height = image.size
        
        # Common text placement areas
        placements = [
            {"position": "top", "area": (0, 0, width, height // 3)},
            {"position": "bottom", "area": (0, 2 * height // 3, width, height)},
            {"position": "center", "area": (width // 4, height // 3, 3 * width // 4, 2 * height // 3)}
        ]
        
        for placement in placements:
            # Calculate readability score for this area
            area = placement["area"]
            readability = self._calculate_text_readability(image, area)
            
            suggestion = {
                "position": placement["position"],
                "area": area,
                "readability_score": readability,
                "recommended": readability > 0.7 and text_score > 0.5,
                "font_size_suggestion": self._suggest_font_size(width, height, placement["position"]),
                "color_suggestions": self._suggest_text_colors(image, area)
            }
            suggestions.append(suggestion)
        
        return suggestions
    
    def _calculate_text_readability(self, image: Image.Image, area: Tuple[int, int, int, int]) -> float:
        """Calculate how readable text would be in given area"""
        x1, y1, x2, y2 = area
        region = image.crop((x1, y1, x2, y2))
        
        # Convert to numpy array
        region_np = np.array(region)
        
        # Calculate variance (low variance = good for text)
        gray = cv2.cvtColor(region_np, cv2.COLOR_RGB2GRAY)
        variance = np.var(gray)
        
        # Low variance is good for text readability
        readability = 1.0 - min(1.0, variance / 1000)
        
        return readability
    
    def _suggest_font_size(self, width: int, height: int, position: str) -> int:
        """Suggest appropriate font size based on image dimensions"""
        base_size = min(width, height) // 20
        
        if position == "center":
            return int(base_size * 1.5)
        elif position == "top":
            return int(base_size * 1.2)
        else:
            return base_size
    
    def _suggest_text_colors(self, image: Image.Image, area: Tuple[int, int, int, int]) -> List[str]:
        """Suggest text colors that would contrast well with background"""
        x1, y1, x2, y2 = area
        region = image.crop((x1, y1, x2, y2))
        
        # Get dominant color
        region_small = region.resize((50, 50))
        pixels = np.array(region_small).reshape(-1, 3)
        mean_color = np.mean(pixels, axis=0)
        
        # Calculate brightness
        brightness = np.mean(mean_color)
        
        # Suggest contrasting colors
        if brightness > 128:
            # Dark background - suggest light colors
            return ["#000000", "#1a1a1a", "#333333"]
        else:
            # Light background - suggest dark colors
            return ["#FFFFFF", "#F0F0F0", "#FFFF00"]
    
    def _prepare_ab_test(self, candidates: List[ThumbnailCandidate]) -> Dict[str, Any]:
        """Prepare A/B testing configuration"""
        return {
            "test_id": hashlib.md5(f"ab_test_{time.time()}".encode()).hexdigest()[:8],
            "variant_a": {
                "frame_index": candidates[0].frame_index,
                "ctr_prediction": candidates[0].ctr_prediction,
                "timestamp": candidates[0].timestamp
            },
            "variant_b": {
                "frame_index": candidates[1].frame_index,
                "ctr_prediction": candidates[1].ctr_prediction,
                "timestamp": candidates[1].timestamp
            },
            "traffic_split": 0.5,
            "minimum_impressions": 1000,
            "confidence_threshold": 0.95
        }
    
    def _generate_analytics(self, candidates: List[ThumbnailCandidate]) -> Dict[str, Any]:
        """Generate analytics from all candidates"""
        return {
            "total_frames_analyzed": len(candidates),
            "average_scores": {
                "visual": np.mean([c.visual_score for c in candidates]),
                "composition": np.mean([c.composition_score for c in candidates]),
                "face": np.mean([c.face_score for c in candidates]),
                "text": np.mean([c.text_score for c in candidates]),
                "motion": np.mean([c.motion_score for c in candidates]),
                "ctr_prediction": np.mean([c.ctr_prediction for c in candidates])
            },
            "best_frame_index": candidates[0].frame_index if candidates else None,
            "best_timestamp": candidates[0].timestamp if candidates else None,
            "quality_distribution": self._calculate_quality_distribution(candidates)
        }
    
    def _calculate_quality_distribution(self, candidates: List[ThumbnailCandidate]) -> Dict[str, int]:
        """Calculate quality distribution of candidates"""
        distribution = {"excellent": 0, "good": 0, "average": 0, "poor": 0}
        
        for candidate in candidates:
            if candidate.ctr_prediction > 0.8:
                distribution["excellent"] += 1
            elif candidate.ctr_prediction > 0.6:
                distribution["good"] += 1
            elif candidate.ctr_prediction > 0.4:
                distribution["average"] += 1
            else:
                distribution["poor"] += 1
        
        return distribution
    
    def _generate_recommendations(self, candidates: List[ThumbnailCandidate]) -> List[str]:
        """Generate recommendations based on analysis"""
        recommendations = []
        
        if candidates:
            top_candidate = candidates[0]
            
            if top_candidate.face_score < 0.3:
                recommendations.append("Consider using frames with visible faces for better engagement")
            
            if top_candidate.composition_score < 0.5:
                recommendations.append("Improve framing using rule of thirds or golden ratio")
            
            if top_candidate.visual_score < 0.5:
                recommendations.append("Select frames with better lighting and sharpness")
            
            if top_candidate.text_score < 0.3:
                recommendations.append("Limited space for text overlay - consider minimal text")
            
            if top_candidate.ctr_prediction < 0.5:
                recommendations.append("CTR prediction is low - consider reshooting thumbnail-specific frames")
        
        if not recommendations:
            recommendations.append("Thumbnail quality is good - ready for publishing")
        
        return recommendations
    
    def _create_error_response(self, error_message: str) -> Dict[str, Any]:
        """Create standardized error response"""
        return {
            "status": "error",
            "error": error_message,
            "thumbnails": [],
            "system_id": self.system_id,
            "timestamp": time.time()
        }

# Auto-registration with base class
engine = ThumbnailIntelligenceEngine()