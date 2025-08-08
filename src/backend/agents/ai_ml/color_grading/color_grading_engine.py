"""
Color Grading Intelligence Engine - Real AI Implementation
=======================================================

Advanced color analysis and grading system using OpenCV and color science
for viral video optimization and aesthetic enhancement.
"""

import cv2
import numpy as np
import torch
import torch.nn as nn
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, field
from enum import Enum
import logging
from pathlib import Path
import asyncio
from datetime import datetime
import json
from sklearn.cluster import KMeans
from scipy import stats
import colorsys

logger = logging.getLogger(__name__)


class ColorMood(Enum):
    """Color mood classifications."""
    WARM = "warm"
    COOL = "cool"
    VIBRANT = "vibrant"
    MUTED = "muted"
    DRAMATIC = "dramatic"
    NATURAL = "natural"
    VINTAGE = "vintage"
    MODERN = "modern"
    CINEMATIC = "cinematic"
    BRIGHT = "bright"
    DARK = "dark"
    PASTEL = "pastel"


class ColorTrend(Enum):
    """Popular color trends for viral content."""
    SUNSET = "sunset"
    OCEAN = "ocean"
    FOREST = "forest"
    URBAN = "urban"
    NEON = "neon"
    MONOCHROME = "monochrome"
    EARTH_TONES = "earth_tones"
    CANDY = "candy"
    MINIMALIST = "minimalist"
    RETRO = "retro"


class PlatformColorProfile(Enum):
    """Color profiles optimized for different platforms."""
    TIKTOK = "tiktok"
    INSTAGRAM = "instagram"
    YOUTUBE = "youtube"
    TWITTER = "twitter"
    FACEBOOK = "facebook"
    SNAPCHAT = "snapchat"


@dataclass
class ColorPalette:
    """A color palette extracted from video."""
    dominant_colors: List[Tuple[int, int, int]]  # RGB values
    color_percentages: List[float]  # Percentage of each color
    color_names: List[str]  # Human-readable color names
    mood: ColorMood
    temperature: float  # Color temperature (warm/cool)
    saturation: float  # Average saturation
    brightness: float  # Average brightness
    contrast: float  # Contrast level


@dataclass
class ColorGradingRecommendation:
    """Color grading recommendation."""
    target_mood: ColorMood
    adjustments: Dict[str, float]  # brightness, contrast, saturation, etc.
    lut_suggestion: Optional[str] = None
    confidence: float = 0.0
    reasoning: str = ""


@dataclass
class ColorTrendAnalysis:
    """Analysis of color trends."""
    current_trend: ColorTrend
    trend_score: float  # How well video matches trend
    viral_color_score: float  # Viral potential based on colors
    platform_optimization: Dict[PlatformColorProfile, float]
    seasonal_relevance: float


@dataclass
class ColorAnalysisResult:
    """Complete color analysis result."""
    palette: ColorPalette
    trend_analysis: ColorTrendAnalysis
    grading_recommendations: List[ColorGradingRecommendation]
    aesthetic_score: float
    viral_potential: float
    platform_scores: Dict[str, float]
    metadata: Dict[str, Any] = field(default_factory=dict)


