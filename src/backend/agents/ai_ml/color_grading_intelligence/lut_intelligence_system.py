"""
LUT Intelligence System
======================

Intelligent LUT (Look-Up Table) selection and application system with trending styles
and content-aware LUT matching.

Features:
- Professional LUT database with categorization
- Content-aware LUT recommendation
- Trending style analysis and tracking
- Smart LUT blending and intensity control
- Platform-specific LUT optimization
- Custom LUT generation and learning
"""

import numpy as np
import cv2
from typing import Dict, List, Any, Optional, Tuple, Union
import logging
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
import json
import pickle
from sklearn.neighbors import NearestNeighbors
import hashlib

logger = logging.getLogger(__name__)


class LUTCategory(Enum):
    """Categories for LUT classification."""
    CINEMATIC = "cinematic"
    VINTAGE = "vintage"
    MODERN = "modern"
    DRAMATIC = "dramatic"
    NATURAL = "natural"
    FANTASY = "fantasy"
    BLACK_WHITE = "black_white"
    WARM = "warm"
    COOL = "cool"
    HIGH_CONTRAST = "high_contrast"
    SOFT = "soft"
    VIBRANT = "vibrant"


class LUTFormat(Enum):
    """Supported LUT file formats."""
    CUBE = ".cube"
    LUT3D = ".3dl"
    LOOK = ".look"
    CSV = ".csv"
    INTERNAL = "internal"


@dataclass
class LUTMetadata:
    """Metadata for a LUT."""
    name: str
    category: LUTCategory
    description: str
    author: str
    created_date: str
    file_path: Optional[str]
    format: LUTFormat
    
    # Technical properties
    lut_size: int = 32  # 32x32x32 standard
    input_colorspace: str = "Rec.709"
    output_colorspace: str = "Rec.709"
    
    # Style characteristics
    color_temperature_shift: float = 0.0  # Kelvin shift
    saturation_factor: float = 1.0
    contrast_factor: float = 1.0
    brightness_factor: float = 1.0
    
    # Emotional characteristics
    mood_tags: List[str] = None
    energy_level: float = 0.5  # 0-1
    warmth_level: float = 0.5  # 0-1
    dramatic_level: float = 0.5  # 0-1
    
    # Usage statistics
    usage_count: int = 0
    average_rating: float = 0.0
    trending_score: float = 0.0
    
    def __post_init__(self):
        if self.mood_tags is None:
            self.mood_tags = []


@dataclass
class LUTRecommendation:
    """Recommendation for a LUT."""
    lut_metadata: LUTMetadata
    confidence: float
    matching_factors: List[str]
    expected_improvement: float
    alternative_luts: List['LUTMetadata'] = None
    
    def __post_init__(self):
        if self.alternative_luts is None:
            self.alternative_luts = []


@dataclass
class LUTApplication:
    """Result of applying a LUT."""
    original_frame: np.ndarray
    lut_applied_frame: np.ndarray
    lut_used: LUTMetadata
    intensity: float
    application_time_ms: float
    color_shift_analysis: Dict[str, float]
    quality_metrics: Dict[str, float]


