"""
Automated Color Corrector
=========================

Professional automated color correction with industry standards.
Uses PyOpenColorIO for color management and colour-science for algorithms.

Features:
- Professional color space management
- Automatic white balance correction
- Exposure and contrast optimization
- Shadow/highlight recovery
- Color temperature adjustment
- Gamma correction with professional curves
"""

import numpy as np
import cv2
from typing import Dict, List, Any, Optional, Tuple, Union
import logging
from pathlib import Path
import colorsys
from dataclasses import dataclass
from enum import Enum

try:
    import PyOpenColorIO as ocio
    OCIO_AVAILABLE = True
except ImportError:
    OCIO_AVAILABLE = False
    logging.warning("PyOpenColorIO not available. Using fallback color management.")

try:
    import colour
    COLOUR_SCIENCE_AVAILABLE = True
except ImportError:
    COLOUR_SCIENCE_AVAILABLE = False
    logging.warning("colour-science not available. Using basic color correction.")

logger = logging.getLogger(__name__)


class ColorSpace(Enum):
    """Supported color spaces for professional color management."""
    SRGB = "sRGB"
    REC709 = "Rec.709"  
    REC2020 = "Rec.2020"
    P3_D65 = "P3-D65"
    LINEAR = "Linear"
    LOG_C = "LogC"
    ACES_CG = "ACES - ACEScg"
    ACES_CC = "ACES - ACEScc"


@dataclass
class ColorCorrectionSettings:
    """Settings for automated color correction."""
    target_color_space: ColorSpace = ColorSpace.SRGB
    auto_white_balance: bool = True
    auto_exposure: bool = True
    shadow_recovery: float = 0.0  # -1.0 to 1.0
    highlight_recovery: float = 0.0  # -1.0 to 1.0
    contrast_adjustment: float = 0.0  # -1.0 to 1.0
    saturation_adjustment: float = 0.0  # -1.0 to 1.0
    temperature_shift: float = 0.0  # Kelvin temperature shift
    tint_adjustment: float = 0.0  # Green/Magenta tint
    gamma_correction: float = 2.4  # Professional gamma curve
    preserve_skin_tones: bool = True
    aggressive_correction: bool = False


@dataclass
class ColorAnalysisResult:
    """Results of color analysis for correction."""
    brightness_level: float  # 0-1
    contrast_level: float    # 0-1
    color_temperature: float  # Kelvin
    tint_level: float        # Green/Magenta bias
    histogram_data: Dict[str, np.ndarray]
    dominant_colors: List[Tuple[int, int, int]]
    color_distribution: Dict[str, float]
    needs_correction: bool
    suggested_adjustments: Dict[str, float]