class ColorExtractor:
    """Extract and analyze colors from video frames."""
    
    def __init__(self, n_colors: int = 8):
        self.n_colors = n_colors
        self.color_names = self._load_color_names()
    
    def extract_palette_from_frame(self, frame: np.ndarray) -> ColorPalette:
        """Extract color palette from a single frame."""
        # Convert BGR to RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Resize for faster processing
        small_frame = cv2.resize(rgb_frame, (150, 150))
        
        # Reshape for clustering
        pixels = small_frame.reshape(-1, 3)
        
        # Remove very dark and very bright pixels
        mask = np.logical_and(
            np.sum(pixels, axis=1) > 30,  # Not too dark
            np.sum(pixels, axis=1) < 720  # Not too bright
        )
        filtered_pixels = pixels[mask]
        
        if len(filtered_pixels) < 100:
            filtered_pixels = pixels
        
        # K-means clustering to find dominant colors
        kmeans = KMeans(n_clusters=min(self.n_colors, len(filtered_pixels)), 
                       random_state=42, n_init=10)
        kmeans.fit(filtered_pixels)
        
        # Get colors and their frequencies
        colors = kmeans.cluster_centers_.astype(int)
        labels = kmeans.labels_
        
        # Calculate color percentages
        unique_labels, counts = np.unique(labels, return_counts=True)
        percentages = counts / len(labels) * 100
        
        # Sort by percentage
        sorted_indices = np.argsort(percentages)[::-1]
        dominant_colors = [tuple(colors[i]) for i in sorted_indices]
        color_percentages = [percentages[i] for i in sorted_indices]
        
        # Get color names
        color_names = [self._get_color_name(color) for color in dominant_colors]
        
        # Analyze color properties
        mood = self._determine_color_mood(dominant_colors, color_percentages)
        temperature = self._calculate_color_temperature(dominant_colors, color_percentages)
        saturation = self._calculate_average_saturation(dominant_colors, color_percentages)
        brightness = self._calculate_average_brightness(dominant_colors, color_percentages)
        contrast = self._calculate_contrast(rgb_frame)
        
        return ColorPalette(
            dominant_colors=dominant_colors,
            color_percentages=color_percentages,
            color_names=color_names,
            mood=mood,
            temperature=temperature,
            saturation=saturation,
            brightness=brightness,
            contrast=contrast
        )
    
    def _load_color_names(self) -> Dict[str, Tuple[int, int, int]]:
        """Load basic color names mapping."""
        return {
            'red': (255, 0, 0),
            'green': (0, 255, 0),
            'blue': (0, 0, 255),
            'yellow': (255, 255, 0),
            'orange': (255, 165, 0),
            'purple': (128, 0, 128),
            'pink': (255, 192, 203),
            'brown': (165, 42, 42),
            'gray': (128, 128, 128),
            'white': (255, 255, 255),
            'black': (0, 0, 0),
            'cyan': (0, 255, 255),
            'magenta': (255, 0, 255),
            'lime': (0, 255, 0),
            'navy': (0, 0, 128),
            'maroon': (128, 0, 0),
            'olive': (128, 128, 0),
            'teal': (0, 128, 128),
            'silver': (192, 192, 192),
            'gold': (255, 215, 0)
        }
    
    def _get_color_name(self, rgb_color: Tuple[int, int, int]) -> str:
        """Get the closest color name for an RGB value."""
        min_distance = float('inf')
        closest_name = 'unknown'
        
        for name, rgb in self.color_names.items():
            distance = np.sqrt(sum((c1 - c2) ** 2 for c1, c2 in zip(rgb_color, rgb)))
            if distance < min_distance:
                min_distance = distance
                closest_name = name
        
        return closest_name
    
    def _determine_color_mood(self, colors: List[Tuple[int, int, int]], 
                            percentages: List[float]) -> ColorMood:
        """Determine the overall mood of the color palette."""
        # Convert to HSV for better analysis
        hsv_colors = [colorsys.rgb_to_hsv(r/255, g/255, b/255) for r, g, b in colors]
        
        # Weighted averages
        total_weight = sum(percentages)
        if total_weight == 0:
            return ColorMood.NATURAL
        
        avg_hue = sum(h * p for (h, s, v), p in zip(hsv_colors, percentages)) / total_weight
        avg_sat = sum(s * p for (h, s, v), p in zip(hsv_colors, percentages)) / total_weight
        avg_val = sum(v * p for (h, s, v), p in zip(hsv_colors, percentages)) / total_weight
        
        # Determine mood based on HSV values
        if avg_sat > 0.8:
            return ColorMood.VIBRANT
        elif avg_sat < 0.3:
            if avg_val > 0.8:
                return ColorMood.BRIGHT
            elif avg_val < 0.3:
                return ColorMood.DARK
            else:
                return ColorMood.MUTED
        
        # Check for warm vs cool
        if 0.0 <= avg_hue <= 0.15 or 0.85 <= avg_hue <= 1.0:  # Reds/oranges
            return ColorMood.WARM
        elif 0.4 <= avg_hue <= 0.7:  # Blues/greens
            return ColorMood.COOL
        
        # Check for specific color patterns
        if avg_sat > 0.6 and avg_val > 0.6:
            return ColorMood.MODERN
        elif avg_sat < 0.5 and 0.2 < avg_val < 0.8:
            return ColorMood.VINTAGE
        
        return ColorMood.NATURAL
    
    def _calculate_color_temperature(self, colors: List[Tuple[int, int, int]], 
                                   percentages: List[float]) -> float:
        """Calculate color temperature (warm = 1.0, cool = 0.0)."""
        temperature_sum = 0.0
        total_weight = sum(percentages)
        
        if total_weight == 0:
            return 0.5
        
        for (r, g, b), weight in zip(colors, percentages):
            # Simple temperature calculation based on red vs blue
            temp = (r - b + 255) / 510  # Normalize to 0-1
            temperature_sum += temp * weight
        
        return temperature_sum / total_weight
    
    def _calculate_average_saturation(self, colors: List[Tuple[int, int, int]], 
                                    percentages: List[float]) -> float:
        """Calculate weighted average saturation."""
        sat_sum = 0.0
        total_weight = sum(percentages)
        
        if total_weight == 0:
            return 0.0
        
        for (r, g, b), weight in zip(colors, percentages):
            _, s, _ = colorsys.rgb_to_hsv(r/255, g/255, b/255)
            sat_sum += s * weight
        
        return sat_sum / total_weight
    
    def _calculate_average_brightness(self, colors: List[Tuple[int, int, int]], 
                                    percentages: List[float]) -> float:
        """Calculate weighted average brightness."""
        bright_sum = 0.0
        total_weight = sum(percentages)
        
        if total_weight == 0:
            return 0.0
        
        for (r, g, b), weight in zip(colors, percentages):
            brightness = (r + g + b) / (3 * 255)
            bright_sum += brightness * weight
        
        return bright_sum / total_weight
    
    def _calculate_contrast(self, image: np.ndarray) -> float:
        """Calculate image contrast using standard deviation."""
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
        return float(np.std(gray)) / 255.0