class LUTIntelligenceSystem:
    """Intelligent LUT selection and application system."""
    
    def __init__(self, lut_database_path: Optional[str] = None):
        """
        Initialize LUT Intelligence System.
        
        Args:
            lut_database_path: Path to LUT database directory
        """
        self.lut_database_path = lut_database_path or "lut_database"
        self.lut_metadata_db: Dict[str, LUTMetadata] = {}
        self.lut_data_cache: Dict[str, np.ndarray] = {}  # LUT lookup tables
        
        # Content analysis for LUT matching
        self.content_analyzer = ContentLUTMatcher()
        self.trending_tracker = LUTTrendingTracker()
        self.lut_recommender = LUTRecommender()
        
        # Initialize LUT database
        self._initialize_lut_database()
        self._load_lut_metadata()
        
        # Learning system for usage patterns
        self.usage_learner = LUTUsageLearner()
        
        logger.info(f"LUT Intelligence System initialized with {len(self.lut_metadata_db)} LUTs")
    
    def _initialize_lut_database(self):
        """Initialize the LUT database directory structure."""
        lut_path = Path(self.lut_database_path)
        lut_path.mkdir(exist_ok=True)
        
        # Create category subdirectories
        for category in LUTCategory:
            category_path = lut_path / category.value
            category_path.mkdir(exist_ok=True)
        
        # Create default LUTs if database is empty
        if not list(lut_path.glob("**/*.cube")) and not list(lut_path.glob("**/*.json")):
            self._create_default_luts()
    
    def _create_default_luts(self):
        """Create default LUTs for the system."""
        default_luts = []
        
        # Cinematic LUT
        cinematic_lut = self._generate_cinematic_lut()
        cinematic_metadata = LUTMetadata(
            name="Cinematic Standard",
            category=LUTCategory.CINEMATIC,
            description="Professional cinematic look with orange/teal contrast",
            author="Auriel AI",
            created_date="2025-01-01",
            file_path=None,
            format=LUTFormat.INTERNAL,
            color_temperature_shift=-200,
            saturation_factor=1.1,
            contrast_factor=1.2,
            brightness_factor=0.95,
            mood_tags=["dramatic", "professional", "cinematic"],
            energy_level=0.7,
            warmth_level=0.4,
            dramatic_level=0.8
        )
        self.lut_metadata_db["cinematic_standard"] = cinematic_metadata
        self.lut_data_cache["cinematic_standard"] = cinematic_lut
        
        # Vintage LUT
        vintage_lut = self._generate_vintage_lut()
        vintage_metadata = LUTMetadata(
            name="Vintage Film",
            category=LUTCategory.VINTAGE,
            description="Nostalgic film look with lifted blacks and warm tone",
            author="Auriel AI",
            created_date="2025-01-01",
            file_path=None,
            format=LUTFormat.INTERNAL,
            color_temperature_shift=400,
            saturation_factor=0.9,
            contrast_factor=0.8,
            brightness_factor=1.05,
            mood_tags=["nostalgic", "warm", "retro"],
            energy_level=0.5,
            warmth_level=0.8,
            dramatic_level=0.4
        )
        self.lut_metadata_db["vintage_film"] = vintage_metadata
        self.lut_data_cache["vintage_film"] = vintage_lut
        
        # Modern Clean LUT
        modern_lut = self._generate_modern_clean_lut()
        modern_metadata = LUTMetadata(
            name="Modern Clean",
            category=LUTCategory.MODERN,
            description="Clean, modern look with balanced colors",
            author="Auriel AI",
            created_date="2025-01-01",
            file_path=None,
            format=LUTFormat.INTERNAL,
            color_temperature_shift=0,
            saturation_factor=1.05,
            contrast_factor=1.1,
            brightness_factor=1.0,
            mood_tags=["clean", "modern", "balanced"],
            energy_level=0.6,
            warmth_level=0.5,
            dramatic_level=0.5
        )
        self.lut_metadata_db["modern_clean"] = modern_metadata
        self.lut_data_cache["modern_clean"] = modern_lut
        
        # Dramatic High Contrast LUT
        dramatic_lut = self._generate_dramatic_lut()
        dramatic_metadata = LUTMetadata(
            name="Dramatic Contrast",
            category=LUTCategory.DRAMATIC,
            description="High contrast dramatic look with crushed blacks",
            author="Auriel AI",
            created_date="2025-01-01",
            file_path=None,
            format=LUTFormat.INTERNAL,
            color_temperature_shift=-100,
            saturation_factor=1.15,
            contrast_factor=1.4,
            brightness_factor=0.9,
            mood_tags=["dramatic", "intense", "high-contrast"],
            energy_level=0.8,
            warmth_level=0.3,
            dramatic_level=0.9
        )
        self.lut_metadata_db["dramatic_contrast"] = dramatic_metadata
        self.lut_data_cache["dramatic_contrast"] = dramatic_lut
        
        # Warm Natural LUT
        warm_lut = self._generate_warm_natural_lut()
        warm_metadata = LUTMetadata(
            name="Warm Natural",
            category=LUTCategory.NATURAL,
            description="Natural warm look for lifestyle content",
            author="Auriel AI",
            created_date="2025-01-01",
            file_path=None,
            format=LUTFormat.INTERNAL,
            color_temperature_shift=300,
            saturation_factor=1.0,
            contrast_factor=0.95,
            brightness_factor=1.02,
            mood_tags=["natural", "warm", "lifestyle"],
            energy_level=0.5,
            warmth_level=0.8,
            dramatic_level=0.3
        )
        self.lut_metadata_db["warm_natural"] = warm_metadata
        self.lut_data_cache["warm_natural"] = warm_lut
        
        logger.info(f"Created {len(self.lut_metadata_db)} default LUTs")
    
    def _generate_cinematic_lut(self, size: int = 32) -> np.ndarray:
        """Generate a cinematic-style LUT."""
        lut = np.zeros((size, size, size, 3), dtype=np.float32)
        
        for b in range(size):
            for g in range(size):
                for r in range(size):
                    # Normalize coordinates to 0-1
                    r_norm = r / (size - 1)
                    g_norm = g / (size - 1)
                    b_norm = b / (size - 1)
                    
                    # Apply cinematic transformations
                    # Orange/teal look: warm highlights, cool shadows
                    luminance = 0.299 * r_norm + 0.587 * g_norm + 0.114 * b_norm
                    
                    # Warm highlights
                    if luminance > 0.6:
                        r_out = r_norm * 1.1  # Boost reds in highlights
                        g_out = g_norm * 1.05
                        b_out = b_norm * 0.9   # Reduce blues in highlights
                    # Cool shadows
                    elif luminance < 0.3:
                        r_out = r_norm * 0.9   # Reduce reds in shadows
                        g_out = g_norm * 0.95
                        b_out = b_norm * 1.1   # Boost blues in shadows
                    # Neutral midtones
                    else:
                        r_out = r_norm
                        g_out = g_norm
                        b_out = b_norm
                    
                    # Apply contrast curve
                    r_out = self._apply_contrast_curve(r_out, 1.2)
                    g_out = self._apply_contrast_curve(g_out, 1.2)
                    b_out = self._apply_contrast_curve(b_out, 1.2)
                    
                    # Clamp values
                    lut[b, g, r, 0] = np.clip(r_out, 0, 1)
                    lut[b, g, r, 1] = np.clip(g_out, 0, 1)
                    lut[b, g, r, 2] = np.clip(b_out, 0, 1)
        
        return lut
    
    def _generate_vintage_lut(self, size: int = 32) -> np.ndarray:
        """Generate a vintage-style LUT."""
        lut = np.zeros((size, size, size, 3), dtype=np.float32)
        
        for b in range(size):
            for g in range(size):
                for r in range(size):
                    r_norm = r / (size - 1)
                    g_norm = g / (size - 1)
                    b_norm = b / (size - 1)
                    
                    # Vintage characteristics: lifted blacks, warm tone, reduced contrast
                    
                    # Lift blacks (crush shadows less)
                    r_out = r_norm * 0.8 + 0.1
                    g_out = g_norm * 0.8 + 0.08
                    b_out = b_norm * 0.8 + 0.05
                    
                    # Add warm tone
                    r_out *= 1.1
                    g_out *= 1.05
                    b_out *= 0.95
                    
                    # Reduce saturation slightly
                    luminance = 0.299 * r_out + 0.587 * g_out + 0.114 * b_out
                    r_out = r_out * 0.9 + luminance * 0.1
                    g_out = g_out * 0.9 + luminance * 0.1
                    b_out = b_out * 0.9 + luminance * 0.1
                    
                    lut[b, g, r, 0] = np.clip(r_out, 0, 1)
                    lut[b, g, r, 1] = np.clip(g_out, 0, 1)
                    lut[b, g, r, 2] = np.clip(b_out, 0, 1)
        
        return lut
    
    def _generate_modern_clean_lut(self, size: int = 32) -> np.ndarray:
        """Generate a modern clean LUT."""
        lut = np.zeros((size, size, size, 3), dtype=np.float32)
        
        for b in range(size):
            for g in range(size):
                for r in range(size):
                    r_norm = r / (size - 1)
                    g_norm = g / (size - 1)
                    b_norm = b / (size - 1)
                    
                    # Modern clean: slight saturation boost, balanced contrast
                    
                    # Apply slight S-curve for contrast
                    r_out = self._apply_s_curve(r_norm, 1.1)
                    g_out = self._apply_s_curve(g_norm, 1.1)
                    b_out = self._apply_s_curve(b_norm, 1.1)
                    
                    # Slight saturation boost
                    luminance = 0.299 * r_out + 0.587 * g_out + 0.114 * b_out
                    r_out = r_out * 1.05 + luminance * -0.05
                    g_out = g_out * 1.05 + luminance * -0.05
                    b_out = b_out * 1.05 + luminance * -0.05
                    
                    lut[b, g, r, 0] = np.clip(r_out, 0, 1)
                    lut[b, g, r, 1] = np.clip(g_out, 0, 1)
                    lut[b, g, r, 2] = np.clip(b_out, 0, 1)
        
        return lut
    
    def _generate_dramatic_lut(self, size: int = 32) -> np.ndarray:
        """Generate a dramatic high-contrast LUT."""
        lut = np.zeros((size, size, size, 3), dtype=np.float32)
        
        for b in range(size):
            for g in range(size):
                for r in range(size):
                    r_norm = r / (size - 1)
                    g_norm = g / (size - 1)
                    b_norm = b / (size - 1)
                    
                    # Dramatic: high contrast, crushed blacks, lifted whites
                    
                    # Apply strong contrast curve
                    r_out = self._apply_contrast_curve(r_norm, 1.4)
                    g_out = self._apply_contrast_curve(g_norm, 1.4)
                    b_out = self._apply_contrast_curve(b_norm, 1.4)
                    
                    # Crush blacks
                    r_out = np.power(r_out, 0.8)
                    g_out = np.power(g_out, 0.8)
                    b_out = np.power(b_out, 0.8)
                    
                    # Boost saturation
                    luminance = 0.299 * r_out + 0.587 * g_out + 0.114 * b_out
                    r_out = r_out * 1.15 + luminance * -0.15
                    g_out = g_out * 1.15 + luminance * -0.15
                    b_out = b_out * 1.15 + luminance * -0.15
                    
                    lut[b, g, r, 0] = np.clip(r_out, 0, 1)
                    lut[b, g, r, 1] = np.clip(g_out, 0, 1)
                    lut[b, g, r, 2] = np.clip(b_out, 0, 1)
        
        return lut
    
    def _generate_warm_natural_lut(self, size: int = 32) -> np.ndarray:
        """Generate a warm natural LUT."""
        lut = np.zeros((size, size, size, 3), dtype=np.float32)
        
        for b in range(size):
            for g in range(size):
                for r in range(size):
                    r_norm = r / (size - 1)
                    g_norm = g / (size - 1)
                    b_norm = b / (size - 1)
                    
                    # Warm natural: slight warm bias, natural contrast
                    
                    # Add warm tone
                    r_out = r_norm * 1.08
                    g_out = g_norm * 1.02
                    b_out = b_norm * 0.96
                    
                    # Gentle contrast adjustment
                    r_out = self._apply_s_curve(r_out, 0.95)
                    g_out = self._apply_s_curve(g_out, 0.95)
                    b_out = self._apply_s_curve(b_out, 0.95)
                    
                    # Slight brightness lift
                    r_out *= 1.02
                    g_out *= 1.02
                    b_out *= 1.02
                    
                    lut[b, g, r, 0] = np.clip(r_out, 0, 1)
                    lut[b, g, r, 1] = np.clip(g_out, 0, 1)
                    lut[b, g, r, 2] = np.clip(b_out, 0, 1)
        
        return lut
    
    def _apply_contrast_curve(self, value: float, contrast: float) -> float:
        """Apply contrast curve to a value."""
        return np.power(value, 1.0 / contrast)
    
    def _apply_s_curve(self, value: float, strength: float) -> float:
        """Apply S-curve contrast adjustment."""
        if strength > 1.0:
            return np.power(value, 1.0 / strength)
        else:
            return 0.5 + (value - 0.5) * strength
    
    def _load_lut_metadata(self):
        """Load LUT metadata from database."""
        metadata_file = Path(self.lut_database_path) / "lut_metadata.json"
        
        if metadata_file.exists():
            try:
                with open(metadata_file, 'r') as f:
                    metadata_dict = json.load(f)
                
                for lut_id, metadata_data in metadata_dict.items():
                    metadata = LUTMetadata(**metadata_data)
                    self.lut_metadata_db[lut_id] = metadata
                
                logger.info(f"Loaded {len(self.lut_metadata_db)} LUT metadata entries")
                
            except Exception as e:
                logger.error(f"Error loading LUT metadata: {e}")
    
    def _save_lut_metadata(self):
        """Save LUT metadata to database."""
        metadata_file = Path(self.lut_database_path) / "lut_metadata.json"
        
        try:
            metadata_dict = {}
            for lut_id, metadata in self.lut_metadata_db.items():
                # Convert dataclass to dict
                metadata_dict[lut_id] = {
                    'name': metadata.name,
                    'category': metadata.category.value,
                    'description': metadata.description,
                    'author': metadata.author,
                    'created_date': metadata.created_date,
                    'file_path': metadata.file_path,
                    'format': metadata.format.value,
                    'lut_size': metadata.lut_size,
                    'input_colorspace': metadata.input_colorspace,
                    'output_colorspace': metadata.output_colorspace,
                    'color_temperature_shift': metadata.color_temperature_shift,
                    'saturation_factor': metadata.saturation_factor,
                    'contrast_factor': metadata.contrast_factor,
                    'brightness_factor': metadata.brightness_factor,
                    'mood_tags': metadata.mood_tags,
                    'energy_level': metadata.energy_level,
                    'warmth_level': metadata.warmth_level,
                    'dramatic_level': metadata.dramatic_level,
                    'usage_count': metadata.usage_count,
                    'average_rating': metadata.average_rating,
                    'trending_score': metadata.trending_score
                }
            
            with open(metadata_file, 'w') as f:
                json.dump(metadata_dict, f, indent=2)
                
        except Exception as e:
            logger.error(f"Error saving LUT metadata: {e}")
    
    def recommend_lut_for_content(self, frames: List[np.ndarray],
                                content_type: Optional[str] = None,
                                mood_preference: Optional[str] = None,
                                platform: Optional[str] = None) -> LUTRecommendation:
        """
        Recommend the best LUT for given content.
        
        Args:
            frames: Video frames to analyze
            content_type: Type of content (optional)
            mood_preference: Preferred mood (optional)
            platform: Target platform (optional)
            
        Returns:
            LUT recommendation with confidence score
        """
        try:
            # Analyze content characteristics
            content_analysis = self.content_analyzer.analyze_content(frames)
            
            # Get trending LUTs for platform
            trending_luts = self.trending_tracker.get_trending_luts(platform)
            
            # Generate recommendations
            recommendations = self.lut_recommender.recommend_luts(
                content_analysis=content_analysis,
                available_luts=self.lut_metadata_db,
                trending_luts=trending_luts,
                mood_preference=mood_preference,
                platform=platform
            )
            
            if recommendations:
                return recommendations[0]  # Return top recommendation
            else:
                # Fallback to default LUT
                fallback_lut = self.lut_metadata_db.get("modern_clean")
                if fallback_lut:
                    return LUTRecommendation(
                        lut_metadata=fallback_lut,
                        confidence=0.5,
                        matching_factors=["fallback"],
                        expected_improvement=0.3
                    )
            
        except Exception as e:
            logger.error(f"Error recommending LUT: {e}")
        
        # Return default recommendation if all else fails
        default_lut = list(self.lut_metadata_db.values())[0]
        return LUTRecommendation(
            lut_metadata=default_lut,
            confidence=0.3,
            matching_factors=["default"],
            expected_improvement=0.2
        )
    
    def apply_lut_to_frame(self, frame: np.ndarray, lut_id: str,
                         intensity: float = 1.0) -> LUTApplication:
        """
        Apply a LUT to a frame with specified intensity.
        
        Args:
            frame: Input frame (BGR format)
            lut_id: ID of LUT to apply
            intensity: Application intensity (0-1)
            
        Returns:
            LUT application result
        """
        if lut_id not in self.lut_metadata_db:
            raise ValueError(f"LUT {lut_id} not found in database")
        
        if lut_id not in self.lut_data_cache:
            # Load LUT data if not cached
            self._load_lut_data(lut_id)
        
        lut_metadata = self.lut_metadata_db[lut_id]
        lut_data = self.lut_data_cache[lut_id]
        
        import time
        start_time = time.time()
        
        # Apply LUT transformation
        original_frame = frame.copy()
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Apply LUT with trilinear interpolation
        lut_applied = self._apply_lut_transformation(rgb_frame, lut_data)
        
        # Blend with original based on intensity
        if intensity < 1.0:
            lut_applied = rgb_frame * (1.0 - intensity) + lut_applied * intensity
        
        # Convert back to BGR
        lut_applied_bgr = cv2.cvtColor(lut_applied.astype(np.uint8), cv2.COLOR_RGB2BGR)
        
        application_time = (time.time() - start_time) * 1000
        
        # Analyze color shift
        color_shift = self._analyze_color_shift(rgb_frame, lut_applied)
        
        # Calculate quality metrics
        quality_metrics = self._calculate_quality_metrics(rgb_frame, lut_applied)
        
        # Update usage statistics
        lut_metadata.usage_count += 1
        
        return LUTApplication(
            original_frame=original_frame,
            lut_applied_frame=lut_applied_bgr,
            lut_used=lut_metadata,
            intensity=intensity,
            application_time_ms=application_time,
            color_shift_analysis=color_shift,
            quality_metrics=quality_metrics
        )
    
    def _load_lut_data(self, lut_id: str):
        """Load LUT data into cache."""
        metadata = self.lut_metadata_db[lut_id]
        
        if metadata.format == LUTFormat.INTERNAL:
            # LUT is already in cache or needs to be generated
            if lut_id not in self.lut_data_cache:
                logger.warning(f"Internal LUT {lut_id} not found in cache")
                return
        elif metadata.file_path:
            # Load from file
            try:
                if metadata.format == LUTFormat.CUBE:
                    lut_data = self._load_cube_lut(metadata.file_path)
                elif metadata.format == LUTFormat.LUT3D:
                    lut_data = self._load_3dl_lut(metadata.file_path)
                else:
                    logger.error(f"Unsupported LUT format: {metadata.format}")
                    return
                
                self.lut_data_cache[lut_id] = lut_data
                
            except Exception as e:
                logger.error(f"Error loading LUT {lut_id}: {e}")
    
    def _load_cube_lut(self, file_path: str) -> np.ndarray:
        """Load a .cube LUT file."""
        # Simplified .cube file parser
        # In production, would use a proper LUT parsing library
        with open(file_path, 'r') as f:
            lines = f.readlines()
        
        # Parse LUT size
        lut_size = 32  # Default
        for line in lines:
            if line.startswith('LUT_3D_SIZE'):
                lut_size = int(line.split()[1])
                break
        
        # Parse LUT data
        lut_data = np.zeros((lut_size, lut_size, lut_size, 3), dtype=np.float32)
        data_lines = [line.strip() for line in lines if line.strip() and not line.startswith('#') and not line.startswith('TITLE') and not line.startswith('LUT_3D_SIZE')]
        
        idx = 0
        for b in range(lut_size):
            for g in range(lut_size):
                for r in range(lut_size):
                    if idx < len(data_lines):
                        values = data_lines[idx].split()
                        if len(values) >= 3:
                            lut_data[b, g, r, 0] = float(values[0])
                            lut_data[b, g, r, 1] = float(values[1])
                            lut_data[b, g, r, 2] = float(values[2])
                        idx += 1
        
        return lut_data
    
    def _load_3dl_lut(self, file_path: str) -> np.ndarray:
        """Load a .3dl LUT file."""
        # Simplified .3dl file parser
        with open(file_path, 'r') as f:
            lines = f.readlines()
        
        lut_size = 32  # Default for .3dl
        lut_data = np.zeros((lut_size, lut_size, lut_size, 3), dtype=np.float32)
        
        # Parse data lines
        data_lines = [line.strip() for line in lines if line.strip() and not line.startswith('#')]
        
        idx = 0
        for line in data_lines:
            values = line.split()
            if len(values) >= 3:
                b = idx // (lut_size * lut_size)
                g = (idx % (lut_size * lut_size)) // lut_size
                r = idx % lut_size
                
                if b < lut_size and g < lut_size and r < lut_size:
                    lut_data[b, g, r, 0] = int(values[0]) / 4095.0  # Normalize from 12-bit
                    lut_data[b, g, r, 1] = int(values[1]) / 4095.0
                    lut_data[b, g, r, 2] = int(values[2]) / 4095.0
                
                idx += 1
        
        return lut_data
    
    def _apply_lut_transformation(self, rgb_frame: np.ndarray, lut_data: np.ndarray) -> np.ndarray:
        """Apply LUT transformation with trilinear interpolation."""
        height, width, channels = rgb_frame.shape
        lut_size = lut_data.shape[0]
        
        # Normalize RGB values to LUT coordinate space
        rgb_normalized = rgb_frame.astype(np.float32) / 255.0
        rgb_coords = rgb_normalized * (lut_size - 1)
        
        # Get integer and fractional parts
        coords_int = np.floor(rgb_coords).astype(np.int32)
        coords_frac = rgb_coords - coords_int
        
        # Clamp coordinates
        coords_int = np.clip(coords_int, 0, lut_size - 2)
        
        # Perform trilinear interpolation
        result = np.zeros_like(rgb_frame, dtype=np.float32)
        
        for i in range(height):
            for j in range(width):
                r_int, g_int, b_int = coords_int[i, j]
                r_frac, g_frac, b_frac = coords_frac[i, j]
                
                # Get 8 corner values for trilinear interpolation
                c000 = lut_data[b_int, g_int, r_int]
                c001 = lut_data[b_int, g_int, r_int + 1]
                c010 = lut_data[b_int, g_int + 1, r_int]
                c011 = lut_data[b_int, g_int + 1, r_int + 1]
                c100 = lut_data[b_int + 1, g_int, r_int]
                c101 = lut_data[b_int + 1, g_int, r_int + 1]
                c110 = lut_data[b_int + 1, g_int + 1, r_int]
                c111 = lut_data[b_int + 1, g_int + 1, r_int + 1]
                
                # Trilinear interpolation
                c00 = c000 * (1 - r_frac) + c001 * r_frac
                c01 = c010 * (1 - r_frac) + c011 * r_frac
                c10 = c100 * (1 - r_frac) + c101 * r_frac
                c11 = c110 * (1 - r_frac) + c111 * r_frac
                
                c0 = c00 * (1 - g_frac) + c01 * g_frac
                c1 = c10 * (1 - g_frac) + c11 * g_frac
                
                result[i, j] = c0 * (1 - b_frac) + c1 * b_frac
        
        # Convert back to 0-255 range
        return np.clip(result * 255.0, 0, 255)
    
    def _analyze_color_shift(self, original: np.ndarray, processed: np.ndarray) -> Dict[str, float]:
        """Analyze color shift between original and LUT-processed frames."""
        orig_mean = np.mean(original, axis=(0, 1))
        proc_mean = np.mean(processed, axis=(0, 1))
        
        color_shift = {
            'red_shift': float(proc_mean[0] - orig_mean[0]),
            'green_shift': float(proc_mean[1] - orig_mean[1]),
            'blue_shift': float(proc_mean[2] - orig_mean[2]),
            'total_shift': float(np.linalg.norm(proc_mean - orig_mean))
        }
        
        return color_shift
    
    def _calculate_quality_metrics(self, original: np.ndarray, processed: np.ndarray) -> Dict[str, float]:
        """Calculate quality metrics for LUT application."""
        # Convert to grayscale for some metrics
        orig_gray = cv2.cvtColor(original.astype(np.uint8), cv2.COLOR_RGB2GRAY)
        proc_gray = cv2.cvtColor(processed.astype(np.uint8), cv2.COLOR_RGB2GRAY)
        
        # Calculate contrast
        orig_contrast = np.std(orig_gray)
        proc_contrast = np.std(proc_gray)
        
        # Calculate saturation
        orig_hsv = cv2.cvtColor(original.astype(np.uint8), cv2.COLOR_RGB2HSV)
        proc_hsv = cv2.cvtColor(processed.astype(np.uint8), cv2.COLOR_RGB2HSV)
        
        orig_saturation = np.mean(orig_hsv[:, :, 1])
        proc_saturation = np.mean(proc_hsv[:, :, 1])
        
        metrics = {
            'contrast_change': float(proc_contrast / max(orig_contrast, 1) - 1),
            'saturation_change': float(proc_saturation / max(orig_saturation, 1) - 1),
            'brightness_change': float(np.mean(proc_gray) / max(np.mean(orig_gray), 1) - 1)
        }
        
        return metrics
    
    def get_trending_luts(self, platform: Optional[str] = None, limit: int = 10) -> List[LUTMetadata]:
        """Get trending LUTs for a platform."""
        return self.trending_tracker.get_trending_luts(platform, limit)
    
    def rate_lut_application(self, lut_id: str, rating: float, feedback: Optional[str] = None):
        """Rate a LUT application for learning purposes."""
        if lut_id in self.lut_metadata_db:
            metadata = self.lut_metadata_db[lut_id]
            
            # Update average rating
            total_ratings = metadata.usage_count
            current_total = metadata.average_rating * (total_ratings - 1)
            new_average = (current_total + rating) / total_ratings
            metadata.average_rating = new_average
            
            # Learn from usage
            self.usage_learner.record_usage(lut_id, rating, feedback)
            
            # Save updated metadata
            self._save_lut_metadata()


