"""
Mood-Based Color Grading System
===============================

Advanced emotional impact optimization through color psychology:
- Mood detection and analysis
- Psychological color theory application
- Emotional response prediction
- Mood-specific LUT generation
- Context-aware color adjustments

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
import colorsys
import math

# Color science for advanced color theory
try:
    import colour
    COLOUR_SCIENCE_AVAILABLE = True
except ImportError:
    COLOUR_SCIENCE_AVAILABLE = False

from .color_grading_engine import (
    ColorAnalysis, ColorCorrection, MoodType, ColorGradingStyle,
    ProfessionalColorCorrector
)

logger = logging.getLogger(__name__)


class EmotionalIntent(Enum):
    """Specific emotional intents for content."""
    INSPIRE = "inspire"
    MOTIVATE = "motivate"
    RELAX = "relax"
    EXCITE = "excite"
    COMFORT = "comfort"
    INTRIGUE = "intrigue"
    EMPOWER = "empower"
    NOSTALGIC = "nostalgic"
    LUXURY = "luxury"
    TRUSTWORTHY = "trustworthy"


class ColorPsychology(Enum):
    """Color psychology associations."""
    RED = {"emotions": ["passion", "energy", "urgency", "power"], "arousal": 0.9, "valence": 0.7}
    ORANGE = {"emotions": ["warmth", "enthusiasm", "creativity"], "arousal": 0.8, "valence": 0.8}
    YELLOW = {"emotions": ["happiness", "optimism", "attention"], "arousal": 0.7, "valence": 0.9}
    GREEN = {"emotions": ["nature", "growth", "harmony", "trust"], "arousal": 0.4, "valence": 0.6}
    BLUE = {"emotions": ["calm", "trust", "professional", "cool"], "arousal": 0.3, "valence": 0.5}
    PURPLE = {"emotions": ["luxury", "mystery", "creativity"], "arousal": 0.5, "valence": 0.6}
    PINK = {"emotions": ["love", "feminine", "playful"], "arousal": 0.6, "valence": 0.8}
    BROWN = {"emotions": ["earthiness", "stability", "comfort"], "arousal": 0.2, "valence": 0.4}
    BLACK = {"emotions": ["sophistication", "mystery", "power"], "arousal": 0.4, "valence": 0.3}
    WHITE = {"emotions": ["purity", "cleanliness", "simplicity"], "arousal": 0.1, "valence": 0.7}


@dataclass
class MoodProfile:
    """Comprehensive mood profile for color grading."""
    primary_mood: MoodType
    secondary_moods: List[MoodType]
    emotional_intent: EmotionalIntent
    target_audience: str
    content_context: str
    
    # Color palette
    dominant_hues: List[Tuple[int, float]]  # (hue, weight)
    saturation_range: Tuple[float, float]
    brightness_range: Tuple[float, float]
    contrast_level: float
    
    # Advanced parameters
    color_temperature: float  # Kelvin
    tint_bias: float  # Magenta/Green
    shadow_color: Tuple[int, int, int]  # RGB
    highlight_color: Tuple[int, int, int]  # RGB
    
    # Psychological parameters
    arousal_target: float  # 0=calm, 1=exciting
    valence_target: float  # 0=negative, 1=positive
    attention_focus: str  # "center", "edges", "distributed"
    
    # Technical specifications
    gamma_curve: float
    lift_gain_gamma: Tuple[float, float, float]
    saturation_curve: List[Tuple[float, float]]  # (input, output) points
    
    confidence_score: float


@dataclass
class MoodGradingResult:
    """Result of mood-based color grading."""
    original_mood_analysis: Dict[MoodType, float]
    target_mood_profile: MoodProfile
    applied_adjustments: List[ColorCorrection]
    achieved_mood_scores: Dict[MoodType, float]
    
    # Effectiveness metrics
    mood_transformation_success: float
    emotional_impact_increase: float
    audience_appeal_score: float
    
    # Quality metrics
    color_harmony_score: float
    naturalness_preservation: float
    technical_quality_score: float
    
    processing_time: float
    confidence_score: float


class MoodAnalyzer:
    """Advanced mood analysis and detection system."""
    
    def __init__(self):
        # Load color psychology database
        self.color_psychology = self._initialize_color_psychology()
        
        # Mood detection models
        self.mood_weights = self._initialize_mood_weights()
        
        # Context understanding
        self.context_keywords = self._load_context_keywords()
        
        logger.info("MoodAnalyzer initialized with psychology database")
    
    def _initialize_color_psychology(self) -> Dict[str, Dict[str, Any]]:
        """Initialize comprehensive color psychology database."""
        return {
            "red": {
                "emotions": ["passion", "energy", "urgency", "power", "love", "anger"],
                "arousal": 0.9,
                "valence": 0.6,
                "attention": 0.95,
                "warmth": 0.9,
                "contexts": ["romance", "sports", "action", "emergency", "celebration"]
            },
            "orange": {
                "emotions": ["warmth", "enthusiasm", "creativity", "adventure", "confidence"],
                "arousal": 0.8,
                "valence": 0.8,
                "attention": 0.8,
                "warmth": 0.85,
                "contexts": ["autumn", "food", "creativity", "adventure", "social"]
            },
            "yellow": {
                "emotions": ["happiness", "optimism", "attention", "energy", "intellect"],
                "arousal": 0.7,
                "valence": 0.9,
                "attention": 0.9,
                "warmth": 0.7,
                "contexts": ["summer", "children", "learning", "warning", "positivity"]
            },
            "green": {
                "emotions": ["nature", "growth", "harmony", "trust", "balance", "health"],
                "arousal": 0.4,
                "valence": 0.6,
                "attention": 0.5,
                "warmth": 0.3,
                "contexts": ["nature", "health", "money", "sustainability", "calm"]
            },
            "blue": {
                "emotions": ["calm", "trust", "professional", "cool", "stability", "sadness"],
                "arousal": 0.3,
                "valence": 0.5,
                "attention": 0.4,
                "warmth": 0.1,
                "contexts": ["business", "technology", "water", "sky", "corporate"]
            },
            "purple": {
                "emotions": ["luxury", "mystery", "creativity", "spirituality", "royalty"],
                "arousal": 0.5,
                "valence": 0.6,
                "attention": 0.7,
                "warmth": 0.4,
                "contexts": ["luxury", "beauty", "creativity", "mystery", "premium"]
            },
            "pink": {
                "emotions": ["love", "feminine", "playful", "sweet", "innocent"],
                "arousal": 0.6,
                "valence": 0.8,
                "attention": 0.6,
                "warmth": 0.7,
                "contexts": ["romance", "beauty", "children", "playful", "soft"]
            },
            "cyan": {
                "emotions": ["fresh", "cool", "modern", "clean", "digital"],
                "arousal": 0.4,
                "valence": 0.7,
                "attention": 0.6,
                "warmth": 0.2,
                "contexts": ["technology", "modern", "fresh", "clean", "digital"]
            },
            "brown": {
                "emotions": ["earthiness", "stability", "comfort", "natural", "reliable"],
                "arousal": 0.2,
                "valence": 0.4,
                "attention": 0.3,
                "warmth": 0.6,
                "contexts": ["nature", "comfort", "rustic", "traditional", "stability"]
            },
            "black": {
                "emotions": ["sophistication", "mystery", "power", "elegance", "dramatic"],
                "arousal": 0.4,
                "valence": 0.3,
                "attention": 0.8,
                "warmth": 0.0,
                "contexts": ["luxury", "formal", "dramatic", "mystery", "power"]
            },
            "white": {
                "emotions": ["purity", "cleanliness", "simplicity", "peace", "sterile"],
                "arousal": 0.1,
                "valence": 0.7,
                "attention": 0.3,
                "warmth": 0.5,
                "contexts": ["medical", "minimal", "clean", "peace", "simple"]
            },
            "grey": {
                "emotions": ["neutral", "professional", "sophisticated", "balanced"],
                "arousal": 0.2,
                "valence": 0.5,
                "attention": 0.2,
                "warmth": 0.5,
                "contexts": ["business", "modern", "neutral", "balanced", "subtle"]
            }
        }
    
    def _initialize_mood_weights(self) -> Dict[MoodType, Dict[str, float]]:
        """Initialize mood detection weights for different color properties."""
        return {
            MoodType.HAPPY: {
                "brightness": 0.3,
                "saturation": 0.25,
                "warmth": 0.2,
                "contrast": 0.1,
                "yellow_presence": 0.15
            },
            MoodType.SAD: {
                "brightness": -0.4,
                "saturation": -0.2,
                "blue_presence": 0.2,
                "contrast": -0.1,
                "warmth": -0.1
            },
            MoodType.ENERGETIC: {
                "saturation": 0.3,
                "contrast": 0.25,
                "red_presence": 0.2,
                "brightness": 0.15,
                "orange_presence": 0.1
            },
            MoodType.CALM: {
                "saturation": -0.2,
                "contrast": -0.15,
                "blue_presence": 0.25,
                "green_presence": 0.2,
                "brightness": 0.1
            },
            MoodType.ROMANTIC: {
                "warmth": 0.3,
                "pink_presence": 0.25,
                "red_presence": 0.2,
                "softness": 0.15,
                "purple_presence": 0.1
            },
            MoodType.MYSTERIOUS: {
                "brightness": -0.3,
                "contrast": 0.2,
                "purple_presence": 0.25,
                "black_presence": 0.15,
                "saturation": -0.1
            },
            MoodType.PROFESSIONAL: {
                "blue_presence": 0.3,
                "grey_presence": 0.2,
                "saturation": -0.15,
                "contrast": 0.15,
                "balance": 0.2
            },
            MoodType.PLAYFUL: {
                "saturation": 0.25,
                "brightness": 0.2,
                "rainbow_diversity": 0.2,
                "yellow_presence": 0.15,
                "pink_presence": 0.1
            },
            MoodType.DRAMATIC: {
                "contrast": 0.4,
                "brightness": -0.2,
                "red_presence": 0.2,
                "black_presence": 0.15,
                "saturation": 0.05
            },
            MoodType.NOSTALGIC: {
                "warmth": 0.25,
                "saturation": -0.2,
                "vintage_tones": 0.3,
                "softness": 0.2,
                "brown_presence": 0.05
            }
        }
    
    def _load_context_keywords(self) -> Dict[str, List[str]]:
        """Load context keywords for mood analysis."""
        return {
            "romantic": ["love", "date", "wedding", "valentine", "couple", "intimate"],
            "energetic": ["workout", "dance", "party", "sports", "active", "dynamic"],
            "professional": ["business", "corporate", "meeting", "work", "office", "formal"],
            "playful": ["fun", "kids", "game", "playful", "creative", "colorful"],
            "mysterious": ["mystery", "dark", "noir", "thriller", "suspense", "hidden"],
            "calm": ["meditation", "peaceful", "serene", "quiet", "relaxing", "zen"],
            "nostalgic": ["vintage", "retro", "memories", "old", "classic", "throwback"],
            "dramatic": ["intense", "powerful", "bold", "striking", "dramatic", "impact"]
        }
    
    def analyze_mood_from_image(self, image: np.ndarray, 
                              context: Optional[str] = None) -> Dict[MoodType, float]:
        """Analyze mood from image color properties."""
        
        # Extract color features
        features = self._extract_mood_features(image)
        
        # Calculate mood scores
        mood_scores = {}
        
        for mood, weights in self.mood_weights.items():
            score = 0.0
            
            # Apply weighted features
            for feature_name, weight in weights.items():
                if feature_name in features:
                    score += features[feature_name] * weight
            
            # Normalize and clamp score
            mood_scores[mood] = max(0.0, min(1.0, score + 0.5))
        
        # Apply context boost if provided
        if context:
            mood_scores = self._apply_context_boost(mood_scores, context)
        
        return mood_scores
    
    def _extract_mood_features(self, image: np.ndarray) -> Dict[str, float]:
        """Extract color features relevant for mood analysis."""
        features = {}
        
        # Basic color properties
        hsv = cv2.cvtColor(image, cv2.COLOR_RGB2HSV)
        lab = cv2.cvtColor(image, cv2.COLOR_RGB2LAB)
        
        # Brightness (from LAB L channel)
        features["brightness"] = float(np.mean(lab[:, :, 0]) / 255.0)
        
        # Saturation
        features["saturation"] = float(np.mean(hsv[:, :, 1]) / 255.0)
        
        # Contrast
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
        features["contrast"] = float(np.std(gray) / 128.0)
        
        # Color temperature (warmth)
        r_avg = np.mean(image[:, :, 0])
        b_avg = np.mean(image[:, :, 2])
        features["warmth"] = float((r_avg - b_avg) / 255.0 + 0.5)
        
        # Color presence analysis
        features.update(self._analyze_color_presence(image, hsv))
        
        # Advanced features
        features["balance"] = self._calculate_color_balance(image)
        features["softness"] = self._calculate_softness(image)
        features["rainbow_diversity"] = self._calculate_color_diversity(hsv)
        features["vintage_tones"] = self._detect_vintage_tones(image)
        
        return features
    
    def _analyze_color_presence(self, image: np.ndarray, hsv: np.ndarray) -> Dict[str, float]:
        """Analyze presence of specific colors in the image."""
        color_presence = {}
        
        # Define hue ranges for major colors
        color_ranges = {
            "red_presence": [(0, 10), (170, 180)],      # Red wraps around
            "orange_presence": [(10, 25)],
            "yellow_presence": [(25, 35)],
            "green_presence": [(35, 85)],
            "cyan_presence": [(85, 100)],
            "blue_presence": [(100, 130)],
            "purple_presence": [(130, 160)],
            "pink_presence": [(160, 170)]
        }
        
        total_pixels = image.shape[0] * image.shape[1]
        
        for color_name, hue_ranges in color_ranges.items():
            color_pixels = 0
            
            for hue_min, hue_max in hue_ranges:
                # Create hue mask
                hue_mask = (hsv[:, :, 0] >= hue_min) & (hsv[:, :, 0] <= hue_max)
                
                # Only count pixels with sufficient saturation
                sat_mask = hsv[:, :, 1] > 50  # Minimum saturation threshold
                
                combined_mask = hue_mask & sat_mask
                color_pixels += np.sum(combined_mask)
            
            color_presence[color_name] = float(color_pixels / total_pixels)
        
        # Special cases
        # Black presence (low value pixels)
        black_mask = hsv[:, :, 2] < 50
        color_presence["black_presence"] = float(np.sum(black_mask) / total_pixels)
        
        # White presence (high value, low saturation)
        white_mask = (hsv[:, :, 2] > 200) & (hsv[:, :, 1] < 50)
        color_presence["white_presence"] = float(np.sum(white_mask) / total_pixels)
        
        # Grey presence (low saturation, medium value)
        grey_mask = (hsv[:, :, 1] < 50) & (hsv[:, :, 2] >= 50) & (hsv[:, :, 2] <= 200)
        color_presence["grey_presence"] = float(np.sum(grey_mask) / total_pixels)
        
        return color_presence
    
    def _calculate_color_balance(self, image: np.ndarray) -> float:
        """Calculate overall color balance (how evenly distributed colors are)."""
        # Convert to HSV and calculate hue distribution
        hsv = cv2.cvtColor(image, cv2.COLOR_RGB2HSV)
        hue_hist = cv2.calcHist([hsv], [0], None, [18], [0, 180])  # 18 bins of 10 degrees each
        
        # Normalize histogram
        hue_hist = hue_hist.flatten() / np.sum(hue_hist)
        
        # Calculate entropy as measure of balance
        entropy = -np.sum(hue_hist * np.log(hue_hist + 1e-10))
        max_entropy = np.log(len(hue_hist))  # Maximum possible entropy
        
        return float(entropy / max_entropy)
    
    def _calculate_softness(self, image: np.ndarray) -> float:
        """Calculate image softness (opposite of sharpness)."""
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
        
        # Calculate gradient magnitude
        grad_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
        grad_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
        gradient_magnitude = np.sqrt(grad_x**2 + grad_y**2)
        
        # Softness is inverse of average gradient
        sharpness = np.mean(gradient_magnitude) / 255.0
        softness = 1.0 - min(1.0, sharpness)
        
        return float(softness)
    
    def _calculate_color_diversity(self, hsv: np.ndarray) -> float:
        """Calculate color diversity (how many different colors are present)."""
        # Create hue histogram with fine bins
        hue_hist = cv2.calcHist([hsv], [0], None, [36], [0, 180])  # 36 bins of 5 degrees
        
        # Count non-empty bins
        non_empty_bins = np.count_nonzero(hue_hist)
        max_bins = len(hue_hist)
        
        diversity = float(non_empty_bins / max_bins)
        
        return diversity
    
    def _detect_vintage_tones(self, image: np.ndarray) -> float:
        """Detect presence of vintage/sepia tones."""
        # Convert to LAB color space
        lab = cv2.cvtColor(image, cv2.COLOR_RGB2LAB)
        
        # Vintage tones typically have:
        # - Shifted colors toward yellow/brown
        # - Reduced contrast
        # - Specific A and B channel characteristics
        
        a_channel = lab[:, :, 1].astype(float) - 128  # Green-Red axis
        b_channel = lab[:, :, 2].astype(float) - 128  # Blue-Yellow axis
        
        # Calculate average color shift
        avg_a = np.mean(a_channel)
        avg_b = np.mean(b_channel)
        
        # Vintage characteristics
        yellow_bias = max(0, avg_b / 50.0)  # Positive B = yellow
        sepia_bias = max(0, (avg_a + avg_b) / 100.0)  # Both positive = sepia
        
        # Combine with low saturation characteristic
        hsv = cv2.cvtColor(image, cv2.COLOR_RGB2HSV)
        low_saturation = 1.0 - (np.mean(hsv[:, :, 1]) / 255.0)
        
        vintage_score = (yellow_bias * 0.4 + sepia_bias * 0.4 + low_saturation * 0.2)
        
        return min(1.0, max(0.0, vintage_score))
    
    def _apply_context_boost(self, mood_scores: Dict[MoodType, float], 
                           context: str) -> Dict[MoodType, float]:
        """Apply context-based boost to mood scores."""
        context_lower = context.lower()
        
        # Context to mood mapping
        context_boosts = {
            "romantic": {MoodType.ROMANTIC: 0.2, MoodType.HAPPY: 0.1},
            "energetic": {MoodType.ENERGETIC: 0.2, MoodType.PLAYFUL: 0.1},
            "professional": {MoodType.PROFESSIONAL: 0.2, MoodType.CALM: 0.1},
            "playful": {MoodType.PLAYFUL: 0.2, MoodType.HAPPY: 0.15},
            "mysterious": {MoodType.MYSTERIOUS: 0.2, MoodType.DRAMATIC: 0.1},
            "calm": {MoodType.CALM: 0.2, MoodType.PROFESSIONAL: 0.1},
            "nostalgic": {MoodType.NOSTALGIC: 0.2, MoodType.ROMANTIC: 0.1},
            "dramatic": {MoodType.DRAMATIC: 0.2, MoodType.MYSTERIOUS: 0.1}
        }
        
        # Apply boosts based on context keywords
        boosted_scores = mood_scores.copy()
        
        for context_key, context_words in self.context_keywords.items():
            if any(word in context_lower for word in context_words):
                if context_key in context_boosts:
                    for mood, boost in context_boosts[context_key].items():
                        boosted_scores[mood] = min(1.0, boosted_scores[mood] + boost)
        
        return boosted_scores


class MoodBasedGrader:
    """Advanced mood-based color grading system."""
    
    def __init__(self):
        self.mood_analyzer = MoodAnalyzer()
        self.color_corrector = ProfessionalColorCorrector()
        
        # Load mood profiles database
        self.mood_profiles = self._initialize_mood_profiles()
        
        # LUT generation system
        self.lut_generator = MoodLUTGenerator()
        
        logger.info("MoodBasedGrader initialized with comprehensive mood profiles")
    
    def _initialize_mood_profiles(self) -> Dict[MoodType, MoodProfile]:
        """Initialize comprehensive mood profiles for grading."""
        profiles = {}
        
        # Happy mood profile
        profiles[MoodType.HAPPY] = MoodProfile(
            primary_mood=MoodType.HAPPY,
            secondary_moods=[MoodType.ENERGETIC, MoodType.PLAYFUL],
            emotional_intent=EmotionalIntent.INSPIRE,
            target_audience="general",
            content_context="positive",
            dominant_hues=[(30, 0.4), (60, 0.3), (0, 0.2), (300, 0.1)],  # Yellow, Orange, Red, Pink
            saturation_range=(0.6, 0.9),
            brightness_range=(0.6, 0.9),
            contrast_level=0.7,
            color_temperature=6000,  # Slightly warm
            tint_bias=0.0,
            shadow_color=(40, 35, 30),
            highlight_color=(255, 250, 245),
            arousal_target=0.7,
            valence_target=0.9,
            attention_focus="distributed",
            gamma_curve=1.1,
            lift_gain_gamma=(0.02, 1.05, 1.1),
            saturation_curve=[(0.0, 0.0), (0.5, 0.6), (1.0, 0.9)],
            confidence_score=0.9
        )
        
        # Sad mood profile
        profiles[MoodType.SAD] = MoodProfile(
            primary_mood=MoodType.SAD,
            secondary_moods=[MoodType.CALM, MoodType.NOSTALGIC],
            emotional_intent=EmotionalIntent.COMFORT,
            target_audience="general",
            content_context="melancholic",
            dominant_hues=[(240, 0.5), (210, 0.3), (0, 0.2)],  # Blue, Cyan, desaturated
            saturation_range=(0.2, 0.5),
            brightness_range=(0.3, 0.6),
            contrast_level=0.4,
            color_temperature=7000,  # Cool
            tint_bias=-0.1,  # Slight green tint
            shadow_color=(25, 30, 35),
            highlight_color=(200, 210, 220),
            arousal_target=0.3,
            valence_target=0.2,
            attention_focus="center",
            gamma_curve=0.9,
            lift_gain_gamma=(-0.02, 0.95, 0.9),
            saturation_curve=[(0.0, 0.0), (0.5, 0.3), (1.0, 0.5)],
            confidence_score=0.8
        )
        
        # Energetic mood profile
        profiles[MoodType.ENERGETIC] = MoodProfile(
            primary_mood=MoodType.ENERGETIC,
            secondary_moods=[MoodType.HAPPY, MoodType.DRAMATIC],
            emotional_intent=EmotionalIntent.EXCITE,
            target_audience="young_adults",
            content_context="dynamic",
            dominant_hues=[(0, 0.4), (30, 0.3), (300, 0.2), (270, 0.1)],  # Red, Orange, Magenta, Purple
            saturation_range=(0.7, 1.0),
            brightness_range=(0.5, 0.8),
            contrast_level=0.9,
            color_temperature=5500,  # Neutral to warm
            tint_bias=0.05,  # Slight magenta
            shadow_color=(20, 15, 25),
            highlight_color=(255, 240, 250),
            arousal_target=0.9,
            valence_target=0.8,
            attention_focus="edges",
            gamma_curve=1.2,
            lift_gain_gamma=(0.0, 1.1, 1.2),
            saturation_curve=[(0.0, 0.0), (0.5, 0.7), (1.0, 1.0)],
            confidence_score=0.85
        )
        
        # Calm mood profile
        profiles[MoodType.CALM] = MoodProfile(
            primary_mood=MoodType.CALM,
            secondary_moods=[MoodType.PROFESSIONAL, MoodType.SAD],
            emotional_intent=EmotionalIntent.RELAX,
            target_audience="adults",
            content_context="peaceful",
            dominant_hues=[(120, 0.4), (240, 0.3), (60, 0.2), (180, 0.1)],  # Green, Blue, muted Yellow, Cyan
            saturation_range=(0.3, 0.6),
            brightness_range=(0.4, 0.7),
            contrast_level=0.5,
            color_temperature=6500,  # Neutral
            tint_bias=0.0,
            shadow_color=(30, 35, 40),
            highlight_color=(240, 245, 250),
            arousal_target=0.3,
            valence_target=0.6,
            attention_focus="center",
            gamma_curve=1.0,
            lift_gain_gamma=(0.01, 1.0, 1.0),
            saturation_curve=[(0.0, 0.0), (0.5, 0.4), (1.0, 0.6)],
            confidence_score=0.9
        )
        
        # Romantic mood profile
        profiles[MoodType.ROMANTIC] = MoodProfile(
            primary_mood=MoodType.ROMANTIC,
            secondary_moods=[MoodType.HAPPY, MoodType.NOSTALGIC],
            emotional_intent=EmotionalIntent.COMFORT,
            target_audience="couples",
            content_context="intimate",
            dominant_hues=[(330, 0.4), (15, 0.3), (300, 0.2), (45, 0.1)],  # Pink, warm Red, Purple, warm Orange
            saturation_range=(0.4, 0.7),
            brightness_range=(0.5, 0.8),
            contrast_level=0.6,
            color_temperature=5000,  # Warm
            tint_bias=0.1,  # Magenta tint
            shadow_color=(40, 30, 35),
            highlight_color=(255, 240, 245),
            arousal_target=0.6,
            valence_target=0.8,
            attention_focus="center",
            gamma_curve=1.05,
            lift_gain_gamma=(0.03, 1.02, 1.05),
            saturation_curve=[(0.0, 0.0), (0.5, 0.5), (1.0, 0.7)],
            confidence_score=0.8
        )
        
        # Add other mood profiles...
        profiles[MoodType.MYSTERIOUS] = MoodProfile(
            primary_mood=MoodType.MYSTERIOUS,
            secondary_moods=[MoodType.DRAMATIC],
            emotional_intent=EmotionalIntent.INTRIGUE,
            target_audience="adults",
            content_context="suspenseful",
            dominant_hues=[(270, 0.4), (240, 0.3), (0, 0.2), (300, 0.1)],  # Purple, Blue, dark Red, Magenta
            saturation_range=(0.3, 0.8),
            brightness_range=(0.2, 0.5),
            contrast_level=0.8,
            color_temperature=7500,  # Cool
            tint_bias=-0.05,
            shadow_color=(10, 15, 25),
            highlight_color=(180, 190, 210),
            arousal_target=0.5,
            valence_target=0.4,
            attention_focus="center",
            gamma_curve=0.85,
            lift_gain_gamma=(-0.05, 0.9, 0.85),
            saturation_curve=[(0.0, 0.0), (0.5, 0.4), (1.0, 0.8)],
            confidence_score=0.75
        )
        
        return profiles
    
    def create_mood_grading(self, image: np.ndarray, 
                          target_mood: MoodType,
                          context: Optional[str] = None,
                          intensity: float = 1.0) -> MoodGradingResult:
        """Create mood-based color grading for an image."""
        
        start_time = datetime.now()
        
        # Analyze current mood
        original_mood_scores = self.mood_analyzer.analyze_mood_from_image(image, context)
        
        # Get target mood profile
        target_profile = self.mood_profiles.get(target_mood)
        if not target_profile:
            raise ValueError(f"No profile found for mood: {target_mood}")
        
        # Generate mood-specific corrections
        corrections = self._generate_mood_corrections(image, target_profile, intensity)
        
        # Apply corrections
        graded_image = image.copy()
        for correction in corrections:
            graded_image = self.color_corrector.apply_correction(graded_image, correction)
        
        # Analyze final mood
        final_mood_scores = self.mood_analyzer.analyze_mood_from_image(graded_image, context)
        
        # Calculate effectiveness metrics
        mood_improvement = final_mood_scores[target_mood] - original_mood_scores[target_mood]
        transformation_success = min(1.0, max(0.0, mood_improvement + 0.5))
        
        # Quality assessment
        color_harmony = self._assess_color_harmony(graded_image)
        naturalness = self._assess_naturalness(image, graded_image)
        technical_quality = self._assess_technical_quality(graded_image)
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return MoodGradingResult(
            original_mood_analysis=original_mood_scores,
            target_mood_profile=target_profile,
            applied_adjustments=corrections,
            achieved_mood_scores=final_mood_scores,
            mood_transformation_success=transformation_success,
            emotional_impact_increase=mood_improvement,
            audience_appeal_score=self._calculate_audience_appeal(final_mood_scores, target_profile),
            color_harmony_score=color_harmony,
            naturalness_preservation=naturalness,
            technical_quality_score=technical_quality,
            processing_time=processing_time,
            confidence_score=min(target_profile.confidence_score, transformation_success)
        )
    
    def _generate_mood_corrections(self, image: np.ndarray, 
                                 mood_profile: MoodProfile,
                                 intensity: float) -> List[ColorCorrection]:
        """Generate color corrections to achieve target mood."""
        
        corrections = []
        
        # Analyze current image
        analysis = self.color_corrector.analyze_color_properties(image)
        
        # Base correction for technical quality
        base_correction = self.color_corrector.generate_auto_correction(analysis)
        
        # Mood-specific adjustments
        mood_correction = ColorCorrection(
            exposure_adjustment=0.0,
            brightness_adjustment=0.0,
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
            correction_reason=f"Mood grading for {mood_profile.primary_mood.value}",
            confidence_score=mood_profile.confidence_score
        )
        
        # Apply mood-specific adjustments
        
        # Brightness adjustment
        target_brightness = (mood_profile.brightness_range[0] + mood_profile.brightness_range[1]) / 2 * 255
        brightness_diff = target_brightness - analysis.brightness
        mood_correction.brightness_adjustment = brightness_diff / 2.55 * intensity  # Scale to -100/+100
        
        # Saturation adjustment
        target_saturation = (mood_profile.saturation_range[0] + mood_profile.saturation_range[1]) / 2 * 255
        saturation_diff = target_saturation - analysis.saturation
        mood_correction.saturation_adjustment = saturation_diff / 2.55 * intensity
        
        # Contrast adjustment
        target_contrast = mood_profile.contrast_level * 64  # Scale to expected range
        contrast_diff = target_contrast - analysis.contrast
        mood_correction.contrast_adjustment = contrast_diff / 0.64 * intensity  # Scale to -100/+100
        
        # Color temperature adjustment
        temp_diff = mood_profile.color_temperature - analysis.color_temperature
        mood_correction.temperature_adjustment = temp_diff * intensity
        
        # Tint adjustment
        mood_correction.tint_adjustment = mood_profile.tint_bias * 50 * intensity  # Scale appropriately
        
        # Gamma adjustment
        gamma_diff = mood_profile.gamma_curve - 1.0
        mood_correction.gamma_adjustment = 1.0 + (gamma_diff * intensity)
        
        # Lift/Gain adjustment (simplified)
        lift_strength = intensity * 0.1
        gain_strength = intensity * 0.1
        
        shadow_rgb = np.array(mood_profile.shadow_color) / 255.0
        highlight_rgb = np.array(mood_profile.highlight_color) / 255.0
        
        mood_correction.lift_adjustment = tuple(shadow_rgb * lift_strength)
        mood_correction.gain_adjustment = tuple(1.0 + (highlight_rgb - 0.5) * gain_strength)
        
        corrections.extend([base_correction, mood_correction])
        
        return corrections
    
    def _assess_color_harmony(self, image: np.ndarray) -> float:
        """Assess color harmony in the graded image."""
        hsv = cv2.cvtColor(image, cv2.COLOR_RGB2HSV)
        
        # Extract dominant colors
        pixels = image.reshape(-1, 3)
        from sklearn.cluster import KMeans
        kmeans = KMeans(n_clusters=5, random_state=42, n_init=10)
        kmeans.fit(pixels)
        dominant_colors = kmeans.cluster_centers_
        
        # Convert to HSV for harmony analysis
        dominant_hsv = []
        for color in dominant_colors:
            # Convert single color to HSV
            color_hsv = cv2.cvtColor(np.uint8([[color]]), cv2.COLOR_RGB2HSV)[0][0]
            dominant_hsv.append(color_hsv)
        
        # Calculate color harmony score based on hue relationships
        harmony_score = 0.0
        total_pairs = 0
        
        for i in range(len(dominant_hsv)):
            for j in range(i + 1, len(dominant_hsv)):
                hue1 = dominant_hsv[i][0]
                hue2 = dominant_hsv[j][0]
                
                # Calculate hue difference (accounting for circular nature)
                hue_diff = min(abs(hue1 - hue2), 180 - abs(hue1 - hue2))
                
                # Score based on common harmony rules
                if hue_diff < 30:  # Analogous
                    harmony_score += 0.8
                elif 150 <= hue_diff <= 210:  # Complementary
                    harmony_score += 1.0
                elif 60 <= hue_diff <= 120:  # Triadic
                    harmony_score += 0.9
                else:
                    harmony_score += 0.5
                
                total_pairs += 1
        
        return harmony_score / total_pairs if total_pairs > 0 else 0.5
    
    def _assess_naturalness(self, original: np.ndarray, graded: np.ndarray) -> float:
        """Assess how natural the graded image looks compared to original."""
        
        # Calculate various metrics to assess naturalness
        
        # Color distribution similarity
        orig_hist = cv2.calcHist([original], [0, 1, 2], None, [32, 32, 32], [0, 256, 0, 256, 0, 256])
        graded_hist = cv2.calcHist([graded], [0, 1, 2], None, [32, 32, 32], [0, 256, 0, 256, 0, 256])
        
        hist_correlation = cv2.compareHist(orig_hist, graded_hist, cv2.HISTCMP_CORREL)
        
        # Skin tone preservation (if skin tones are present)
        skin_preservation = self._assess_skin_tone_preservation(original, graded)
        
        # Overall color shift
        orig_mean = np.mean(original.reshape(-1, 3), axis=0)
        graded_mean = np.mean(graded.reshape(-1, 3), axis=0)
        color_shift = np.linalg.norm(orig_mean - graded_mean) / (255 * np.sqrt(3))
        color_shift_score = 1.0 - min(1.0, color_shift)
        
        # Combine metrics
        naturalness = (hist_correlation * 0.4 + skin_preservation * 0.3 + color_shift_score * 0.3)
        
        return max(0.0, min(1.0, naturalness))
    
    def _assess_skin_tone_preservation(self, original: np.ndarray, graded: np.ndarray) -> float:
        """Assess preservation of natural skin tones."""
        
        # Define skin tone ranges in HSV
        skin_ranges = [
            ((0, 10, 60), (20, 150, 255)),      # Light skin
            ((0, 25, 80), (25, 180, 255)),     # Medium skin
            ((10, 50, 20), (25, 200, 200))     # Dark skin
        ]
        
        orig_hsv = cv2.cvtColor(original, cv2.COLOR_RGB2HSV)
        graded_hsv = cv2.cvtColor(graded, cv2.COLOR_RGB2HSV)
        
        skin_pixels_orig = []
        skin_pixels_graded = []
        
        for (lower, upper) in skin_ranges:
            mask = cv2.inRange(orig_hsv, np.array(lower), np.array(upper))
            
            if np.sum(mask) > 100:  # At least 100 skin pixels
                skin_orig = original[mask > 0]
                skin_graded = graded[mask > 0]
                
                skin_pixels_orig.extend(skin_orig)
                skin_pixels_graded.extend(skin_graded)
        
        if len(skin_pixels_orig) == 0:
            return 1.0  # No skin detected, assume perfect preservation
        
        # Calculate color difference in skin tones
        skin_orig = np.array(skin_pixels_orig)
        skin_graded = np.array(skin_pixels_graded)
        
        orig_mean = np.mean(skin_orig, axis=0)
        graded_mean = np.mean(skin_graded, axis=0)
        
        skin_shift = np.linalg.norm(orig_mean - graded_mean) / (255 * np.sqrt(3))
        preservation_score = 1.0 - min(1.0, skin_shift * 2)  # More sensitive to skin changes
        
        return max(0.0, preservation_score)
    
    def _assess_technical_quality(self, image: np.ndarray) -> float:
        """Assess technical quality of the graded image."""
        
        # Check for clipping
        clipped_highlights = np.sum(np.max(image, axis=2) >= 250)
        clipped_shadows = np.sum(np.min(image, axis=2) <= 5)
        total_pixels = image.shape[0] * image.shape[1]
        
        clipping_score = 1.0 - (clipped_highlights + clipped_shadows) / total_pixels * 10
        
        # Check color gamut
        out_of_gamut = self.color_corrector._count_out_of_gamut_pixels(image)
        gamut_score = 1.0 - out_of_gamut / 100.0
        
        # Check noise level
        noise_level = self.color_corrector._estimate_noise_level(image)
        noise_score = 1.0 - noise_level
        
        # Overall technical quality
        technical_quality = (clipping_score * 0.4 + gamut_score * 0.3 + noise_score * 0.3)
        
        return max(0.0, min(1.0, technical_quality))
    
    def _calculate_audience_appeal(self, mood_scores: Dict[MoodType, float], 
                                 mood_profile: MoodProfile) -> float:
        """Calculate audience appeal score based on achieved moods."""
        
        # Weight the primary mood most heavily
        primary_score = mood_scores[mood_profile.primary_mood] * 0.6
        
        # Add secondary moods
        secondary_score = 0.0
        if mood_profile.secondary_moods:
            for mood in mood_profile.secondary_moods:
                secondary_score += mood_scores[mood] * (0.4 / len(mood_profile.secondary_moods))
        
        appeal_score = primary_score + secondary_score
        
        return min(1.0, max(0.0, appeal_score))


class MoodLUTGenerator:
    """Generate custom LUTs based on mood profiles."""
    
    def __init__(self):
        self.lut_cache = {}
        logger.info("MoodLUTGenerator initialized")
    
    def generate_mood_lut(self, mood_profile: MoodProfile, 
                         size: int = 64) -> np.ndarray:
        """Generate a 3D LUT for the specified mood profile."""
        
        # Create identity LUT
        lut = np.zeros((size, size, size, 3), dtype=np.float32)
        
        for r in range(size):
            for g in range(size):
                for b in range(size):
                    # Normalize to 0-1 range
                    rgb_input = np.array([r, g, b], dtype=np.float32) / (size - 1)
                    
                    # Apply mood-based transformations
                    rgb_output = self._apply_mood_transform(rgb_input, mood_profile)
                    
                    lut[r, g, b] = rgb_output
        
        return lut
    
    def _apply_mood_transform(self, rgb: np.ndarray, mood_profile: MoodProfile) -> np.ndarray:
        """Apply mood-specific color transformation to RGB values."""
        
        # Convert to HSV for easier manipulation
        hsv = np.array(colorsys.rgb_to_hsv(rgb[0], rgb[1], rgb[2]))
        
        # Apply hue shifts based on dominant hues
        for hue_target, weight in mood_profile.dominant_hues:
            hue_distance = min(abs(hsv[0] * 360 - hue_target), 
                             360 - abs(hsv[0] * 360 - hue_target))
            if hue_distance < 60:  # Within range of influence
                influence = (60 - hue_distance) / 60.0 * weight
                hsv[0] = (hsv[0] * 360 * (1 - influence) + hue_target * influence) / 360.0
        
        # Apply saturation curve
        sat_input = hsv[1]
        sat_output = sat_input
        for i in range(len(mood_profile.saturation_curve) - 1):
            x1, y1 = mood_profile.saturation_curve[i]
            x2, y2 = mood_profile.saturation_curve[i + 1]
            
            if x1 <= sat_input <= x2:
                # Linear interpolation
                t = (sat_input - x1) / (x2 - x1) if x2 != x1 else 0
                sat_output = y1 + t * (y2 - y1)
                break
        
        hsv[1] = np.clip(sat_output, 0.0, 1.0)
        
        # Apply brightness adjustments
        target_brightness = (mood_profile.brightness_range[0] + mood_profile.brightness_range[1]) / 2
        brightness_factor = target_brightness / 0.5  # Normalize around 0.5
        hsv[2] = np.clip(hsv[2] * brightness_factor, 0.0, 1.0)
        
        # Convert back to RGB
        rgb_output = np.array(colorsys.hsv_to_rgb(hsv[0], hsv[1], hsv[2]))
        
        return np.clip(rgb_output, 0.0, 1.0)


# Global instances
global_mood_analyzer = MoodAnalyzer()
global_mood_grader = MoodBasedGrader()