class ColorTrendAnalyzer:
    """Analyze color trends for viral potential."""
    
    def __init__(self):
        self.viral_color_trends = self._load_viral_trends()
        self.platform_preferences = self._load_platform_preferences()
    
    def analyze_trends(self, palette: ColorPalette) -> ColorTrendAnalysis:
        """Analyze color trends in the palette."""
        # Determine current trend match
        current_trend = self._match_to_trend(palette)
        trend_score = self._calculate_trend_score(palette, current_trend)
        
        # Calculate viral potential
        viral_score = self._calculate_viral_color_score(palette)
        
        # Platform optimization scores
        platform_scores = {}
        for platform in PlatformColorProfile:
            platform_scores[platform] = self._calculate_platform_score(palette, platform)
        
        # Seasonal relevance
        seasonal_score = self._calculate_seasonal_relevance(palette)
        
        return ColorTrendAnalysis(
            current_trend=current_trend,
            trend_score=trend_score,
            viral_color_score=viral_score,
            platform_optimization=platform_scores,
            seasonal_relevance=seasonal_score
        )
    
    def _load_viral_trends(self) -> Dict[ColorTrend, Dict[str, Any]]:
        """Load viral color trend definitions."""
        return {
            ColorTrend.SUNSET: {
                'colors': [(255, 165, 0), (255, 69, 0), (255, 20, 147)],
                'saturation_range': (0.6, 1.0),
                'brightness_range': (0.5, 0.9),
                'viral_score': 0.85
            },
            ColorTrend.OCEAN: {
                'colors': [(0, 191, 255), (30, 144, 255), (0, 255, 255)],
                'saturation_range': (0.4, 0.8),
                'brightness_range': (0.4, 0.8),
                'viral_score': 0.75
            },
            ColorTrend.NEON: {
                'colors': [(57, 255, 20), (255, 20, 147), (0, 255, 255)],
                'saturation_range': (0.8, 1.0),
                'brightness_range': (0.7, 1.0),
                'viral_score': 0.9
            },
            ColorTrend.VINTAGE: {
                'colors': [(139, 69, 19), (160, 82, 45), (205, 133, 63)],
                'saturation_range': (0.2, 0.6),
                'brightness_range': (0.3, 0.7),
                'viral_score': 0.7
            },
            ColorTrend.MONOCHROME: {
                'colors': [(255, 255, 255), (128, 128, 128), (0, 0, 0)],
                'saturation_range': (0.0, 0.2),
                'brightness_range': (0.0, 1.0),
                'viral_score': 0.65
            }
        }
    
    def _load_platform_preferences(self) -> Dict[PlatformColorProfile, Dict[str, Any]]:
        """Load platform-specific color preferences."""
        return {
            PlatformColorProfile.TIKTOK: {
                'preferred_saturation': 0.8,
                'preferred_brightness': 0.7,
                'preferred_contrast': 0.6,
                'boost_vibrant': True
            },
            PlatformColorProfile.INSTAGRAM: {
                'preferred_saturation': 0.7,
                'preferred_brightness': 0.6,
                'preferred_contrast': 0.5,
                'boost_warm': True
            },
            PlatformColorProfile.YOUTUBE: {
                'preferred_saturation': 0.6,
                'preferred_brightness': 0.5,
                'preferred_contrast': 0.7,
                'boost_cinematic': True
            }
        }
    
    def _match_to_trend(self, palette: ColorPalette) -> ColorTrend:
        """Match palette to the best matching trend."""
        best_match = ColorTrend.NATURAL
        best_score = 0.0
        
        for trend, trend_data in self.viral_color_trends.items():
            score = self._calculate_trend_match_score(palette, trend_data)
            if score > best_score:
                best_score = score
                best_match = trend
        
        return best_match
    
    def _calculate_trend_match_score(self, palette: ColorPalette, 
                                   trend_data: Dict[str, Any]) -> float:
        """Calculate how well a palette matches a trend."""
        score = 0.0
        
        # Color similarity
        trend_colors = trend_data['colors']
        color_similarity = 0.0
        
        for palette_color in palette.dominant_colors[:3]:  # Top 3 colors
            max_similarity = 0.0
            for trend_color in trend_colors:
                similarity = 1.0 - (np.sqrt(sum((c1 - c2) ** 2 for c1, c2 in 
                                              zip(palette_color, trend_color))) / 441.67)
                max_similarity = max(max_similarity, similarity)
            color_similarity += max_similarity
        
        color_similarity /= min(3, len(palette.dominant_colors))
        score += color_similarity * 0.5
        
        # Saturation range match
        sat_range = trend_data['saturation_range']
        if sat_range[0] <= palette.saturation <= sat_range[1]:
            score += 0.25
        else:
            score += 0.25 * (1.0 - abs(palette.saturation - 
                                     (sat_range[0] + sat_range[1]) / 2))
        
        # Brightness range match
        bright_range = trend_data['brightness_range']
        if bright_range[0] <= palette.brightness <= bright_range[1]:
            score += 0.25
        else:
            score += 0.25 * (1.0 - abs(palette.brightness - 
                                     (bright_range[0] + bright_range[1]) / 2))
        
        return min(score, 1.0)
    
    def _calculate_trend_score(self, palette: ColorPalette, trend: ColorTrend) -> float:
        """Calculate how well the palette matches the trend."""
        if trend not in self.viral_color_trends:
            return 0.5
        
        trend_data = self.viral_color_trends[trend]
        return self._calculate_trend_match_score(palette, trend_data)
    
    def _calculate_viral_color_score(self, palette: ColorPalette) -> float:
        """Calculate viral potential based on color characteristics."""
        score = 0.0
        
        # High saturation tends to be more viral
        score += min(palette.saturation, 1.0) * 0.3
        
        # Moderate to high brightness is preferred
        brightness_score = 1.0 - abs(palette.brightness - 0.7)
        score += brightness_score * 0.2
        
        # Good contrast is important
        score += min(palette.contrast, 1.0) * 0.2
        
        # Color mood impact
        mood_scores = {
            ColorMood.VIBRANT: 0.9,
            ColorMood.WARM: 0.8,
            ColorMood.MODERN: 0.8,
            ColorMood.BRIGHT: 0.7,
            ColorMood.DRAMATIC: 0.7,
            ColorMood.COOL: 0.6,
            ColorMood.NATURAL: 0.5,
            ColorMood.VINTAGE: 0.6,
            ColorMood.MUTED: 0.4,
            ColorMood.DARK: 0.3,
            ColorMood.PASTEL: 0.6,
            ColorMood.CINEMATIC: 0.7
        }
        
        score += mood_scores.get(palette.mood, 0.5) * 0.3
        
        return min(score, 1.0)
    
    def _calculate_platform_score(self, palette: ColorPalette, 
                                platform: PlatformColorProfile) -> float:
        """Calculate optimization score for a specific platform."""
        if platform not in self.platform_preferences:
            return 0.5
        
        prefs = self.platform_preferences[platform]
        score = 0.0
        
        # Saturation preference
        sat_diff = abs(palette.saturation - prefs['preferred_saturation'])
        score += (1.0 - sat_diff) * 0.3
        
        # Brightness preference
        bright_diff = abs(palette.brightness - prefs['preferred_brightness'])
        score += (1.0 - bright_diff) * 0.3
        
        # Contrast preference
        contrast_diff = abs(palette.contrast - prefs['preferred_contrast'])
        score += (1.0 - contrast_diff) * 0.2
        
        # Special boosts
        if prefs.get('boost_vibrant') and palette.mood == ColorMood.VIBRANT:
            score += 0.1
        if prefs.get('boost_warm') and palette.mood == ColorMood.WARM:
            score += 0.1
        if prefs.get('boost_cinematic') and palette.mood == ColorMood.CINEMATIC:
            score += 0.1
        
        return min(score, 1.0)
    
    def _calculate_seasonal_relevance(self, palette: ColorPalette) -> float:
        """Calculate seasonal relevance of colors."""
        # This would ideally use current date and seasonal color preferences
        # For now, return a base score
        return 0.7