class ContentLUTMatcher:
    """Matches content characteristics to appropriate LUTs."""
    
    def analyze_content(self, frames: List[np.ndarray]) -> Dict[str, Any]:
        """Analyze content characteristics for LUT matching."""
        if not frames:
            return {}
        
        analysis = {}
        
        # Analyze color characteristics
        color_analysis = self._analyze_colors(frames)
        analysis['color_characteristics'] = color_analysis
        
        # Analyze brightness and contrast
        luminance_analysis = self._analyze_luminance(frames)
        analysis['luminance_characteristics'] = luminance_analysis
        
        # Analyze scene type
        scene_analysis = self._analyze_scene_type(frames)
        analysis['scene_characteristics'] = scene_analysis
        
        return analysis
    
    def _analyze_colors(self, frames: List[np.ndarray]) -> Dict[str, float]:
        """Analyze color characteristics of frames."""
        all_colors = []
        
        for frame in frames[:5]:  # Analyze first 5 frames
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            colors = rgb_frame.reshape(-1, 3)
            all_colors.append(colors)
        
        all_colors = np.vstack(all_colors)
        
        # Calculate color statistics
        mean_colors = np.mean(all_colors, axis=0)
        
        # Analyze temperature (R/B ratio)
        temperature_ratio = mean_colors[0] / max(mean_colors[2], 1)
        
        # Analyze saturation
        hsv = cv2.cvtColor(all_colors.reshape(1, -1, 3).astype(np.uint8), cv2.COLOR_RGB2HSV)
        saturation = np.mean(hsv[:, :, 1]) / 255.0
        
        return {
            'temperature_ratio': float(temperature_ratio),
            'saturation_level': float(saturation),
            'brightness_level': float(np.mean(mean_colors) / 255.0)
        }
    
    def _analyze_luminance(self, frames: List[np.ndarray]) -> Dict[str, float]:
        """Analyze luminance characteristics."""
        luminance_stats = []
        
        for frame in frames[:5]:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            luminance_stats.append({
                'mean': np.mean(gray),
                'std': np.std(gray),
                'min': np.min(gray),
                'max': np.max(gray)
            })
        
        # Average across frames
        avg_stats = {}
        for key in luminance_stats[0].keys():
            avg_stats[key] = np.mean([stats[key] for stats in luminance_stats])
        
        return {
            'brightness': float(avg_stats['mean'] / 255.0),
            'contrast': float(avg_stats['std'] / 127.5),
            'dynamic_range': float((avg_stats['max'] - avg_stats['min']) / 255.0)
        }
    
    def _analyze_scene_type(self, frames: List[np.ndarray]) -> Dict[str, float]:
        """Analyze scene type characteristics."""
        # Simplified scene analysis
        scene_scores = {
            'indoor': 0.5,
            'outdoor': 0.5,
            'portrait': 0.5,
            'landscape': 0.5,
            'low_light': 0.5,
            'high_key': 0.5
        }
        
        for frame in frames[:3]:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            brightness = np.mean(gray) / 255.0
            
            # Low light detection
            if brightness < 0.3:
                scene_scores['low_light'] += 0.2
            
            # High key detection
            if brightness > 0.8:
                scene_scores['high_key'] += 0.2
        
        # Normalize scores
        for key in scene_scores:
            scene_scores[key] = min(scene_scores[key], 1.0)
        
        return scene_scores


