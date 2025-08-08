"""
LUT Optimizer
============

Optimizes Look-Up Tables (LUTs) for color grading based on engagement performance.
Learns which color grading styles work best for different content types and platforms,
automatically generating and optimizing LUTs for maximum visual appeal.
"""

from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import torch
import torch.nn as nn
import cv2
import logging
from collections import defaultdict

logger = logging.getLogger(__name__)


class LUTOptimizer:
    """Optimizes LUTs for color grading based on performance data."""
    
    def __init__(self, model_path: Optional[str] = None):
        """Initialize LUT optimizer."""
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Initialize components
        self.lut_generator = LUTGenerator()
        self.color_analyzer = ColorGradingAnalyzer()
        self.effectiveness_predictor = self._init_effectiveness_predictor(model_path)
        self.platform_lut_preferences = PlatformLUTPreferences()
        
        # Learning data
        self.lut_performance = defaultdict(list)
        self.optimized_luts = {}
        self.color_mapping_history = defaultdict(list)
        
        # Standard LUT size (typically 64x64x64 for RGB)
        self.lut_size = 64
        
    def _init_effectiveness_predictor(self, model_path: Optional[str]) -> nn.Module:
        """Initialize LUT effectiveness prediction model."""
        model = LUTEffectivenessNet()
        
        if model_path:
            try:
                model.load_state_dict(torch.load(model_path, map_location=self.device))
                logger.info(f"Loaded LUT model from {model_path}")
            except Exception as e:
                logger.warning(f"Could not load model from {model_path}: {e}")
        
        model.to(self.device)
        model.eval()
        return model
    
    def optimize_lut_for_content(self, frames: List[np.ndarray],
                               engagement_data: Optional[Dict[str, float]] = None,
                               platform: str = 'general',
                               content_type: str = 'general') -> Dict[str, Any]:
        """Optimize LUT for specific content and platform."""
        optimization_result = {
            'current_color_analysis': {},
            'optimal_lut': None,
            'lut_adjustments': {},
            'predicted_improvement': 0.0,
            'platform_optimization': {},
            'recommendations': []
        }
        
        try:
            if not frames:
                logger.warning("No frames provided for LUT optimization")
                return optimization_result
            
            # Analyze current color characteristics
            color_analysis = self.color_analyzer.analyze_color_characteristics(frames)
            optimization_result['current_color_analysis'] = color_analysis
            
            # Generate optimal LUT
            optimal_lut = self._generate_optimal_lut(color_analysis, platform, content_type)
            optimization_result['optimal_lut'] = optimal_lut
            
            # Calculate LUT adjustments needed
            lut_adjustments = self._calculate_lut_adjustments(color_analysis, optimal_lut)
            optimization_result['lut_adjustments'] = lut_adjustments
            
            # Predict improvement from LUT optimization
            predicted_improvement = self._predict_lut_improvement(
                color_analysis, optimal_lut, platform, content_type
            )
            optimization_result['predicted_improvement'] = predicted_improvement
            
            # Platform-specific optimization
            platform_optimization = self.platform_lut_preferences.optimize_for_platform(
                color_analysis, platform
            )
            optimization_result['platform_optimization'] = platform_optimization
            
            # Generate recommendations
            recommendations = self._generate_lut_recommendations(
                color_analysis, optimal_lut, platform, content_type
            )
            optimization_result['recommendations'] = recommendations
            
            # Learn from engagement data
            if engagement_data:
                self._learn_from_engagement(optimization_result, engagement_data, platform, content_type)
            
        except Exception as e:
            logger.error(f"Error in LUT optimization: {e}")
            optimization_result['error'] = str(e)
        
        return optimization_result
    
    def _generate_optimal_lut(self, color_analysis: Dict[str, Any],
                            platform: str, content_type: str) -> np.ndarray:
        """Generate optimal LUT based on color analysis and platform."""
        # Create base identity LUT
        lut = self.lut_generator.create_identity_lut(self.lut_size)
        
        # Apply optimizations based on analysis
        lut = self._apply_brightness_optimization(lut, color_analysis, platform)
        lut = self._apply_contrast_optimization(lut, color_analysis, platform)
        lut = self._apply_saturation_optimization(lut, color_analysis, platform)
        lut = self._apply_color_balance_optimization(lut, color_analysis, platform)
        lut = self._apply_platform_specific_optimization(lut, platform)
        lut = self._apply_content_type_optimization(lut, content_type)
        
        return lut
    
    def _apply_brightness_optimization(self, lut: np.ndarray, 
                                     color_analysis: Dict[str, Any],
                                     platform: str) -> np.ndarray:
        """Apply brightness optimization to LUT."""
        current_brightness = color_analysis.get('brightness', {}).get('mean', 0.5)
        
        # Platform-specific brightness targets
        target_brightness = {
            'tiktok': 0.6,     # Slightly brighter for mobile viewing
            'instagram': 0.65,  # Bright and appealing
            'youtube': 0.55     # Professional, not too bright
        }.get(platform, 0.6)
        
        brightness_adjustment = target_brightness - current_brightness
        
        if abs(brightness_adjustment) > 0.1:  # Only adjust if significant difference
            # Apply gamma correction for brightness
            gamma = 1.0 + brightness_adjustment * 2  # Convert to gamma value
            gamma = max(0.3, min(3.0, gamma))  # Clamp gamma
            
            # Apply gamma to LUT
            lut_normalized = lut / 255.0
            lut_adjusted = np.power(lut_normalized, 1.0 / gamma)
            lut = (lut_adjusted * 255.0).astype(np.uint8)
        
        return lut
    
    def _apply_contrast_optimization(self, lut: np.ndarray,
                                   color_analysis: Dict[str, Any],
                                   platform: str) -> np.ndarray:
        """Apply contrast optimization to LUT."""
        current_contrast = color_analysis.get('contrast', {}).get('std', 0.5)
        
        # Platform-specific contrast targets
        target_contrast = {
            'tiktok': 0.7,     # High contrast for impact
            'instagram': 0.5,  # Moderate contrast for aesthetics
            'youtube': 0.6     # Good contrast for clarity
        }.get(platform, 0.6)
        
        contrast_adjustment = target_contrast - current_contrast
        
        if abs(contrast_adjustment) > 0.1:
            # Apply S-curve for contrast adjustment
            contrast_factor = 1.0 + contrast_adjustment
            contrast_factor = max(0.5, min(2.0, contrast_factor))
            
            # Create S-curve adjustment
            lut_normalized = lut / 255.0
            lut_adjusted = self._apply_s_curve(lut_normalized, contrast_factor)
            lut = (lut_adjusted * 255.0).astype(np.uint8)
        
        return lut
    
    def _apply_saturation_optimization(self, lut: np.ndarray,
                                     color_analysis: Dict[str, Any],
                                     platform: str) -> np.ndarray:
        """Apply saturation optimization to LUT."""
        current_saturation = color_analysis.get('saturation', {}).get('mean', 0.5)
        
        # Platform-specific saturation targets
        target_saturation = {
            'tiktok': 0.8,     # High saturation for vibrancy
            'instagram': 0.6,  # Moderate saturation for aesthetics
            'youtube': 0.5     # Natural saturation
        }.get(platform, 0.6)
        
        saturation_adjustment = target_saturation - current_saturation
        
        if abs(saturation_adjustment) > 0.1:
            saturation_factor = 1.0 + saturation_adjustment
            saturation_factor = max(0.2, min(2.0, saturation_factor))
            
            # Apply saturation adjustment through HSV conversion
            lut = self._adjust_lut_saturation(lut, saturation_factor)
        
        return lut
    
    def _apply_color_balance_optimization(self, lut: np.ndarray,
                                        color_analysis: Dict[str, Any],
                                        platform: str) -> np.ndarray:
        """Apply color balance optimization to LUT."""
        color_balance = color_analysis.get('color_balance', {})
        
        # Check for color casts
        red_bias = color_balance.get('red_bias', 0.0)
        green_bias = color_balance.get('green_bias', 0.0)
        blue_bias = color_balance.get('blue_bias', 0.0)
        
        # Correct color casts
        if abs(red_bias) > 0.1 or abs(green_bias) > 0.1 or abs(blue_bias) > 0.1:
            # Apply color balance correction
            correction_factors = [
                1.0 - red_bias * 0.5,
                1.0 - green_bias * 0.5,
                1.0 - blue_bias * 0.5
            ]
            
            # Ensure factors are reasonable
            correction_factors = [max(0.5, min(1.5, factor)) for factor in correction_factors]
            
            # Apply correction to LUT
            for i in range(3):  # RGB channels
                lut[:, :, :, i] = np.clip(lut[:, :, :, i] * correction_factors[i], 0, 255)
        
        return lut
    
    def _apply_platform_specific_optimization(self, lut: np.ndarray, platform: str) -> np.ndarray:
        """Apply platform-specific LUT optimizations."""
        if platform == 'tiktok':
            # TikTok: Boost vibrancy and punch
            lut = self._boost_vibrancy(lut, factor=1.2)
            lut = self._add_punch(lut, factor=1.1)
        
        elif platform == 'instagram':
            # Instagram: Add warmth and softness
            lut = self._add_warmth(lut, factor=1.15)
            lut = self._add_softness(lut, factor=1.1)
        
        elif platform == 'youtube':
            # YouTube: Professional, clean look
            lut = self._enhance_clarity(lut, factor=1.1)
            lut = self._balance_colors(lut)
        
        return lut
    
    def _apply_content_type_optimization(self, lut: np.ndarray, content_type: str) -> np.ndarray:
        """Apply content-type-specific LUT optimizations."""
        if content_type == 'beauty':
            lut = self._beauty_optimization(lut)
        elif content_type == 'food':
            lut = self._food_optimization(lut)
        elif content_type == 'landscape':
            lut = self._landscape_optimization(lut)
        elif content_type == 'portrait':
            lut = self._portrait_optimization(lut)
        
        return lut
    
    def _calculate_lut_adjustments(self, color_analysis: Dict[str, Any],
                                 optimal_lut: np.ndarray) -> Dict[str, float]:
        """Calculate the adjustments made in the optimal LUT."""
        identity_lut = self.lut_generator.create_identity_lut(self.lut_size)
        
        # Calculate difference between optimal and identity LUT
        lut_diff = optimal_lut.astype(np.float32) - identity_lut.astype(np.float32)
        
        adjustments = {
            'brightness_adjustment': float(np.mean(lut_diff) / 255.0),
            'contrast_adjustment': float(np.std(lut_diff) / 255.0),
            'red_adjustment': float(np.mean(lut_diff[:, :, :, 0]) / 255.0),
            'green_adjustment': float(np.mean(lut_diff[:, :, :, 1]) / 255.0),
            'blue_adjustment': float(np.mean(lut_diff[:, :, :, 2]) / 255.0),
            'total_adjustment_magnitude': float(np.mean(np.abs(lut_diff)) / 255.0)
        }
        
        return adjustments
    
    def _predict_lut_improvement(self, color_analysis: Dict[str, Any],
                               optimal_lut: np.ndarray,
                               platform: str, content_type: str) -> float:
        """Predict improvement from applying the optimal LUT."""
        # Extract features for prediction
        features = self._extract_lut_prediction_features(
            color_analysis, optimal_lut, platform, content_type
        )
        features_tensor = torch.FloatTensor(features).unsqueeze(0).to(self.device)
        
        with torch.no_grad():
            prediction = self.effectiveness_predictor(features_tensor)
            improvement = torch.sigmoid(prediction).item()
        
        return float(improvement)
    
    def _extract_lut_prediction_features(self, color_analysis: Dict[str, Any],
                                       optimal_lut: np.ndarray,
                                       platform: str, content_type: str) -> List[float]:
        """Extract features for LUT improvement prediction."""
        features = []
        
        # Current color characteristics
        brightness = color_analysis.get('brightness', {})
        features.extend([
            brightness.get('mean', 0.5),
            brightness.get('std', 0.0)
        ])
        
        contrast = color_analysis.get('contrast', {})
        features.extend([
            contrast.get('std', 0.5),
            contrast.get('range', 0.5)
        ])
        
        saturation = color_analysis.get('saturation', {})
        features.extend([
            saturation.get('mean', 0.5),
            saturation.get('std', 0.0)
        ])
        
        color_balance = color_analysis.get('color_balance', {})
        features.extend([
            color_balance.get('red_bias', 0.0),
            color_balance.get('green_bias', 0.0),
            color_balance.get('blue_bias', 0.0)
        ])
        
        # LUT adjustment magnitude
        identity_lut = self.lut_generator.create_identity_lut(self.lut_size)
        lut_diff = optimal_lut.astype(np.float32) - identity_lut.astype(np.float32)
        adjustment_magnitude = np.mean(np.abs(lut_diff)) / 255.0
        features.append(adjustment_magnitude)
        
        # Platform encoding
        platform_encoding = [0.0, 0.0, 0.0]
        if platform == 'tiktok':
            platform_encoding[0] = 1.0
        elif platform == 'instagram':
            platform_encoding[1] = 1.0
        elif platform == 'youtube':
            platform_encoding[2] = 1.0
        features.extend(platform_encoding)
        
        # Content type encoding
        content_types = ['general', 'beauty', 'food', 'landscape', 'portrait']
        content_encoding = [1.0 if content_type == ct else 0.0 for ct in content_types]
        features.extend(content_encoding)
        
        # Pad to expected dimension
        target_dim = 32
        if len(features) < target_dim:
            features.extend([0.0] * (target_dim - len(features)))
        
        return features[:target_dim]
    
    def _generate_lut_recommendations(self, color_analysis: Dict[str, Any],
                                    optimal_lut: np.ndarray,
                                    platform: str, content_type: str) -> List[Dict[str, Any]]:
        """Generate LUT optimization recommendations."""
        recommendations = []
        
        # Calculate adjustments
        adjustments = self._calculate_lut_adjustments(color_analysis, optimal_lut)
        
        # Brightness recommendations
        brightness_adj = adjustments.get('brightness_adjustment', 0.0)
        if abs(brightness_adj) > 0.1:
            recommendations.append({
                'parameter': 'brightness',
                'adjustment': float(brightness_adj),
                'description': f'Adjust brightness by {brightness_adj:+.2f} for {platform}',
                'priority': 'high' if abs(brightness_adj) > 0.2 else 'medium',
                'expected_improvement': min(0.15, abs(brightness_adj))
            })
        
        # Contrast recommendations
        contrast_adj = adjustments.get('contrast_adjustment', 0.0)
        if abs(contrast_adj) > 0.1:
            recommendations.append({
                'parameter': 'contrast',
                'adjustment': float(contrast_adj),
                'description': f'Adjust contrast by {contrast_adj:+.2f} for better impact',
                'priority': 'medium',
                'expected_improvement': min(0.12, abs(contrast_adj))
            })
        
        # Color balance recommendations
        red_adj = adjustments.get('red_adjustment', 0.0)
        green_adj = adjustments.get('green_adjustment', 0.0)
        blue_adj = adjustments.get('blue_adjustment', 0.0)
        
        if max(abs(red_adj), abs(green_adj), abs(blue_adj)) > 0.1:
            recommendations.append({
                'parameter': 'color_balance',
                'adjustments': {
                    'red': float(red_adj),
                    'green': float(green_adj),
                    'blue': float(blue_adj)
                },
                'description': 'Correct color balance for natural appearance',
                'priority': 'medium',
                'expected_improvement': 0.1
            })
        
        # Platform-specific recommendations
        platform_recs = self._get_platform_lut_recommendations(platform)
        recommendations.extend(platform_recs)
        
        return recommendations
    
    def _get_platform_lut_recommendations(self, platform: str) -> List[Dict[str, Any]]:
        """Get platform-specific LUT recommendations."""
        recommendations = []
        
        if platform == 'tiktok':
            recommendations.append({
                'parameter': 'platform_optimization',
                'description': 'Apply TikTok-optimized color grading',
                'specific_actions': [
                    'Boost saturation for vibrancy',
                    'Increase contrast for impact',
                    'Enhance colors for mobile viewing'
                ],
                'priority': 'medium',
                'expected_improvement': 0.15
            })
        
        elif platform == 'instagram':
            recommendations.append({
                'parameter': 'platform_optimization',
                'description': 'Apply Instagram-optimized color grading',
                'specific_actions': [
                    'Add warmth for aesthetic appeal',
                    'Soften harsh contrasts',
                    'Optimize for feed viewing'
                ],
                'priority': 'medium',
                'expected_improvement': 0.12
            })
        
        elif platform == 'youtube':
            recommendations.append({
                'parameter': 'platform_optimization',
                'description': 'Apply YouTube-optimized color grading',
                'specific_actions': [
                    'Maintain natural colors',
                    'Ensure thumbnail clarity',
                    'Professional color balance'
                ],
                'priority': 'medium',
                'expected_improvement': 0.1
            })
        
        return recommendations
    
    def _learn_from_engagement(self, optimization_result: Dict[str, Any],
                             engagement_data: Dict[str, float],
                             platform: str, content_type: str):
        """Learn from engagement data to improve LUT optimization."""
        try:
            engagement_score = engagement_data.get('overall_engagement', 0.5)
            
            learning_entry = {
                'engagement_score': engagement_score,
                'predicted_improvement': optimization_result['predicted_improvement'],
                'lut_adjustments': optimization_result['lut_adjustments'],
                'color_analysis': optimization_result['current_color_analysis'],
                'timestamp': np.datetime64('now')
            }
            
            key = f"{platform}_{content_type}"
            self.lut_performance[key].append(learning_entry)
            
            # Update optimized LUTs based on performance
            if engagement_score > 0.7:  # High performing content
                self.optimized_luts[key] = optimization_result['optimal_lut']
            
        except Exception as e:
            logger.error(f"Error learning from engagement data: {e}")
    
    # LUT manipulation helper methods
    def _apply_s_curve(self, normalized_lut: np.ndarray, contrast_factor: float) -> np.ndarray:
        """Apply S-curve for contrast adjustment."""
        # S-curve formula: output = input^gamma where gamma varies by input
        midpoint = 0.5
        
        # Create S-curve
        s_curve = np.zeros_like(normalized_lut)
        
        # Lower half (shadows)
        lower_mask = normalized_lut <= midpoint
        s_curve[lower_mask] = 0.5 * np.power(2 * normalized_lut[lower_mask], contrast_factor)
        
        # Upper half (highlights)
        upper_mask = normalized_lut > midpoint
        s_curve[upper_mask] = 1.0 - 0.5 * np.power(2 * (1 - normalized_lut[upper_mask]), contrast_factor)
        
        return s_curve
    
    def _adjust_lut_saturation(self, lut: np.ndarray, saturation_factor: float) -> np.ndarray:
        """Adjust saturation in LUT through HSV manipulation."""
        # This is a simplified saturation adjustment
        # In practice, would convert each LUT entry through HSV
        
        # Convert to float for processing
        lut_float = lut.astype(np.float32) / 255.0
        
        # Simple saturation boost by moving away from grayscale
        gray = np.mean(lut_float, axis=3, keepdims=True)
        lut_adjusted = gray + (lut_float - gray) * saturation_factor
        
        # Clamp values
        lut_adjusted = np.clip(lut_adjusted, 0.0, 1.0)
        
        return (lut_adjusted * 255.0).astype(np.uint8)
    
    def _boost_vibrancy(self, lut: np.ndarray, factor: float) -> np.ndarray:
        """Boost vibrancy in LUT."""
        return self._adjust_lut_saturation(lut, factor)
    
    def _add_punch(self, lut: np.ndarray, factor: float) -> np.ndarray:
        """Add punch to LUT through contrast boost."""
        lut_normalized = lut / 255.0
        lut_punchy = self._apply_s_curve(lut_normalized, factor)
        return (lut_punchy * 255.0).astype(np.uint8)
    
    def _add_warmth(self, lut: np.ndarray, factor: float) -> np.ndarray:
        """Add warmth to LUT by boosting reds and reducing blues."""
        lut_adjusted = lut.copy().astype(np.float32)
        
        # Boost reds slightly
        lut_adjusted[:, :, :, 0] *= factor
        
        # Reduce blues slightly
        lut_adjusted[:, :, :, 2] /= factor
        
        return np.clip(lut_adjusted, 0, 255).astype(np.uint8)
    
    def _add_softness(self, lut: np.ndarray, factor: float) -> np.ndarray:
        """Add softness by slightly reducing contrast."""
        lut_normalized = lut / 255.0
        lut_soft = self._apply_s_curve(lut_normalized, 1.0 / factor)
        return (lut_soft * 255.0).astype(np.uint8)
    
    def _enhance_clarity(self, lut: np.ndarray, factor: float) -> np.ndarray:
        """Enhance clarity through subtle contrast boost."""
        return self._add_punch(lut, factor)
    
    def _balance_colors(self, lut: np.ndarray) -> np.ndarray:
        """Balance colors in LUT."""
        # Ensure no channel is significantly different
        channel_means = [np.mean(lut[:, :, :, i]) for i in range(3)]
        overall_mean = np.mean(channel_means)
        
        # Adjust channels toward overall mean
        for i in range(3):
            if abs(channel_means[i] - overall_mean) > 5:  # Threshold
                adjustment = (overall_mean - channel_means[i]) * 0.1  # Gentle adjustment
                lut[:, :, :, i] = np.clip(lut[:, :, :, i] + adjustment, 0, 255)
        
        return lut
    
    def _beauty_optimization(self, lut: np.ndarray) -> np.ndarray:
        """Optimize LUT for beauty content."""
        # Add warmth and softness
        lut = self._add_warmth(lut, 1.1)
        lut = self._add_softness(lut, 1.1)
        return lut
    
    def _food_optimization(self, lut: np.ndarray) -> np.ndarray:
        """Optimize LUT for food content."""
        # Boost reds and oranges, enhance appetite appeal
        lut = self._add_warmth(lut, 1.2)
        lut = self._boost_vibrancy(lut, 1.15)
        return lut
    
    def _landscape_optimization(self, lut: np.ndarray) -> np.ndarray:
        """Optimize LUT for landscape content."""
        # Enhance blues and greens, boost clarity
        lut = self._enhance_clarity(lut, 1.1)
        return lut
    
    def _portrait_optimization(self, lut: np.ndarray) -> np.ndarray:
        """Optimize LUT for portrait content."""
        # Warm skin tones, soften
        lut = self._add_warmth(lut, 1.05)
        lut = self._add_softness(lut, 1.05)
        return lut