class ColorGradingRecommender:
    """Generate color grading recommendations."""
    
    def __init__(self):
        self.lut_library = self._load_lut_suggestions()
    
    def generate_recommendations(self, palette: ColorPalette, 
                               target_platform: Optional[PlatformColorProfile] = None) -> List[ColorGradingRecommendation]:
        """Generate color grading recommendations."""
        recommendations = []
        
        # Enhance for viral potential
        viral_rec = self._create_viral_enhancement_recommendation(palette)
        if viral_rec:
            recommendations.append(viral_rec)
        
        # Platform-specific optimization
        if target_platform:
            platform_rec = self._create_platform_optimization_recommendation(palette, target_platform)
            if platform_rec:
                recommendations.append(platform_rec)
        
        # Mood enhancement
        mood_rec = self._create_mood_enhancement_recommendation(palette)
        if mood_rec:
            recommendations.append(mood_rec)
        
        # Trend alignment
        trend_rec = self._create_trend_alignment_recommendation(palette)
        if trend_rec:
            recommendations.append(trend_rec)
        
        return recommendations
    
    def _create_viral_enhancement_recommendation(self, palette: ColorPalette) -> Optional[ColorGradingRecommendation]:
        """Create recommendation to enhance viral potential."""
        adjustments = {}
        
        # Boost saturation if too low
        if palette.saturation < 0.6:
            adjustments['saturation'] = min(0.3, 0.7 - palette.saturation)
        
        # Optimize brightness
        if palette.brightness < 0.5:
            adjustments['brightness'] = min(0.2, 0.6 - palette.brightness)
        elif palette.brightness > 0.8:
            adjustments['brightness'] = max(-0.2, 0.7 - palette.brightness)
        
        # Enhance contrast if needed
        if palette.contrast < 0.4:
            adjustments['contrast'] = min(0.3, 0.5 - palette.contrast)
        
        if not adjustments:
            return None
        
        return ColorGradingRecommendation(
            target_mood=ColorMood.VIBRANT,
            adjustments=adjustments,
            confidence=0.8,
            reasoning="Enhance saturation and contrast for better viral potential"
        )
    
    def _create_platform_optimization_recommendation(self, palette: ColorPalette,
                                                   platform: PlatformColorProfile) -> Optional[ColorGradingRecommendation]:
        """Create platform-specific optimization recommendation."""
        platform_adjustments = {
            PlatformColorProfile.TIKTOK: {
                'target_saturation': 0.8,
                'target_brightness': 0.7,
                'target_contrast': 0.6
            },
            PlatformColorProfile.INSTAGRAM: {
                'target_saturation': 0.7,
                'target_brightness': 0.6,
                'target_contrast': 0.5
            },
            PlatformColorProfile.YOUTUBE: {
                'target_saturation': 0.6,
                'target_brightness': 0.5,
                'target_contrast': 0.7
            }
        }
        
        if platform not in platform_adjustments:
            return None
        
        targets = platform_adjustments[platform]
        adjustments = {}
        
        # Calculate needed adjustments
        if abs(palette.saturation - targets['target_saturation']) > 0.1:
            adjustments['saturation'] = targets['target_saturation'] - palette.saturation
        
        if abs(palette.brightness - targets['target_brightness']) > 0.1:
            adjustments['brightness'] = targets['target_brightness'] - palette.brightness
        
        if abs(palette.contrast - targets['target_contrast']) > 0.1:
            adjustments['contrast'] = targets['target_contrast'] - palette.contrast
        
        if not adjustments:
            return None
        
        return ColorGradingRecommendation(
            target_mood=ColorMood.MODERN,
            adjustments=adjustments,
            confidence=0.9,
            reasoning=f"Optimize colors for {platform.value} platform preferences"
        )
    
    def _create_mood_enhancement_recommendation(self, palette: ColorPalette) -> Optional[ColorGradingRecommendation]:
        """Create mood-based enhancement recommendation."""
        mood_enhancements = {
            ColorMood.DARK: {
                'brightness': 0.2,
                'contrast': 0.1
            },
            ColorMood.MUTED: {
                'saturation': 0.2,
                'contrast': 0.15
            },
            ColorMood.COOL: {
                'temperature': 0.1,  # Warm it up slightly
                'brightness': 0.1
            }
        }
        
        if palette.mood not in mood_enhancements:
            return None
        
        adjustments = mood_enhancements[palette.mood]
        
        return ColorGradingRecommendation(
            target_mood=ColorMood.VIBRANT,
            adjustments=adjustments,
            confidence=0.7,
            reasoning=f"Enhance {palette.mood.value} mood for better engagement"
        )
    
    def _create_trend_alignment_recommendation(self, palette: ColorPalette) -> Optional[ColorGradingRecommendation]:
        """Create trend alignment recommendation."""
        # This would analyze current color trends and suggest adjustments
        # For now, provide a general trending enhancement
        
        adjustments = {
            'saturation': 0.1,
            'warmth': 0.05,
            'contrast': 0.1
        }
        
        lut_suggestion = self._suggest_lut(palette)
        
        return ColorGradingRecommendation(
            target_mood=ColorMood.MODERN,
            adjustments=adjustments,
            lut_suggestion=lut_suggestion,
            confidence=0.6,
            reasoning="Align with current color trends for maximum impact"
        )
    
    def _load_lut_suggestions(self) -> Dict[str, str]:
        """Load LUT (Look-Up Table) suggestions."""
        return {
            'warm_sunset': 'warm_cinematic_lut.cube',
            'cool_ocean': 'cool_teal_orange_lut.cube',
            'vibrant_pop': 'saturated_pop_lut.cube',
            'vintage_film': 'vintage_film_lut.cube',
            'dramatic_contrast': 'high_contrast_lut.cube'
        }
    
    def _suggest_lut(self, palette: ColorPalette) -> Optional[str]:
        """Suggest appropriate LUT based on palette."""
        if palette.mood == ColorMood.WARM:
            return self.lut_library.get('warm_sunset')
        elif palette.mood == ColorMood.COOL:
            return self.lut_library.get('cool_ocean')
        elif palette.mood == ColorMood.VIBRANT:
            return self.lut_library.get('vibrant_pop')
        elif palette.mood == ColorMood.VINTAGE:
            return self.lut_library.get('vintage_film')
        elif palette.mood == ColorMood.DRAMATIC:
            return self.lut_library.get('dramatic_contrast')
        
        return None


