"""
Color Grading Intelligence Engine
================================

Professional automated color correction and grading system with:
- Professional color management using PyOpenColorIO
- Advanced color theory algorithms
- Intelligent color correction and optimization
- Professional standards compliance
- Real-time color analysis and adjustment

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
import threading
from concurrent.futures import ThreadPoolExecutor
import warnings

# Professional color management (would use PyOpenColorIO in production)
try:
    import PyOpenColorIO as ocio
    OCIO_AVAILABLE = True
except ImportError:
    OCIO_AVAILABLE = False
    warnings.warn("PyOpenColorIO not available. Using fallback color management.")

# Color science library (would use colour-science in production)
try:
    import colour
    COLOUR_SCIENCE_AVAILABLE = True
except ImportError:
    COLOUR_SCIENCE_AVAILABLE = False
    warnings.warn("colour-science not available. Using built-in color algorithms.")

# Fast image processing
try:
    from PIL import Image, ImageEnhance, ImageOps
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False
    warnings.warn("PIL not available. Using OpenCV for image processing.")

logger = logging.getLogger(__name__)


class ColorSpace(Enum):
    """Standard color spaces for video production."""
    REC709 = "rec709"       # Standard HDTV
    REC2020 = "rec2020"     # Ultra HDTV / 4K
    SRGB = "srgb"          # Standard web/computer
    DCI_P3 = "dci_p3"      # Cinema display
    ADOBE_RGB = "adobe_rgb" # Photography
    ACES = "aces"          # Academy Color Encoding System


class ColorGradingStyle(Enum):
    """Pre-defined color grading styles."""
    NATURAL = "natural"
    CINEMATIC = "cinematic"
    VIBRANT = "vibrant"
    MOODY = "moody"
    VINTAGE = "vintage"
    COOL_BLUE = "cool_blue"
    WARM_ORANGE = "warm_orange"
    HIGH_CONTRAST = "high_contrast"
    SOFT_PASTEL = "soft_pastel"
    DRAMATIC = "dramatic"
    INSTAGRAM = "instagram"
    TIKTOK = "tiktok"
    YOUTUBE = "youtube"


class MoodType(Enum):
    """Emotional moods for color grading."""
    HAPPY = "happy"
    SAD = "sad"
    ENERGETIC = "energetic"
    CALM = "calm"
    ROMANTIC = "romantic"
    MYSTERIOUS = "mysterious"
    PROFESSIONAL = "professional"
    PLAYFUL = "playful"
    DRAMATIC = "dramatic"
    NOSTALGIC = "nostalgic"


@dataclass
class ColorAnalysis:
    """Comprehensive color analysis results."""
    # Color distribution
    dominant_colors: List[Tuple[int, int, int]]
    color_histogram: Dict[str, Any]
    color_temperature: float  # Kelvin
    color_balance: Dict[str, float]  # RGB balance
    
    # Technical metrics
    brightness: float
    contrast: float
    saturation: float
    exposure: float
    shadows: float
    highlights: float
    
    # Color space analysis
    color_space: ColorSpace
    gamut_coverage: float
    out_of_gamut_pixels: float
    
    # Style analysis
    detected_style: Optional[ColorGradingStyle]
    mood_scores: Dict[MoodType, float]
    
    # Quality assessment
    noise_level: float
    sharpness: float
    color_cast: Optional[str]
    white_balance_accuracy: float
    
    # Metadata
    analysis_timestamp: datetime
    confidence_score: float


@dataclass
class ColorCorrection:
    """Color correction parameters and adjustments."""
    # Basic corrections
    exposure_adjustment: float      # EV stops
    brightness_adjustment: float    # -100 to +100
    contrast_adjustment: float      # -100 to +100
    highlights_adjustment: float    # -100 to +100
    shadows_adjustment: float       # -100 to +100
    
    # Color adjustments
    temperature_adjustment: float   # Kelvin shift
    tint_adjustment: float          # Magenta/Green shift
    saturation_adjustment: float    # -100 to +100
    vibrance_adjustment: float      # -100 to +100
    
    # RGB adjustments
    red_adjustment: float
    green_adjustment: float
    blue_adjustment: float
    
    # Advanced corrections
    gamma_adjustment: float
    lift_adjustment: Tuple[float, float, float]  # RGB lift (shadows)
    gain_adjustment: Tuple[float, float, float]  # RGB gain (highlights)
    
    # LUT application
    lut_file: Optional[str]
    lut_strength: float  # 0.0 to 1.0
    
    # Metadata
    correction_reason: str
    confidence_score: float


@dataclass
class ColorGradingResult:
    """Complete color grading operation result."""
    original_analysis: ColorAnalysis
    applied_corrections: List[ColorCorrection]
    final_analysis: ColorAnalysis
    
    # Performance metrics
    processing_time: float
    quality_improvement: float
    style_consistency: float
    
    # Output information
    output_color_space: ColorSpace
    output_format: str
    lut_applied: Optional[str]
    
    # Validation
    meets_broadcast_standards: bool
    platform_optimized: bool
    brand_consistent: bool


class ProfessionalColorCorrector:
    """Professional color correction engine with industry standards."""
    
    def __init__(self, color_space: ColorSpace = ColorSpace.REC709):
        self.color_space = color_space
        self.ocio_config = None
        
        # Initialize OCIO if available
        if OCIO_AVAILABLE:
            self._initialize_ocio()
        
        # Color correction standards
        self.broadcast_standards = {
            'min_brightness': 16,
            'max_brightness': 235,
            'safe_saturation': 88,
            'max_chroma': 110,
            'white_point': (0.3127, 0.3290),  # D65
            'black_point': (0.0, 0.0)
        }
        
        logger.info(f"ProfessionalColorCorrector initialized with {color_space.value}")
    
    def _initialize_ocio(self) -> None:
        """Initialize OpenColorIO configuration."""
        try:
            # In production, would load proper OCIO config
            self.ocio_config = ocio.Config.CreateFromEnv()
            logger.info("OCIO configuration loaded successfully")
        except Exception as e:
            logger.warning(f"Failed to initialize OCIO: {e}")
            self.ocio_config = None
    
    def analyze_color_properties(self, image: np.ndarray) -> ColorAnalysis:
        """Analyze comprehensive color properties of an image."""
        
        if len(image.shape) != 3 or image.shape[2] != 3:
            raise ValueError("Input image must be RGB with 3 channels")
        
        # Convert to different color spaces for analysis
        hsv = cv2.cvtColor(image, cv2.COLOR_RGB2HSV)
        lab = cv2.cvtColor(image, cv2.COLOR_RGB2LAB)
        
        # Calculate dominant colors
        dominant_colors = self._extract_dominant_colors(image)
        
        # Calculate color histogram
        color_histogram = self._calculate_color_histogram(image)
        
        # Analyze color temperature
        color_temperature = self._estimate_color_temperature(image)
        
        # Calculate technical metrics
        brightness = float(np.mean(cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)))
        contrast = float(np.std(cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)))
        saturation = float(np.mean(hsv[:, :, 1]))
        
        # Advanced color analysis
        exposure = self._calculate_exposure(image)
        shadows, highlights = self._analyze_tone_distribution(image)
        
        # Color balance analysis
        color_balance = {
            'red': float(np.mean(image[:, :, 0]) / 255.0),
            'green': float(np.mean(image[:, :, 1]) / 255.0),
            'blue': float(np.mean(image[:, :, 2]) / 255.0)
        }
        
        # Gamut analysis
        gamut_coverage = self._calculate_gamut_coverage(image)
        out_of_gamut = self._count_out_of_gamut_pixels(image)
        
        # Style detection
        detected_style = self._detect_color_style(image)
        mood_scores = self._analyze_mood(image, hsv, lab)
        
        # Quality assessment
        noise_level = self._estimate_noise_level(image)
        sharpness = self._calculate_sharpness(image)
        color_cast = self._detect_color_cast(image)
        white_balance_accuracy = self._evaluate_white_balance(image)
        
        # Calculate overall confidence
        confidence_score = self._calculate_analysis_confidence(
            brightness, contrast, saturation, noise_level
        )
        
        return ColorAnalysis(
            dominant_colors=dominant_colors,
            color_histogram=color_histogram,
            color_temperature=color_temperature,
            color_balance=color_balance,
            brightness=brightness,
            contrast=contrast,
            saturation=saturation,
            exposure=exposure,
            shadows=shadows,
            highlights=highlights,
            color_space=self.color_space,
            gamut_coverage=gamut_coverage,
            out_of_gamut_pixels=out_of_gamut,
            detected_style=detected_style,
            mood_scores=mood_scores,
            noise_level=noise_level,
            sharpness=sharpness,
            color_cast=color_cast,
            white_balance_accuracy=white_balance_accuracy,
            analysis_timestamp=datetime.now(),
            confidence_score=confidence_score
        )
    
    def _extract_dominant_colors(self, image: np.ndarray, k: int = 5) -> List[Tuple[int, int, int]]:
        """Extract dominant colors using K-means clustering."""
        # Reshape image to be a list of pixels
        pixels = image.reshape(-1, 3)
        
        # Use k-means to find dominant colors
        from sklearn.cluster import KMeans
        kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
        kmeans.fit(pixels)
        
        # Get dominant colors and sort by frequency
        colors = kmeans.cluster_centers_.astype(int)
        labels = kmeans.labels_
        
        # Count frequency of each cluster
        unique, counts = np.unique(labels, return_counts=True)
        
        # Sort colors by frequency
        color_counts = list(zip(colors, counts))
        color_counts.sort(key=lambda x: x[1], reverse=True)
        
        return [tuple(color) for color, _ in color_counts]
    
    def _calculate_color_histogram(self, image: np.ndarray) -> Dict[str, Any]:
        """Calculate comprehensive color histogram."""
        # RGB histograms
        rgb_histograms = {}
        for i, color in enumerate(['red', 'green', 'blue']):
            hist = cv2.calcHist([image], [i], None, [256], [0, 256])
            rgb_histograms[color] = hist.flatten().tolist()
        
        # HSV histograms
        hsv = cv2.cvtColor(image, cv2.COLOR_RGB2HSV)
        hsv_histograms = {}
        for i, component in enumerate(['hue', 'saturation', 'value']):
            hist = cv2.calcHist([hsv], [i], None, [256], [0, 256])
            hsv_histograms[component] = hist.flatten().tolist()
        
        return {
            'rgb': rgb_histograms,
            'hsv': hsv_histograms,
            'total_pixels': image.shape[0] * image.shape[1]
        }
    
    def _estimate_color_temperature(self, image: np.ndarray) -> float:
        """Estimate color temperature in Kelvin."""
        # Calculate average RGB values
        r_avg = np.mean(image[:, :, 0])
        g_avg = np.mean(image[:, :, 1])
        b_avg = np.mean(image[:, :, 2])
        
        # Calculate color temperature using empirical formula
        # This is a simplified approximation
        if r_avg > 0 and b_avg > 0:
            ratio = r_avg / b_avg
            if ratio > 1:
                # Warm temperature
                temp = 2000 + (ratio - 1) * 3000
            else:
                # Cool temperature
                temp = 6500 + (1 - ratio) * 4000
        else:
            temp = 5500  # Default neutral temperature
        
        return min(max(temp, 2000), 12000)  # Clamp to reasonable range
    
    def _calculate_exposure(self, image: np.ndarray) -> float:
        """Calculate exposure value (EV)."""
        # Convert to grayscale for luminance calculation
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
        
        # Calculate average luminance
        avg_luminance = np.mean(gray) / 255.0
        
        # Convert to EV (simplified calculation)
        if avg_luminance > 0:
            exposure = np.log2(avg_luminance / 0.18)  # 18% gray reference
        else:
            exposure = -5.0  # Very underexposed
        
        return float(exposure)
    
    def _analyze_tone_distribution(self, image: np.ndarray) -> Tuple[float, float]:
        """Analyze shadow and highlight distribution."""
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
        
        # Calculate shadow and highlight percentages
        shadows = np.sum(gray < 64) / gray.size * 100  # < 25% brightness
        highlights = np.sum(gray > 192) / gray.size * 100  # > 75% brightness
        
        return float(shadows), float(highlights)
    
    def _calculate_gamut_coverage(self, image: np.ndarray) -> float:
        """Calculate color gamut coverage percentage."""
        # Convert to LAB color space for better gamut analysis
        lab = cv2.cvtColor(image, cv2.COLOR_RGB2LAB)
        
        # Calculate chroma (color saturation in LAB)
        a_channel = lab[:, :, 1].astype(float) - 128
        b_channel = lab[:, :, 2].astype(float) - 128
        chroma = np.sqrt(a_channel**2 + b_channel**2)
        
        # Calculate gamut coverage based on chroma distribution
        max_chroma = np.max(chroma)
        avg_chroma = np.mean(chroma)
        
        # Normalize to percentage (rough approximation)
        coverage = min(100.0, (avg_chroma / 50.0) * 100)
        
        return float(coverage)
    
    def _count_out_of_gamut_pixels(self, image: np.ndarray) -> float:
        """Count pixels that are out of the target color gamut."""
        # For Rec.709, check if any RGB values exceed the standard range
        out_of_gamut = 0
        total_pixels = image.shape[0] * image.shape[1]
        
        # Check for clipped highlights and crushed shadows
        clipped_highlights = np.sum(np.any(image > 235, axis=2))
        crushed_shadows = np.sum(np.any(image < 16, axis=2))
        
        out_of_gamut = clipped_highlights + crushed_shadows
        
        return float(out_of_gamut / total_pixels * 100)
    
    def _detect_color_style(self, image: np.ndarray) -> Optional[ColorGradingStyle]:
        """Detect the color grading style of the image."""
        analysis = self._quick_style_analysis(image)
        
        # Rule-based style detection
        if analysis['saturation'] > 150:
            if analysis['contrast'] > 120:
                return ColorGradingStyle.VIBRANT
            else:
                return ColorGradingStyle.INSTAGRAM
        elif analysis['saturation'] < 80:
            if analysis['warmth'] < -20:
                return ColorGradingStyle.COOL_BLUE
            elif analysis['contrast'] < 80:
                return ColorGradingStyle.VINTAGE
            else:
                return ColorGradingStyle.MOODY
        elif analysis['contrast'] > 130:
            return ColorGradingStyle.HIGH_CONTRAST
        elif analysis['warmth'] > 20:
            return ColorGradingStyle.WARM_ORANGE
        else:
            return ColorGradingStyle.NATURAL
    
    def _quick_style_analysis(self, image: np.ndarray) -> Dict[str, float]:
        """Quick style analysis for classification."""
        hsv = cv2.cvtColor(image, cv2.COLOR_RGB2HSV)
        
        saturation = float(np.mean(hsv[:, :, 1]) * 100 / 255)
        contrast = float(np.std(cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)))
        
        # Calculate warmth (red/orange vs blue bias)
        r_avg = np.mean(image[:, :, 0])
        b_avg = np.mean(image[:, :, 2])
        warmth = float((r_avg - b_avg) / 2.55)  # -100 to +100 scale
        
        return {
            'saturation': saturation,
            'contrast': contrast,
            'warmth': warmth
        }
    
    def _analyze_mood(self, image: np.ndarray, hsv: np.ndarray, lab: np.ndarray) -> Dict[MoodType, float]:
        """Analyze emotional mood based on color properties."""
        mood_scores = {}
        
        # Extract color properties
        brightness = np.mean(lab[:, :, 0]) / 255.0
        saturation = np.mean(hsv[:, :, 1]) / 255.0
        contrast = np.std(cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)) / 128.0
        
        # Color temperature analysis
        r_avg = np.mean(image[:, :, 0])
        b_avg = np.mean(image[:, :, 2])
        warmth = (r_avg - b_avg) / 255.0
        
        # Mood scoring based on color psychology
        mood_scores[MoodType.HAPPY] = min(1.0, (brightness * 0.4 + saturation * 0.4 + max(0, warmth) * 0.2))
        mood_scores[MoodType.SAD] = min(1.0, ((1-brightness) * 0.5 + (1-saturation) * 0.3 + max(0, -warmth) * 0.2))
        mood_scores[MoodType.ENERGETIC] = min(1.0, (saturation * 0.5 + contrast * 0.3 + brightness * 0.2))
        mood_scores[MoodType.CALM] = min(1.0, ((1-saturation) * 0.4 + (1-contrast) * 0.4 + brightness * 0.2))
        mood_scores[MoodType.ROMANTIC] = min(1.0, (max(0, warmth) * 0.5 + (1-contrast) * 0.3 + saturation * 0.2))
        mood_scores[MoodType.MYSTERIOUS] = min(1.0, ((1-brightness) * 0.5 + contrast * 0.3 + (1-saturation) * 0.2))
        mood_scores[MoodType.PROFESSIONAL] = min(1.0, ((1-saturation) * 0.4 + brightness * 0.3 + contrast * 0.3))
        mood_scores[MoodType.PLAYFUL] = min(1.0, (saturation * 0.5 + brightness * 0.3 + max(0, warmth) * 0.2))
        mood_scores[MoodType.DRAMATIC] = min(1.0, (contrast * 0.6 + (1-brightness) * 0.4))
        mood_scores[MoodType.NOSTALGIC] = min(1.0, ((1-saturation) * 0.4 + max(0, warmth) * 0.4 + (1-contrast) * 0.2))
        
        return mood_scores
    
    def _estimate_noise_level(self, image: np.ndarray) -> float:
        """Estimate image noise level."""
        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY).astype(np.float32)
        
        # Apply Laplacian filter to detect noise
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        noise_level = float(np.var(laplacian) / 10000.0)  # Normalize
        
        return min(1.0, noise_level)
    
    def _calculate_sharpness(self, image: np.ndarray) -> float:
        """Calculate image sharpness score."""
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
        
        # Use Sobel operator to detect edges
        sobelx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
        sobely = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
        
        # Calculate magnitude
        magnitude = np.sqrt(sobelx**2 + sobely**2)
        sharpness = float(np.mean(magnitude) / 255.0)
        
        return min(1.0, sharpness)
    
    def _detect_color_cast(self, image: np.ndarray) -> Optional[str]:
        """Detect color cast in the image."""
        # Calculate average RGB values
        r_avg = np.mean(image[:, :, 0])
        g_avg = np.mean(image[:, :, 1])
        b_avg = np.mean(image[:, :, 2])
        
        # Find dominant color channel
        max_channel = max(r_avg, g_avg, b_avg)
        threshold = 10  # Minimum difference for color cast detection
        
        if r_avg - max(g_avg, b_avg) > threshold:
            return "red_cast"
        elif g_avg - max(r_avg, b_avg) > threshold:
            return "green_cast"
        elif b_avg - max(r_avg, g_avg) > threshold:
            return "blue_cast"
        else:
            return None
    
    def _evaluate_white_balance(self, image: np.ndarray) -> float:
        """Evaluate white balance accuracy."""
        # Find the brightest pixels (assumed to be white/neutral)
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
        bright_threshold = np.percentile(gray, 95)
        
        # Get RGB values of bright pixels
        bright_mask = gray > bright_threshold
        if np.sum(bright_mask) > 0:
            bright_r = np.mean(image[:, :, 0][bright_mask])
            bright_g = np.mean(image[:, :, 1][bright_mask])
            bright_b = np.mean(image[:, :, 2][bright_mask])
            
            # Calculate deviation from neutral (equal RGB)
            avg_bright = (bright_r + bright_g + bright_b) / 3
            r_dev = abs(bright_r - avg_bright) / avg_bright if avg_bright > 0 else 0
            g_dev = abs(bright_g - avg_bright) / avg_bright if avg_bright > 0 else 0
            b_dev = abs(bright_b - avg_bright) / avg_bright if avg_bright > 0 else 0
            
            # Calculate accuracy (1.0 = perfect, 0.0 = terrible)
            max_deviation = max(r_dev, g_dev, b_dev)
            accuracy = max(0.0, 1.0 - max_deviation)
        else:
            accuracy = 0.5  # No bright pixels found, assume moderate accuracy
        
        return float(accuracy)
    
    def _calculate_analysis_confidence(self, brightness: float, contrast: float, 
                                     saturation: float, noise_level: float) -> float:
        """Calculate confidence score for the analysis."""
        # Penalize extreme values and high noise
        brightness_score = 1.0 - abs(brightness - 128) / 128  # Ideal around middle gray
        contrast_score = min(1.0, contrast / 64)  # Good contrast is important
        saturation_score = min(1.0, saturation / 128)  # Reasonable saturation
        noise_score = 1.0 - noise_level  # Lower noise = higher confidence
        
        # Weighted average
        confidence = (
            brightness_score * 0.2 +
            contrast_score * 0.3 +
            saturation_score * 0.2 +
            noise_score * 0.3
        )
        
        return max(0.1, min(1.0, confidence))
    
    def generate_auto_correction(self, analysis: ColorAnalysis) -> ColorCorrection:
        """Generate automatic color correction based on analysis."""
        
        # Initialize correction parameters
        correction = ColorCorrection(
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
            correction_reason="Auto correction based on analysis",
            confidence_score=analysis.confidence_score
        )
        
        # Exposure correction
        if analysis.exposure < -1.0:
            correction.exposure_adjustment = min(2.0, abs(analysis.exposure) * 0.8)
            correction.correction_reason += f" | Underexposed by {analysis.exposure:.1f} EV"
        elif analysis.exposure > 1.0:
            correction.exposure_adjustment = max(-2.0, -analysis.exposure * 0.8)
            correction.correction_reason += f" | Overexposed by {analysis.exposure:.1f} EV"
        
        # Brightness correction
        ideal_brightness = 128
        brightness_diff = analysis.brightness - ideal_brightness
        if abs(brightness_diff) > 20:
            correction.brightness_adjustment = -brightness_diff / 2.55  # Scale to -100/+100
            correction.correction_reason += f" | Brightness adjusted by {correction.brightness_adjustment:.1f}"
        
        # Contrast enhancement
        if analysis.contrast < 40:
            correction.contrast_adjustment = 20
            correction.correction_reason += " | Low contrast enhanced"
        elif analysis.contrast > 100:
            correction.contrast_adjustment = -15
            correction.correction_reason += " | High contrast reduced"
        
        # Color temperature correction
        ideal_temp = 6500  # D65 white point
        temp_diff = analysis.color_temperature - ideal_temp
        if abs(temp_diff) > 500:
            correction.temperature_adjustment = -temp_diff * 0.5
            correction.correction_reason += f" | Color temperature adjusted by {correction.temperature_adjustment:.0f}K"
        
        # Color cast correction
        if analysis.color_cast:
            if "red" in analysis.color_cast:
                correction.red_adjustment = -10
                correction.green_adjustment = 3
                correction.blue_adjustment = 3
            elif "green" in analysis.color_cast:
                correction.red_adjustment = 3
                correction.green_adjustment = -10
                correction.blue_adjustment = 3
            elif "blue" in analysis.color_cast:
                correction.red_adjustment = 3
                correction.green_adjustment = 3
                correction.blue_adjustment = -10
            correction.correction_reason += f" | {analysis.color_cast} corrected"
        
        # Saturation adjustment
        if analysis.saturation < 80:
            correction.saturation_adjustment = 15
            correction.vibrance_adjustment = 10
            correction.correction_reason += " | Low saturation enhanced"
        elif analysis.saturation > 180:
            correction.saturation_adjustment = -10
            correction.correction_reason += " | High saturation reduced"
        
        # Shadow/highlight recovery
        if analysis.shadows > 30:  # Too many shadows
            correction.shadows_adjustment = 25
            correction.correction_reason += " | Shadows lifted"
        
        if analysis.highlights > 20:  # Too many highlights
            correction.highlights_adjustment = -20
            correction.correction_reason += " | Highlights recovered"
        
        # Gamma correction for overall tone
        if analysis.brightness < 100:
            correction.gamma_adjustment = 1.1  # Brighten midtones
        elif analysis.brightness > 160:
            correction.gamma_adjustment = 0.9  # Darken midtones
        
        return correction
    
    def apply_correction(self, image: np.ndarray, correction: ColorCorrection) -> np.ndarray:
        """Apply color correction to an image."""
        
        # Work with float32 for better precision
        corrected = image.astype(np.float32) / 255.0
        
        # Apply exposure correction
        if correction.exposure_adjustment != 0:
            exposure_factor = 2.0 ** correction.exposure_adjustment
            corrected = corrected * exposure_factor
        
        # Apply gamma correction
        if correction.gamma_adjustment != 1.0:
            corrected = np.power(corrected, 1.0 / correction.gamma_adjustment)
        
        # Apply brightness and contrast
        if correction.brightness_adjustment != 0 or correction.contrast_adjustment != 0:
            brightness_factor = correction.brightness_adjustment / 100.0
            contrast_factor = 1.0 + (correction.contrast_adjustment / 100.0)
            
            corrected = (corrected - 0.5) * contrast_factor + 0.5 + brightness_factor
        
        # Apply RGB adjustments
        rgb_adjustments = np.array([
            1.0 + correction.red_adjustment / 100.0,
            1.0 + correction.green_adjustment / 100.0,
            1.0 + correction.blue_adjustment / 100.0
        ])
        corrected = corrected * rgb_adjustments
        
        # Apply lift (shadows) and gain (highlights)
        if any(correction.lift_adjustment) or any(x != 1.0 for x in correction.gain_adjustment):
            lift = np.array(correction.lift_adjustment)
            gain = np.array(correction.gain_adjustment)
            
            # Simple lift/gain application
            corrected = corrected * gain + lift
        
        # Color temperature adjustment (simplified)
        if correction.temperature_adjustment != 0:
            temp_factor = correction.temperature_adjustment / 6500.0
            if temp_factor > 0:  # Warmer
                corrected[:, :, 0] *= (1.0 + temp_factor * 0.2)  # More red
                corrected[:, :, 2] *= (1.0 - temp_factor * 0.1)  # Less blue
            else:  # Cooler
                corrected[:, :, 0] *= (1.0 + temp_factor * 0.1)  # Less red
                corrected[:, :, 2] *= (1.0 - temp_factor * 0.2)  # More blue
        
        # Saturation adjustment
        if correction.saturation_adjustment != 0 or correction.vibrance_adjustment != 0:
            hsv = cv2.cvtColor((corrected * 255).astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
            
            # Saturation adjustment
            if correction.saturation_adjustment != 0:
                sat_factor = 1.0 + (correction.saturation_adjustment / 100.0)
                hsv[:, :, 1] = np.clip(hsv[:, :, 1] * sat_factor, 0, 255)
            
            # Vibrance adjustment (non-linear saturation)
            if correction.vibrance_adjustment != 0:
                vibrance_factor = correction.vibrance_adjustment / 100.0
                # Apply more vibrance to less saturated pixels
                sat_mask = hsv[:, :, 1] / 255.0
                vibrance_strength = vibrance_factor * (1.0 - sat_mask)
                hsv[:, :, 1] = np.clip(hsv[:, :, 1] * (1.0 + vibrance_strength), 0, 255)
            
            corrected = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB).astype(np.float32) / 255.0
        
        # Shadow/highlight adjustment
        if correction.shadows_adjustment != 0 or correction.highlights_adjustment != 0:
            # Create luminance mask
            luminance = cv2.cvtColor((corrected * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0
            
            # Shadow adjustment
            if correction.shadows_adjustment != 0:
                shadow_mask = (1.0 - luminance) ** 2  # Strong mask for shadows
                shadow_factor = correction.shadows_adjustment / 100.0
                corrected = corrected + (shadow_factor * shadow_mask[:, :, np.newaxis])
            
            # Highlight adjustment
            if correction.highlights_adjustment != 0:
                highlight_mask = luminance ** 2  # Strong mask for highlights
                highlight_factor = correction.highlights_adjustment / 100.0
                corrected = corrected + (highlight_factor * highlight_mask[:, :, np.newaxis])
        
        # Clamp values and convert back to uint8
        corrected = np.clip(corrected, 0.0, 1.0)
        return (corrected * 255).astype(np.uint8)
    
    def validate_broadcast_standards(self, image: np.ndarray) -> bool:
        """Validate image meets broadcast standards."""
        
        # Check brightness levels (16-235 for Rec.709)
        if np.min(image) < 16 or np.max(image) > 235:
            return False
        
        # Check chroma levels
        yuv = cv2.cvtColor(image, cv2.COLOR_RGB2YUV)
        u_channel = yuv[:, :, 1]
        v_channel = yuv[:, :, 2]
        
        if np.max(np.abs(u_channel - 128)) > 112 or np.max(np.abs(v_channel - 128)) > 112:
            return False
        
        return True


# Global instance
global_color_corrector = ProfessionalColorCorrector()