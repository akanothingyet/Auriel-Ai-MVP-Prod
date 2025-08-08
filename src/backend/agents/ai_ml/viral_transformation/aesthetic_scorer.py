"""
AESTHETIC_SCORER - Improve composition and colors
===============================================

This system analyzes and improves video composition, colors, and overall aesthetic appeal
using computer vision and AI techniques to maximize viral potential.
"""

import cv2
import numpy as np
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from enum import Enum
import logging
import json
from datetime import datetime
import math

logger = logging.getLogger(__name__)

class CompositionRule(Enum):
    """Photography/videography composition rules"""
    RULE_OF_THIRDS = "rule_of_thirds"
    GOLDEN_RATIO = "golden_ratio"
    CENTER_COMPOSITION = "center_composition"
    LEADING_LINES = "leading_lines"
    SYMMETRY = "symmetry"
    FRAMING = "framing"

class ColorScheme(Enum):
    """Color scheme types"""
    COMPLEMENTARY = "complementary"
    ANALOGOUS = "analogous"
    TRIADIC = "triadic"
    MONOCHROMATIC = "monochromatic"
    WARM_TONES = "warm_tones"
    COOL_TONES = "cool_tones"

class AestheticAspect(Enum):
    """Aspects of aesthetic analysis"""
    COMPOSITION = "composition"
    COLOR_HARMONY = "color_harmony"
    CONTRAST = "contrast"
    BRIGHTNESS_BALANCE = "brightness_balance"
    FOCUS_CLARITY = "focus_clarity"
    VISUAL_WEIGHT = "visual_weight"

@dataclass
class AestheticScore:
    """Aesthetic scoring results"""
    overall_score: float  # 0-100
    composition_score: float
    color_score: float
    contrast_score: float
    brightness_score: float
    focus_score: float
    improvements_suggested: List[str]
    
@dataclass
class CompositionAnalysis:
    """Results of composition analysis"""
    rule_of_thirds_score: float
    subject_placement: Tuple[float, float]
    balance_score: float
    leading_lines_detected: bool
    symmetry_score: float
    suggested_adjustments: List[str]

@dataclass
class ColorAnalysis:
    """Results of color analysis"""
    dominant_colors: List[Tuple[int, int, int]]
    color_harmony_score: float
    saturation_level: float
    color_temperature: float  # Warm vs cool
    color_scheme: ColorScheme
    suggested_adjustments: List[str]