class ColorGradingEngine:
    """Main color grading intelligence engine."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.extractor = ColorExtractor(n_colors=self.config.get('n_colors', 8))
        self.trend_analyzer = ColorTrendAnalyzer()
        self.recommender = ColorGradingRecommender()
        
        logger.info("Color Grading Engine initialized")
    
    async def analyze_video_colors(self, video_path: str,
                                 sample_frames: int = 30) -> ColorAnalysisResult:
        """Comprehensive color analysis of a video."""
        try:
            cap = cv2.VideoCapture(video_path)
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            
            # Sample frames evenly throughout the video
            sample_indices = np.linspace(0, frame_count - 1, sample_frames, dtype=int)
            
            palettes = []
            
            for idx in sample_indices:
                cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
                ret, frame = cap.read()
                
                if not ret:
                    continue
                
                palette = self.extractor.extract_palette_from_frame(frame)
                palettes.append(palette)
                
                await asyncio.sleep(0.01)  # Yield control
            
            cap.release()
            
            if not palettes:
                raise ValueError("No valid frames found for color analysis")
            
            # Aggregate palettes into overall analysis
            overall_palette = self._aggregate_palettes(palettes)
            
            # Analyze trends
            trend_analysis = self.trend_analyzer.analyze_trends(overall_palette)
            
            # Generate recommendations
            recommendations = self.recommender.generate_recommendations(overall_palette)
            
            # Calculate scores
            aesthetic_score = self._calculate_aesthetic_score(overall_palette)
            viral_potential = trend_analysis.viral_color_score
            
            # Platform-specific scores
            platform_scores = {}
            for platform in PlatformColorProfile:
                platform_scores[platform.value] = trend_analysis.platform_optimization[platform]
            
            return ColorAnalysisResult(
                palette=overall_palette,
                trend_analysis=trend_analysis,
                grading_recommendations=recommendations,
                aesthetic_score=aesthetic_score,
                viral_potential=viral_potential,
                platform_scores=platform_scores,
                metadata={
                    'sample_frames': len(palettes),
                    'fps': fps,
                    'frame_count': frame_count,
                    'analysis_timestamp': datetime.now().isoformat()
                }
            )
            
        except Exception as e:
            logger.error(f"Error analyzing video colors: {str(e)}")
            raise
    
    def _aggregate_palettes(self, palettes: List[ColorPalette]) -> ColorPalette:
        """Aggregate multiple palettes into a single representative palette."""
        if len(palettes) == 1:
            return palettes[0]
        
        # Collect all colors with their weights
        all_colors = []
        all_weights = []
        
        for palette in palettes:
            for color, percentage in zip(palette.dominant_colors, palette.color_percentages):
                all_colors.append(color)
                all_weights.append(percentage)
        
        # Cluster similar colors
        if len(all_colors) > 8:
            colors_array = np.array(all_colors)
            weights_array = np.array(all_weights)
            
            # Use weighted K-means
            kmeans = KMeans(n_clusters=8, random_state=42, n_init=10)
            labels = kmeans.fit_predict(colors_array)
            
            # Aggregate colors and weights by cluster
            aggregated_colors = []
            aggregated_weights = []
            
            for i in range(8):
                mask = labels == i
                if np.any(mask):
                    cluster_colors = colors_array[mask]
                    cluster_weights = weights_array[mask]
                    
                    # Weighted average color
                    total_weight = np.sum(cluster_weights)
                    avg_color = np.average(cluster_colors, axis=0, weights=cluster_weights)
                    
                    aggregated_colors.append(tuple(avg_color.astype(int)))
                    aggregated_weights.append(total_weight)
            
        else:
            aggregated_colors = all_colors[:8]
            aggregated_weights = all_weights[:8]
        
        # Normalize weights to percentages
        total_weight = sum(aggregated_weights)
        if total_weight > 0:
            percentages = [w / total_weight * 100 for w in aggregated_weights]
        else:
            percentages = [100 / len(aggregated_colors)] * len(aggregated_colors)
        
        # Get color names
        color_names = [self.extractor._get_color_name(color) for color in aggregated_colors]
        
        # Calculate aggregated properties
        avg_saturation = np.mean([p.saturation for p in palettes])
        avg_brightness = np.mean([p.brightness for p in palettes])
        avg_contrast = np.mean([p.contrast for p in palettes])
        avg_temperature = np.mean([p.temperature for p in palettes])
        
        # Determine most common mood
        moods = [p.mood for p in palettes]
        most_common_mood = max(set(moods), key=moods.count)
        
        return ColorPalette(
            dominant_colors=aggregated_colors,
            color_percentages=percentages,
            color_names=color_names,
            mood=most_common_mood,
            temperature=avg_temperature,
            saturation=avg_saturation,
            brightness=avg_brightness,
            contrast=avg_contrast
        )
    
    def _calculate_aesthetic_score(self, palette: ColorPalette) -> float:
        """Calculate aesthetic score based on color theory principles."""
        score = 0.0
        
        # Color harmony (complementary, analogous, etc.)
        harmony_score = self._calculate_color_harmony(palette.dominant_colors)
        score += harmony_score * 0.3
        
        # Balance of saturation
        sat_balance = 1.0 - abs(palette.saturation - 0.6)  # Optimal around 0.6
        score += sat_balance * 0.2
        
        # Brightness balance
        bright_balance = 1.0 - abs(palette.brightness - 0.6)  # Optimal around 0.6
        score += bright_balance * 0.2
        
        # Contrast adequacy
        contrast_score = min(palette.contrast / 0.5, 1.0)  # Good contrast above 0.5
        score += contrast_score * 0.2
        
        # Color diversity (not too many similar colors)
        diversity_score = self._calculate_color_diversity(palette.dominant_colors)
        score += diversity_score * 0.1
        
        return min(score, 1.0)
    
    def _calculate_color_harmony(self, colors: List[Tuple[int, int, int]]) -> float:
        """Calculate color harmony score based on color wheel relationships."""
        if len(colors) < 2:
            return 0.5
        
        # Convert to HSV for hue analysis
        hsv_colors = [colorsys.rgb_to_hsv(r/255, g/255, b/255) for r, g, b in colors[:4]]
        hues = [h * 360 for h, s, v in hsv_colors]  # Convert to degrees
        
        # Check for complementary colors (opposite on color wheel)
        complementary_score = 0.0
        for i in range(len(hues)):
            for j in range(i + 1, len(hues)):
                diff = abs(hues[i] - hues[j])
                diff = min(diff, 360 - diff)  # Circular distance
                
                if 170 <= diff <= 190:  # Near complementary
                    complementary_score += 0.3
                elif 110 <= diff <= 130:  # Triadic
                    complementary_score += 0.2
                elif 20 <= diff <= 40:  # Analogous
                    complementary_score += 0.1
        
        return min(complementary_score, 1.0)
    
    def _calculate_color_diversity(self, colors: List[Tuple[int, int, int]]) -> float:
        """Calculate color diversity to avoid monotone palettes."""
        if len(colors) < 2:
            return 0.0
        
        # Calculate average distance between colors
        total_distance = 0.0
        count = 0
        
        for i in range(len(colors)):
            for j in range(i + 1, len(colors)):
                distance = np.sqrt(sum((c1 - c2) ** 2 for c1, c2 in zip(colors[i], colors[j])))
                total_distance += distance
                count += 1
        
        if count == 0:
            return 0.0
        
        avg_distance = total_distance / count
        # Normalize to 0-1 (max possible distance is ~441.67 for RGB)
        return min(avg_distance / 200.0, 1.0)
    
    def get_color_corrections(self, analysis_result: ColorAnalysisResult,
                            target_mood: Optional[ColorMood] = None) -> Dict[str, float]:
        """Get specific color correction values."""
        corrections = {}
        
        # Find the best recommendation
        best_rec = None
        if target_mood:
            # Look for recommendation matching target mood
            for rec in analysis_result.grading_recommendations:
                if rec.target_mood == target_mood:
                    best_rec = rec
                    break
        
        if not best_rec and analysis_result.grading_recommendations:
            # Use the most confident recommendation
            best_rec = max(analysis_result.grading_recommendations, 
                          key=lambda x: x.confidence)
        
        if best_rec:
            corrections = best_rec.adjustments.copy()
        
        return corrections


# Factory function for easy instantiation
def create_color_grading_engine(config: Optional[Dict[str, Any]] = None) -> ColorGradingEngine:
    """Create a color grading engine with the given configuration."""
    return ColorGradingEngine(config)


# Async wrapper for batch processing
async def analyze_video_batch_colors(video_paths: List[str],
                                   config: Optional[Dict[str, Any]] = None) -> List[ColorAnalysisResult]:
    """Analyze colors for multiple videos concurrently."""
    engine = create_color_grading_engine(config)
    
    tasks = [engine.analyze_video_colors(path) for path in video_paths]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    # Filter out exceptions and log errors
    valid_results = []
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            logger.error(f"Error analyzing video colors {video_paths[i]}: {str(result)}")
        else:
            valid_results.append(result)
    
    return valid_results