"""
System 08: Color Analysis Engine - Main Implementation
====================================================

Production-ready color analysis system that extracts dominant colors,
analyzes color psychology/mood, detects color transitions, and provides 
engagement scoring based on color theory.

Features:
- K-means clustering for dominant color extraction
- RGB to HSV conversion and color space analysis  
- Frame sampling for performance optimization
- Color psychology and mood analysis
- Color transition detection with timeline
- Engagement scoring based on color research
- Performance optimized for real-time processing

Author: Auriel AI Systems Team
Version: 1.0.0
System ID: 08
"""

import cv2
import numpy as np
import logging
import time
import asyncio
import gc
from typing import Dict, List, Any, Optional, Tuple, Union
from pathlib import Path
from datetime import datetime, timedelta
from dataclasses import dataclass
import yaml
import colorsys
import math

# Scientific computing imports
from sklearn.cluster import KMeans
from sklearn.utils import shuffle
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors

# Base system imports
import sys
sys.path.append(str(Path(__file__).parent.parent.parent))
from agents.ai_ml.core.base_ai_system import BaseAISystem

logger = logging.getLogger(__name__)

@dataclass
class ColorInfo:
    """Represents a single color with all its properties"""
    rgb: Tuple[int, int, int]
    hex: str
    hsv: Tuple[float, float, float]
    percentage: float
    pixel_count: int
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'rgb': list(self.rgb),
            'hex': self.hex,
            'hsv': list(self.hsv),
            'percentage': round(self.percentage, 3),
            'pixel_count': self.pixel_count
        }

@dataclass  
class ColorTransition:
    """Represents a color transition event"""
    timestamp: float
    frame_index: int
    change_magnitude: float
    dominant_color_before: ColorInfo
    dominant_color_after: ColorInfo
    transition_type: str  # 'gradual', 'abrupt', 'scene_boundary'
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'timestamp': self.timestamp,
            'frame_index': self.frame_index,
            'change_magnitude': round(self.change_magnitude, 3),
            'dominant_color_before': self.dominant_color_before.to_dict(),
            'dominant_color_after': self.dominant_color_after.to_dict(),
            'transition_type': self.transition_type
        }

@dataclass
class MoodAnalysis:
    """Color psychology and mood analysis results"""
    dominant_mood: str
    mood_confidence: float
    warm_percentage: float
    cool_percentage: float
    neutral_percentage: float
    energy_score: float  # 0-1 scale
    engagement_score: float  # 0-1 scale
    psychological_attributes: List[str]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'dominant_mood': self.dominant_mood,
            'mood_confidence': round(self.mood_confidence, 3),
            'warm_percentage': round(self.warm_percentage, 3),
            'cool_percentage': round(self.cool_percentage, 3),
            'neutral_percentage': round(self.neutral_percentage, 3),
            'energy_score': round(self.energy_score, 3),
            'engagement_score': round(self.engagement_score, 3),
            'psychological_attributes': self.psychological_attributes
        }

@dataclass
class FrameColorAnalysis:
    """Complete color analysis for a single frame"""
    frame_index: int
    timestamp: float
    dominant_colors: List[ColorInfo]
    average_color: ColorInfo
    color_variety_score: float
    brightness_score: float
    saturation_score: float
    mood_analysis: MoodAnalysis
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'frame_index': self.frame_index,
            'timestamp': self.timestamp,
            'dominant_colors': [c.to_dict() for c in self.dominant_colors],
            'average_color': self.average_color.to_dict(),
            'color_variety_score': round(self.color_variety_score, 3),
            'brightness_score': round(self.brightness_score, 3),
            'saturation_score': round(self.saturation_score, 3),
            'mood_analysis': self.mood_analysis.to_dict()
        }

@dataclass
class VideoColorAnalysis:
    """Complete color analysis results for entire video"""
    video_path: str
    total_frames: int
    processed_frames: int
    frame_analyses: List[FrameColorAnalysis]
    color_timeline: List[ColorTransition]
    overall_mood: MoodAnalysis
    dominant_color_palette: List[ColorInfo]
    processing_stats: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'video_path': self.video_path,
            'total_frames': self.total_frames,
            'processed_frames': self.processed_frames,
            'frame_analyses': [f.to_dict() for f in self.frame_analyses],
            'color_timeline': [t.to_dict() for t in self.color_timeline],
            'overall_mood': self.overall_mood.to_dict(),
            'dominant_color_palette': [c.to_dict() for c in self.dominant_color_palette],
            'processing_stats': self.processing_stats
        }

