"""
Intelligent LUT Application System
==================================

Advanced Look-Up Table (LUT) system with intelligent selection:
- Custom LUT database with trending styles
- Intelligent LUT selection based on content analysis
- LUT blending and customization
- Real-time LUT generation
- Professional LUT formats support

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
import struct
import io
import colorsys

from .color_grading_engine import ColorAnalysis, ColorGradingStyle, MoodType
from .mood_based_grading import MoodProfile

logger = logging.getLogger(__name__)


class LUTFormat(Enum):
    """Supported LUT file formats."""
    CUBE = "cube"           # Adobe .cube format
    _3DL = "3dl"           # Autodesk .3dl format
    CSP = "csp"            # Rising Sun Research .csp format
    CUSTOM = "custom"       # Custom binary format
    PNG = "png"            # PNG-based LUT


class LUTCategory(Enum):
    """Categories of LUTs for organization."""
    CINEMATIC = "cinematic"
    VINTAGE = "vintage"
    MODERN = "modern"
    FILM_EMULATION = "film_emulation"
    CREATIVE = "creative"
    CORRECTION = "correction"
    PLATFORM_OPTIMIZED = "platform_optimized"
    TRENDING = "trending"
    MOOD_BASED = "mood_based"
    BRAND_SPECIFIC = "brand_specific"


@dataclass
class LUTMetadata:
    """Comprehensive LUT metadata."""
    name: str
    description: str
    category: LUTCategory
    style: Optional[ColorGradingStyle]
    target_mood: Optional[MoodType]
    
    # Technical specifications
    size: int  # 17, 33, 65, etc.
    format: LUTFormat
    color_space: str  # "Rec709", "sRGB", "LogC", etc.
    
    # Usage statistics
    usage_count: int = 0
    rating: float = 0.0  # 0.0 to 5.0
    trending_score: float = 0.0
    
    # Content suitability
    suitable_content_types: List[str] = field(default_factory=list)
    target_platforms: List[str] = field(default_factory=list)
    target_demographics: List[str] = field(default_factory=list)
    
    # Technical characteristics
    brightness_shift: float = 0.0
    contrast_boost: float = 0.0
    saturation_change: float = 0.0
    color_temperature_shift: float = 0.0
    
    # Creator information
    creator: str = "Unknown"
    creation_date: Optional[datetime] = None
    last_updated: Optional[datetime] = None
    
    # Quality metrics
    quality_score: float = 0.0
    compatibility_score: float = 1.0
    
    # Usage context
    recommended_strength: float = 1.0
    blend_modes: List[str] = field(default_factory=lambda: ["normal"])


@dataclass
class LUTRecommendation:
    """LUT recommendation with reasoning."""
    lut_name: str
    metadata: LUTMetadata
    confidence_score: float
    recommended_strength: float
    
    # Reasoning
    selection_reasons: List[str]
    content_compatibility: float
    style_match: float
    mood_alignment: float
    
    # Expected impact
    expected_improvements: List[str]
    potential_issues: List[str]
    
    # Usage recommendations
    blend_mode: str = "normal"
    pre_adjustments: List[str] = field(default_factory=list)
    post_adjustments: List[str] = field(default_factory=list)


class LUTDatabase:
    """Comprehensive LUT database with intelligent management."""
    
    def __init__(self, database_path: str = "color_grading_luts"):
        self.database_path = Path(database_path)
        self.database_path.mkdir(exist_ok=True)
        
        # In-memory LUT storage
        self.luts: Dict[str, np.ndarray] = {}
        self.metadata: Dict[str, LUTMetadata] = {}
        
        # Trending and usage analytics
        self.usage_stats: Dict[str, Dict[str, Any]] = {}
        self.trending_weights: Dict[str, float] = {}
        
        # Initialize with built-in LUTs
        self._initialize_builtin_luts()
        self._load_custom_luts()
        
        logger.info(f"LUT Database initialized with {len(self.luts)} LUTs")
    
    def _initialize_builtin_luts(self):
        """Initialize built-in LUTs for common styles."""
        
        # Generate basic correction LUTs
        self._create_basic_luts()
        
        # Generate cinematic LUTs
        self._create_cinematic_luts()
        
        # Generate vintage LUTs
        self._create_vintage_luts()
        
        # Generate platform-optimized LUTs
        self._create_platform_luts()
        
        # Generate mood-based LUTs
        self._create_mood_luts()
    
    def _create_basic_luts(self):
        """Create basic color correction LUTs."""
        
        # Brightness correction LUTs
        for brightness in [-20, -10, 10, 20]:
            lut_name = f"brightness_{brightness:+d}"
            lut = self._generate_brightness_lut(brightness / 100.0)
            
            metadata = LUTMetadata(
                name=lut_name,
                description=f"Brightness adjustment {brightness:+d}%",
                category=LUTCategory.CORRECTION,
                style=None,
                target_mood=None,
                size=33,
                format=LUTFormat.CUSTOM,
                color_space="sRGB",
                suitable_content_types=["all"],
                brightness_shift=brightness / 100.0,
                quality_score=0.9,
                creator="System Generated"
            )
            
            self.luts[lut_name] = lut
            self.metadata[lut_name] = metadata
        
        # Contrast adjustment LUTs
        for contrast in [0.8, 0.9, 1.1, 1.3, 1.5]:
            lut_name = f"contrast_{contrast:.1f}"
            lut = self._generate_contrast_lut(contrast)
            
            metadata = LUTMetadata(
                name=lut_name,
                description=f"Contrast adjustment {contrast:.1f}x",
                category=LUTCategory.CORRECTION,
                style=None,
                target_mood=None,
                size=33,
                format=LUTFormat.CUSTOM,
                color_space="sRGB",
                suitable_content_types=["all"],
                contrast_boost=contrast - 1.0,
                quality_score=0.9,
                creator="System Generated"
            )
            
            self.luts[lut_name] = lut
            self.metadata[lut_name] = metadata
    
    def _create_cinematic_luts(self):
        """Create cinematic style LUTs."""
        
        cinematic_styles = [
            {
                "name": "orange_teal",
                "description": "Classic orange and teal cinematic look",
                "highlights": (1.1, 0.95, 0.85),  # Orange highlights
                "shadows": (0.85, 0.95, 1.1),     # Teal shadows
                "saturation": 1.2,
                "contrast": 1.1
            },
            {
                "name": "warm_cinematic",
                "description": "Warm cinematic look with golden tones",
                "highlights": (1.15, 1.05, 0.9),
                "shadows": (0.95, 0.9, 0.85),
                "saturation": 1.1,
                "contrast": 1.05
            },
            {
                "name": "cool_cinematic",
                "description": "Cool cinematic look with blue tones",
                "highlights": (0.9, 0.95, 1.1),
                "shadows": (0.85, 0.9, 1.05),
                "saturation": 1.1,
                "contrast": 1.1
            },
            {
                "name": "film_noir",
                "description": "High contrast black and white inspired look",
                "highlights": (1.2, 1.2, 1.2),
                "shadows": (0.7, 0.7, 0.7),
                "saturation": 0.8,
                "contrast": 1.4
            }
        ]
        
        for style in cinematic_styles:
            lut_name = f"cinematic_{style['name']}"
            lut = self._generate_cinematic_lut(
                style["highlights"],
                style["shadows"],
                style["saturation"],
                style["contrast"]
            )
            
            metadata = LUTMetadata(
                name=lut_name,
                description=style["description"],
                category=LUTCategory.CINEMATIC,
                style=ColorGradingStyle.CINEMATIC,
                target_mood=MoodType.DRAMATIC,
                size=33,
                format=LUTFormat.CUSTOM,
                color_space="Rec709",
                suitable_content_types=["film", "video", "documentary"],
                target_platforms=["youtube", "vimeo", "cinema"],
                saturation_change=style["saturation"] - 1.0,
                contrast_boost=style["contrast"] - 1.0,
                quality_score=0.95,
                creator="System Generated"
            )
            
            self.luts[lut_name] = lut
            self.metadata[lut_name] = metadata
    
    def _create_vintage_luts(self):
        """Create vintage style LUTs."""
        
        vintage_styles = [
            {
                "name": "sepia_classic",
                "description": "Classic sepia tone vintage look",
                "color_matrix": np.array([
                    [0.393, 0.769, 0.189],
                    [0.349, 0.686, 0.168],
                    [0.272, 0.534, 0.131]
                ]),
                "saturation": 0.6,
                "brightness": 0.05
            },
            {
                "name": "warm_vintage",
                "description": "Warm vintage look with faded colors",
                "color_matrix": np.array([
                    [1.1, 0.0, 0.0],
                    [0.0, 0.9, 0.0],
                    [0.0, 0.0, 0.7]
                ]),
                "saturation": 0.8,
                "brightness": 0.1
            },
            {
                "name": "faded_film",
                "description": "Faded film emulation with lifted blacks",
                "color_matrix": np.array([
                    [0.9, 0.05, 0.05],
                    [0.05, 0.85, 0.05],
                    [0.05, 0.05, 0.8]
                ]),
                "saturation": 0.7,
                "brightness": 0.15
            }
        ]
        
        for style in vintage_styles:
            lut_name = f"vintage_{style['name']}"
            lut = self._generate_vintage_lut(
                style["color_matrix"],
                style["saturation"],
                style["brightness"]
            )
            
            metadata = LUTMetadata(
                name=lut_name,
                description=style["description"],
                category=LUTCategory.VINTAGE,
                style=ColorGradingStyle.VINTAGE,
                target_mood=MoodType.NOSTALGIC,
                size=33,
                format=LUTFormat.CUSTOM,
                color_space="sRGB",
                suitable_content_types=["lifestyle", "portrait", "creative"],
                target_platforms=["instagram", "tiktok"],
                saturation_change=style["saturation"] - 1.0,
                brightness_shift=style["brightness"],
                quality_score=0.9,
                creator="System Generated"
            )
            
            self.luts[lut_name] = lut
            self.metadata[lut_name] = metadata
    
    def _create_platform_luts(self):
        """Create platform-optimized LUTs."""
        
        platform_configs = {
            "instagram": {
                "saturation": 1.3,
                "contrast": 1.2,
                "brightness": 0.1,
                "warmth": 0.05,
                "description": "Instagram-optimized for mobile viewing"
            },
            "tiktok": {
                "saturation": 1.4,
                "contrast": 1.3,
                "brightness": 0.15,
                "warmth": 0.1,
                "description": "TikTok-optimized for high engagement"
            },
            "youtube": {
                "saturation": 1.1,
                "contrast": 1.1,
                "brightness": 0.05,
                "warmth": 0.0,
                "description": "YouTube-optimized for long-form content"
            },
            "twitter": {
                "saturation": 1.2,
                "contrast": 1.15,
                "brightness": 0.08,
                "warmth": 0.02,
                "description": "Twitter-optimized for social engagement"
            }
        }
        
        for platform, config in platform_configs.items():
            lut_name = f"platform_{platform}"
            lut = self._generate_platform_lut(
                config["saturation"],
                config["contrast"],
                config["brightness"],
                config["warmth"]
            )
            
            metadata = LUTMetadata(
                name=lut_name,
                description=config["description"],
                category=LUTCategory.PLATFORM_OPTIMIZED,
                style=ColorGradingStyle.VIBRANT,
                target_mood=MoodType.ENERGETIC,
                size=33,
                format=LUTFormat.CUSTOM,
                color_space="sRGB",
                suitable_content_types=["social_media", "marketing"],
                target_platforms=[platform],
                saturation_change=config["saturation"] - 1.0,
                contrast_boost=config["contrast"] - 1.0,
                brightness_shift=config["brightness"],
                quality_score=0.95,
                trending_score=0.8,
                creator="System Generated"
            )
            
            self.luts[lut_name] = lut
            self.metadata[lut_name] = metadata
    
    def _create_mood_luts(self):
        """Create mood-based LUTs."""
        
        mood_configs = {
            MoodType.HAPPY: {
                "saturation": 1.3,
                "brightness": 0.15,
                "warmth": 0.1,
                "contrast": 1.1,
                "yellow_boost": 0.2
            },
            MoodType.CALM: {
                "saturation": 0.9,
                "brightness": 0.0,
                "warmth": -0.05,
                "contrast": 0.95,
                "blue_boost": 0.1
            },
            MoodType.DRAMATIC: {
                "saturation": 1.0,
                "brightness": -0.1,
                "warmth": 0.0,
                "contrast": 1.4,
                "shadow_lift": -0.1
            },
            MoodType.ROMANTIC: {
                "saturation": 1.1,
                "brightness": 0.08,
                "warmth": 0.15,
                "contrast": 1.05,
                "pink_boost": 0.15
            },
            MoodType.ENERGETIC: {
                "saturation": 1.4,
                "brightness": 0.12,
                "warmth": 0.08,
                "contrast": 1.25,
                "red_boost": 0.1
            }
        }
        
        for mood, config in mood_configs.items():
            lut_name = f"mood_{mood.value}"
            lut = self._generate_mood_lut(config)
            
            metadata = LUTMetadata(
                name=lut_name,
                description=f"Optimized for {mood.value} emotional impact",
                category=LUTCategory.MOOD_BASED,
                style=None,
                target_mood=mood,
                size=33,
                format=LUTFormat.CUSTOM,
                color_space="sRGB",
                suitable_content_types=["all"],
                target_platforms=["all"],
                saturation_change=config["saturation"] - 1.0,
                brightness_shift=config["brightness"],
                contrast_boost=config["contrast"] - 1.0,
                quality_score=0.9,
                creator="System Generated"
            )
            
            self.luts[lut_name] = lut
            self.metadata[lut_name] = metadata
    
    def _generate_brightness_lut(self, brightness_shift: float, size: int = 33) -> np.ndarray:
        """Generate a brightness adjustment LUT."""
        lut = np.zeros((size, size, size, 3), dtype=np.float32)
        
        for r in range(size):
            for g in range(size):
                for b in range(size):
                    # Normalize to 0-1 range
                    rgb = np.array([r, g, b], dtype=np.float32) / (size - 1)
                    
                    # Apply brightness shift
                    rgb_out = np.clip(rgb + brightness_shift, 0.0, 1.0)
                    
                    lut[r, g, b] = rgb_out
        
        return lut
    
    def _generate_contrast_lut(self, contrast_factor: float, size: int = 33) -> np.ndarray:
        """Generate a contrast adjustment LUT."""
        lut = np.zeros((size, size, size, 3), dtype=np.float32)
        
        for r in range(size):
            for g in range(size):
                for b in range(size):
                    # Normalize to 0-1 range
                    rgb = np.array([r, g, b], dtype=np.float32) / (size - 1)
                    
                    # Apply contrast (around midpoint 0.5)
                    rgb_out = (rgb - 0.5) * contrast_factor + 0.5
                    rgb_out = np.clip(rgb_out, 0.0, 1.0)
                    
                    lut[r, g, b] = rgb_out
        
        return lut
    
    def _generate_cinematic_lut(self, highlights: Tuple[float, float, float],
                               shadows: Tuple[float, float, float],
                               saturation: float,
                               contrast: float,
                               size: int = 33) -> np.ndarray:
        """Generate a cinematic style LUT."""
        lut = np.zeros((size, size, size, 3), dtype=np.float32)
        
        for r in range(size):
            for g in range(size):
                for b in range(size):
                    # Normalize to 0-1 range
                    rgb = np.array([r, g, b], dtype=np.float32) / (size - 1)
                    
                    # Convert to HSV for saturation adjustment
                    hsv = np.array(colorsys.rgb_to_hsv(rgb[0], rgb[1], rgb[2]))
                    hsv[1] = np.clip(hsv[1] * saturation, 0.0, 1.0)  # Adjust saturation
                    rgb = np.array(colorsys.hsv_to_rgb(hsv[0], hsv[1], hsv[2]))
                    
                    # Apply contrast
                    rgb = (rgb - 0.5) * contrast + 0.5
                    
                    # Calculate luminance for shadow/highlight separation
                    luminance = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]
                    
                    # Apply color grading based on luminance
                    if luminance > 0.5:  # Highlights
                        highlight_weight = (luminance - 0.5) * 2.0
                        rgb = rgb * (1.0 - highlight_weight) + np.array(highlights) * rgb * highlight_weight
                    else:  # Shadows
                        shadow_weight = (0.5 - luminance) * 2.0
                        rgb = rgb * (1.0 - shadow_weight) + np.array(shadows) * rgb * shadow_weight
                    
                    lut[r, g, b] = np.clip(rgb, 0.0, 1.0)
        
        return lut
    
    def _generate_vintage_lut(self, color_matrix: np.ndarray,
                             saturation: float,
                             brightness: float,
                             size: int = 33) -> np.ndarray:
        """Generate a vintage style LUT."""
        lut = np.zeros((size, size, size, 3), dtype=np.float32)
        
        for r in range(size):
            for g in range(size):
                for b in range(size):
                # Normalize to 0-1 range
                rgb = np.array([r, g, b], dtype=np.float32) / (size - 1)
                
                # Apply color matrix transformation
                rgb_transformed = np.dot(color_matrix, rgb)
                
                # Convert to HSV for saturation adjustment
                hsv = np.array(colorsys.rgb_to_hsv(
                    np.clip(rgb_transformed[0], 0, 1),
                    np.clip(rgb_transformed[1], 0, 1),
                    np.clip(rgb_transformed[2], 0, 1)
                ))
                
                # Adjust saturation and brightness
                hsv[1] = np.clip(hsv[1] * saturation, 0.0, 1.0)
                hsv[2] = np.clip(hsv[2] + brightness, 0.0, 1.0)
                
                # Convert back to RGB
                rgb_out = np.array(colorsys.hsv_to_rgb(hsv[0], hsv[1], hsv[2]))
                
                lut[r, g, b] = np.clip(rgb_out, 0.0, 1.0)
        
        return lut
    
    def _generate_platform_lut(self, saturation: float,
                              contrast: float,
                              brightness: float,
                              warmth: float,
                              size: int = 33) -> np.ndarray:
        """Generate a platform-optimized LUT."""
        lut = np.zeros((size, size, size, 3), dtype=np.float32)
        
        for r in range(size):
            for g in range(size):
                for b in range(size):
                # Normalize to 0-1 range
                rgb = np.array([r, g, b], dtype=np.float32) / (size - 1)
                
                # Apply warmth adjustment
                if warmth != 0.0:
                    if warmth > 0:  # Warmer
                        rgb[0] = np.clip(rgb[0] + warmth * 0.1, 0.0, 1.0)  # More red
                        rgb[2] = np.clip(rgb[2] - warmth * 0.05, 0.0, 1.0)  # Less blue
                    else:  # Cooler
                        rgb[0] = np.clip(rgb[0] + warmth * 0.05, 0.0, 1.0)  # Less red
                        rgb[2] = np.clip(rgb[2] - warmth * 0.1, 0.0, 1.0)   # More blue
                
                # Convert to HSV for saturation adjustment
                hsv = np.array(colorsys.rgb_to_hsv(rgb[0], rgb[1], rgb[2]))
                
                # Adjust saturation
                hsv[1] = np.clip(hsv[1] * saturation, 0.0, 1.0)
                
                # Adjust brightness
                hsv[2] = np.clip(hsv[2] + brightness, 0.0, 1.0)
                
                # Convert back to RGB
                rgb_out = np.array(colorsys.hsv_to_rgb(hsv[0], hsv[1], hsv[2]))
                
                # Apply contrast
                rgb_out = (rgb_out - 0.5) * contrast + 0.5
                
                lut[r, g, b] = np.clip(rgb_out, 0.0, 1.0)
        
        return lut
    
    def _generate_mood_lut(self, config: Dict[str, Any], size: int = 33) -> np.ndarray:
        """Generate a mood-based LUT."""
        lut = np.zeros((size, size, size, 3), dtype=np.float32)
        
        for r in range(size):
            for g in range(size):
                for b in range(size):
                # Normalize to 0-1 range
                rgb = np.array([r, g, b], dtype=np.float32) / (size - 1)
                
                # Apply warmth if specified
                if "warmth" in config and config["warmth"] != 0.0:
                    warmth = config["warmth"]
                    if warmth > 0:
                        rgb[0] = np.clip(rgb[0] + warmth * 0.1, 0.0, 1.0)
                        rgb[2] = np.clip(rgb[2] - warmth * 0.05, 0.0, 1.0)
                    else:
                        rgb[0] = np.clip(rgb[0] + warmth * 0.05, 0.0, 1.0)
                        rgb[2] = np.clip(rgb[2] - warmth * 0.1, 0.0, 1.0)
                
                # Convert to HSV
                hsv = np.array(colorsys.rgb_to_hsv(rgb[0], rgb[1], rgb[2]))
                
                # Apply specific color boosts
                if "yellow_boost" in config and config["yellow_boost"] > 0:
                    if 0.08 < hsv[0] < 0.19:  # Yellow hue range
                        boost = config["yellow_boost"] * (1.0 - abs(hsv[0] - 0.135) / 0.055)
                        hsv[1] = np.clip(hsv[1] + boost, 0.0, 1.0)
                
                if "blue_boost" in config and config["blue_boost"] > 0:
                    if 0.55 < hsv[0] < 0.75:  # Blue hue range
                        boost = config["blue_boost"] * (1.0 - abs(hsv[0] - 0.65) / 0.1)
                        hsv[1] = np.clip(hsv[1] + boost, 0.0, 1.0)
                
                # Apply general adjustments
                hsv[1] = np.clip(hsv[1] * config["saturation"], 0.0, 1.0)
                hsv[2] = np.clip(hsv[2] + config["brightness"], 0.0, 1.0)
                
                # Convert back to RGB
                rgb_out = np.array(colorsys.hsv_to_rgb(hsv[0], hsv[1], hsv[2]))
                
                # Apply contrast
                rgb_out = (rgb_out - 0.5) * config["contrast"] + 0.5
                
                # Apply shadow lift if specified
                if "shadow_lift" in config:
                    luminance = 0.299 * rgb_out[0] + 0.587 * rgb_out[1] + 0.114 * rgb_out[2]
                    if luminance < 0.3:  # Shadows
                        shadow_factor = (0.3 - luminance) / 0.3
                        rgb_out += config["shadow_lift"] * shadow_factor
                
                lut[r, g, b] = np.clip(rgb_out, 0.0, 1.0)
        
        return lut
    
    def _load_custom_luts(self):
        """Load custom LUTs from database directory."""
        # This would load actual LUT files in production
        # For now, we'll simulate with some additional generated LUTs
        pass
    
    def apply_lut(self, image: np.ndarray, lut_name: str, strength: float = 1.0) -> np.ndarray:
        """Apply a LUT to an image with specified strength."""
        
        if lut_name not in self.luts:
            raise ValueError(f"LUT '{lut_name}' not found in database")
        
        lut = self.luts[lut_name]
        lut_size = lut.shape[0]
        
        # Ensure image is float32 in 0-1 range
        if image.dtype == np.uint8:
            img_float = image.astype(np.float32) / 255.0
        else:
            img_float = image.astype(np.float32)
        
        # Apply LUT using trilinear interpolation
        result = self._apply_lut_trilinear(img_float, lut, lut_size)
        
        # Blend with original based on strength
        if strength < 1.0:
            result = img_float * (1.0 - strength) + result * strength
        
        # Update usage statistics
        self._update_usage_stats(lut_name)
        
        return result
    
    def _apply_lut_trilinear(self, image: np.ndarray, lut: np.ndarray, lut_size: int) -> np.ndarray:
        """Apply LUT using trilinear interpolation."""
        
        height, width, channels = image.shape
        result = np.zeros_like(image)
        
        # Scale image values to LUT coordinates
        scale_factor = lut_size - 1
        
        for y in range(height):
            for x in range(width):
                r, g, b = image[y, x] * scale_factor
                
                # Get integer coordinates
                r0, g0, b0 = int(r), int(g), int(b)
                r1, g1, b1 = min(r0 + 1, lut_size - 1), min(g0 + 1, lut_size - 1), min(b0 + 1, lut_size - 1)
                
                # Get fractional parts
                fr, fg, fb = r - r0, g - g0, b - b0
                
                # Trilinear interpolation
                c000 = lut[r0, g0, b0]
                c001 = lut[r0, g0, b1]
                c010 = lut[r0, g1, b0]
                c011 = lut[r0, g1, b1]
                c100 = lut[r1, g0, b0]
                c101 = lut[r1, g0, b1]
                c110 = lut[r1, g1, b0]
                c111 = lut[r1, g1, b1]
                
                # Interpolate along r-axis
                c00 = c000 * (1 - fr) + c100 * fr
                c01 = c001 * (1 - fr) + c101 * fr
                c10 = c010 * (1 - fr) + c110 * fr
                c11 = c011 * (1 - fr) + c111 * fr
                
                # Interpolate along g-axis
                c0 = c00 * (1 - fg) + c10 * fg
                c1 = c01 * (1 - fg) + c11 * fg
                
                # Interpolate along b-axis
                result[y, x] = c0 * (1 - fb) + c1 * fb
        
        return result
    
    def _update_usage_stats(self, lut_name: str):
        """Update usage statistics for a LUT."""
        if lut_name not in self.usage_stats:
            self.usage_stats[lut_name] = {
                "usage_count": 0,
                "last_used": datetime.now(),
                "recent_usage": []
            }
        
        stats = self.usage_stats[lut_name]
        stats["usage_count"] += 1
        stats["last_used"] = datetime.now()
        stats["recent_usage"].append(datetime.now())
        
        # Keep only recent usage (last 30 days)
        cutoff = datetime.now().timestamp() - (30 * 24 * 3600)
        stats["recent_usage"] = [
            usage for usage in stats["recent_usage"]
            if usage.timestamp() > cutoff
        ]
        
        # Update metadata
        if lut_name in self.metadata:
            self.metadata[lut_name].usage_count = stats["usage_count"]
    
    def get_trending_luts(self, limit: int = 10) -> List[str]:
        """Get currently trending LUTs."""
        
        # Calculate trending scores
        trending_luts = []
        
        for lut_name, metadata in self.metadata.items():
            if lut_name in self.usage_stats:
                stats = self.usage_stats[lut_name]
                recent_usage = len(stats["recent_usage"])
                total_usage = stats["usage_count"]
                
                # Trending score based on recent vs total usage
                if total_usage > 0:
                    trending_score = (recent_usage / 30.0) * (recent_usage / total_usage) * metadata.quality_score
                else:
                    trending_score = 0.0
                
                trending_luts.append((lut_name, trending_score))
        
        # Sort by trending score and return top results
        trending_luts.sort(key=lambda x: x[1], reverse=True)
        return [lut_name for lut_name, _ in trending_luts[:limit]]
    
    def search_luts(self, 
                   category: Optional[LUTCategory] = None,
                   style: Optional[ColorGradingStyle] = None,
                   mood: Optional[MoodType] = None,
                   platform: Optional[str] = None,
                   content_type: Optional[str] = None) -> List[str]:
        """Search for LUTs based on criteria."""
        
        matching_luts = []
        
        for lut_name, metadata in self.metadata.items():
            matches = True
            
            if category and metadata.category != category:
                matches = False
            
            if style and metadata.style != style:
                matches = False
            
            if mood and metadata.target_mood != mood:
                matches = False
            
            if platform and platform not in metadata.target_platforms and "all" not in metadata.target_platforms:
                matches = False
            
            if content_type and content_type not in metadata.suitable_content_types and "all" not in metadata.suitable_content_types:
                matches = False
            
            if matches:
                matching_luts.append(lut_name)
        
        return matching_luts


class IntelligentLUTSelector:
    """Intelligent LUT selection system."""
    
    def __init__(self, lut_database: LUTDatabase):
        self.lut_database = lut_database
        self.selection_weights = {
            "content_match": 0.25,
            "style_match": 0.20,
            "mood_match": 0.20,
            "quality_score": 0.15,
            "trending_score": 0.10,
            "usage_history": 0.10
        }
        
        logger.info("IntelligentLUTSelector initialized")
    
    def recommend_luts(self, 
                      color_analysis: ColorAnalysis,
                      target_style: Optional[ColorGradingStyle] = None,
                      target_mood: Optional[MoodType] = None,
                      platform: Optional[str] = None,
                      content_type: Optional[str] = None,
                      user_preferences: Optional[Dict[str, Any]] = None,
                      max_recommendations: int = 5) -> List[LUTRecommendation]:
        """Get intelligent LUT recommendations based on analysis and context."""
        
        recommendations = []
        
        # Score all available LUTs
        for lut_name, metadata in self.lut_database.metadata.items():
            score_details = self._calculate_lut_score(
                lut_name, metadata, color_analysis, target_style, 
                target_mood, platform, content_type, user_preferences
            )
            
            if score_details["total_score"] > 0.3:  # Minimum threshold
                recommendation = self._create_recommendation(
                    lut_name, metadata, score_details, color_analysis
                )
                recommendations.append(recommendation)
        
        # Sort by score and return top recommendations
        recommendations.sort(key=lambda r: r.confidence_score, reverse=True)
        return recommendations[:max_recommendations]
    
    def _calculate_lut_score(self, 
                            lut_name: str,
                            metadata: LUTMetadata,
                            color_analysis: ColorAnalysis,
                            target_style: Optional[ColorGradingStyle],
                            target_mood: Optional[MoodType],
                            platform: Optional[str],
                            content_type: Optional[str],
                            user_preferences: Optional[Dict[str, Any]]) -> Dict[str, float]:
        """Calculate comprehensive score for a LUT."""
        
        scores = {}
        
        # Content compatibility
        if content_type:
            if content_type in metadata.suitable_content_types or "all" in metadata.suitable_content_types:
                scores["content_match"] = 1.0
            elif any(ct in content_type for ct in metadata.suitable_content_types):
                scores["content_match"] = 0.7
            else:
                scores["content_match"] = 0.3
        else:
            scores["content_match"] = 0.8  # Neutral when not specified
        
        # Style matching
        if target_style:
            if metadata.style == target_style:
                scores["style_match"] = 1.0
            elif metadata.style is None:
                scores["style_match"] = 0.6  # Generic LUTs can work
            else:
                # Calculate style compatibility
                scores["style_match"] = self._calculate_style_compatibility(metadata.style, target_style)
        else:
            scores["style_match"] = 0.8
        
        # Mood matching
        if target_mood:
            if metadata.target_mood == target_mood:
                scores["mood_match"] = 1.0
            elif metadata.target_mood is None:
                scores["mood_match"] = 0.6
            else:
                # Calculate mood compatibility
                scores["mood_match"] = self._calculate_mood_compatibility(metadata.target_mood, target_mood)
        else:
            scores["mood_match"] = 0.8
        
        # Quality score
        scores["quality_score"] = metadata.quality_score
        
        # Trending score
        trending_luts = self.lut_database.get_trending_luts(20)
        if lut_name in trending_luts:
            position = trending_luts.index(lut_name)
            scores["trending_score"] = 1.0 - (position / 20.0)
        else:
            scores["trending_score"] = 0.2
        
        # Usage history
        if lut_name in self.lut_database.usage_stats:
            usage_count = self.lut_database.usage_stats[lut_name]["usage_count"]
            scores["usage_history"] = min(1.0, usage_count / 100.0)  # Normalize to 100 uses
        else:
            scores["usage_history"] = 0.0
        
        # Platform compatibility
        platform_bonus = 0.0
        if platform and (platform in metadata.target_platforms or "all" in metadata.target_platforms):
            platform_bonus = 0.2
        
        # Calculate weighted total score
        total_score = 0.0
        for score_type, score_value in scores.items():
            weight = self.selection_weights.get(score_type, 0.0)
            total_score += score_value * weight
        
        total_score += platform_bonus
        scores["total_score"] = min(1.0, total_score)
        
        return scores
    
    def _calculate_style_compatibility(self, lut_style: ColorGradingStyle, target_style: ColorGradingStyle) -> float:
        """Calculate compatibility between two color grading styles."""
        
        # Define style compatibility matrix
        compatibility_matrix = {
            ColorGradingStyle.CINEMATIC: {
                ColorGradingStyle.DRAMATIC: 0.8,
                ColorGradingStyle.MOODY: 0.7,
                ColorGradingStyle.HIGH_CONTRAST: 0.6,
                ColorGradingStyle.NATURAL: 0.5
            },
            ColorGradingStyle.VINTAGE: {
                ColorGradingStyle.NOSTALGIC: 0.9,
                ColorGradingStyle.WARM_ORANGE: 0.7,
                ColorGradingStyle.SOFT_PASTEL: 0.6,
                ColorGradingStyle.NATURAL: 0.5
            },
            ColorGradingStyle.VIBRANT: {
                ColorGradingStyle.INSTAGRAM: 0.9,
                ColorGradingStyle.TIKTOK: 0.8,
                ColorGradingStyle.HIGH_CONTRAST: 0.7,
                ColorGradingStyle.NATURAL: 0.4
            }
        }
        
        if lut_style in compatibility_matrix and target_style in compatibility_matrix[lut_style]:
            return compatibility_matrix[lut_style][target_style]
        
        return 0.3  # Default low compatibility
    
    def _calculate_mood_compatibility(self, lut_mood: MoodType, target_mood: MoodType) -> float:
        """Calculate compatibility between two moods."""
        
        # Define mood compatibility matrix
        compatibility_matrix = {
            MoodType.HAPPY: {
                MoodType.ENERGETIC: 0.8,
                MoodType.PLAYFUL: 0.9,
                MoodType.ROMANTIC: 0.6
            },
            MoodType.CALM: {
                MoodType.PROFESSIONAL: 0.8,
                MoodType.SAD: 0.6,
                MoodType.NOSTALGIC: 0.7
            },
            MoodType.DRAMATIC: {
                MoodType.MYSTERIOUS: 0.8,
                MoodType.ENERGETIC: 0.6,
                MoodType.PROFESSIONAL: 0.5
            },
            MoodType.ROMANTIC: {
                MoodType.HAPPY: 0.7,
                MoodType.NOSTALGIC: 0.8,
                MoodType.CALM: 0.6
            }
        }
        
        if lut_mood in compatibility_matrix and target_mood in compatibility_matrix[lut_mood]:
            return compatibility_matrix[lut_mood][target_mood]
        
        return 0.2  # Default low compatibility
    
    def _create_recommendation(self, 
                              lut_name: str,
                              metadata: LUTMetadata,
                              score_details: Dict[str, float],
                              color_analysis: ColorAnalysis) -> LUTRecommendation:
        """Create a comprehensive LUT recommendation."""
        
        # Generate selection reasons
        reasons = []
        if score_details.get("style_match", 0) > 0.8:
            reasons.append(f"Excellent match for {metadata.style.value if metadata.style else 'general'} style")
        if score_details.get("mood_match", 0) > 0.8:
            reasons.append(f"Perfect for {metadata.target_mood.value if metadata.target_mood else 'neutral'} mood")
        if score_details.get("trending_score", 0) > 0.7:
            reasons.append("Currently trending and popular")
        if metadata.quality_score > 0.9:
            reasons.append("High quality LUT with proven results")
        
        # Generate expected improvements
        improvements = []
        if metadata.saturation_change > 0.1:
            improvements.append("Enhanced color vibrancy")
        if metadata.contrast_boost > 0.1:
            improvements.append("Improved contrast and depth")
        if metadata.brightness_shift != 0:
            improvements.append("Optimized brightness levels")
        if metadata.category == LUTCategory.PLATFORM_OPTIMIZED:
            improvements.append("Platform-specific optimization")
        
        # Identify potential issues
        issues = []
        if metadata.saturation_change > 0.3:
            issues.append("May oversaturate some colors")
        if metadata.contrast_boost > 0.4:
            issues.append("Risk of losing shadow/highlight detail")
        if color_analysis.saturation > 200 and metadata.saturation_change > 0:
            issues.append("Image already highly saturated")
        
        # Determine recommended strength
        if color_analysis.quality_score > 0.8:
            recommended_strength = 0.8  # Reduce strength for high-quality images
        elif color_analysis.quality_score < 0.5:
            recommended_strength = 1.0  # Full strength for low-quality images
        else:
            recommended_strength = 0.9
        
        # Adjust based on LUT characteristics
        if abs(metadata.brightness_shift) > 0.2 or abs(metadata.contrast_boost) > 0.3:
            recommended_strength *= 0.8  # Reduce for strong adjustments
        
        return LUTRecommendation(
            lut_name=lut_name,
            metadata=metadata,
            confidence_score=score_details["total_score"],
            recommended_strength=recommended_strength,
            selection_reasons=reasons,
            content_compatibility=score_details.get("content_match", 0.5),
            style_match=score_details.get("style_match", 0.5),
            mood_alignment=score_details.get("mood_match", 0.5),
            expected_improvements=improvements,
            potential_issues=issues,
            blend_mode="normal",
            pre_adjustments=[],
            post_adjustments=[]
        )


# Global instances
global_lut_database = LUTDatabase()
global_lut_selector = IntelligentLUTSelector(global_lut_database)