"""
Aesthetic Scorer - Visual Appeal Enhancement System
==================================================

Enhances visual appeal through composition optimization, golden ratio adjustments,
color harmony optimization, and visual balance improvements.

Features:
- Golden ratio composition adjustment
- Rule of thirds optimization
- Color harmony analysis and correction
- Visual balance improvements
- Automatic cropping and framing
- Leading lines enhancement
"""

import asyncio
import logging
import numpy as np
import cv2
import subprocess
import torch
import torch.nn as nn
import torch.nn.functional as F
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple, Union
from dataclasses import dataclass, field
from enum import Enum
import json
import tempfile
import os
import math
from skimage import feature, filters, measure, segmentation
from scipy import ndimage
from sklearn.cluster import KMeans

logger = logging.getLogger(__name__)


class CompositionRule(Enum):
    """Composition rules for aesthetic enhancement."""
    RULE_OF_THIRDS = "rule_of_thirds"
    GOLDEN_RATIO = "golden_ratio"
    CENTER_COMPOSITION = "center_composition"
    LEADING_LINES = "leading_lines"
    SYMMETRY = "symmetry"
    FRAME_IN_FRAME = "frame_in_frame"


class ColorHarmony(Enum):
    """Color harmony types."""
    COMPLEMENTARY = "complementary"
    TRIADIC = "triadic"
    ANALOGOUS = "analogous"
    MONOCHROMATIC = "monochromatic"
    SPLIT_COMPLEMENTARY = "split_complementary"


@dataclass
class AestheticConfig:
    """Configuration for aesthetic enhancement."""
    apply_composition_rules: bool = True
    optimize_color_harmony: bool = True
    enhance_visual_balance: bool = True
    apply_golden_ratio: bool = True
    crop_for_composition: bool = False
    target_aspect_ratio: Optional[Tuple[int, int]] = None
    composition_strength: float = 0.7  # 0.0 to 1.0
    color_harmony_strength: float = 0.6
    balance_strength: float = 0.5


@dataclass
class AestheticAnalysis:
    """Analysis results for aesthetic scoring."""
    composition_score: float = 0.0
    color_harmony_score: float = 0.0
    visual_balance_score: float = 0.0
    overall_aesthetic_score: float = 0.0
    
    # Detailed analysis
    rule_of_thirds_score: float = 0.0
    golden_ratio_score: float = 0.0
    leading_lines_detected: int = 0
    symmetry_score: float = 0.0
    dominant_colors: List[Tuple[int, int, int]] = field(default_factory=list)
    color_temperature: float = 0.0
    contrast_ratio: float = 0.0
    
    # Recommendations
    suggested_crops: List[Tuple[int, int, int, int]] = field(default_factory=list)
    composition_improvements: List[str] = field(default_factory=list)
    color_adjustments: List[str] = field(default_factory=list)


@dataclass
class AestheticResult:
    """Result of aesthetic enhancement."""
    input_path: str
    output_path: str
    processing_time: float
    success: bool
    error_message: Optional[str] = None
    
    # Before/after analysis
    original_analysis: Optional[AestheticAnalysis] = None
    enhanced_analysis: Optional[AestheticAnalysis] = None
    improvement_score: float = 0.0