class AestheticScorer:
    """Analyze and improve video composition and colors"""
    
    def __init__(self):
        self.temp_dir = Path(tempfile.gettempdir()) / "aesthetic_scorer"
        self.temp_dir.mkdir(exist_ok=True)
        
        # Initialize aesthetic models and analyzers
        self._initialize_analyzers()
        
    def _initialize_analyzers(self):
        """Initialize computer vision analyzers"""
        try:
            # Initialize face detector for subject analysis
            self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
            
            # Initialize edge detector for composition analysis
            self.edge_detector = cv2.createLineSegmentDetector()
            
            logger.info("Aesthetic analyzers initialized successfully")
        except Exception as e:
            logger.warning(f"Could not initialize all analyzers: {e}")
    
    def analyze_and_improve_aesthetics(
        self, 
        input_path: str, 
        output_path: str,
        improvement_level: str = "standard",
        progress_callback: Optional[callable] = None
    ) -> Dict[str, Any]:
        """Analyze video aesthetics and apply improvements"""
        try:
            # Step 1: Analyze current aesthetic quality
            aesthetic_analysis = self._analyze_video_aesthetics(input_path)
            
            # Step 2: Determine improvements needed
            improvements = self._determine_improvements(aesthetic_analysis, improvement_level)
            
            # Step 3: Apply aesthetic improvements
            result = self._apply_aesthetic_improvements(
                input_path, output_path, improvements, progress_callback
            )
            
            # Add analysis results to output
            result.update({
                "original_aesthetic_score": aesthetic_analysis.overall_score,
                "improvements_applied": improvements,
                "composition_improved": aesthetic_analysis.composition_score < 75,
                "color_improved": aesthetic_analysis.color_score < 75
            })
            
            return result
            
        except Exception as e:
            logger.error(f"Error in aesthetic improvement: {e}")
            return {"success": False, "error": str(e)}
    
    def _analyze_video_aesthetics(self, video_path: str) -> AestheticScore:
        """Analyze overall aesthetic quality of video"""
        try:
            # Extract sample frames for analysis
            sample_frames = self._extract_sample_frames(video_path, 10)
            
            if not sample_frames:
                return AestheticScore(0, 0, 0, 0, 0, 0, ["Could not analyze video"])
            
            # Analyze each aspect
            composition_scores = []
            color_scores = []
            contrast_scores = []
            brightness_scores = []
            focus_scores = []
            
            for frame in sample_frames:
                comp_analysis = self._analyze_composition(frame)
                color_analysis = self._analyze_colors(frame)
                
                composition_scores.append(comp_analysis.rule_of_thirds_score * 0.4 + 
                                        comp_analysis.balance_score * 0.3 + 
                                        comp_analysis.symmetry_score * 0.3)
                
                color_scores.append(color_analysis.color_harmony_score)
                contrast_scores.append(self._calculate_contrast_score(frame))
                brightness_scores.append(self._calculate_brightness_score(frame))
                focus_scores.append(self._calculate_focus_score(frame))
            
            # Calculate average scores
            avg_composition = np.mean(composition_scores)
            avg_color = np.mean(color_scores)
            avg_contrast = np.mean(contrast_scores)
            avg_brightness = np.mean(brightness_scores)
            avg_focus = np.mean(focus_scores)
            
            # Calculate overall score
            overall = (avg_composition * 0.25 + avg_color * 0.25 + avg_contrast * 0.2 + 
                      avg_brightness * 0.15 + avg_focus * 0.15)
            
            # Generate improvement suggestions
            suggestions = []
            if avg_composition < 70:
                suggestions.append("Improve subject placement and composition")
            if avg_color < 70:
                suggestions.append("Enhance color harmony and saturation")
            if avg_contrast < 70:
                suggestions.append("Increase contrast for better definition")
            if avg_brightness < 70:
                suggestions.append("Adjust brightness and exposure")
            if avg_focus < 70:
                suggestions.append("Enhance sharpness and clarity")
            
            return AestheticScore(
                overall_score=overall,
                composition_score=avg_composition,
                color_score=avg_color,
                contrast_score=avg_contrast,
                brightness_score=avg_brightness,
                focus_score=avg_focus,
                improvements_suggested=suggestions
            )
            
        except Exception as e:
            logger.error(f"Error analyzing aesthetics: {e}")
            return AestheticScore(50, 50, 50, 50, 50, 50, ["Analysis failed"])
    
    def _analyze_composition(self, frame: np.ndarray) -> CompositionAnalysis:
        """Analyze composition quality of frame"""
        try:
            height, width = frame.shape[:2]
            
            # Rule of thirds analysis
            thirds_score = self._analyze_rule_of_thirds(frame)
            
            # Subject placement analysis
            subject_location = self._find_main_subject(frame)
            
            # Balance analysis
            balance_score = self._analyze_visual_balance(frame)
            
            # Symmetry analysis
            symmetry_score = self._analyze_symmetry(frame)
            
            # Leading lines detection
            leading_lines = self._detect_leading_lines(frame)
            
            # Generate suggestions
            suggestions = []
            if thirds_score < 60:
                suggestions.append("Reposition main subject according to rule of thirds")
            if balance_score < 60:
                suggestions.append("Improve visual balance distribution")
            if symmetry_score < 40 and balance_score < 60:
                suggestions.append("Consider symmetrical composition")
            
            return CompositionAnalysis(
                rule_of_thirds_score=thirds_score,
                subject_placement=subject_location,
                balance_score=balance_score,
                leading_lines_detected=leading_lines,
                symmetry_score=symmetry_score,
                suggested_adjustments=suggestions
            )
            
        except Exception as e:
            logger.error(f"Error analyzing composition: {e}")
            return CompositionAnalysis(50, (0.5, 0.5), 50, False, 50, [])
    
    def _analyze_rule_of_thirds(self, frame: np.ndarray) -> float:
        """Analyze how well frame follows rule of thirds"""
        try:
            height, width = frame.shape[:2]
            
            # Define thirds lines
            third_h = height // 3
            third_w = width // 3
            
            # Find interesting points (corners, edges, faces)
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Detect faces as primary subjects
            faces = self.face_cascade.detectMultiScale(gray, 1.1, 4)
            
            # Detect corners as secondary interest points
            corners = cv2.goodFeaturesToTrack(gray, 100, 0.01, 10)
            
            score = 0
            total_weight = 0
            
            # Score face positions (higher weight)
            for (x, y, w, h) in faces:
                center_x = x + w // 2
                center_y = y + h // 2
                
                # Distance to nearest third line
                dist_to_third = min(
                    abs(center_x - third_w), abs(center_x - 2 * third_w),
                    abs(center_y - third_h), abs(center_y - 2 * third_h)
                )
                
                # Score inversely proportional to distance
                face_score = max(0, 100 - (dist_to_third / min(width, height)) * 200)
                score += face_score * 3  # High weight for faces
                total_weight += 3
            
            # Score corner positions (lower weight)
            if corners is not None:
                for corner in corners[:20]:  # Limit to top 20 corners
                    x, y = corner.ravel()
                    
                    dist_to_third = min(
                        abs(x - third_w), abs(x - 2 * third_w),
                        abs(y - third_h), abs(y - 2 * third_h)
                    )
                    
                    corner_score = max(0, 100 - (dist_to_third / min(width, height)) * 300)
                    score += corner_score * 1
                    total_weight += 1
            
            return score / total_weight if total_weight > 0 else 50
            
        except Exception as e:
            logger.error(f"Error in rule of thirds analysis: {e}")
            return 50
    
    def _find_main_subject(self, frame: np.ndarray) -> Tuple[float, float]:
        """Find the main subject in the frame"""
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            height, width = frame.shape[:2]
            
            # Try to find faces first
            faces = self.face_cascade.detectMultiScale(gray, 1.1, 4)
            
            if len(faces) > 0:
                # Use largest face as main subject
                largest_face = max(faces, key=lambda f: f[2] * f[3])
                x, y, w, h = largest_face
                center_x = (x + w // 2) / width
                center_y = (y + h // 2) / height
                return (center_x, center_y)
            
            # Fallback: use center of mass of edges
            edges = cv2.Canny(gray, 50, 150)
            moments = cv2.moments(edges)
            
            if moments['m00'] != 0:
                center_x = moments['m10'] / moments['m00'] / width
                center_y = moments['m01'] / moments['m00'] / height
                return (center_x, center_y)
            
            # Default: center of frame
            return (0.5, 0.5)
            
        except Exception as e:
            logger.error(f"Error finding main subject: {e}")
            return (0.5, 0.5)
    
    def _analyze_visual_balance(self, frame: np.ndarray) -> float:
        """Analyze visual balance of the frame"""
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            height, width = frame.shape[:2]
            
            # Split frame into quadrants
            mid_h, mid_w = height // 2, width // 2
            
            quadrants = [
                gray[:mid_h, :mid_w],      # Top-left
                gray[:mid_h, mid_w:],      # Top-right
                gray[mid_h:, :mid_w],      # Bottom-left
                gray[mid_h:, mid_w:]       # Bottom-right
            ]
            
            # Calculate visual weight for each quadrant
            weights = []
            for quad in quadrants:
                # Visual weight = combination of brightness and edge density
                brightness_weight = np.mean(quad) / 255.0
                edges = cv2.Canny(quad, 50, 150)
                edge_weight = np.sum(edges > 0) / (quad.shape[0] * quad.shape[1])
                
                total_weight = brightness_weight + edge_weight
                weights.append(total_weight)
            
            # Calculate balance score
            # Perfect balance would have equal weights
            mean_weight = np.mean(weights)
            balance_variance = np.var(weights)
            
            # Score inversely related to variance
            balance_score = max(0, 100 - (balance_variance / mean_weight) * 500)
            
            return min(balance_score, 100)
            
        except Exception as e:
            logger.error(f"Error analyzing visual balance: {e}")
            return 50
    
    def _analyze_symmetry(self, frame: np.ndarray) -> float:
        """Analyze symmetry in the frame"""
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            height, width = frame.shape[:2]
            
            # Vertical symmetry
            left_half = gray[:, :width//2]
            right_half = cv2.flip(gray[:, width//2:], 1)
            
            # Resize to same dimensions if needed
            min_width = min(left_half.shape[1], right_half.shape[1])
            left_half = left_half[:, :min_width]
            right_half = right_half[:, :min_width]
            
            # Calculate difference
            diff = cv2.absdiff(left_half, right_half)
            symmetry_score = max(0, 100 - (np.mean(diff) / 255.0) * 100)
            
            return symmetry_score
            
        except Exception as e:
            logger.error(f"Error analyzing symmetry: {e}")
            return 50
    
    def _detect_leading_lines(self, frame: np.ndarray) -> bool:
        """Detect leading lines in the frame"""
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Detect lines using HoughLinesP
            edges = cv2.Canny(gray, 50, 150)
            lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold=100, 
                                   minLineLength=100, maxLineGap=10)
            
            if lines is not None and len(lines) > 5:
                # Analyze line directions to see if they lead toward center or subjects
                # This is a simplified check - in production you'd want more sophisticated analysis
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error detecting leading lines: {e}")
            return False
    
    def _analyze_colors(self, frame: np.ndarray) -> ColorAnalysis:
        """Analyze color harmony and characteristics"""
        try:
            # Convert to different color spaces for analysis
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
            
            # Find dominant colors
            dominant_colors = self._find_dominant_colors(frame, 5)
            
            # Calculate color harmony score
            harmony_score = self._calculate_color_harmony(dominant_colors)
            
            # Calculate saturation level
            saturation_level = np.mean(hsv[:, :, 1]) / 255.0
            
            # Calculate color temperature (warm vs cool)
            temperature = self._calculate_color_temperature(frame)
            
            # Determine color scheme
            color_scheme = self._determine_color_scheme(dominant_colors)
            
            # Generate suggestions
            suggestions = []
            if harmony_score < 60:
                suggestions.append("Improve color harmony")
            if saturation_level < 0.3:
                suggestions.append("Increase color saturation")
            elif saturation_level > 0.8:
                suggestions.append("Reduce oversaturation")
            if temperature < -0.2:
                suggestions.append("Add warmth to colors")
            elif temperature > 0.3:
                suggestions.append("Cool down color temperature")
            
            return ColorAnalysis(
                dominant_colors=dominant_colors,
                color_harmony_score=harmony_score,
                saturation_level=saturation_level,
                color_temperature=temperature,
                color_scheme=color_scheme,
                suggested_adjustments=suggestions
            )
            
        except Exception as e:
            logger.error(f"Error analyzing colors: {e}")
            return ColorAnalysis([], 50, 0.5, 0, ColorScheme.ANALOGOUS, [])
    
    def _find_dominant_colors(self, frame: np.ndarray, num_colors: int) -> List[Tuple[int, int, int]]:
        """Find dominant colors in frame using K-means clustering"""
        try:
            # Reshape frame to list of pixels
            pixels = frame.reshape(-1, 3)
            pixels = np.float32(pixels)
            
            # Apply K-means clustering
            criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
            _, labels, centers = cv2.kmeans(pixels, num_colors, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS)
            
            # Convert centers back to int and BGR format
            centers = np.uint8(centers)
            dominant_colors = [tuple(color) for color in centers]
            
            return dominant_colors
            
        except Exception as e:
            logger.error(f"Error finding dominant colors: {e}")
            return [(128, 128, 128)]  # Default gray
    
    def _calculate_color_harmony(self, colors: List[Tuple[int, int, int]]) -> float:
        """Calculate color harmony score based on color theory"""
        try:
            if len(colors) < 2:
                return 50
            
            # Convert BGR to HSV for better color analysis
            harmony_score = 0
            comparisons = 0
            
            for i, color1 in enumerate(colors):
                for color2 in colors[i+1:]:
                    # Convert single pixel to HSV
                    hsv1 = cv2.cvtColor(np.uint8([[color1]]), cv2.COLOR_BGR2HSV)[0][0]
                    hsv2 = cv2.cvtColor(np.uint8([[color2]]), cv2.COLOR_BGR2HSV)[0][0]
                    
                    # Calculate hue difference
                    hue_diff = abs(int(hsv1[0]) - int(hsv2[0]))
                    hue_diff = min(hue_diff, 180 - hue_diff)  # Circular distance
                    
                    # Score based on harmonious relationships
                    if hue_diff < 30:  # Analogous
                        pair_score = 90
                    elif 150 < hue_diff < 180:  # Complementary
                        pair_score = 95
                    elif 110 < hue_diff < 130:  # Triadic
                        pair_score = 85
                    elif 80 < hue_diff < 100:  # Square
                        pair_score = 80
                    else:
                        pair_score = 60  # Less harmonious
                    
                    harmony_score += pair_score
                    comparisons += 1
            
            return harmony_score / comparisons if comparisons > 0 else 50
            
        except Exception as e:
            logger.error(f"Error calculating color harmony: {e}")
            return 50
    
    def _calculate_color_temperature(self, frame: np.ndarray) -> float:
        """Calculate color temperature (-1 = cool, +1 = warm)"""
        try:
            # Calculate average color values
            avg_b = np.mean(frame[:, :, 0])
            avg_g = np.mean(frame[:, :, 1])  
            avg_r = np.mean(frame[:, :, 2])
            
            # Simple temperature calculation based on R/B ratio
            if avg_b > 0:
                temperature = (avg_r - avg_b) / (avg_r + avg_b)
            else:
                temperature = 0
            
            return np.clip(temperature, -1, 1)
            
        except Exception as e:
            logger.error(f"Error calculating color temperature: {e}")
            return 0
    
    def _determine_color_scheme(self, colors: List[Tuple[int, int, int]]) -> ColorScheme:
        """Determine the color scheme type"""
        try:
            if len(colors) < 2:
                return ColorScheme.MONOCHROMATIC
            
            # Convert to HSV for analysis
            hsv_colors = []
            for color in colors:
                hsv = cv2.cvtColor(np.uint8([[color]]), cv2.COLOR_BGR2HSV)[0][0]
                hsv_colors.append(hsv)
            
            # Analyze hue relationships
            hues = [hsv[0] for hsv in hsv_colors]
            hue_range = max(hues) - min(hues)
            
            if hue_range < 30:
                return ColorScheme.MONOCHROMATIC
            elif hue_range < 60:
                return ColorScheme.ANALOGOUS
            else:
                # Check for complementary or triadic patterns
                for i, hue1 in enumerate(hues):
                    for hue2 in hues[i+1:]:
                        diff = abs(hue1 - hue2)
                        diff = min(diff, 180 - diff)
                        
                        if 150 < diff < 180:
                            return ColorScheme.COMPLEMENTARY
                        elif 110 < diff < 130:
                            return ColorScheme.TRIADIC
            
            return ColorScheme.ANALOGOUS  # Default
            
        except Exception as e:
            logger.error(f"Error determining color scheme: {e}")
            return ColorScheme.ANALOGOUS
    
    def _calculate_contrast_score(self, frame: np.ndarray) -> float:
        """Calculate contrast score"""
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Calculate standard deviation as measure of contrast
            contrast = np.std(gray)
            
            # Normalize to 0-100 scale
            # Typical contrast values range from 0-80
            contrast_score = min((contrast / 80) * 100, 100)
            
            return contrast_score
            
        except Exception as e:
            logger.error(f"Error calculating contrast score: {e}")
            return 50
    
    def _calculate_brightness_score(self, frame: np.ndarray) -> float:
        """Calculate brightness balance score"""
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            avg_brightness = np.mean(gray)
            
            # Optimal brightness is around 128 (middle gray)
            # Score based on distance from optimal
            distance_from_optimal = abs(avg_brightness - 128)
            brightness_score = max(0, 100 - (distance_from_optimal / 128) * 100)
            
            return brightness_score
            
        except Exception as e:
            logger.error(f"Error calculating brightness score: {e}")
            return 50
    
    def _calculate_focus_score(self, frame: np.ndarray) -> float:
        """Calculate focus/sharpness score"""
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Use Laplacian operator to measure sharpness
            laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
            
            # Normalize to 0-100 scale
            # Typical values range from 0-2000
            focus_score = min((laplacian_var / 2000) * 100, 100)
            
            return focus_score
            
        except Exception as e:
            logger.error(f"Error calculating focus score: {e}")
            return 50
    
    def _extract_sample_frames(self, video_path: str, num_frames: int) -> List[np.ndarray]:
        """Extract sample frames from video for analysis"""
        try:
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                return []
            
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            sample_indices = np.linspace(0, frame_count - 1, num_frames, dtype=int)
            
            frames = []
            for idx in sample_indices:
                cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
                ret, frame = cap.read()
                if ret:
                    frames.append(frame)
            
            cap.release()
            return frames
            
        except Exception as e:
            logger.error(f"Error extracting sample frames: {e}")
            return []
    
    def _determine_improvements(self, analysis: AestheticScore, level: str) -> List[str]:
        """Determine what improvements to apply based on analysis"""
        improvements = []
        
        # Thresholds based on improvement level
        thresholds = {
            "basic": 60,
            "standard": 70,
            "aggressive": 80
        }
        threshold = thresholds.get(level, 70)
        
        if analysis.composition_score < threshold:
            improvements.append("composition_enhancement")
        
        if analysis.color_score < threshold:
            improvements.append("color_correction")
        
        if analysis.contrast_score < threshold:
            improvements.append("contrast_enhancement")
        
        if analysis.brightness_score < threshold:
            improvements.append("brightness_adjustment")
        
        if analysis.focus_score < threshold:
            improvements.append("sharpness_enhancement")
        
        return improvements
    
    def _apply_aesthetic_improvements(
        self, 
        input_path: str, 
        output_path: str, 
        improvements: List[str],
        progress_callback: Optional[callable] = None
    ) -> Dict[str, Any]:
        """Apply aesthetic improvements to video"""
        try:
            if not improvements:
                # No improvements needed, just copy file
                import shutil
                shutil.copy2(input_path, output_path)
                return {
                    "success": True,
                    "improvements_applied": [],
                    "message": "Video already has good aesthetic quality"
                }
            
            # Process video frame by frame with improvements
            cap = cv2.VideoCapture(input_path)
            if not cap.isOpened():
                raise ValueError(f"Cannot open video: {input_path}")
            
            # Get video properties
            fps = int(cap.get(cv2.CAP_PROP_FPS))
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            # Create temporary video file
            temp_video = self.temp_dir / f"aesthetic_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp4"
            
            # Setup video writer
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(str(temp_video), fourcc, fps, (width, height))
            
            processed_frames = 0
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                # Apply improvements
                improved_frame = self._apply_frame_improvements(frame, improvements)
                out.write(improved_frame)
                
                processed_frames += 1
                
                if progress_callback:
                    progress = (processed_frames / frame_count) * 100
                    progress_callback(progress, f"Improving frame {processed_frames}/{frame_count}")
            
            cap.release()
            out.release()
            cv2.destroyAllWindows()
            
            # Copy audio and finalize
            self._copy_audio_with_ffmpeg(input_path, str(temp_video), output_path)
            
            # Clean up
            temp_video.unlink(missing_ok=True)
            
            return {
                "success": True,
                "improvements_applied": improvements,
                "frames_processed": processed_frames,
                "output_path": output_path
            }
            
        except Exception as e:
            logger.error(f"Error applying aesthetic improvements: {e}")
            return {"success": False, "error": str(e)}
    
    def _apply_frame_improvements(self, frame: np.ndarray, improvements: List[str]) -> np.ndarray:
        """Apply aesthetic improvements to a single frame"""
        improved_frame = frame.copy()
        
        try:
            for improvement in improvements:
                if improvement == "contrast_enhancement":
                    improved_frame = self._enhance_contrast(improved_frame)
                elif improvement == "color_correction":
                    improved_frame = self._correct_colors(improved_frame)
                elif improvement == "brightness_adjustment":
                    improved_frame = self._adjust_brightness(improved_frame)
                elif improvement == "sharpness_enhancement":
                    improved_frame = self._enhance_sharpness(improved_frame)
                elif improvement == "composition_enhancement":
                    improved_frame = self._enhance_composition(improved_frame)
            
            return improved_frame
            
        except Exception as e:
            logger.error(f"Error applying frame improvements: {e}")
            return frame  # Return original on error
    
    def _enhance_contrast(self, frame: np.ndarray) -> np.ndarray:
        """Enhance contrast of frame"""
        # Apply CLAHE (Contrast Limited Adaptive Histogram Equalization)
        lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        lab[:, :, 0] = clahe.apply(lab[:, :, 0])
        enhanced = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
        return enhanced
    
    def _correct_colors(self, frame: np.ndarray) -> np.ndarray:
        """Apply color correction"""
        # Auto white balance and color enhancement
        result = cv2.xphoto.createSimpleWB().balanceWhite(frame)
        
        # Enhance saturation slightly
        hsv = cv2.cvtColor(result, cv2.COLOR_BGR2HSV).astype(np.float32)
        hsv[:, :, 1] *= 1.1  # Increase saturation by 10%
        hsv[:, :, 1] = np.clip(hsv[:, :, 1], 0, 255)
        
        result = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
        return result
    
    def _adjust_brightness(self, frame: np.ndarray) -> np.ndarray:
        """Adjust brightness to optimal level"""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        current_brightness = np.mean(gray)
        target_brightness = 128  # Middle gray
        
        adjustment = target_brightness - current_brightness
        
        # Apply brightness adjustment
        adjusted = cv2.convertScaleAbs(frame, alpha=1.0, beta=adjustment * 0.5)
        return adjusted
    
    def _enhance_sharpness(self, frame: np.ndarray) -> np.ndarray:
        """Enhance sharpness of frame"""
        # Unsharp mask filter
        blurred = cv2.GaussianBlur(frame, (5, 5), 1.0)
        sharpened = cv2.addWeighted(frame, 1.5, blurred, -0.5, 0)
        return sharpened
    
    def _enhance_composition(self, frame: np.ndarray) -> np.ndarray:
        """Apply composition enhancements (cropping, reframing)"""
        # For now, just apply a subtle vignette to draw attention to center
        height, width = frame.shape[:2]
        
        # Create vignette mask
        center_x, center_y = width // 2, height // 2
        max_distance = np.sqrt(center_x**2 + center_y**2)
        
        y, x = np.ogrid[:height, :width]
        distances = np.sqrt((x - center_x)**2 + (y - center_y)**2)
        
        # Subtle vignette
        vignette = 1 - (distances / max_distance) * 0.2
        vignette = np.clip(vignette, 0, 1)
        
        # Apply vignette
        result = frame.copy().astype(np.float32)
        for c in range(3):
            result[:, :, c] *= vignette
        
        return result.astype(np.uint8)
    
    def _copy_audio_with_ffmpeg(self, input_path: str, video_path: str, output_path: str):
        """Copy audio from original video using FFmpeg"""
        try:
            cmd = [
                'ffmpeg', '-i', video_path, '-i', input_path,
                '-c:v', 'copy', '-c:a', 'aac', '-map', '0:v:0', '-map', '1:a:0',
                '-shortest', '-y', output_path
            ]
            subprocess.run(cmd, check=True, capture_output=True)
        except subprocess.CalledProcessError as e:
            logger.warning(f"Could not copy audio: {e}")
            os.rename(video_path, output_path)


# Integration with AI Orchestration Engine
class AestheticScorerService:
    """Service wrapper for integration with AI orchestration"""
    
    def __init__(self):
        self.scorer = AestheticScorer()
        self.active = True
    
    async def process_video(self, video_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process video with aesthetic improvements"""
        try:
            input_path = video_data.get('input_path')
            output_path = video_data.get('output_path')
            improvement_level = video_data.get('improvement_level', 'standard')
            
            if not input_path or not output_path:
                return {"success": False, "error": "Missing input or output path"}
            
            # Apply aesthetic improvements
            result = self.scorer.analyze_and_improve_aesthetics(
                input_path=input_path,
                output_path=output_path,
                improvement_level=improvement_level
            )
            
            return result
            
        except Exception as e:
            logger.error(f"AestheticScorer service error: {e}")
            return {"success": False, "error": str(e)}
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get service health status"""
        return {
            "service": "AestheticScorer",
            "active": self.active,
            "analyzers_loaded": hasattr(self.scorer, 'face_cascade'),
            "temp_directory": str(self.scorer.temp_dir)
        }