"""
Mood-Based Color Grader
=======================

Intelligent color grading system that applies mood-specific color adjustments
for emotional impact optimization.

Features:
- Psychological color theory implementation
- 12 distinct mood profiles with color science
- Emotional impact prediction and optimization
- Content-aware mood detection
- Platform-specific mood preferences
- Dynamic mood blending and transitions
"""

import numpy as np
import cv2
from typing import Dict, List, Any, Optional, Tuple, Union
import logging
from dataclasses import dataclass
from enum import Enum
import colorsys
import json
from pathlib import Path

logger = logging.getLogger(__name__)


class MoodType(Enum):
    """Supported mood types for color grading."""
    ENERGETIC = "energetic"          # Vibrant, high energy content
    CALM = "calm"                   # Peaceful, relaxing content
    DRAMATIC = "dramatic"           # Intense, high-contrast content
    ROMANTIC = "romantic"           # Warm, soft, intimate content
    MYSTERIOUS = "mysterious"       # Dark, moody, intriguing content
    JOYFUL = "joyful"              # Bright, happy, uplifting content
    MELANCHOLIC = "melancholic"     # Subdued, contemplative content
    PROFESSIONAL = "professional"   # Clean, corporate, trustworthy content
    VINTAGE = "vintage"             # Nostalgic, aged, retro content
    CINEMATIC = "cinematic"         # Film-like, storytelling content
    FRESH = "fresh"                 # Clean, modern, minimalist content
    WARM = "warm"                   # Cozy, comfortable, inviting content


@dataclass
class MoodProfile:
    """Color profile for a specific mood."""
    name: str
    description: str
    
    # Color adjustments (-1.0 to 1.0)
    temperature_shift: float      # Warm/cool bias
    tint_adjustment: float        # Green/magenta bias  
    saturation_boost: float       # Saturation level
    contrast_adjustment: float    # Contrast level
    brightness_adjustment: float  # Brightness level
    
    # Advanced color adjustments
    shadow_tint: Tuple[float, float, float]    # RGB shadow tint
    highlight_tint: Tuple[float, float, float] # RGB highlight tint
    midtone_saturation: float     # Midtone saturation
    
    # Color curve adjustments
    gamma_adjustment: float       # Gamma curve
    lift: Tuple[float, float, float]     # Shadow lift (RGB)
    gamma: Tuple[float, float, float]    # Midtone gamma (RGB)  
    gain: Tuple[float, float, float]     # Highlight gain (RGB)
    
    # Emotional impact factors
    energy_level: float          # 0-1 energy conveyed
    emotional_warmth: float      # 0-1 warmth conveyed
    trustworthiness: float       # 0-1 trustworthiness
    attention_grabbing: float    # 0-1 attention-grabbing quality


@dataclass
class MoodAnalysisResult:
    """Result of mood analysis for content."""
    detected_moods: List[Tuple[MoodType, float]]  # Mood and confidence
    primary_mood: MoodType
    confidence: float
    emotional_indicators: Dict[str, float]
    color_mood_alignment: float  # How well current colors match detected mood
    suggested_adjustments: Dict[str, float]
    processing_metadata: Dict[str, Any]