class LUTEffectivenessNet(nn.Module):
    """Neural network for predicting LUT effectiveness."""
    
    def __init__(self, input_dim: int = 32):
        super().__init__()
        
        self.network = nn.Sequential(
            nn.Linear(input_dim, 64),
            nn.BatchNorm1d(64),
            nn.ReLU(),
            nn.Dropout(0.3),
            
            nn.Linear(64, 32),
            nn.BatchNorm1d(32),
            nn.ReLU(),
            nn.Dropout(0.3),
            
            nn.Linear(32, 16),
            nn.BatchNorm1d(16),
            nn.ReLU(),
            
            nn.Linear(16, 1)
        )
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.network(x)


class LUTGenerator:
    """Generates and manipulates LUTs."""
    
    def create_identity_lut(self, size: int = 64) -> np.ndarray:
        """Create identity LUT of specified size."""
        lut = np.zeros((size, size, size, 3), dtype=np.uint8)
        
        for r in range(size):
            for g in range(size):
                for b in range(size):
                    lut[r, g, b, 0] = int(r * 255 / (size - 1))  # Red
                    lut[r, g, b, 1] = int(g * 255 / (size - 1))  # Green
                    lut[r, g, b, 2] = int(b * 255 / (size - 1))  # Blue
        
        return lut
    
    def apply_lut_to_image(self, image: np.ndarray, lut: np.ndarray) -> np.ndarray:
        """Apply LUT to image."""
        # This is a simplified LUT application
        # In practice, would use proper 3D interpolation
        
        lut_size = lut.shape[0]
        scale_factor = (lut_size - 1) / 255.0
        
        # Get LUT indices for each pixel
        r_indices = (image[:, :, 0] * scale_factor).astype(np.int32)
        g_indices = (image[:, :, 1] * scale_factor).astype(np.int32)
        b_indices = (image[:, :, 2] * scale_factor).astype(np.int32)
        
        # Clamp indices
        r_indices = np.clip(r_indices, 0, lut_size - 1)
        g_indices = np.clip(g_indices, 0, lut_size - 1)
        b_indices = np.clip(b_indices, 0, lut_size - 1)
        
        # Apply LUT
        result = np.zeros_like(image)
        result[:, :, 0] = lut[r_indices, g_indices, b_indices, 0]
        result[:, :, 1] = lut[r_indices, g_indices, b_indices, 1]
        result[:, :, 2] = lut[r_indices, g_indices, b_indices, 2]
        
        return result