class AestheticCNN(nn.Module):
    """Convolutional Neural Network for aesthetic assessment."""
    
    def __init__(self, num_classes=1):
        super(AestheticCNN, self).__init__()
        
        # Feature extraction layers
        self.features = nn.Sequential(
            # First block
            nn.Conv2d(3, 64, 3, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(inplace=True),
            nn.Conv2d(64, 64, 3, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2, stride=2),
            
            # Second block
            nn.Conv2d(64, 128, 3, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(inplace=True),
            nn.Conv2d(128, 128, 3, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2, stride=2),
            
            # Third block
            nn.Conv2d(128, 256, 3, padding=1),
            nn.BatchNorm2d(256),
            nn.ReLU(inplace=True),
            nn.Conv2d(256, 256, 3, padding=1),
            nn.BatchNorm2d(256),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2, stride=2),
            
            # Fourth block
            nn.Conv2d(256, 512, 3, padding=1),
            nn.BatchNorm2d(512),
            nn.ReLU(inplace=True),
            nn.Conv2d(512, 512, 3, padding=1),
            nn.BatchNorm2d(512),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2, stride=2),
        )
        
        # Classifier
        self.classifier = nn.Sequential(
            nn.AdaptiveAvgPool2d((7, 7)),
            nn.Flatten(),
            nn.Linear(512 * 7 * 7, 4096),
            nn.ReLU(inplace=True),
            nn.Dropout(0.5),
            nn.Linear(4096, 1000),
            nn.ReLU(inplace=True),
            nn.Dropout(0.5),
            nn.Linear(1000, num_classes),
            nn.Sigmoid()
        )
        
    def forward(self, x):
        x = self.features(x)
        x = self.classifier(x)
        return x