class MoodBasedColorGrader:
    """Intelligent mood-based color grading system."""
    
    def __init__(self, profiles_path: Optional[str] = None):
        """
        Initialize mood-based color grader.
        
        Args:
            profiles_path: Path to custom mood profiles JSON file
        """
        self.mood_profiles = self._load_mood_profiles(profiles_path)
        self.mood_detector = MoodDetector()
        self.color_psychology = ColorPsychology()
        
        # Platform preferences for moods
        self.platform_mood_preferences = {
            'tiktok': [MoodType.ENERGETIC, MoodType.JOYFUL, MoodType.DRAMATIC],
            'instagram': [MoodType.FRESH, MoodType.ROMANTIC, MoodType.VINTAGE],
            'youtube': [MoodType.PROFESSIONAL, MoodType.CINEMATIC, MoodType.WARM],
            'linkedin': [MoodType.PROFESSIONAL, MoodType.TRUSTWORTHY, MoodType.FRESH]
        }
        
        logger.info("Mood-based Color Grader initialized with {} mood profiles".format(len(self.mood_profiles)))
    
    def _load_mood_profiles(self, profiles_path: Optional[str]) -> Dict[MoodType, MoodProfile]:
        """Load mood profiles from file or create defaults."""
        if profiles_path and Path(profiles_path).exists():
            try:
                with open(profiles_path, 'r') as f:
                    data = json.load(f)
                return self._parse_mood_profiles_from_json(data)
            except Exception as e:
                logger.warning(f"Failed to load mood profiles from {profiles_path}: {e}")
        
        # Create default mood profiles
        return self._create_default_mood_profiles()
    
    def _create_default_mood_profiles(self) -> Dict[MoodType, MoodProfile]:
        """Create default mood profiles based on color psychology."""
        profiles = {}
        
        # Energetic: High contrast, vibrant colors, warm temperature
        profiles[MoodType.ENERGETIC] = MoodProfile(
            name="Energetic",
            description="High-energy, vibrant content for maximum engagement",
            temperature_shift=200,      # Slightly warm
            tint_adjustment=0.0,
            saturation_boost=0.3,       # Boost saturation
            contrast_adjustment=0.2,    # Increase contrast
            brightness_adjustment=0.1,  # Slightly brighter
            shadow_tint=(0.95, 1.0, 1.05),    # Slight blue shadows
            highlight_tint=(1.05, 1.0, 0.95), # Slight yellow highlights
            midtone_saturation=0.2,
            gamma_adjustment=2.2,
            lift=(0.0, 0.0, 0.0),
            gamma=(1.0, 1.0, 1.0),
            gain=(1.0, 1.0, 1.0),
            energy_level=0.9,
            emotional_warmth=0.7,
            trustworthiness=0.6,
            attention_grabbing=0.9
        )
        
        # Calm: Cool temperature, reduced saturation, softer contrast
        profiles[MoodType.CALM] = MoodProfile(
            name="Calm",
            description="Peaceful, relaxing atmosphere",
            temperature_shift=-300,     # Cool temperature
            tint_adjustment=0.1,        # Slight green tint
            saturation_boost=-0.2,      # Reduce saturation
            contrast_adjustment=-0.1,   # Softer contrast
            brightness_adjustment=0.0,
            shadow_tint=(1.0, 1.05, 1.1),     # Blue-green shadows
            highlight_tint=(0.98, 1.0, 1.02), # Slightly cool highlights
            midtone_saturation=-0.1,
            gamma_adjustment=2.4,
            lift=(0.02, 0.02, 0.05),
            gamma=(1.0, 1.0, 1.0),
            gain=(0.98, 1.0, 1.02),
            energy_level=0.2,
            emotional_warmth=0.3,
            trustworthiness=0.8,
            attention_grabbing=0.3
        )
        
        # Dramatic: High contrast, crushed blacks, lifted whites
        profiles[MoodType.DRAMATIC] = MoodProfile(
            name="Dramatic",
            description="Intense, high-impact cinematic look",
            temperature_shift=-100,     # Slightly cool
            tint_adjustment=-0.1,       # Slight magenta
            saturation_boost=0.1,
            contrast_adjustment=0.4,    # High contrast
            brightness_adjustment=-0.05, # Slightly darker
            shadow_tint=(0.9, 0.95, 1.1),     # Blue shadows
            highlight_tint=(1.1, 1.05, 0.9),  # Warm highlights
            midtone_saturation=0.15,
            gamma_adjustment=2.0,       # Darker gamma
            lift=(-0.05, -0.03, 0.0),   # Crush blacks
            gamma=(0.9, 0.95, 1.0),
            gain=(1.1, 1.05, 1.0),      # Lift highlights
            energy_level=0.8,
            emotional_warmth=0.4,
            trustworthiness=0.7,
            attention_grabbing=0.9
        )
        
        # Romantic: Warm temperature, soft contrast, pink/orange bias
        profiles[MoodType.ROMANTIC] = MoodProfile(
            name="Romantic",
            description="Warm, intimate, soft atmosphere",
            temperature_shift=500,      # Warm temperature
            tint_adjustment=-0.1,       # Slight magenta
            saturation_boost=0.0,
            contrast_adjustment=-0.2,   # Soft contrast
            brightness_adjustment=0.05,
            shadow_tint=(1.05, 0.98, 0.95),   # Warm shadows
            highlight_tint=(1.1, 1.02, 0.9),  # Golden highlights
            midtone_saturation=0.1,
            gamma_adjustment=2.6,       # Soft gamma
            lift=(0.02, 0.01, 0.0),
            gamma=(1.05, 1.02, 0.98),
            gain=(1.05, 1.02, 0.95),
            energy_level=0.4,
            emotional_warmth=0.9,
            trustworthiness=0.6,
            attention_grabbing=0.5
        )
        
        # Mysterious: Desaturated, blue/teal tint, crushed blacks
        profiles[MoodType.MYSTERIOUS] = MoodProfile(
            name="Mysterious",
            description="Dark, moody, intriguing atmosphere",
            temperature_shift=-500,     # Cool temperature
            tint_adjustment=0.2,        # Green tint
            saturation_boost=-0.3,      # Desaturated
            contrast_adjustment=0.3,    # High contrast
            brightness_adjustment=-0.2, # Darker overall
            shadow_tint=(0.85, 1.0, 1.2),     # Teal shadows
            highlight_tint=(0.9, 0.98, 1.05), # Cool highlights
            midtone_saturation=-0.2,
            gamma_adjustment=1.8,       # Dark gamma
            lift=(-0.1, -0.05, 0.0),    # Heavy shadow crush
            gamma=(0.85, 0.9, 1.0),
            gain=(0.95, 0.98, 1.05),
            energy_level=0.6,
            emotional_warmth=0.2,
            trustworthiness=0.5,
            attention_grabbing=0.8
        )
        
        # Joyful: Bright, saturated, warm highlights
        profiles[MoodType.JOYFUL] = MoodProfile(
            name="Joyful",
            description="Happy, uplifting, bright atmosphere",
            temperature_shift=300,      # Warm
            tint_adjustment=0.0,
            saturation_boost=0.25,      # High saturation
            contrast_adjustment=0.1,
            brightness_adjustment=0.15, # Brighter
            shadow_tint=(0.98, 1.0, 1.02),    # Neutral shadows
            highlight_tint=(1.08, 1.05, 0.95), # Golden highlights
            midtone_saturation=0.2,
            gamma_adjustment=2.4,
            lift=(0.03, 0.02, 0.01),
            gamma=(1.0, 1.0, 1.0),
            gain=(1.05, 1.03, 0.98),
            energy_level=0.8,
            emotional_warmth=0.8,
            trustworthiness=0.7,
            attention_grabbing=0.7
        )
        
        # Add more mood profiles...
        profiles[MoodType.PROFESSIONAL] = self._create_professional_profile()
        profiles[MoodType.VINTAGE] = self._create_vintage_profile()
        profiles[MoodType.CINEMATIC] = self._create_cinematic_profile()
        profiles[MoodType.FRESH] = self._create_fresh_profile()
        profiles[MoodType.WARM] = self._create_warm_profile()
        profiles[MoodType.MELANCHOLIC] = self._create_melancholic_profile()
        
        return profiles
    
    def _create_professional_profile(self) -> MoodProfile:
        """Create professional mood profile."""
        return MoodProfile(
            name="Professional",
            description="Clean, trustworthy, corporate atmosphere",
            temperature_shift=-100,
            tint_adjustment=0.0,
            saturation_boost=-0.1,
            contrast_adjustment=0.1,
            brightness_adjustment=0.05,
            shadow_tint=(1.0, 1.0, 1.0),
            highlight_tint=(1.0, 1.0, 1.0),
            midtone_saturation=0.0,
            gamma_adjustment=2.2,
            lift=(0.0, 0.0, 0.0),
            gamma=(1.0, 1.0, 1.0),
            gain=(1.0, 1.0, 1.0),
            energy_level=0.5,
            emotional_warmth=0.4,
            trustworthiness=0.9,
            attention_grabbing=0.4
        )
    
    def _create_vintage_profile(self) -> MoodProfile:
        """Create vintage mood profile."""
        return MoodProfile(
            name="Vintage",
            description="Nostalgic, aged, retro atmosphere",
            temperature_shift=400,
            tint_adjustment=-0.05,
            saturation_boost=-0.15,
            contrast_adjustment=-0.05,
            brightness_adjustment=-0.05,
            shadow_tint=(1.1, 1.05, 0.9),
            highlight_tint=(1.15, 1.1, 0.85),
            midtone_saturation=-0.1,
            gamma_adjustment=2.6,
            lift=(0.05, 0.03, 0.0),
            gamma=(1.1, 1.05, 0.95),
            gain=(1.1, 1.08, 0.9),
            energy_level=0.4,
            emotional_warmth=0.8,
            trustworthiness=0.6,
            attention_grabbing=0.6
        )
    
    def _create_cinematic_profile(self) -> MoodProfile:
        """Create cinematic mood profile."""
        return MoodProfile(
            name="Cinematic",
            description="Film-like, storytelling atmosphere",
            temperature_shift=0,
            tint_adjustment=0.05,
            saturation_boost=0.05,
            contrast_adjustment=0.15,
            brightness_adjustment=0.0,
            shadow_tint=(0.95, 1.0, 1.1),
            highlight_tint=(1.05, 1.0, 0.95),
            midtone_saturation=0.1,
            gamma_adjustment=2.35,
            lift=(-0.02, 0.0, 0.02),
            gamma=(0.98, 1.0, 1.02),
            gain=(1.02, 1.0, 0.98),
            energy_level=0.6,
            emotional_warmth=0.5,
            trustworthiness=0.8,
            attention_grabbing=0.7
        )
    
    def _create_fresh_profile(self) -> MoodProfile:
        """Create fresh mood profile."""
        return MoodProfile(
            name="Fresh",
            description="Clean, modern, minimalist atmosphere",
            temperature_shift=-200,
            tint_adjustment=0.05,
            saturation_boost=0.1,
            contrast_adjustment=0.05,
            brightness_adjustment=0.1,
            shadow_tint=(0.98, 1.0, 1.05),
            highlight_tint=(0.98, 1.0, 1.02),
            midtone_saturation=0.05,
            gamma_adjustment=2.3,
            lift=(0.01, 0.01, 0.02),
            gamma=(1.0, 1.0, 1.0),
            gain=(0.99, 1.0, 1.01),
            energy_level=0.6,
            emotional_warmth=0.4,
            trustworthiness=0.8,
            attention_grabbing=0.6
        )
    
    def _create_warm_profile(self) -> MoodProfile:
        """Create warm mood profile."""
        return MoodProfile(
            name="Warm",
            description="Cozy, comfortable, inviting atmosphere",
            temperature_shift=600,
            tint_adjustment=-0.05,
            saturation_boost=0.05,
            contrast_adjustment=-0.05,
            brightness_adjustment=0.0,
            shadow_tint=(1.08, 1.02, 0.9),
            highlight_tint=(1.12, 1.05, 0.85),
            midtone_saturation=0.1,
            gamma_adjustment=2.5,
            lift=(0.02, 0.01, 0.0),
            gamma=(1.05, 1.02, 0.95),
            gain=(1.08, 1.03, 0.92),
            energy_level=0.5,
            emotional_warmth=0.9,
            trustworthiness=0.7,
            attention_grabbing=0.5
        )
    
    def _create_melancholic_profile(self) -> MoodProfile:
        """Create melancholic mood profile."""
        return MoodProfile(
            name="Melancholic",
            description="Subdued, contemplative, introspective atmosphere",
            temperature_shift=-300,
            tint_adjustment=0.0,
            saturation_boost=-0.25,
            contrast_adjustment=-0.1,
            brightness_adjustment=-0.1,
            shadow_tint=(1.0, 1.05, 1.1),
            highlight_tint=(0.95, 1.0, 1.05),
            midtone_saturation=-0.15,
            gamma_adjustment=2.6,
            lift=(0.0, 0.02, 0.05),
            gamma=(0.95, 1.0, 1.05),
            gain=(0.95, 1.0, 1.05),
            energy_level=0.3,
            emotional_warmth=0.3,
            trustworthiness=0.6,
            attention_grabbing=0.4
        )
    
    def analyze_content_mood(self, frames: List[np.ndarray], 
                           audio_features: Optional[Dict[str, Any]] = None,
                           content_metadata: Optional[Dict[str, Any]] = None) -> MoodAnalysisResult:
        """
        Analyze content to detect the appropriate mood for color grading.
        
        Args:
            frames: List of video frames
            audio_features: Optional audio analysis results
            content_metadata: Optional metadata about content
            
        Returns:
            Mood analysis results with recommendations
        """
        try:
            # Visual mood detection
            visual_moods = self.mood_detector.detect_visual_mood(frames)
            
            # Audio mood detection (if available)
            audio_moods = []
            if audio_features:
                audio_moods = self.mood_detector.detect_audio_mood(audio_features)
            
            # Content metadata analysis
            metadata_moods = []
            if content_metadata:
                metadata_moods = self.mood_detector.analyze_content_metadata(content_metadata)
            
            # Combine all mood indicators
            combined_moods = self._combine_mood_indicators(visual_moods, audio_moods, metadata_moods)
            
            # Determine primary mood
            primary_mood, confidence = combined_moods[0] if combined_moods else (MoodType.PROFESSIONAL, 0.5)
            
            # Analyze color-mood alignment
            color_alignment = self._analyze_color_mood_alignment(frames, primary_mood)
            
            # Generate emotional indicators
            emotional_indicators = self._extract_emotional_indicators(frames, combined_moods)
            
            # Generate adjustment suggestions
            suggestions = self._generate_mood_adjustment_suggestions(
                frames, primary_mood, color_alignment
            )
            
            return MoodAnalysisResult(
                detected_moods=combined_moods,
                primary_mood=primary_mood,
                confidence=confidence,
                emotional_indicators=emotional_indicators,
                color_mood_alignment=color_alignment,
                suggested_adjustments=suggestions,
                processing_metadata={
                    'visual_mood_count': len(visual_moods),
                    'audio_mood_count': len(audio_moods),
                    'metadata_mood_count': len(metadata_moods),
                    'frames_analyzed': len(frames)
                }
            )
            
        except Exception as e:
            logger.error(f"Error analyzing content mood: {e}")
            return MoodAnalysisResult(
                detected_moods=[(MoodType.PROFESSIONAL, 0.5)],
                primary_mood=MoodType.PROFESSIONAL,
                confidence=0.5,
                emotional_indicators={},
                color_mood_alignment=0.5,
                suggested_adjustments={},
                processing_metadata={'error': str(e)}
            )
    
    def apply_mood_grading(self, frame: np.ndarray, mood: MoodType, 
                          strength: float = 1.0, 
                          preserve_skin_tones: bool = True) -> Dict[str, Any]:
        """
        Apply mood-based color grading to a frame.
        
        Args:
            frame: Input frame (BGR format)
            mood: Target mood for grading
            strength: Grading strength (0-1)
            preserve_skin_tones: Whether to preserve skin tones
            
        Returns:
            Dictionary with graded frame and grading metadata
        """
        if mood not in self.mood_profiles:
            logger.warning(f"Mood {mood} not found in profiles, using PROFESSIONAL")
            mood = MoodType.PROFESSIONAL
        
        profile = self.mood_profiles[mood]
        
        result = {
            'original_frame': frame.copy(),
            'graded_frame': frame.copy(),
            'mood_applied': mood.value,
            'grading_strength': strength,
            'profile_used': profile.name,
            'adjustments_applied': [],
            'emotional_impact': {},
            'processing_time_ms': 0
        }
        
        try:
            import time
            start_time = time.time()
            
            # Convert to RGB for processing
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Apply mood-specific adjustments
            graded_frame = self._apply_mood_adjustments(rgb_frame, profile, strength, preserve_skin_tones)
            
            # Convert back to BGR
            graded_bgr = cv2.cvtColor(graded_frame, cv2.COLOR_RGB2BGR)
            
            processing_time = (time.time() - start_time) * 1000
            
            # Calculate emotional impact
            emotional_impact = self._calculate_emotional_impact(profile, strength)
            
            result.update({
                'graded_frame': graded_bgr,
                'adjustments_applied': self._get_applied_adjustments(profile, strength),
                'emotional_impact': emotional_impact,
                'processing_time_ms': processing_time
            })
            
        except Exception as e:
            logger.error(f"Error applying mood grading: {e}")
            result['error'] = str(e)
        
        return result
    
    def get_platform_recommended_moods(self, platform: str) -> List[MoodType]:
        """Get recommended moods for a specific platform."""
        return self.platform_mood_preferences.get(platform.lower(), [MoodType.PROFESSIONAL])
    
    def blend_moods(self, frame: np.ndarray, mood1: MoodType, mood2: MoodType, 
                   blend_ratio: float = 0.5) -> Dict[str, Any]:
        """
        Blend two moods for dynamic color grading.
        
        Args:
            frame: Input frame
            mood1: First mood
            mood2: Second mood  
            blend_ratio: Blend ratio (0=mood1, 1=mood2)
            
        Returns:
            Dictionary with blended result
        """
        # Apply both moods separately
        result1 = self.apply_mood_grading(frame, mood1, strength=1.0)
        result2 = self.apply_mood_grading(frame, mood2, strength=1.0)
        
        # Blend the results
        frame1 = result1['graded_frame'].astype(np.float32)
        frame2 = result2['graded_frame'].astype(np.float32)
        
        blended = frame1 * (1.0 - blend_ratio) + frame2 * blend_ratio
        blended = np.clip(blended, 0, 255).astype(np.uint8)
        
        return {
            'blended_frame': blended,
            'mood1': mood1.value,
            'mood2': mood2.value,
            'blend_ratio': blend_ratio,
            'emotional_impact': self._blend_emotional_impact(
                result1['emotional_impact'], result2['emotional_impact'], blend_ratio
            )
        }
    
    def _combine_mood_indicators(self, visual_moods: List[Tuple[MoodType, float]], 
                               audio_moods: List[Tuple[MoodType, float]],
                               metadata_moods: List[Tuple[MoodType, float]]) -> List[Tuple[MoodType, float]]:
        """Combine mood indicators from different sources."""
        mood_scores = {}
        
        # Weight different sources
        visual_weight = 0.5
        audio_weight = 0.3
        metadata_weight = 0.2
        
        # Combine visual moods
        for mood, score in visual_moods:
            mood_scores[mood] = mood_scores.get(mood, 0) + score * visual_weight
        
        # Combine audio moods
        for mood, score in audio_moods:
            mood_scores[mood] = mood_scores.get(mood, 0) + score * audio_weight
        
        # Combine metadata moods
        for mood, score in metadata_moods:
            mood_scores[mood] = mood_scores.get(mood, 0) + score * metadata_weight
        
        # Sort by score and return top moods
        sorted_moods = sorted(mood_scores.items(), key=lambda x: x[1], reverse=True)
        return [(mood, score) for mood, score in sorted_moods[:5]]
    
    def _analyze_color_mood_alignment(self, frames: List[np.ndarray], mood: MoodType) -> float:
        """Analyze how well current colors align with the target mood."""
        if not frames or mood not in self.mood_profiles:
            return 0.5
        
        profile = self.mood_profiles[mood]
        
        # Analyze color properties of frames
        total_alignment = 0.0
        
        for frame in frames[:5]:  # Sample first 5 frames
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Analyze color temperature
            temp_alignment = self._analyze_temperature_alignment(rgb_frame, profile)
            
            # Analyze saturation alignment  
            sat_alignment = self._analyze_saturation_alignment(rgb_frame, profile)
            
            # Analyze contrast alignment
            contrast_alignment = self._analyze_contrast_alignment(rgb_frame, profile)
            
            frame_alignment = (temp_alignment + sat_alignment + contrast_alignment) / 3.0
            total_alignment += frame_alignment
        
        return total_alignment / len(frames[:5])
    
    def _apply_mood_adjustments(self, rgb_frame: np.ndarray, profile: MoodProfile,
                              strength: float, preserve_skin_tones: bool) -> np.ndarray:
        """Apply all mood-specific adjustments to frame."""
        float_frame = rgb_frame.astype(np.float32) / 255.0
        
        # Apply lift-gamma-gain (primary color correction)
        float_frame = self._apply_lift_gamma_gain(float_frame, profile, strength)
        
        # Apply temperature and tint
        float_frame = self._apply_mood_temperature_tint(float_frame, profile, strength)
        
        # Apply saturation adjustments
        float_frame = self._apply_mood_saturation(float_frame, profile, strength, preserve_skin_tones)
        
        # Apply shadow/highlight tints
        float_frame = self._apply_shadow_highlight_tints(float_frame, profile, strength)
        
        # Apply contrast and brightness
        float_frame = self._apply_mood_contrast_brightness(float_frame, profile, strength)
        
        # Ensure values are in range
        float_frame = np.clip(float_frame, 0.0, 1.0)
        
        return (float_frame * 255.0).astype(np.uint8)
    
    def _apply_lift_gamma_gain(self, float_frame: np.ndarray, profile: MoodProfile, strength: float) -> np.ndarray:
        """Apply lift-gamma-gain color correction."""
        # Apply lift (shadows)
        lift_r, lift_g, lift_b = profile.lift
        float_frame[:, :, 0] += lift_r * strength * 0.1
        float_frame[:, :, 1] += lift_g * strength * 0.1  
        float_frame[:, :, 2] += lift_b * strength * 0.1
        
        # Apply gamma (midtones)
        gamma_r, gamma_g, gamma_b = profile.gamma
        float_frame[:, :, 0] = np.power(float_frame[:, :, 0], 1.0 / (gamma_r * strength + (1.0 - strength)))
        float_frame[:, :, 1] = np.power(float_frame[:, :, 1], 1.0 / (gamma_g * strength + (1.0 - strength)))
        float_frame[:, :, 2] = np.power(float_frame[:, :, 2], 1.0 / (gamma_b * strength + (1.0 - strength)))
        
        # Apply gain (highlights)
        gain_r, gain_g, gain_b = profile.gain
        float_frame[:, :, 0] *= (gain_r * strength + (1.0 - strength))
        float_frame[:, :, 1] *= (gain_g * strength + (1.0 - strength))
        float_frame[:, :, 2] *= (gain_b * strength + (1.0 - strength))
        
        return float_frame
    
    def _apply_mood_temperature_tint(self, float_frame: np.ndarray, profile: MoodProfile, strength: float) -> np.ndarray:
        """Apply mood-specific temperature and tint."""
        temp_shift = profile.temperature_shift * strength / 1000.0  # Normalize
        tint_shift = profile.tint_adjustment * strength
        
        # Temperature adjustment
        if temp_shift > 0:  # Warmer
            float_frame[:, :, 0] *= (1.0 + temp_shift * 0.2)  # More red
            float_frame[:, :, 2] *= (1.0 - temp_shift * 0.1)  # Less blue
        else:  # Cooler
            float_frame[:, :, 0] *= (1.0 + temp_shift * 0.2)  # Less red
            float_frame[:, :, 2] *= (1.0 - temp_shift * 0.1)  # More blue
        
        # Tint adjustment
        if tint_shift > 0:  # More green
            float_frame[:, :, 1] *= (1.0 + tint_shift * 0.1)
        else:  # More magenta
            float_frame[:, :, 0] *= (1.0 + abs(tint_shift) * 0.05)
            float_frame[:, :, 2] *= (1.0 + abs(tint_shift) * 0.05)
        
        return float_frame
    
    def _apply_mood_saturation(self, float_frame: np.ndarray, profile: MoodProfile,
                             strength: float, preserve_skin_tones: bool) -> np.ndarray:
        """Apply mood-specific saturation adjustments."""
        # Convert to HSV for saturation adjustment
        hsv_frame = cv2.cvtColor((float_frame * 255).astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
        
        # Apply saturation boost
        sat_multiplier = 1.0 + profile.saturation_boost * strength
        hsv_frame[:, :, 1] *= sat_multiplier
        
        # Apply midtone saturation
        mid_sat_multiplier = 1.0 + profile.midtone_saturation * strength
        # Create midtone mask (values around 50% brightness)
        v_channel = hsv_frame[:, :, 2] / 255.0
        midtone_mask = 1.0 - 2.0 * np.abs(v_channel - 0.5)  # Peak at 0.5
        midtone_mask = np.clip(midtone_mask, 0, 1)
        
        hsv_frame[:, :, 1] *= (1.0 + (mid_sat_multiplier - 1.0) * midtone_mask)
        
        # Clip saturation
        hsv_frame[:, :, 1] = np.clip(hsv_frame[:, :, 1], 0, 255)
        
        # Convert back to RGB
        rgb_result = cv2.cvtColor(hsv_frame.astype(np.uint8), cv2.COLOR_HSV2RGB).astype(np.float32) / 255.0
        
        return rgb_result
    
    def _apply_shadow_highlight_tints(self, float_frame: np.ndarray, profile: MoodProfile, strength: float) -> np.ndarray:
        """Apply shadow and highlight tints."""
        # Calculate luminance mask
        luminance = 0.299 * float_frame[:, :, 0] + 0.587 * float_frame[:, :, 1] + 0.114 * float_frame[:, :, 2]
        
        # Create shadow and highlight masks
        shadow_mask = 1.0 - luminance  # Stronger in darker areas
        highlight_mask = luminance     # Stronger in brighter areas
        
        # Apply shadow tint
        shadow_r, shadow_g, shadow_b = profile.shadow_tint
        float_frame[:, :, 0] *= (1.0 + (shadow_r - 1.0) * shadow_mask[:, :, np.newaxis].squeeze() * strength)
        float_frame[:, :, 1] *= (1.0 + (shadow_g - 1.0) * shadow_mask[:, :, np.newaxis].squeeze() * strength)
        float_frame[:, :, 2] *= (1.0 + (shadow_b - 1.0) * shadow_mask[:, :, np.newaxis].squeeze() * strength)
        
        # Apply highlight tint
        highlight_r, highlight_g, highlight_b = profile.highlight_tint
        float_frame[:, :, 0] *= (1.0 + (highlight_r - 1.0) * highlight_mask[:, :, np.newaxis].squeeze() * strength)
        float_frame[:, :, 1] *= (1.0 + (highlight_g - 1.0) * highlight_mask[:, :, np.newaxis].squeeze() * strength)
        float_frame[:, :, 2] *= (1.0 + (highlight_b - 1.0) * highlight_mask[:, :, np.newaxis].squeeze() * strength)
        
        return float_frame
    
    def _apply_mood_contrast_brightness(self, float_frame: np.ndarray, profile: MoodProfile, strength: float) -> np.ndarray:
        """Apply mood-specific contrast and brightness."""
        # Brightness adjustment
        brightness_adj = profile.brightness_adjustment * strength
        float_frame += brightness_adj * 0.1
        
        # Contrast adjustment using power curve
        contrast_adj = profile.contrast_adjustment * strength
        if contrast_adj > 0:
            power = 1.0 + contrast_adj
            float_frame = np.power(float_frame, power)
        elif contrast_adj < 0:
            # Compress toward middle gray
            mid_gray = 0.5
            float_frame = mid_gray + (float_frame - mid_gray) * (1.0 + contrast_adj)
        
        return float_frame
    
    def _calculate_emotional_impact(self, profile: MoodProfile, strength: float) -> Dict[str, float]:
        """Calculate the emotional impact of the applied grading."""
        return {
            'energy_level': profile.energy_level * strength,
            'emotional_warmth': profile.emotional_warmth * strength,  
            'trustworthiness': profile.trustworthiness * strength,
            'attention_grabbing': profile.attention_grabbing * strength
        }
    
    def _get_applied_adjustments(self, profile: MoodProfile, strength: float) -> List[str]:
        """Get list of adjustments that were applied."""
        adjustments = []
        
        if abs(profile.temperature_shift * strength) > 50:
            adjustments.append('temperature_adjustment')
        if abs(profile.saturation_boost * strength) > 0.05:
            adjustments.append('saturation_adjustment')
        if abs(profile.contrast_adjustment * strength) > 0.05:
            adjustments.append('contrast_adjustment')
        if abs(profile.brightness_adjustment * strength) > 0.05:
            adjustments.append('brightness_adjustment')
        if any(abs(x - 1.0) > 0.02 for x in profile.lift):
            adjustments.append('lift_adjustment')
        if any(abs(x - 1.0) > 0.02 for x in profile.gamma):
            adjustments.append('gamma_adjustment')
        if any(abs(x - 1.0) > 0.02 for x in profile.gain):
            adjustments.append('gain_adjustment')
        
        return adjustments
    
    # Implement remaining helper methods...
    def _analyze_temperature_alignment(self, rgb_frame: np.ndarray, profile: MoodProfile) -> float:
        """Analyze temperature alignment with mood profile."""
        # Simplified temperature analysis
        avg_r = np.mean(rgb_frame[:, :, 0])
        avg_b = np.mean(rgb_frame[:, :, 2])
        
        if avg_b > 0:
            current_rb_ratio = avg_r / avg_b
            target_temp = 5600 + profile.temperature_shift
            
            # Map temperature to expected R/B ratio (simplified)
            if target_temp > 5600:
                expected_ratio = 1.0 + (target_temp - 5600) / 2000.0
            else:
                expected_ratio = 1.0 - (5600 - target_temp) / 3000.0
            
            alignment = 1.0 - abs(current_rb_ratio - expected_ratio) / max(current_rb_ratio, expected_ratio)
            return float(np.clip(alignment, 0, 1))
        
        return 0.5
    
    def _analyze_saturation_alignment(self, rgb_frame: np.ndarray, profile: MoodProfile) -> float:
        """Analyze saturation alignment with mood profile."""
        # Convert to HSV and analyze saturation
        hsv = cv2.cvtColor(rgb_frame, cv2.COLOR_RGB2HSV)
        current_sat = np.mean(hsv[:, :, 1]) / 255.0
        
        # Expected saturation based on profile
        base_saturation = 0.5  # Assume neutral starting point
        expected_sat = base_saturation + profile.saturation_boost
        expected_sat = np.clip(expected_sat, 0, 1)
        
        alignment = 1.0 - abs(current_sat - expected_sat)
        return float(np.clip(alignment, 0, 1))
    
    def _analyze_contrast_alignment(self, rgb_frame: np.ndarray, profile: MoodProfile) -> float:
        """Analyze contrast alignment with mood profile."""
        # Calculate current contrast
        gray = cv2.cvtColor(rgb_frame, cv2.COLOR_RGB2GRAY)
        current_contrast = np.std(gray) / 127.5
        
        # Expected contrast based on profile
        base_contrast = 0.5
        expected_contrast = base_contrast + profile.contrast_adjustment
        expected_contrast = np.clip(expected_contrast, 0, 1)
        
        alignment = 1.0 - abs(current_contrast - expected_contrast)
        return float(np.clip(alignment, 0, 1))
    
    def _extract_emotional_indicators(self, frames: List[np.ndarray], 
                                    moods: List[Tuple[MoodType, float]]) -> Dict[str, float]:
        """Extract emotional indicators from content."""
        indicators = {
            'energy_level': 0.0,
            'emotional_warmth': 0.0,
            'trustworthiness': 0.0,
            'attention_grabbing': 0.0
        }
        
        # Weight by mood confidence
        for mood, confidence in moods:
            if mood in self.mood_profiles:
                profile = self.mood_profiles[mood]
                indicators['energy_level'] += profile.energy_level * confidence
                indicators['emotional_warmth'] += profile.emotional_warmth * confidence
                indicators['trustworthiness'] += profile.trustworthiness * confidence
                indicators['attention_grabbing'] += profile.attention_grabbing * confidence
        
        # Normalize
        total_confidence = sum(confidence for _, confidence in moods)
        if total_confidence > 0:
            for key in indicators:
                indicators[key] /= total_confidence
        
        return indicators
    
    def _generate_mood_adjustment_suggestions(self, frames: List[np.ndarray],
                                            mood: MoodType, alignment: float) -> Dict[str, float]:
        """Generate mood-specific adjustment suggestions."""
        suggestions = {}
        
        if mood not in self.mood_profiles:
            return suggestions
        
        profile = self.mood_profiles[mood]
        
        # Suggest adjustments based on low alignment
        if alignment < 0.7:
            suggestions['mood_grading_strength'] = 0.8
            suggestions['temperature_shift'] = profile.temperature_shift * 0.5
            suggestions['saturation_boost'] = profile.saturation_boost * 0.5
            suggestions['contrast_adjustment'] = profile.contrast_adjustment * 0.5
        
        return suggestions
    
    def _blend_emotional_impact(self, impact1: Dict[str, float], impact2: Dict[str, float], 
                              blend_ratio: float) -> Dict[str, float]:
        """Blend emotional impacts from two moods."""
        blended = {}
        for key in impact1:
            if key in impact2:
                blended[key] = impact1[key] * (1.0 - blend_ratio) + impact2[key] * blend_ratio
            else:
                blended[key] = impact1[key] * (1.0 - blend_ratio)
        
        return blended


class MoodDetector:
    """Detects mood from visual and audio content."""
    
    def detect_visual_mood(self, frames: List[np.ndarray]) -> List[Tuple[MoodType, float]]:
        """Detect mood from visual content."""
        # Simplified visual mood detection
        moods = []
        
        for frame in frames[:3]:  # Analyze first 3 frames
            # Analyze color temperature
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Basic color analysis for mood detection
            avg_r = np.mean(rgb_frame[:, :, 0])
            avg_g = np.mean(rgb_frame[:, :, 1])
            avg_b = np.mean(rgb_frame[:, :, 2])
            
            # Determine mood based on color characteristics
            if avg_r > avg_b * 1.2:  # Warm colors
                if avg_r > 150:
                    moods.append((MoodType.JOYFUL, 0.7))
                else:
                    moods.append((MoodType.WARM, 0.6))
            elif avg_b > avg_r * 1.2:  # Cool colors
                if avg_b > 150:
                    moods.append((MoodType.CALM, 0.6))
                else:
                    moods.append((MoodType.MYSTERIOUS, 0.7))
            else:  # Neutral
                moods.append((MoodType.PROFESSIONAL, 0.5))
        
        # Aggregate moods
        mood_scores = {}
        for mood, score in moods:
            mood_scores[mood] = mood_scores.get(mood, 0) + score
        
        # Sort and return top moods
        sorted_moods = sorted(mood_scores.items(), key=lambda x: x[1], reverse=True)
        return sorted_moods[:3]
    
    def detect_audio_mood(self, audio_features: Dict[str, Any]) -> List[Tuple[MoodType, float]]:
        """Detect mood from audio features."""
        moods = []
        
        # Analyze energy level
        energy = audio_features.get('energy', 0.5)
        if energy > 0.7:
            moods.append((MoodType.ENERGETIC, energy))
        elif energy < 0.3:
            moods.append((MoodType.CALM, 1.0 - energy))
        
        # Analyze tempo
        tempo = audio_features.get('tempo', 120)
        if tempo > 140:
            moods.append((MoodType.JOYFUL, min(tempo / 180, 1.0)))
        elif tempo < 80:
            moods.append((MoodType.MELANCHOLIC, min(1.0 - tempo / 120, 1.0)))
        
        return moods
    
    def analyze_content_metadata(self, metadata: Dict[str, Any]) -> List[Tuple[MoodType, float]]:
        """Analyze content metadata for mood indicators."""
        moods = []
        
        # Analyze content type
        content_type = metadata.get('content_type', '').lower()
        if 'corporate' in content_type or 'business' in content_type:
            moods.append((MoodType.PROFESSIONAL, 0.8))
        elif 'party' in content_type or 'celebration' in content_type:
            moods.append((MoodType.JOYFUL, 0.8))
        elif 'romantic' in content_type or 'wedding' in content_type:
            moods.append((MoodType.ROMANTIC, 0.9))
        
        # Analyze platform
        platform = metadata.get('platform', '').lower()
        if platform == 'tiktok':
            moods.append((MoodType.ENERGETIC, 0.7))
        elif platform == 'instagram':
            moods.append((MoodType.FRESH, 0.6))
        elif platform == 'linkedin':
            moods.append((MoodType.PROFESSIONAL, 0.8))
        
        return moods


class ColorPsychology:
    """Color psychology knowledge base for mood-based grading."""
    
    def __init__(self):
        self.color_emotions = {
            'red': ['energy', 'passion', 'excitement', 'aggression'],
            'orange': ['enthusiasm', 'creativity', 'warmth', 'fun'],
            'yellow': ['happiness', 'optimism', 'attention', 'cheerfulness'],
            'green': ['nature', 'growth', 'harmony', 'freshness'],
            'blue': ['trust', 'calm', 'professional', 'cool'],
            'purple': ['luxury', 'creativity', 'mystery', 'sophistication'],
            'pink': ['romance', 'femininity', 'playfulness', 'sweetness'],
            'brown': ['earthiness', 'reliability', 'comfort', 'natural'],
            'black': ['elegance', 'power', 'mystery', 'formality'],
            'white': ['purity', 'cleanliness', 'simplicity', 'minimalism'],
            'gray': ['neutrality', 'balance', 'professionalism', 'calm']
        }
    
    def get_color_emotions(self, color: str) -> List[str]:
        """Get emotional associations for a color."""
        return self.color_emotions.get(color.lower(), [])