class ColorGradingAnalyzer:
    """Analyzes color grading characteristics of video content."""
    
    def analyze_color_characteristics(self, frames: List[np.ndarray]) -> Dict[str, Any]:
        """Analyze color characteristics across frames."""
        if not frames:
            return {}
        
        analysis = {
            'brightness': {},
            'contrast': {},
            'saturation': {},
            'color_balance': {},
            'color_temperature': {},
            'dynamic_range': {}
        }
        
        # Analyze representative frame (middle frame)
        frame = frames[len(frames) // 2]
        
        # Brightness analysis
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        analysis['brightness'] = {
            'mean': float(np.mean(gray) / 255.0),
            'std': float(np.std(gray) / 255.0),
            'histogram': np.histogram(gray, bins=64)[0].tolist()
        }
        
        # Contrast analysis
        analysis['contrast'] = {
            'std': float(np.std(gray) / 255.0),
            'range': float((np.max(gray) - np.min(gray)) / 255.0)
        }
        
        # Saturation analysis
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        analysis['saturation'] = {
            'mean': float(np.mean(hsv[:, :, 1]) / 255.0),
            'std': float(np.std(hsv[:, :, 1]) / 255.0)
        }
        
        # Color balance analysis
        b_mean = np.mean(frame[:, :, 0])
        g_mean = np.mean(frame[:, :, 1])
        r_mean = np.mean(frame[:, :, 2])
        total_mean = (b_mean + g_mean + r_mean) / 3
        
        analysis['color_balance'] = {
            'red_bias': float((r_mean - total_mean) / 255.0),
            'green_bias': float((g_mean - total_mean) / 255.0),
            'blue_bias': float((b_mean - total_mean) / 255.0)
        }
        
        # Color temperature analysis
        analysis['color_temperature'] = {
            'warmth': float((r_mean - b_mean) / 255.0),
            'tint': float((g_mean - (r_mean + b_mean) / 2) / 255.0)
        }
        
        # Dynamic range analysis
        analysis['dynamic_range'] = {
            'shadows': float(np.percentile(gray, 10) / 255.0),
            'highlights': float(np.percentile(gray, 90) / 255.0),
            'midtones': float(np.percentile(gray, 50) / 255.0)
        }
        
        return analysis


class PlatformLUTPreferences:
    """Manages platform-specific LUT preferences."""
    
    def __init__(self):
        self.platform_preferences = {
            'tiktok': {
                'brightness_target': 0.6,
                'contrast_target': 0.7,
                'saturation_target': 0.8,
                'warmth_preference': 0.1,
                'vibrancy_boost': 1.2
            },
            'instagram': {
                'brightness_target': 0.65,
                'contrast_target': 0.5,
                'saturation_target': 0.6,
                'warmth_preference': 0.15,
                'vibrancy_boost': 1.1
            },
            'youtube': {
                'brightness_target': 0.55,
                'contrast_target': 0.6,
                'saturation_target': 0.5,
                'warmth_preference': 0.05,
                'vibrancy_boost': 1.0
            }
        }
    
    def optimize_for_platform(self, color_analysis: Dict[str, Any], 
                            platform: str) -> Dict[str, Any]:
        """Optimize color grading for specific platform."""
        preferences = self.platform_preferences.get(platform, self.platform_preferences['youtube'])
        
        optimization = {
            'target_adjustments': {},
            'compatibility_score': 0.0,
            'recommendations': []
        }
        
        # Calculate target adjustments
        current_brightness = color_analysis.get('brightness', {}).get('mean', 0.5)
        target_brightness = preferences['brightness_target']
        optimization['target_adjustments']['brightness'] = target_brightness - current_brightness
        
        current_contrast = color_analysis.get('contrast', {}).get('std', 0.5)
        target_contrast = preferences['contrast_target']
        optimization['target_adjustments']['contrast'] = target_contrast - current_contrast
        
        current_saturation = color_analysis.get('saturation', {}).get('mean', 0.5)
        target_saturation = preferences['saturation_target']
        optimization['target_adjustments']['saturation'] = target_saturation - current_saturation
        
        # Calculate compatibility score
        brightness_diff = abs(current_brightness - target_brightness)
        contrast_diff = abs(current_contrast - target_contrast)
        saturation_diff = abs(current_saturation - target_saturation)
        
        compatibility_score = 1.0 - (brightness_diff + contrast_diff + saturation_diff) / 3
        optimization['compatibility_score'] = float(max(0.0, compatibility_score))
        
        return optimization