class AutomatedColorCorrector:
    """Professional automated color correction system."""
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize automated color corrector.
        
        Args:
            config_path: Path to OCIO configuration file
        """
        self.config_path = config_path
        self.ocio_config = self._load_ocio_config()
        
        # Professional color correction parameters
        self.skin_tone_ranges = [
            (0.05, 0.15),  # Hue range for skin tones (normalized)
            (0.1, 0.6),    # Saturation range
            (0.2, 0.9)     # Value range
        ]
        
        # Color temperature reference points (Kelvin)
        self.temp_references = {
            'candle': 1900,
            'tungsten': 3200,
            'daylight': 5600,
            'cloudy': 6500,
            'shade': 7500
        }
        
        # Professional gamma curves
        self.gamma_curves = {
            'linear': 1.0,
            'srgb': 2.2,
            'rec709': 2.4,
            'cinema': 2.6
        }
        
        logger.info("Automated Color Corrector initialized")
    
    def _load_ocio_config(self) -> Optional[ocio.Config]:
        """Load OpenColorIO configuration."""
        if not OCIO_AVAILABLE:
            return None
        
        try:
            if self.config_path and Path(self.config_path).exists():
                config = ocio.Config.CreateFromFile(self.config_path)
            else:
                # Use built-in ACES config
                config = ocio.Config.CreateBuiltinConfig('studio-config-v1.0.0_aces-v1.3_ocio-v2.1')
            
            logger.info("OpenColorIO configuration loaded successfully")
            return config
        except Exception as e:
            logger.error(f"Failed to load OCIO config: {e}")
            return None
    
    def analyze_frame_color_properties(self, frame: np.ndarray) -> ColorAnalysisResult:
        """
        Analyze color properties of a frame for correction.
        
        Args:
            frame: Input frame (BGR format)
            
        Returns:
            Color analysis results with correction suggestions
        """
        try:
            # Convert to RGB for analysis
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Basic color analysis
            brightness = self._analyze_brightness(rgb_frame)
            contrast = self._analyze_contrast(rgb_frame)
            temperature, tint = self._analyze_color_temperature(rgb_frame)
            histogram = self._compute_histograms(rgb_frame)
            dominant_colors = self._extract_dominant_colors(rgb_frame)
            color_dist = self._analyze_color_distribution(rgb_frame)
            
            # Determine if correction is needed
            needs_correction = self._needs_color_correction(
                brightness, contrast, temperature, histogram
            )
            
            # Generate correction suggestions
            suggestions = self._generate_correction_suggestions(
                brightness, contrast, temperature, tint
            )
            
            return ColorAnalysisResult(
                brightness_level=brightness,
                contrast_level=contrast,
                color_temperature=temperature,
                tint_level=tint,
                histogram_data=histogram,
                dominant_colors=dominant_colors,
                color_distribution=color_dist,
                needs_correction=needs_correction,
                suggested_adjustments=suggestions
            )
            
        except Exception as e:
            logger.error(f"Error analyzing frame color properties: {e}")
            # Return default analysis
            return ColorAnalysisResult(
                brightness_level=0.5,
                contrast_level=0.5,
                color_temperature=5600.0,
                tint_level=0.0,
                histogram_data={'r': np.zeros(256), 'g': np.zeros(256), 'b': np.zeros(256)},
                dominant_colors=[],
                color_distribution={},
                needs_correction=False,
                suggested_adjustments={}
            )
    
    def apply_automated_correction(self, 
                                 frame: np.ndarray,
                                 settings: Optional[ColorCorrectionSettings] = None,
                                 analysis: Optional[ColorAnalysisResult] = None) -> Dict[str, Any]:
        """
        Apply automated color correction to frame.
        
        Args:
            frame: Input frame (BGR format)
            settings: Correction settings
            analysis: Pre-computed color analysis
            
        Returns:
            Dictionary with corrected frame and correction metadata
        """
        if settings is None:
            settings = ColorCorrectionSettings()
        
        if analysis is None:
            analysis = self.analyze_frame_color_properties(frame)
        
        result = {
            'original_frame': frame.copy(),
            'corrected_frame': frame.copy(),
            'corrections_applied': [],
            'correction_strength': 0.0,
            'analysis_result': analysis,
            'processing_time_ms': 0
        }
        
        try:
            import time
            start_time = time.time()
            
            corrected_frame = frame.copy()
            corrections_applied = []
            total_correction_strength = 0.0
            
            # Convert to RGB for processing
            rgb_frame = cv2.cvtColor(corrected_frame, cv2.COLOR_BGR2RGB)
            
            # Apply color space conversion if using OCIO
            if self.ocio_config and settings.target_color_space != ColorSpace.SRGB:
                rgb_frame = self._apply_color_space_transform(rgb_frame, settings.target_color_space)
                corrections_applied.append('color_space_conversion')
            
            # Automatic white balance
            if settings.auto_white_balance and abs(analysis.color_temperature - 5600) > 200:
                rgb_frame, wb_strength = self._apply_white_balance(rgb_frame, analysis)
                corrections_applied.append('white_balance')
                total_correction_strength += wb_strength
            
            # Automatic exposure correction
            if settings.auto_exposure and (analysis.brightness_level < 0.3 or analysis.brightness_level > 0.8):
                rgb_frame, exp_strength = self._apply_exposure_correction(rgb_frame, analysis)
                corrections_applied.append('exposure_correction')
                total_correction_strength += exp_strength
            
            # Shadow/Highlight recovery
            if settings.shadow_recovery != 0.0 or settings.highlight_recovery != 0.0:
                rgb_frame = self._apply_shadow_highlight_recovery(
                    rgb_frame, settings.shadow_recovery, settings.highlight_recovery
                )
                corrections_applied.append('shadow_highlight_recovery')
                total_correction_strength += abs(settings.shadow_recovery) + abs(settings.highlight_recovery)
            
            # Contrast adjustment
            contrast_adjustment = settings.contrast_adjustment
            if settings.auto_exposure and analysis.contrast_level < 0.4:
                contrast_adjustment += 0.3  # Auto boost low contrast
            
            if contrast_adjustment != 0.0:
                rgb_frame = self._apply_contrast_adjustment(rgb_frame, contrast_adjustment)
                corrections_applied.append('contrast_adjustment')
                total_correction_strength += abs(contrast_adjustment)
            
            # Saturation adjustment
            if settings.saturation_adjustment != 0.0:
                rgb_frame = self._apply_saturation_adjustment(
                    rgb_frame, settings.saturation_adjustment, settings.preserve_skin_tones
                )
                corrections_applied.append('saturation_adjustment')
                total_correction_strength += abs(settings.saturation_adjustment)
            
            # Temperature and tint adjustment
            if settings.temperature_shift != 0.0 or settings.tint_adjustment != 0.0:
                rgb_frame = self._apply_temperature_tint_adjustment(
                    rgb_frame, settings.temperature_shift, settings.tint_adjustment
                )
                corrections_applied.append('temperature_tint_adjustment')
                total_correction_strength += (abs(settings.temperature_shift) / 1000.0) + abs(settings.tint_adjustment)
            
            # Gamma correction
            if settings.gamma_correction != 2.2:  # sRGB default
                rgb_frame = self._apply_gamma_correction(rgb_frame, settings.gamma_correction)
                corrections_applied.append('gamma_correction')
                total_correction_strength += abs(settings.gamma_correction - 2.2) / 2.2
            
            # Convert back to BGR
            corrected_bgr = cv2.cvtColor(rgb_frame, cv2.COLOR_RGB2BGR)
            
            # Ensure values are in valid range
            corrected_bgr = np.clip(corrected_bgr, 0, 255).astype(np.uint8)
            
            processing_time = (time.time() - start_time) * 1000
            
            result.update({
                'corrected_frame': corrected_bgr,
                'corrections_applied': corrections_applied,
                'correction_strength': min(total_correction_strength, 1.0),
                'processing_time_ms': processing_time
            })
            
        except Exception as e:
            logger.error(f"Error applying automated correction: {e}")
            result['error'] = str(e)
        
        return result
    
    def _analyze_brightness(self, rgb_frame: np.ndarray) -> float:
        """Analyze average brightness level (0-1)."""
        # Convert to LAB for perceptual brightness
        lab = cv2.cvtColor(rgb_frame, cv2.COLOR_RGB2LAB)
        l_channel = lab[:, :, 0]
        return float(np.mean(l_channel) / 255.0)
    
    def _analyze_contrast(self, rgb_frame: np.ndarray) -> float:
        """Analyze contrast level (0-1)."""
        # Convert to grayscale
        gray = cv2.cvtColor(rgb_frame, cv2.COLOR_RGB2GRAY)
        # Calculate standard deviation as contrast measure
        contrast = float(np.std(gray) / 127.5)  # Normalize to 0-1
        return min(contrast, 1.0)
    
    def _analyze_color_temperature(self, rgb_frame: np.ndarray) -> Tuple[float, float]:
        """
        Estimate color temperature and tint.
        
        Returns:
            Tuple of (temperature_kelvin, tint_level)
        """
        # Average RGB values
        avg_r = float(np.mean(rgb_frame[:, :, 0]))
        avg_g = float(np.mean(rgb_frame[:, :, 1])) 
        avg_b = float(np.mean(rgb_frame[:, :, 2]))
        
        # Estimate color temperature based on R/B ratio
        if avg_b > 0:
            rb_ratio = avg_r / avg_b
            # Empirical formula for temperature estimation
            if rb_ratio > 1.0:
                temperature = 2000 + (rb_ratio - 1.0) * 2000  # Warm
            else:
                temperature = 2000 + rb_ratio * 4000  # Cool
        else:
            temperature = 5600  # Default daylight
        
        # Estimate tint from G vs average of R and B
        avg_rb = (avg_r + avg_b) / 2.0
        if avg_rb > 0:
            tint = (avg_g - avg_rb) / avg_rb
        else:
            tint = 0.0
        
        return float(np.clip(temperature, 1000, 20000)), float(np.clip(tint, -1.0, 1.0))
    
    def _compute_histograms(self, rgb_frame: np.ndarray) -> Dict[str, np.ndarray]:
        """Compute RGB histograms."""
        histograms = {}
        colors = ['r', 'g', 'b']
        
        for i, color in enumerate(colors):
            hist = cv2.calcHist([rgb_frame[:, :, i]], [0], None, [256], [0, 256])
            histograms[color] = hist.flatten()
        
        return histograms
    
    def _extract_dominant_colors(self, rgb_frame: np.ndarray, n_colors: int = 5) -> List[Tuple[int, int, int]]:
        """Extract dominant colors using K-means clustering."""
        from sklearn.cluster import KMeans
        
        # Reshape for clustering
        pixels = rgb_frame.reshape(-1, 3)
        
        # Apply K-means
        kmeans = KMeans(n_clusters=n_colors, random_state=42, n_init=10)
        kmeans.fit(pixels)
        
        # Get color centers
        colors = kmeans.cluster_centers_.astype(int)
        return [tuple(color) for color in colors]
    
    def _analyze_color_distribution(self, rgb_frame: np.ndarray) -> Dict[str, float]:
        """Analyze distribution of colors by hue ranges."""
        # Convert to HSV
        hsv = cv2.cvtColor(rgb_frame, cv2.COLOR_RGB2HSV)
        h_channel = hsv[:, :, 0]
        
        # Define hue ranges
        hue_ranges = {
            'red': [0, 10, 170, 180],     # Red wraps around
            'orange': [10, 25],
            'yellow': [25, 35],
            'green': [35, 85],
            'cyan': [85, 95],
            'blue': [95, 125],
            'purple': [125, 150],
            'magenta': [150, 170]
        }
        
        total_pixels = h_channel.size
        distribution = {}
        
        for color_name, ranges in hue_ranges.items():
            if len(ranges) == 2:
                mask = (h_channel >= ranges[0]) & (h_channel < ranges[1])
            else:  # Red case with wrap-around
                mask = ((h_channel >= ranges[0]) & (h_channel < ranges[1])) | \
                       ((h_channel >= ranges[2]) & (h_channel < ranges[3]))
            
            distribution[color_name] = float(np.sum(mask) / total_pixels)
        
        return distribution
    
    def _needs_color_correction(self, brightness: float, contrast: float, 
                               temperature: float, histogram: Dict[str, np.ndarray]) -> bool:
        """Determine if frame needs color correction."""
        # Check brightness range
        if brightness < 0.2 or brightness > 0.9:
            return True
        
        # Check contrast 
        if contrast < 0.3:
            return True
        
        # Check color temperature
        if abs(temperature - 5600) > 1000:  # More than 1000K from daylight
            return True
        
        # Check histogram clipping
        for channel_hist in histogram.values():
            if channel_hist[0] > len(channel_hist) * 0.01 or channel_hist[-1] > len(channel_hist) * 0.01:
                return True  # Significant clipping in shadows or highlights
        
        return False
    
    def _generate_correction_suggestions(self, brightness: float, contrast: float,
                                       temperature: float, tint: float) -> Dict[str, float]:
        """Generate automated correction suggestions."""
        suggestions = {}
        
        # Brightness/Exposure correction
        if brightness < 0.4:
            suggestions['exposure_adjustment'] = (0.4 - brightness) * 2.0  # Boost exposure
        elif brightness > 0.7:
            suggestions['exposure_adjustment'] = (0.7 - brightness) * 2.0  # Reduce exposure
        
        # Contrast correction
        if contrast < 0.4:
            suggestions['contrast_adjustment'] = (0.5 - contrast)
        
        # Temperature correction (target daylight 5600K)
        if abs(temperature - 5600) > 200:
            temp_shift = 5600 - temperature
            suggestions['temperature_shift'] = float(np.clip(temp_shift, -2000, 2000))
        
        # Tint correction
        if abs(tint) > 0.1:
            suggestions['tint_adjustment'] = -tint * 0.5  # Counter the tint
        
        return suggestions
    
    def _apply_color_space_transform(self, rgb_frame: np.ndarray, target_space: ColorSpace) -> np.ndarray:
        """Apply OCIO color space transformation."""
        if not self.ocio_config:
            return rgb_frame
        
        try:
            # Create processor for transformation
            processor = self.ocio_config.getProcessor(
                ocio.ColorSpace.ROLE_SCENE_LINEAR,
                target_space.value
            )
            
            # Apply transformation
            cpu_processor = processor.getDefaultCPUProcessor()
            
            # Convert to float32 for processing
            float_frame = rgb_frame.astype(np.float32) / 255.0
            
            # Apply transformation
            transformed = cpu_processor.applyRGB(float_frame)
            
            # Convert back to uint8
            return np.clip(transformed * 255.0, 0, 255).astype(np.uint8)
            
        except Exception as e:
            logger.error(f"Error applying color space transform: {e}")
            return rgb_frame
    
    def _apply_white_balance(self, rgb_frame: np.ndarray, analysis: ColorAnalysisResult) -> Tuple[np.ndarray, float]:
        """Apply automatic white balance correction."""
        # Gray world assumption - average should be neutral gray
        avg_r = float(np.mean(rgb_frame[:, :, 0]))
        avg_g = float(np.mean(rgb_frame[:, :, 1]))
        avg_b = float(np.mean(rgb_frame[:, :, 2]))
        
        # Calculate correction factors
        avg_gray = (avg_r + avg_g + avg_b) / 3.0
        
        if avg_gray > 0:
            r_factor = avg_gray / avg_r if avg_r > 0 else 1.0
            g_factor = avg_gray / avg_g if avg_g > 0 else 1.0
            b_factor = avg_gray / avg_b if avg_b > 0 else 1.0
            
            # Limit correction strength to prevent overcorrection
            max_factor = 2.0
            r_factor = np.clip(r_factor, 1.0/max_factor, max_factor)
            g_factor = np.clip(g_factor, 1.0/max_factor, max_factor) 
            b_factor = np.clip(b_factor, 1.0/max_factor, max_factor)
            
            # Apply correction
            corrected = rgb_frame.copy().astype(np.float32)
            corrected[:, :, 0] *= r_factor
            corrected[:, :, 1] *= g_factor
            corrected[:, :, 2] *= b_factor
            
            # Calculate correction strength
            correction_strength = (abs(r_factor - 1.0) + abs(g_factor - 1.0) + abs(b_factor - 1.0)) / 3.0
            
            return np.clip(corrected, 0, 255).astype(np.uint8), float(correction_strength)
        
        return rgb_frame, 0.0
    
    def _apply_exposure_correction(self, rgb_frame: np.ndarray, analysis: ColorAnalysisResult) -> Tuple[np.ndarray, float]:
        """Apply automatic exposure correction."""
        target_brightness = 0.5
        current_brightness = analysis.brightness_level
        
        # Calculate exposure adjustment (in stops)
        exposure_stops = np.log2(target_brightness / max(current_brightness, 0.01))
        exposure_stops = np.clip(exposure_stops, -3.0, 3.0)  # Limit to ±3 stops
        
        # Apply exposure adjustment
        multiplier = 2.0 ** exposure_stops
        
        corrected = rgb_frame.astype(np.float32) * multiplier
        corrected = np.clip(corrected, 0, 255).astype(np.uint8)
        
        correction_strength = abs(exposure_stops) / 3.0  # Normalize to 0-1
        
        return corrected, float(correction_strength)
    
    def _apply_shadow_highlight_recovery(self, rgb_frame: np.ndarray, 
                                       shadow_recovery: float, highlight_recovery: float) -> np.ndarray:
        """Apply shadow and highlight recovery."""
        # Convert to float for processing
        float_frame = rgb_frame.astype(np.float32) / 255.0
        
        # Create luminance mask
        luminance = 0.299 * float_frame[:, :, 0] + 0.587 * float_frame[:, :, 1] + 0.114 * float_frame[:, :, 2]
        
        # Shadow recovery (boost dark areas)
        if shadow_recovery > 0:
            shadow_mask = 1.0 - luminance  # Stronger effect in darker areas
            shadow_boost = 1.0 + shadow_recovery * shadow_mask[:, :, np.newaxis]
            float_frame *= shadow_boost
        elif shadow_recovery < 0:
            shadow_mask = 1.0 - luminance
            shadow_reduce = 1.0 + shadow_recovery * shadow_mask[:, :, np.newaxis]
            float_frame *= shadow_reduce
        
        # Highlight recovery (reduce bright areas)
        if highlight_recovery > 0:
            highlight_mask = luminance  # Stronger effect in brighter areas  
            highlight_reduce = 1.0 - highlight_recovery * highlight_mask[:, :, np.newaxis]
            float_frame *= highlight_reduce
        elif highlight_recovery < 0:
            highlight_mask = luminance
            highlight_boost = 1.0 - highlight_recovery * highlight_mask[:, :, np.newaxis]
            float_frame *= highlight_boost
        
        # Ensure values stay in range
        float_frame = np.clip(float_frame, 0.0, 1.0)
        
        return (float_frame * 255.0).astype(np.uint8)
    
    def _apply_contrast_adjustment(self, rgb_frame: np.ndarray, contrast_adjustment: float) -> np.ndarray:
        """Apply contrast adjustment using S-curve."""
        # Convert to float
        float_frame = rgb_frame.astype(np.float32) / 255.0
        
        # Apply S-curve contrast adjustment
        # Positive values increase contrast, negative decrease
        if contrast_adjustment > 0:
            # Increase contrast with S-curve
            power = 1.0 + contrast_adjustment * 2.0
            float_frame = np.power(float_frame, power)
        elif contrast_adjustment < 0:
            # Decrease contrast by compressing toward middle gray
            mid_gray = 0.5
            float_frame = mid_gray + (float_frame - mid_gray) * (1.0 + contrast_adjustment)
        
        float_frame = np.clip(float_frame, 0.0, 1.0)
        return (float_frame * 255.0).astype(np.uint8)
    
    def _apply_saturation_adjustment(self, rgb_frame: np.ndarray, saturation_adjustment: float,
                                   preserve_skin_tones: bool = True) -> np.ndarray:
        """Apply saturation adjustment with optional skin tone preservation."""
        # Convert to HSV
        hsv = cv2.cvtColor(rgb_frame, cv2.COLOR_RGB2HSV).astype(np.float32)
        
        if preserve_skin_tones:
            # Create mask for skin tones
            skin_mask = self._create_skin_tone_mask(hsv)
            # Reduce saturation adjustment in skin tone areas
            saturation_multiplier = 1.0 + saturation_adjustment * (1.0 - skin_mask)
        else:
            saturation_multiplier = 1.0 + saturation_adjustment
        
        # Apply saturation adjustment
        hsv[:, :, 1] *= saturation_multiplier
        hsv[:, :, 1] = np.clip(hsv[:, :, 1], 0, 255)
        
        # Convert back to RGB
        return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB)
    
    def _apply_temperature_tint_adjustment(self, rgb_frame: np.ndarray, 
                                         temperature_shift: float, tint_adjustment: float) -> np.ndarray:
        """Apply color temperature and tint adjustments."""
        float_frame = rgb_frame.astype(np.float32) / 255.0
        
        # Temperature adjustment (warm/cool)
        if temperature_shift != 0:
            # Positive shift = warmer (more red/yellow), negative = cooler (more blue)
            temp_factor = temperature_shift / 5000.0  # Normalize
            
            if temp_factor > 0:  # Warmer
                float_frame[:, :, 0] *= (1.0 + temp_factor * 0.3)  # Increase red
                float_frame[:, :, 2] *= (1.0 - temp_factor * 0.2)  # Decrease blue
            else:  # Cooler
                float_frame[:, :, 0] *= (1.0 + temp_factor * 0.3)  # Decrease red
                float_frame[:, :, 2] *= (1.0 - temp_factor * 0.2)  # Increase blue
        
        # Tint adjustment (green/magenta)
        if tint_adjustment != 0:
            if tint_adjustment > 0:  # More green
                float_frame[:, :, 1] *= (1.0 + tint_adjustment * 0.2)
            else:  # More magenta
                float_frame[:, :, 0] *= (1.0 + abs(tint_adjustment) * 0.1)  # Boost red
                float_frame[:, :, 2] *= (1.0 + abs(tint_adjustment) * 0.1)  # Boost blue
        
        float_frame = np.clip(float_frame, 0.0, 1.0)
        return (float_frame * 255.0).astype(np.uint8)
    
    def _apply_gamma_correction(self, rgb_frame: np.ndarray, gamma: float) -> np.ndarray:
        """Apply gamma correction."""
        float_frame = rgb_frame.astype(np.float32) / 255.0
        
        # Apply gamma curve
        corrected = np.power(float_frame, 1.0 / gamma)
        corrected = np.clip(corrected, 0.0, 1.0)
        
        return (corrected * 255.0).astype(np.uint8)
    
    def _create_skin_tone_mask(self, hsv_frame: np.ndarray) -> np.ndarray:
        """Create mask for skin tone areas."""
        h, s, v = hsv_frame[:, :, 0], hsv_frame[:, :, 1], hsv_frame[:, :, 2]
        
        # Skin tone ranges in HSV (normalized to 0-255)
        hue_min, hue_max = int(self.skin_tone_ranges[0][0] * 179), int(self.skin_tone_ranges[0][1] * 179)
        sat_min, sat_max = int(self.skin_tone_ranges[1][0] * 255), int(self.skin_tone_ranges[1][1] * 255)
        val_min, val_max = int(self.skin_tone_ranges[2][0] * 255), int(self.skin_tone_ranges[2][1] * 255)
        
        # Create mask
        mask = ((h >= hue_min) & (h <= hue_max) & 
                (s >= sat_min) & (s <= sat_max) & 
                (v >= val_min) & (v <= val_max))
        
        return mask.astype(np.float32)