class LUTTrendingTracker:
    """Tracks trending LUTs and their popularity."""
    
    def __init__(self):
        self.trending_data = {}
        self.platform_preferences = {
            'tiktok': [LUTCategory.DRAMATIC, LUTCategory.VIBRANT, LUTCategory.HIGH_CONTRAST],
            'instagram': [LUTCategory.VINTAGE, LUTCategory.WARM, LUTCategory.MODERN],
            'youtube': [LUTCategory.CINEMATIC, LUTCategory.NATURAL, LUTCategory.MODERN]
        }
    
    def get_trending_luts(self, platform: Optional[str] = None, limit: int = 10) -> List[str]:
        """Get trending LUT IDs for a platform."""
        # Simplified trending logic
        if platform and platform.lower() in self.platform_preferences:
            preferred_categories = self.platform_preferences[platform.lower()]
            return [f"{cat.value}_standard" for cat in preferred_categories][:limit]
        
        return ["modern_clean", "cinematic_standard", "warm_natural"][:limit]


class LUTRecommender:
    """Recommends LUTs based on content analysis and preferences."""
    
    def recommend_luts(self, content_analysis: Dict[str, Any],
                      available_luts: Dict[str, LUTMetadata],
                      trending_luts: List[str],
                      mood_preference: Optional[str] = None,
                      platform: Optional[str] = None,
                      top_k: int = 5) -> List[LUTRecommendation]:
        """Generate LUT recommendations based on analysis."""
        recommendations = []
        
        for lut_id, metadata in available_luts.items():
            score = self._calculate_lut_score(
                content_analysis, metadata, trending_luts, 
                mood_preference, platform
            )
            
            if score > 0.3:  # Minimum threshold
                matching_factors = self._get_matching_factors(
                    content_analysis, metadata, mood_preference
                )
                
                recommendation = LUTRecommendation(
                    lut_metadata=metadata,
                    confidence=score,
                    matching_factors=matching_factors,
                    expected_improvement=score * 0.5  # Simplified
                )
                
                recommendations.append(recommendation)
        
        # Sort by score
        recommendations.sort(key=lambda x: x.confidence, reverse=True)
        
        return recommendations[:top_k]
    
    def _calculate_lut_score(self, content_analysis: Dict[str, Any], 
                           metadata: LUTMetadata,
                           trending_luts: List[str],
                           mood_preference: Optional[str],
                           platform: Optional[str]) -> float:
        """Calculate compatibility score for a LUT."""
        score = 0.5  # Base score
        
        # Color characteristics matching
        if 'color_characteristics' in content_analysis:
            color_chars = content_analysis['color_characteristics']
            
            # Temperature matching
            temp_ratio = color_chars.get('temperature_ratio', 1.0)
            temp_shift = metadata.color_temperature_shift
            
            if (temp_ratio > 1.1 and temp_shift > 0) or (temp_ratio < 0.9 and temp_shift < 0):
                score += 0.2
            
            # Saturation matching
            saturation = color_chars.get('saturation_level', 0.5)
            if (saturation > 0.6 and metadata.saturation_factor > 1.0) or \
               (saturation < 0.4 and metadata.saturation_factor < 1.0):
                score += 0.15
        
        # Mood preference matching
        if mood_preference and mood_preference.lower() in [tag.lower() for tag in metadata.mood_tags]:
            score += 0.3
        
        # Trending bonus
        if metadata.name.lower().replace(' ', '_') in trending_luts:
            score += 0.1
        
        # Usage popularity bonus
        if metadata.usage_count > 10:
            score += min(0.1, metadata.usage_count / 1000.0)
        
        # Rating bonus
        if metadata.average_rating > 3.5:
            score += (metadata.average_rating - 3.5) / 2.0 * 0.1
        
        return min(score, 1.0)
    
    def _get_matching_factors(self, content_analysis: Dict[str, Any],
                            metadata: LUTMetadata,
                            mood_preference: Optional[str]) -> List[str]:
        """Get list of factors that make this LUT a good match."""
        factors = []
        
        if mood_preference and mood_preference.lower() in [tag.lower() for tag in metadata.mood_tags]:
            factors.append("mood_match")
        
        if metadata.usage_count > 50:
            factors.append("popular_choice")
        
        if metadata.average_rating > 4.0:
            factors.append("highly_rated")
        
        factors.append(f"category_{metadata.category.value}")
        
        return factors


class LUTUsageLearner:
    """Learns from LUT usage patterns to improve recommendations."""
    
    def __init__(self):
        self.usage_history = []
    
    def record_usage(self, lut_id: str, rating: float, feedback: Optional[str] = None):
        """Record LUT usage for learning."""
        usage_record = {
            'lut_id': lut_id,
            'rating': rating,
            'feedback': feedback,
            'timestamp': np.datetime64('now')
        }
        
        self.usage_history.append(usage_record)
        
        # Keep only recent history (last 1000 records)
        if len(self.usage_history) > 1000:
            self.usage_history = self.usage_history[-1000:]