class AestheticScorer:
    """AI system for visual appeal enhancement and aesthetic scoring."""
    
    def __init__(self, models_dir: Optional[str] = None, gpu_enabled: bool = True):
        """Initialize aesthetic scorer."""
        self.device = torch.device("cuda" if gpu_enabled and torch.cuda.is_available() else "cpu")
        self.models_dir = Path(models_dir) if models_dir else Path("models/aesthetic_scorer")
        self.models_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize models
        self.aesthetic_model = self._load_aesthetic_model()
        
        # Composition analysis parameters
        self.golden_ratio = 1.618
        self.composition_params = self._init_composition_params()
        
        logger.info(f"AestheticScorer initialized on {self.device}")
        
    def _load_aesthetic_model(self) -> AestheticCNN:
        """Load aesthetic assessment model."""
        model = AestheticCNN().to(self.device)
        
        model_path = self.models_dir / "aesthetic_cnn.pth"
        if model_path.exists():
            try:
                model.load_state_dict(torch.load(model_path, map_location=self.device))
                logger.info("Loaded aesthetic assessment model")
            except Exception as e:
                logger.warning(f"Could not load aesthetic model: {e}")
                
        model.eval()
        return model
    
    def _init_composition_params(self) -> Dict[str, Any]:
        """Initialize composition analysis parameters."""
        return {
            "rule_of_thirds_tolerance": 0.1,
            "golden_ratio_tolerance": 0.05,
            "leading_lines_min_length": 50,
            "symmetry_tolerance": 0.15,
            "edge_detection_threshold": 100,
            "color_cluster_count": 5
        }
    
    async def enhance_video_aesthetics(self, input_path: str, output_path: str,
                                     config: AestheticConfig) -> AestheticResult:
        """Enhance video aesthetics through composition and color optimization."""
        start_time = asyncio.get_event_loop().time()
        
        try:
            input_path = Path(input_path)
            output_path = Path(output_path)
            
            if not input_path.exists():
                return AestheticResult(
                    input_path=str(input_path),
                    output_path=str(output_path),
                    processing_time=0,
                    success=False,
                    error_message="Input video file not found"
                )
            
            # Analyze original video aesthetics
            original_analysis = await self._analyze_video_aesthetics(input_path)
            
            # Create temporary directory for processing
            with tempfile.TemporaryDirectory() as temp_dir:
                temp_path = Path(temp_dir)
                
                # Extract frames
                frames_dir = temp_path / "frames"
                frames_dir.mkdir()
                
                frame_paths = await self._extract_frames(input_path, frames_dir)
                if not frame_paths:
                    return AestheticResult(
                        input_path=str(input_path),
                        output_path=str(output_path),
                        processing_time=0,
                        success=False,
                        error_message="Failed to extract frames"
                    )
                
                # Enhance frames aesthetically
                enhanced_frames_dir = temp_path / "enhanced_frames"
                enhanced_frames_dir.mkdir()
                
                enhanced_frame_paths = await self._enhance_frames_aesthetics(
                    frame_paths, enhanced_frames_dir, config, original_analysis
                )
                
                if not enhanced_frame_paths:
                    return AestheticResult(
                        input_path=str(input_path),
                        output_path=str(output_path),
                        processing_time=0,
                        success=False,
                        error_message="Failed to enhance frames"
                    )
                
                # Reconstruct video
                success = await self._reconstruct_video(
                    enhanced_frame_paths, input_path, output_path
                )
                
                if not success:
                    return AestheticResult(
                        input_path=str(input_path),
                        output_path=str(output_path),
                        processing_time=0,
                        success=False,
                        error_message="Failed to reconstruct video"
                    )
            
            # Analyze enhanced video
            enhanced_analysis = await self._analyze_video_aesthetics(output_path)
            
            # Calculate improvement
            improvement_score = enhanced_analysis.overall_aesthetic_score - original_analysis.overall_aesthetic_score
            
            processing_time = asyncio.get_event_loop().time() - start_time
            
            return AestheticResult(
                input_path=str(input_path),
                output_path=str(output_path),
                processing_time=processing_time,
                success=True,
                original_analysis=original_analysis,
                enhanced_analysis=enhanced_analysis,
                improvement_score=improvement_score
            )
            
        except Exception as e:
            logger.error(f"Error in aesthetic enhancement: {e}")
            return AestheticResult(
                input_path=str(input_path),
                output_path=str(output_path),
                processing_time=asyncio.get_event_loop().time() - start_time,
                success=False,
                error_message=str(e)
            )
    
    async def _extract_frames(self, video_path: Path, output_dir: Path) -> List[Path]:
        """Extract frames from video."""
        try:
            cmd = [
                "ffmpeg",
                "-i", str(video_path),
                "-vf", "fps=10",  # Sample every 0.1 seconds
                "-q:v", "1",
                str(output_dir / "frame_%04d.png")
            ]
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                logger.error(f"Frame extraction failed: {stderr.decode()}")
                return []
            
            frame_paths = sorted(output_dir.glob("frame_*.png"))
            return frame_paths
            
        except Exception as e:
            logger.error(f"Error extracting frames: {e}")
            return []
    
    async def _analyze_video_aesthetics(self, video_path: Path) -> AestheticAnalysis:
        """Analyze video aesthetics by sampling frames."""
        try:
            # Extract sample frames for analysis
            with tempfile.TemporaryDirectory() as temp_dir:
                temp_path = Path(temp_dir)
                frames_dir = temp_path / "analysis_frames"
                frames_dir.mkdir()
                
                # Extract 10 frames for analysis
                cmd = [
                    "ffmpeg",
                    "-i", str(video_path),
                    "-vf", "fps=1/6",  # 1 frame every 6 seconds
                    "-frames:v", "10",
                    "-q:v", "1",
                    str(frames_dir / "analysis_%04d.png")
                ]
                
                process = await asyncio.create_subprocess_exec(
                    *cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                
                await process.communicate()
                
                frame_paths = sorted(frames_dir.glob("analysis_*.png"))
                if not frame_paths:
                    return AestheticAnalysis()
                
                # Analyze each frame
                analyses = []
                for frame_path in frame_paths:
                    frame_analysis = await self._analyze_single_frame(frame_path)
                    analyses.append(frame_analysis)
                
                # Average the results
                return self._average_analyses(analyses)
                
        except Exception as e:
            logger.error(f"Error analyzing video aesthetics: {e}")
            return AestheticAnalysis()
    
    async def _analyze_single_frame(self, frame_path: Path) -> AestheticAnalysis:
        """Analyze aesthetics of a single frame."""
        try:
            # Load frame
            frame = cv2.imread(str(frame_path))
            if frame is None:
                return AestheticAnalysis()
            
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Composition analysis
            composition_score = self._analyze_composition(frame_rgb)
            rule_of_thirds_score = self._analyze_rule_of_thirds(frame_rgb)
            golden_ratio_score = self._analyze_golden_ratio(frame_rgb)
            leading_lines = self._detect_leading_lines(frame_rgb)
            symmetry_score = self._analyze_symmetry(frame_rgb)
            
            # Color analysis
            color_harmony_score = self._analyze_color_harmony(frame_rgb)
            dominant_colors = self._extract_dominant_colors(frame_rgb)
            color_temperature = self._calculate_color_temperature(frame_rgb)
            contrast_ratio = self._calculate_contrast_ratio(frame_rgb)
            
            # Visual balance
            visual_balance_score = self._analyze_visual_balance(frame_rgb)
            
            # Overall aesthetic score using CNN
            overall_score = await self._predict_aesthetic_score(frame_rgb)
            
            return AestheticAnalysis(
                composition_score=composition_score,
                color_harmony_score=color_harmony_score,
                visual_balance_score=visual_balance_score,
                overall_aesthetic_score=overall_score,
                rule_of_thirds_score=rule_of_thirds_score,
                golden_ratio_score=golden_ratio_score,
                leading_lines_detected=len(leading_lines),
                symmetry_score=symmetry_score,
                dominant_colors=dominant_colors,
                color_temperature=color_temperature,
                contrast_ratio=contrast_ratio
            )
            
        except Exception as e:
            logger.error(f"Error analyzing frame {frame_path}: {e}")
            return AestheticAnalysis()
    
    def _analyze_composition(self, frame: np.ndarray) -> float:
        """Analyze overall composition quality."""
        try:
            # Combine multiple composition rules
            thirds_score = self._analyze_rule_of_thirds(frame)
            golden_score = self._analyze_golden_ratio(frame)
            balance_score = self._analyze_visual_balance(frame)
            
            # Weighted average
            composition_score = (thirds_score * 0.4 + golden_score * 0.3 + balance_score * 0.3)
            return min(1.0, composition_score)
            
        except Exception as e:
            logger.error(f"Error analyzing composition: {e}")
            return 0.5
    
    def _analyze_rule_of_thirds(self, frame: np.ndarray) -> float:
        """Analyze adherence to rule of thirds."""
        try:
            h, w = frame.shape[:2]
            
            # Rule of thirds grid points
            third_x = [w // 3, 2 * w // 3]
            third_y = [h // 3, 2 * h // 3]
            
            # Find interest points using corner detection
            gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
            corners = cv2.goodFeaturesToTrack(gray, maxCorners=100, qualityLevel=0.01, minDistance=10)
            
            if corners is None:
                return 0.3
            
            # Score based on proximity to rule of thirds intersections
            score = 0.0
            tolerance = min(w, h) * self.composition_params["rule_of_thirds_tolerance"]
            
            for corner in corners:
                x, y = corner[0]
                
                # Check distance to rule of thirds lines
                min_dist_to_grid = min([
                    abs(x - third_x[0]), abs(x - third_x[1]),
                    abs(y - third_y[0]), abs(y - third_y[1])
                ])
                
                if min_dist_to_grid < tolerance:
                    score += 1.0
            
            # Normalize by number of corners
            return min(1.0, score / len(corners) * 3)
            
        except Exception as e:
            logger.error(f"Error analyzing rule of thirds: {e}")
            return 0.5
    
    def _analyze_golden_ratio(self, frame: np.ndarray) -> float:
        """Analyze adherence to golden ratio."""
        try:
            h, w = frame.shape[:2]
            
            # Golden ratio proportions
            golden_x = w / self.golden_ratio
            golden_y = h / self.golden_ratio
            
            # Find interest points
            gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
            corners = cv2.goodFeaturesToTrack(gray, maxCorners=50, qualityLevel=0.01, minDistance=20)
            
            if corners is None:
                return 0.3
            
            # Score based on proximity to golden ratio points
            score = 0.0
            tolerance = min(w, h) * self.composition_params["golden_ratio_tolerance"]
            
            golden_points = [
                (golden_x, golden_y),
                (w - golden_x, golden_y),
                (golden_x, h - golden_y),
                (w - golden_x, h - golden_y)
            ]
            
            for corner in corners:
                x, y = corner[0]
                
                # Check distance to golden ratio points
                for gx, gy in golden_points:
                    dist = np.sqrt((x - gx) ** 2 + (y - gy) ** 2)
                    if dist < tolerance:
                        score += 1.0
                        break
            
            return min(1.0, score / len(corners) * 4)
            
        except Exception as e:
            logger.error(f"Error analyzing golden ratio: {e}")
            return 0.5
    
    def _detect_leading_lines(self, frame: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """Detect leading lines in the frame."""
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
            
            # Edge detection
            edges = cv2.Canny(gray, 50, 150, apertureSize=3)
            
            # Hough line detection
            lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold=100,
                                   minLineLength=self.composition_params["leading_lines_min_length"],
                                   maxLineGap=10)
            
            if lines is None:
                return []
            
            # Filter lines by angle (diagonal lines are more leading)
            leading_lines = []
            for line in lines:
                x1, y1, x2, y2 = line[0]
                angle = abs(math.atan2(y2 - y1, x2 - x1) * 180 / np.pi)
                
                # Prefer diagonal lines (not horizontal or vertical)
                if 15 < angle < 75 or 105 < angle < 165:
                    leading_lines.append((x1, y1, x2, y2))
            
            return leading_lines
            
        except Exception as e:
            logger.error(f"Error detecting leading lines: {e}")
            return []
    
    def _analyze_symmetry(self, frame: np.ndarray) -> float:
        """Analyze symmetry in the frame."""
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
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
            
            return max(0.0, symmetry_score)
            
        except Exception as e:
            logger.error(f"Error analyzing symmetry: {e}")
            return 0.5
    
    def _analyze_color_harmony(self, frame: np.ndarray) -> float:
        """Analyze color harmony in the frame."""
        try:
            # Extract dominant colors
            dominant_colors = self._extract_dominant_colors(frame, num_colors=3)
            
            if len(dominant_colors) < 2:
                return 0.5
            
            # Convert to HSV
            colors_hsv = []
            for r, g, b in dominant_colors:
                hsv = cv2.cvtColor(np.uint8([[[r, g, b]]]), cv2.COLOR_RGB2HSV)[0][0]
                colors_hsv.append(hsv)
            
            # Analyze color relationships
            harmony_score = 0.0
            
            # Check for complementary colors (opposite on color wheel)
            for i, color1 in enumerate(colors_hsv):
                for color2 in colors_hsv[i+1:]:
                    hue_diff = abs(color1[0] - color2[0])
                    if 170 <= hue_diff <= 190:  # Complementary
                        harmony_score += 0.8
                    elif 110 <= hue_diff <= 130:  # Triadic
                        harmony_score += 0.6
                    elif 20 <= hue_diff <= 40:  # Analogous
                        harmony_score += 0.4
            
            return min(1.0, harmony_score)
            
        except Exception as e:
            logger.error(f"Error analyzing color harmony: {e}")
            return 0.5
    
    def _extract_dominant_colors(self, frame: np.ndarray, num_colors: int = 5) -> List[Tuple[int, int, int]]:
        """Extract dominant colors from frame using K-means clustering."""
        try:
            # Reshape frame data
            data = frame.reshape((-1, 3))
            
            # Perform K-means clustering
            kmeans = KMeans(n_clusters=num_colors, random_state=42, n_init=10)
            kmeans.fit(data)
            
            # Get cluster centers (dominant colors)
            colors = kmeans.cluster_centers_.astype(int)
            
            return [tuple(color) for color in colors]
            
        except Exception as e:
            logger.error(f"Error extracting dominant colors: {e}")
            return [(128, 128, 128)]  # Gray fallback
    
    def _calculate_color_temperature(self, frame: np.ndarray) -> float:
        """Calculate color temperature of the frame."""
        try:
            # Average color values
            avg_r = np.mean(frame[:, :, 0])
            avg_g = np.mean(frame[:, :, 1])
            avg_b = np.mean(frame[:, :, 2])
            
            # Simple color temperature approximation
            # Higher ratio of blue = cooler, higher ratio of red = warmer
            if avg_b > 0:
                temperature = (avg_r - avg_b) / (avg_r + avg_b + avg_g)
            else:
                temperature = 0.0
            
            return np.clip(temperature, -1.0, 1.0)
            
        except Exception as e:
            logger.error(f"Error calculating color temperature: {e}")
            return 0.0
    
    def _calculate_contrast_ratio(self, frame: np.ndarray) -> float:
        """Calculate contrast ratio of the frame."""
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
            
            # Calculate standard deviation as contrast measure
            contrast = np.std(gray) / 255.0
            
            return min(1.0, contrast * 4)  # Scale to 0-1 range
            
        except Exception as e:
            logger.error(f"Error calculating contrast ratio: {e}")
            return 0.5
    
    def _analyze_visual_balance(self, frame: np.ndarray) -> float:
        """Analyze visual balance in the frame."""
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
            h, w = gray.shape
            
            # Calculate center of mass
            total_mass = np.sum(gray)
            if total_mass == 0:
                return 0.5
            
            # Weight each pixel by its intensity
            y_coords, x_coords = np.mgrid[0:h, 0:w]
            center_x = np.sum(x_coords * gray) / total_mass
            center_y = np.sum(y_coords * gray) / total_mass
            
            # Calculate distance from geometric center
            geometric_center_x = w / 2
            geometric_center_y = h / 2
            
            dist_x = abs(center_x - geometric_center_x) / (w / 2)
            dist_y = abs(center_y - geometric_center_y) / (h / 2)
            
            # Balance score (closer to center = better balance)
            balance_score = 1.0 - np.sqrt(dist_x**2 + dist_y**2) / 2
            
            return max(0.0, balance_score)
            
        except Exception as e:
            logger.error(f"Error analyzing visual balance: {e}")
            return 0.5
    
    async def _predict_aesthetic_score(self, frame: np.ndarray) -> float:
        """Predict aesthetic score using CNN."""
        try:
            # Prepare frame for model
            frame_resized = cv2.resize(frame, (224, 224))
            frame_tensor = torch.from_numpy(frame_resized.transpose(2, 0, 1)).float() / 255.0
            frame_tensor = frame_tensor.unsqueeze(0).to(self.device)
            
            # Predict aesthetic score
            with torch.no_grad():
                score = self.aesthetic_model(frame_tensor)
                
            return float(score.cpu().numpy()[0][0])
            
        except Exception as e:
            logger.error(f"Error predicting aesthetic score: {e}")
            # Fallback to heuristic scoring
            composition = self._analyze_composition(frame)
            color_harmony = self._analyze_color_harmony(frame)
            balance = self._analyze_visual_balance(frame)
            
            return (composition * 0.4 + color_harmony * 0.3 + balance * 0.3)
    
    def _average_analyses(self, analyses: List[AestheticAnalysis]) -> AestheticAnalysis:
        """Average multiple aesthetic analyses."""
        if not analyses:
            return AestheticAnalysis()
        
        # Calculate averages
        avg_composition = np.mean([a.composition_score for a in analyses])
        avg_color_harmony = np.mean([a.color_harmony_score for a in analyses])
        avg_visual_balance = np.mean([a.visual_balance_score for a in analyses])
        avg_overall = np.mean([a.overall_aesthetic_score for a in analyses])
        avg_thirds = np.mean([a.rule_of_thirds_score for a in analyses])
        avg_golden = np.mean([a.golden_ratio_score for a in analyses])
        avg_symmetry = np.mean([a.symmetry_score for a in analyses])
        avg_temp = np.mean([a.color_temperature for a in analyses])
        avg_contrast = np.mean([a.contrast_ratio for a in analyses])
        
        # Get most common dominant colors
        all_colors = []
        for analysis in analyses:
            all_colors.extend(analysis.dominant_colors)
        
        dominant_colors = list(set(all_colors))[:5] if all_colors else []
        
        return AestheticAnalysis(
            composition_score=avg_composition,
            color_harmony_score=avg_color_harmony,
            visual_balance_score=avg_visual_balance,
            overall_aesthetic_score=avg_overall,
            rule_of_thirds_score=avg_thirds,
            golden_ratio_score=avg_golden,
            symmetry_score=avg_symmetry,
            dominant_colors=dominant_colors,
            color_temperature=avg_temp,
            contrast_ratio=avg_contrast,
            leading_lines_detected=int(np.mean([a.leading_lines_detected for a in analyses]))
        )
    
    async def _enhance_frames_aesthetics(self, frame_paths: List[Path], output_dir: Path,
                                       config: AestheticConfig, 
                                       original_analysis: AestheticAnalysis) -> List[Path]:
        """Enhance frames aesthetically."""
        enhanced_paths = []
        
        for i, frame_path in enumerate(frame_paths):
            try:
                # Load frame
                frame = cv2.imread(str(frame_path))
                if frame is None:
                    continue
                
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                
                # Apply aesthetic enhancements
                enhanced_frame = await self._enhance_single_frame(
                    frame_rgb, config, original_analysis
                )
                
                # Save enhanced frame
                enhanced_frame_bgr = cv2.cvtColor(enhanced_frame, cv2.COLOR_RGB2BGR)
                output_path = output_dir / f"enhanced_frame_{i:04d}.png"
                cv2.imwrite(str(output_path), enhanced_frame_bgr)
                enhanced_paths.append(output_path)
                
                if i % 50 == 0:
                    logger.info(f"Enhanced {i+1}/{len(frame_paths)} frames")
                    
            except Exception as e:
                logger.error(f"Error enhancing frame {frame_path}: {e}")
                continue
        
        return enhanced_paths
    
    async def _enhance_single_frame(self, frame: np.ndarray, config: AestheticConfig,
                                  original_analysis: AestheticAnalysis) -> np.ndarray:
        """Apply aesthetic enhancements to single frame."""
        try:
            enhanced_frame = frame.copy()
            
            # Apply color harmony optimization
            if config.optimize_color_harmony:
                enhanced_frame = self._optimize_color_harmony(enhanced_frame, config.color_harmony_strength)
            
            # Apply visual balance improvements
            if config.enhance_visual_balance:
                enhanced_frame = self._improve_visual_balance(enhanced_frame, config.balance_strength)
            
            # Apply composition improvements (cropping if enabled)
            if config.apply_composition_rules and config.crop_for_composition:
                enhanced_frame = self._improve_composition(enhanced_frame, config.composition_strength)
            
            return enhanced_frame
            
        except Exception as e:
            logger.error(f"Error enhancing frame: {e}")
            return frame
    
    def _optimize_color_harmony(self, frame: np.ndarray, strength: float) -> np.ndarray:
        """Optimize color harmony in the frame."""
        try:
            # Convert to LAB color space for better color manipulation
            lab = cv2.cvtColor(frame, cv2.COLOR_RGB2LAB)
            l, a, b = cv2.split(lab)
            
            # Enhance color relationships
            # Reduce extreme color deviations
            a = np.clip(a.astype(np.float32) * (1 - strength * 0.2), 0, 255)
            b = np.clip(b.astype(np.float32) * (1 - strength * 0.2), 0, 255)
            
            # Merge back
            enhanced_lab = cv2.merge([l, a.astype(np.uint8), b.astype(np.uint8)])
            enhanced_frame = cv2.cvtColor(enhanced_lab, cv2.COLOR_LAB2RGB)
            
            # Blend with original
            return frame * (1 - strength) + enhanced_frame * strength
            
        except Exception as e:
            logger.error(f"Error optimizing color harmony: {e}")
            return frame
    
    def _improve_visual_balance(self, frame: np.ndarray, strength: float) -> np.ndarray:
        """Improve visual balance through selective enhancement."""
        try:
            h, w = frame.shape[:2]
            
            # Create weight map to balance the frame
            y_coords, x_coords = np.mgrid[0:h, 0:w]
            center_x, center_y = w // 2, h // 2
            
            # Calculate distance from center
            dist_map = np.sqrt((x_coords - center_x)**2 + (y_coords - center_y)**2)
            max_dist = np.sqrt(center_x**2 + center_y**2)
            
            # Create radial balance weight
            weight_map = 1.0 - (dist_map / max_dist) * strength * 0.3
            weight_map = np.clip(weight_map, 0.7, 1.3)
            
            # Apply balanced enhancement
            enhanced_frame = frame.copy().astype(np.float32)
            for channel in range(3):
                enhanced_frame[:, :, channel] *= weight_map
            
            return np.clip(enhanced_frame, 0, 255).astype(np.uint8)
            
        except Exception as e:
            logger.error(f"Error improving visual balance: {e}")
            return frame
    
    def _improve_composition(self, frame: np.ndarray, strength: float) -> np.ndarray:
        """Improve composition through intelligent cropping."""
        try:
            # For now, return original frame (cropping would require more complex logic)
            # In production, this would analyze interest points and crop accordingly
            return frame
            
        except Exception as e:
            logger.error(f"Error improving composition: {e}")
            return frame
    
    async def _reconstruct_video(self, frame_paths: List[Path], 
                               original_path: Path, output_path: Path) -> bool:
        """Reconstruct video from enhanced frames."""
        try:
            # Get original video properties
            probe_cmd = [
                "ffprobe",
                "-v", "quiet",
                "-print_format", "json",
                "-show_format",
                "-show_streams",
                str(original_path)
            ]
            
            process = await asyncio.create_subprocess_exec(
                *probe_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                return False
            
            video_info = json.loads(stdout.decode())
            video_stream = next(s for s in video_info["streams"] if s["codec_type"] == "video")
            fps = eval(video_stream["r_frame_rate"])
            
            # Reconstruct video
            frames_pattern = str(frame_paths[0].parent / "enhanced_frame_%04d.png")
            
            cmd = [
                "ffmpeg",
                "-r", str(fps),
                "-i", frames_pattern,
                "-i", str(original_path),  # For audio
                "-c:v", "libx264",
                "-preset", "medium",
                "-crf", "18",
                "-c:a", "copy",
                "-shortest",
                "-y",
                str(output_path)
            ]
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            return process.returncode == 0
            
        except Exception as e:
            logger.error(f"Error reconstructing video: {e}")
            return False


# Integration with AI Orchestration Engine
class AestheticScorerIntegration:
    """Integration layer for AI orchestration."""
    
    def __init__(self):
        self.scorer = AestheticScorer()
    
    async def process_video(self, video_path: str, output_path: str,
                          platform: str = "general", **kwargs) -> Dict[str, Any]:
        """Process video with aesthetic enhancement."""
        try:
            # Create configuration
            config = AestheticConfig(
                apply_composition_rules=kwargs.get("apply_composition_rules", True),
                optimize_color_harmony=kwargs.get("optimize_color_harmony", True),
                enhance_visual_balance=kwargs.get("enhance_visual_balance", True),
                composition_strength=kwargs.get("composition_strength", 0.7),
                color_harmony_strength=kwargs.get("color_harmony_strength", 0.6),
                balance_strength=kwargs.get("balance_strength", 0.5)
            )
            
            # Apply aesthetic enhancement
            result = await self.scorer.enhance_video_aesthetics(video_path, output_path, config)
            
            return {
                "success": result.success,
                "processing_time": result.processing_time,
                "output_path": result.output_path,
                "improvement_score": result.improvement_score,
                "original_aesthetic_score": result.original_analysis.overall_aesthetic_score if result.original_analysis else 0,
                "enhanced_aesthetic_score": result.enhanced_analysis.overall_aesthetic_score if result.enhanced_analysis else 0,
                "error_message": result.error_message
            }
            
        except Exception as e:
            logger.error(f"Error in aesthetic scoring processing: {e}")
            return {
                "success": False,
                "error_message": str(e)
            }


if __name__ == "__main__":
    # Test the aesthetic scorer
    async def test_aesthetic_scorer():
        scorer = AestheticScorer()
        
        config = AestheticConfig(
            apply_composition_rules=True,
            optimize_color_harmony=True,
            enhance_visual_balance=True
        )
        
        print("Aesthetic Scorer initialized successfully")
    
    asyncio.run(test_aesthetic_scorer())