class ColorAnalysisEngine(BaseAISystem):
    """
    System 08: Color Analysis Engine
    
    Advanced color analysis system with K-means clustering, color psychology,
    mood analysis, and transition detection optimized for video processing.
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize Color Analysis Engine"""
        
        # Load system configuration
        config_path = Path(__file__).parent / 'config.yaml'
        if config_path.exists():
            with open(config_path, 'r') as f:
                system_config = yaml.safe_load(f)
        else:
            system_config = self._get_default_config()
        
        # Merge with provided config
        if config:
            system_config = self._merge_configs(system_config, config)
        
        # Initialize base system
        super().__init__(system_config)
        
        # System identification
        self.system_id = "08"
        self.system_name = "Color Analysis Engine"
        self._version = "1.0.0"  # Use _version to set the property
        self.system_type = "video_analysis"
        
        # Extract configuration parameters
        self.color_config = system_config.get('color_analysis', {})
        self.performance_config = system_config.get('performance', {})
        self.psychology_config = system_config.get('color_psychology', {})
        self.transition_config = system_config.get('transition_detection', {})
        self.output_config = system_config.get('output', {})
        self.fallback_config = system_config.get('fallback', {})
        
        # K-means parameters
        self.n_clusters = self.color_config.get('n_clusters', 5)
        self.max_iterations = self.color_config.get('max_iterations', 300)
        self.tolerance = self.color_config.get('tolerance', 1e-4)
        
        # Performance parameters
        self.target_width = self.performance_config.get('target_width', 150)
        self.target_height = self.performance_config.get('target_height', 150)
        self.sample_rate = self.color_config.get('frame_sampling', {}).get('sample_rate', 15)
        self.max_frames = self.color_config.get('frame_sampling', {}).get('max_frames', 300)
        
        # Processing state
        self.kmeans_model = None
        self.is_initialized = False
        
        logger.info(f"Initialized {self.system_name} v{self.version} - System ID: {self.system_id}")
    
    def _merge_configs(self, base_config: Dict, override_config: Dict) -> Dict:
        """Deep merge configuration dictionaries"""
        result = base_config.copy()
        for key, value in override_config.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._merge_configs(result[key], value)
            else:
                result[key] = value
        return result
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration if config file is not available"""
        return {
            'color_analysis': {
                'n_clusters': 5,
                'max_iterations': 300,
                'tolerance': 1e-4,
                'frame_sampling': {'sample_rate': 15, 'max_frames': 300}
            },
            'performance': {
                'target_width': 150,
                'target_height': 150,
                'batch_size': 32
            },
            'color_psychology': {
                'engagement_weights': {
                    'saturation_weight': 0.4,
                    'brightness_weight': 0.3,
                    'color_variety_weight': 0.2,
                    'transition_weight': 0.1
                }
            },
            'transition_detection': {
                'rgb_distance_threshold': 50,
                'dominant_color_threshold': 0.3
            }
        }
    
    async def _initialize_system(self):
        """Initialize color analysis components"""
        try:
            # Initialize K-means model
            self.kmeans_model = KMeans(
                n_clusters=self.n_clusters,
                max_iter=self.max_iterations,
                tol=self.tolerance,
                n_init=10,
                random_state=42
            )
            
            self.is_initialized = True
            logger.info("Color Analysis Engine initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize Color Analysis Engine: {e}")
            return False
    
    def _process_request(self, request_data: Any) -> Dict[str, Any]:
        """
        Process color analysis request
        
        Args:
            request_data: Video path string or configuration dict
            
        Returns:
            Color analysis results
        """
        try:
            # Parse input
            if isinstance(request_data, str):
                video_path = request_data
                config_overrides = {}
            elif isinstance(request_data, dict):
                video_path = request_data.get('video_path')
                config_overrides = request_data.get('config', {})
            else:
                raise ValueError(f"Unsupported input type: {type(request_data)}")
            
            if not video_path:
                raise ValueError("No video_path provided")
            
            # Validate video file
            if not Path(video_path).exists():
                raise FileNotFoundError(f"Video file not found: {video_path}")
            
            # Run synchronous processing (for now)
            result = asyncio.run(self._analyze_video_colors(video_path, config_overrides))
            
            return result.to_dict()
            
        except Exception as e:
            logger.error(f"Color analysis request failed: {e}")
            return self._create_error_response(str(e))
    
    async def _analyze_video_colors(self, video_path: str, config_overrides: Dict = None) -> VideoColorAnalysis:
        """Main video color analysis pipeline"""
        start_time = time.time()
        
        # Initialize if needed
        if not self.is_initialized:
            await self._initialize_system()
        
        logger.info(f"Starting color analysis for: {video_path}")
        
        try:
            # Open video
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                raise ValueError(f"Cannot open video file: {video_path}")
            
            # Get video properties
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            
            # Process frames
            frame_analyses = []
            frame_count = 0
            processed_frames = 0
            
            logger.info(f"Processing {total_frames} frames at {fps:.2f} FPS")
            
            while processed_frames < self.max_frames and frame_count < total_frames:
                ret, frame = cap.read()
                if not ret:
                    break
                
                # Sample frames for performance
                if frame_count % self.sample_rate != 0:
                    frame_count += 1
                    continue
                
                # Analyze frame colors
                timestamp = frame_count / fps
                frame_analysis = await self._analyze_frame_colors(
                    frame, frame_count, timestamp
                )
                
                frame_analyses.append(frame_analysis)
                processed_frames += 1
                
                # Progress logging
                if processed_frames % 20 == 0:
                    progress = (processed_frames / min(self.max_frames, total_frames // self.sample_rate)) * 100
                    logger.info(f"Color analysis progress: {progress:.1f}%")
                
                frame_count += 1
                
                # Memory management
                if processed_frames % 50 == 0:
                    gc.collect()
            
            cap.release()
            
            # Generate color timeline and transitions
            color_timeline = self._detect_color_transitions(frame_analyses)
            
            # Calculate overall mood and palette
            overall_mood = self._calculate_overall_mood(frame_analyses)
            dominant_palette = self._extract_dominant_palette(frame_analyses)
            
            # Processing statistics
            processing_time = time.time() - start_time
            processing_stats = {
                'processing_time_seconds': round(processing_time, 3),
                'frames_per_second': round(processed_frames / processing_time, 2),
                'sample_rate_used': self.sample_rate,
                'memory_efficient': True,
                'algorithm_version': '1.0.0'
            }
            
            logger.info(f"Color analysis complete: {processed_frames} frames in {processing_time:.2f}s")
            
            return VideoColorAnalysis(
                video_path=video_path,
                total_frames=total_frames,
                processed_frames=processed_frames,
                frame_analyses=frame_analyses,
                color_timeline=color_timeline,
                overall_mood=overall_mood,
                dominant_color_palette=dominant_palette,
                processing_stats=processing_stats
            )
            
        except Exception as e:
            logger.error(f"Video color analysis failed: {e}")
            raise
    
    async def _analyze_frame_colors(self, frame: np.ndarray, frame_index: int, timestamp: float) -> FrameColorAnalysis:
        """Analyze colors in a single frame"""
        
        # Resize frame for performance
        resized_frame = cv2.resize(frame, (self.target_width, self.target_height))
        
        # Convert BGR to RGB
        rgb_frame = cv2.cvtColor(resized_frame, cv2.COLOR_BGR2RGB)
        
        # Extract dominant colors using K-means
        dominant_colors = await self._extract_dominant_colors(rgb_frame)
        
        # Calculate average color
        average_color = self._calculate_average_color(rgb_frame)
        
        # Calculate color scores
        color_variety_score = self._calculate_color_variety(dominant_colors)
        brightness_score = self._calculate_brightness_score(rgb_frame)
        saturation_score = self._calculate_saturation_score(rgb_frame)
        
        # Perform mood analysis
        mood_analysis = self._analyze_color_psychology(dominant_colors, average_color)
        
        return FrameColorAnalysis(
            frame_index=frame_index,
            timestamp=timestamp,
            dominant_colors=dominant_colors,
            average_color=average_color,
            color_variety_score=color_variety_score,
            brightness_score=brightness_score,
            saturation_score=saturation_score,
            mood_analysis=mood_analysis
        )
    
    async def _extract_dominant_colors(self, rgb_frame: np.ndarray) -> List[ColorInfo]:
        """Extract dominant colors using K-means clustering"""
        try:
            # Reshape frame to pixel array
            pixels = rgb_frame.reshape(-1, 3)
            total_pixels = len(pixels)
            
            # Sample pixels for performance (if frame is large)
            if total_pixels > 10000:
                pixels = shuffle(pixels, n_samples=10000, random_state=42)
            
            # Apply K-means clustering
            self.kmeans_model.fit(pixels)
            
            # Get cluster centers (dominant colors)
            centers = self.kmeans_model.cluster_centers_.astype(int)
            labels = self.kmeans_model.labels_
            
            # Calculate color percentages
            unique_labels, counts = np.unique(labels, return_counts=True)
            percentages = counts / len(labels)
            
            # Create ColorInfo objects
            dominant_colors = []
            for i, (center, percentage) in enumerate(zip(centers, percentages)):
                if percentage >= self.color_config.get('min_color_percentage', 0.05):
                    rgb = tuple(center)
                    hex_color = "#{:02x}{:02x}{:02x}".format(rgb[0], rgb[1], rgb[2])
                    hsv = self._rgb_to_hsv(rgb)
                    pixel_count = int(counts[i])
                    
                    color_info = ColorInfo(
                        rgb=rgb,
                        hex=hex_color,
                        hsv=hsv,
                        percentage=percentage,
                        pixel_count=pixel_count
                    )
                    dominant_colors.append(color_info)
            
            # Sort by percentage (most dominant first)
            dominant_colors.sort(key=lambda x: x.percentage, reverse=True)
            
            return dominant_colors[:5]  # Return top 5 colors
            
        except Exception as e:
            logger.warning(f"K-means clustering failed, using fallback: {e}")
            return await self._extract_colors_fallback(rgb_frame)
    
    async def _extract_colors_fallback(self, rgb_frame: np.ndarray) -> List[ColorInfo]:
        """Fallback color extraction using histogram analysis"""
        try:
            # Simple histogram-based approach
            pixels = rgb_frame.reshape(-1, 3)
            
            # Calculate histogram for each channel
            hist_r = np.histogram(pixels[:, 0], bins=32, range=(0, 256))[0]
            hist_g = np.histogram(pixels[:, 1], bins=32, range=(0, 256))[0]  
            hist_b = np.histogram(pixels[:, 2], bins=32, range=(0, 256))[0]
            
            # Find peaks in histograms
            dominant_colors = []
            
            # Simple approach: take the most common color
            flat_pixels = pixels.reshape(-1, 3)
            unique_colors, counts = np.unique(flat_pixels.view(np.void), return_counts=True)
            
            # Get top colors
            top_indices = np.argsort(counts)[-3:][::-1]  # Top 3 colors
            
            for idx in top_indices:
                # Reconstruct RGB from void view
                color_bytes = unique_colors[idx].view(np.uint8)
                if len(color_bytes) >= 3:
                    rgb = tuple(color_bytes[:3])
                    hex_color = "#{:02x}{:02x}{:02x}".format(rgb[0], rgb[1], rgb[2])
                    hsv = self._rgb_to_hsv(rgb)
                    percentage = counts[idx] / len(flat_pixels)
                    
                    if percentage >= 0.01:  # At least 1%
                        color_info = ColorInfo(
                            rgb=rgb,
                            hex=hex_color,
                            hsv=hsv,
                            percentage=percentage,
                            pixel_count=int(counts[idx])
                        )
                        dominant_colors.append(color_info)
            
            return dominant_colors
            
        except Exception as e:
            logger.error(f"Fallback color extraction failed: {e}")
            # Return a basic analysis
            avg_color = np.mean(rgb_frame.reshape(-1, 3), axis=0).astype(int)
            rgb = tuple(avg_color)
            return [ColorInfo(
                rgb=rgb,
                hex="#{:02x}{:02x}{:02x}".format(rgb[0], rgb[1], rgb[2]),
                hsv=self._rgb_to_hsv(rgb),
                percentage=1.0,
                pixel_count=rgb_frame.size // 3
            )]
    
    def _calculate_average_color(self, rgb_frame: np.ndarray) -> ColorInfo:
        """Calculate the average color of the frame"""
        pixels = rgb_frame.reshape(-1, 3)
        avg_color = np.mean(pixels, axis=0).astype(int)
        
        rgb = tuple(avg_color)
        hex_color = "#{:02x}{:02x}{:02x}".format(rgb[0], rgb[1], rgb[2])
        hsv = self._rgb_to_hsv(rgb)
        
        return ColorInfo(
            rgb=rgb,
            hex=hex_color,
            hsv=hsv,
            percentage=1.0,  # Average represents entire frame
            pixel_count=len(pixels)
        )
    
    def _rgb_to_hsv(self, rgb: Tuple[int, int, int]) -> Tuple[float, float, float]:
        """Convert RGB to HSV color space"""
        r, g, b = [x / 255.0 for x in rgb]
        h, s, v = colorsys.rgb_to_hsv(r, g, b)
        return (h * 360, s, v)  # H in degrees, S and V in 0-1 range
    
    def _calculate_color_variety(self, dominant_colors: List[ColorInfo]) -> float:
        """Calculate color variety score (0-1 scale)"""
        if not dominant_colors:
            return 0.0
        
        # More colors with balanced percentages = higher variety
        num_colors = len(dominant_colors)
        
        # Calculate entropy-based variety
        percentages = [color.percentage for color in dominant_colors]
        entropy = -sum(p * math.log2(p + 1e-10) for p in percentages)  # Avoid log(0)
        
        # Normalize entropy (max entropy for equal distribution)
        max_entropy = math.log2(num_colors) if num_colors > 1 else 0
        
        if max_entropy > 0:
            variety_score = entropy / max_entropy
        else:
            variety_score = 0.0
        
        return min(1.0, variety_score)
    
    def _calculate_brightness_score(self, rgb_frame: np.ndarray) -> float:
        """Calculate overall brightness score (0-1 scale)"""
        # Convert to grayscale to measure luminance
        gray = cv2.cvtColor(rgb_frame, cv2.COLOR_RGB2GRAY)
        
        # Calculate mean brightness
        mean_brightness = np.mean(gray) / 255.0
        
        return mean_brightness
    
    def _calculate_saturation_score(self, rgb_frame: np.ndarray) -> float:
        """Calculate overall saturation score (0-1 scale)"""
        # Convert to HSV to access saturation channel
        hsv = cv2.cvtColor(rgb_frame, cv2.COLOR_RGB2HSV)
        saturation = hsv[:, :, 1]
        
        # Calculate mean saturation
        mean_saturation = np.mean(saturation) / 255.0
        
        return mean_saturation
    
    def _analyze_color_psychology(self, dominant_colors: List[ColorInfo], average_color: ColorInfo) -> MoodAnalysis:
        """Analyze color psychology and mood"""
        
        # Initialize counters
        warm_weight = 0.0
        cool_weight = 0.0
        neutral_weight = 0.0
        energy_factors = []
        psychological_attributes = []
        
        # Analyze each dominant color
        for color in dominant_colors:
            h, s, v = color.hsv
            weight = color.percentage
            
            # Categorize by hue (warm/cool/neutral)
            if self._is_warm_color(h):
                warm_weight += weight
                psychological_attributes.extend(['energetic', 'passionate', 'stimulating'])
            elif self._is_cool_color(h):
                cool_weight += weight  
                psychological_attributes.extend(['calming', 'peaceful', 'professional'])
            else:
                neutral_weight += weight
                psychological_attributes.extend(['balanced', 'neutral', 'stable'])
            
            # Energy contribution based on saturation and brightness
            energy_contribution = (s + v) / 2.0 * weight
            energy_factors.append(energy_contribution)
        
        # Determine dominant mood
        if warm_weight > cool_weight and warm_weight > neutral_weight:
            dominant_mood = 'energetic'
            mood_confidence = warm_weight
        elif cool_weight > warm_weight and cool_weight > neutral_weight:
            dominant_mood = 'calm'
            mood_confidence = cool_weight
        else:
            dominant_mood = 'balanced'
            mood_confidence = neutral_weight
        
        # Calculate energy and engagement scores
        energy_score = sum(energy_factors)
        
        # Engagement score based on multiple factors
        weights = self.psychology_config.get('engagement_weights', {})
        saturation_weight = weights.get('saturation_weight', 0.4)
        brightness_weight = weights.get('brightness_weight', 0.3)
        variety_weight = weights.get('color_variety_weight', 0.2)
        
        avg_saturation = average_color.hsv[1]
        avg_brightness = average_color.hsv[2]
        variety_score = len(dominant_colors) / 5.0  # Normalized by max colors
        
        engagement_score = (
            avg_saturation * saturation_weight +
            avg_brightness * brightness_weight +
            variety_score * variety_weight +
            warm_weight * weights.get('transition_weight', 0.1)  # Warm colors engage more
        )
        
        # Remove duplicate attributes
        psychological_attributes = list(set(psychological_attributes))
        
        return MoodAnalysis(
            dominant_mood=dominant_mood,
            mood_confidence=mood_confidence,
            warm_percentage=warm_weight,
            cool_percentage=cool_weight,
            neutral_percentage=neutral_weight,
            energy_score=min(1.0, energy_score),
            engagement_score=min(1.0, engagement_score),
            psychological_attributes=psychological_attributes[:5]  # Limit to top 5
        )
    
    def _is_warm_color(self, hue: float) -> bool:
        """Check if hue represents a warm color"""
        # Warm colors: Red (0-15°), Orange (16-45°), Yellow (46-75°), Red (330-360°)
        warm_ranges = self.psychology_config.get('warm_colors', {})
        
        for color_name, ranges in warm_ranges.items():
            for hue_range in ranges:
                if isinstance(hue_range, list) and len(hue_range) == 2:
                    if hue_range[0] <= hue <= hue_range[1]:
                        return True
                elif len(hue_range) == 4:  # Handle wrapping ranges like [330, 360, 0, 15]
                    if (hue_range[0] <= hue <= hue_range[1]) or (hue_range[2] <= hue <= hue_range[3]):
                        return True
        
        return False
    
    def _is_cool_color(self, hue: float) -> bool:
        """Check if hue represents a cool color"""
        # Cool colors: Blue (180-240°), Cyan (150-179°), Green (76-149°)
        cool_ranges = self.psychology_config.get('cool_colors', {})
        
        for color_name, hue_range in cool_ranges.items():
            if isinstance(hue_range, list) and len(hue_range) == 2:
                if hue_range[0] <= hue <= hue_range[1]:
                    return True
        
        return False
    
    def _detect_color_transitions(self, frame_analyses: List[FrameColorAnalysis]) -> List[ColorTransition]:
        """Detect significant color transitions between frames"""
        transitions = []
        
        if len(frame_analyses) < 2:
            return transitions
        
        threshold = self.transition_config.get('rgb_distance_threshold', 50)
        
        for i in range(1, len(frame_analyses)):
            prev_frame = frame_analyses[i-1]
            curr_frame = frame_analyses[i]
            
            # Calculate color change magnitude
            change_magnitude = self._calculate_color_distance(
                prev_frame.dominant_colors[0] if prev_frame.dominant_colors else None,
                curr_frame.dominant_colors[0] if curr_frame.dominant_colors else None
            )
            
            # Check if change is significant
            if change_magnitude > threshold:
                # Determine transition type
                transition_type = 'gradual'
                if change_magnitude > threshold * 2:
                    transition_type = 'abrupt'
                if change_magnitude > threshold * 3:
                    transition_type = 'scene_boundary'
                
                transition = ColorTransition(
                    timestamp=curr_frame.timestamp,
                    frame_index=curr_frame.frame_index,
                    change_magnitude=change_magnitude,
                    dominant_color_before=prev_frame.dominant_colors[0] if prev_frame.dominant_colors else None,
                    dominant_color_after=curr_frame.dominant_colors[0] if curr_frame.dominant_colors else None,
                    transition_type=transition_type
                )
                
                transitions.append(transition)
        
        logger.info(f"Detected {len(transitions)} color transitions")
        return transitions
    
    def _calculate_color_distance(self, color1: Optional[ColorInfo], color2: Optional[ColorInfo]) -> float:
        """Calculate RGB distance between two colors"""
        if not color1 or not color2:
            return 0.0
        
        # Euclidean distance in RGB space
        r1, g1, b1 = color1.rgb
        r2, g2, b2 = color2.rgb
        
        distance = math.sqrt((r2-r1)**2 + (g2-g1)**2 + (b2-b1)**2)
        return distance
    
    def _calculate_overall_mood(self, frame_analyses: List[FrameColorAnalysis]) -> MoodAnalysis:
        """Calculate overall mood for entire video"""
        if not frame_analyses:
            return MoodAnalysis(
                dominant_mood='unknown',
                mood_confidence=0.0,
                warm_percentage=0.0,
                cool_percentage=0.0,
                neutral_percentage=0.0,
                energy_score=0.0,
                engagement_score=0.0,
                psychological_attributes=[]
            )
        
        # Aggregate mood metrics across all frames
        total_warm = sum(f.mood_analysis.warm_percentage for f in frame_analyses)
        total_cool = sum(f.mood_analysis.cool_percentage for f in frame_analyses)
        total_neutral = sum(f.mood_analysis.neutral_percentage for f in frame_analyses)
        
        num_frames = len(frame_analyses)
        avg_warm = total_warm / num_frames
        avg_cool = total_cool / num_frames
        avg_neutral = total_neutral / num_frames
        
        # Determine overall dominant mood
        if avg_warm > avg_cool and avg_warm > avg_neutral:
            dominant_mood = 'energetic'
            mood_confidence = avg_warm
        elif avg_cool > avg_warm and avg_cool > avg_neutral:
            dominant_mood = 'calm'
            mood_confidence = avg_cool
        else:
            dominant_mood = 'balanced'
            mood_confidence = avg_neutral
        
        # Average other scores
        avg_energy = sum(f.mood_analysis.energy_score for f in frame_analyses) / num_frames
        avg_engagement = sum(f.mood_analysis.engagement_score for f in frame_analyses) / num_frames
        
        # Aggregate psychological attributes
        all_attributes = []
        for frame in frame_analyses:
            all_attributes.extend(frame.mood_analysis.psychological_attributes)
        
        # Count attribute frequency and take top 5
        from collections import Counter
        attribute_counts = Counter(all_attributes)
        top_attributes = [attr for attr, count in attribute_counts.most_common(5)]
        
        return MoodAnalysis(
            dominant_mood=dominant_mood,
            mood_confidence=mood_confidence,
            warm_percentage=avg_warm,
            cool_percentage=avg_cool,
            neutral_percentage=avg_neutral,
            energy_score=avg_energy,
            engagement_score=avg_engagement,
            psychological_attributes=top_attributes
        )
    
    def _extract_dominant_palette(self, frame_analyses: List[FrameColorAnalysis]) -> List[ColorInfo]:
        """Extract overall dominant color palette for the video"""
        # Collect all dominant colors from all frames
        all_colors = []
        for frame in frame_analyses:
            all_colors.extend(frame.dominant_colors)
        
        if not all_colors:
            return []
        
        # Group similar colors and aggregate their weights
        color_groups = {}
        similarity_threshold = self.color_config.get('similarity_threshold', 0.15)
        
        for color in all_colors:
            # Find similar existing color or create new group
            similar_group = None
            for existing_rgb in color_groups.keys():
                if self._colors_similar(color.rgb, existing_rgb, similarity_threshold):
                    similar_group = existing_rgb
                    break
            
            if similar_group:
                # Add to existing group
                color_groups[similar_group]['weight'] += color.percentage
                color_groups[similar_group]['count'] += 1
            else:
                # Create new group
                color_groups[color.rgb] = {
                    'color': color,
                    'weight': color.percentage,
                    'count': 1
                }
        
        # Convert groups to ColorInfo objects and sort by weight
        palette_colors = []
        for group_data in color_groups.values():
            base_color = group_data['color']
            total_weight = group_data['weight']
            
            # Create palette color with aggregated weight
            palette_color = ColorInfo(
                rgb=base_color.rgb,
                hex=base_color.hex,
                hsv=base_color.hsv,
                percentage=total_weight / len(frame_analyses),  # Normalize by frame count
                pixel_count=base_color.pixel_count * group_data['count']
            )
            palette_colors.append(palette_color)
        
        # Sort by weight and return top colors
        palette_colors.sort(key=lambda x: x.percentage, reverse=True)
        return palette_colors[:8]  # Top 8 colors for palette
    
    def _colors_similar(self, rgb1: Tuple[int, int, int], rgb2: Tuple[int, int, int], threshold: float) -> bool:
        """Check if two RGB colors are similar within threshold"""
        distance = math.sqrt(sum((a - b) ** 2 for a, b in zip(rgb1, rgb2)))
        max_distance = math.sqrt(3 * 255 ** 2)  # Maximum possible RGB distance
        normalized_distance = distance / max_distance
        
        return normalized_distance < threshold
    
    def _create_error_response(self, error_message: str) -> Dict[str, Any]:
        """Create standardized error response"""
        return {
            'success': False,
            'error': error_message,
            'system_id': self.system_id,
            'system_name': self.system_name,
            'timestamp': datetime.now().isoformat(),
            'frame_analyses': [],
            'color_timeline': [],
            'dominant_color_palette': []
        }
    
    def _system_health_check(self) -> Dict[str, Any]:
        """System-specific health check"""
        health_data = {}
        
        try:
            # Check K-means model
            if self.kmeans_model is not None:
                health_data['kmeans_model'] = 'loaded'
            else:
                health_data['kmeans_model'] = 'not_loaded'
            
            # Check dependencies
            health_data['dependencies'] = self._check_dependencies()
            
            # Memory status
            health_data['memory_usage'] = self.get_memory_usage()
            
            # Configuration status
            health_data['configuration'] = {
                'n_clusters': self.n_clusters,
                'sample_rate': self.sample_rate,
                'max_frames': self.max_frames
            }
            
            return health_data
            
        except Exception as e:
            return {'error': str(e)}
    
    def _check_dependencies(self) -> Dict[str, bool]:
        """Check if all required dependencies are available"""
        dependencies = {}
        
        try:
            import cv2
            dependencies['opencv'] = True
        except ImportError:
            dependencies['opencv'] = False
        
        try:
            import numpy
            dependencies['numpy'] = True
        except ImportError:
            dependencies['numpy'] = False
        
        try:
            from sklearn.cluster import KMeans
            dependencies['scikit-learn'] = True
        except ImportError:
            dependencies['scikit-learn'] = False
        
        try:
            import matplotlib
            dependencies['matplotlib'] = True
        except ImportError:
            dependencies['matplotlib'] = False
            
        return dependencies

# Legacy compatibility function
def analyze_video_colors(video_path: str, config: Dict = None) -> Dict[str, Any]:
    """
    Legacy compatibility function for existing integrations
    
    Args:
        video_path: Path to video file
        config: Optional configuration overrides
        
    Returns:
        Color analysis results in legacy format
    """
    try:
        # Create engine instance
        engine = ColorAnalysisEngine(config)
        
        # Process video
        result = engine.process_request(video_path)
        
        if result.get('success', False):
            return result
        else:
            return {
                'system_id': '08',
                'error': result.get('error', 'Unknown error'),
                'frame_analyses': [],
                'color_timeline': []
            }
    
    except Exception as e:
        logger.error(f"Legacy color analysis function failed: {e}")
        return {
            'system_id': '08',
            'error': str(e),
            'frame_analyses': [],
            'color_timeline': []
        }