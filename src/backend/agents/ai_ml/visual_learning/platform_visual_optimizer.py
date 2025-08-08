"""
Platform Visual Optimizer
=========================

Optimizes visual content for specific platforms (TikTok, Instagram, YouTube).
Learns platform-specific preferences and automatically adjusts visual parameters
for maximum engagement on each platform.
"""

from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import torch
import torch.nn as nn
import cv2
import logging
from collections import defaultdict

logger = logging.getLogger(__name__)


class PlatformVisualOptimizer:
    """Optimizes visual content for platform-specific preferences."""
    
    def __init__(self, model_path: Optional[str] = None):
        """Initialize platform visual optimizer."""
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Initialize platform-specific optimizers
        self.platform_analyzers = {
            'tiktok': TikTokVisualAnalyzer(),
            'instagram': InstagramVisualAnalyzer(),
            'youtube': YouTubeVisualAnalyzer()
        }
        
        self.optimization_model = self._init_optimization_model(model_path)
        self.platform_preferences = self._init_platform_preferences()
        self.performance_tracker = PlatformPerformanceTracker()
        
        # Learning data
        self.optimization_history = defaultdict(list)
        self.platform_performance = {}
    
    def _init_optimization_model(self, model_path: Optional[str]) -> nn.Module:
        """Initialize visual optimization model."""
        model = PlatformOptimizationNet()
        
        if model_path:
            try:
                model.load_state_dict(torch.load(model_path, map_location=self.device))
                logger.info(f"Loaded optimization model from {model_path}")
            except Exception as e:
                logger.warning(f"Could not load model from {model_path}: {e}")
        
        model.to(self.device)
        model.eval()
        return model
    
    def _init_platform_preferences(self) -> Dict[str, Dict[str, Any]]:
        """Initialize platform-specific visual preferences."""
        return {
            'tiktok': {
                'aspect_ratio': (9, 16),  # Vertical
                'color_saturation': 0.8,  # High saturation
                'contrast': 0.7,          # High contrast
                'brightness': 0.6,        # Moderate brightness
                'motion_preference': 'high',
                'text_overlay_tolerance': 'high',
                'aesthetic_style': 'vibrant',
                'composition_style': 'dynamic'
            },
            'instagram': {
                'aspect_ratio': (1, 1),   # Square (or 4:5)
                'color_saturation': 0.6,  # Moderate saturation
                'contrast': 0.5,          # Moderate contrast
                'brightness': 0.7,        # Higher brightness
                'motion_preference': 'medium',
                'text_overlay_tolerance': 'medium',
                'aesthetic_style': 'aesthetic',
                'composition_style': 'balanced'
            },
            'youtube': {
                'aspect_ratio': (16, 9),  # Horizontal
                'color_saturation': 0.5,  # Professional saturation
                'contrast': 0.6,          # Good contrast
                'brightness': 0.6,        # Balanced brightness
                'motion_preference': 'medium',
                'text_overlay_tolerance': 'low',
                'aesthetic_style': 'professional',
                'composition_style': 'cinematic'
            }
        }
    
    def optimize_for_platform(self, frames: List[np.ndarray],
                            platform: str,
                            engagement_data: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
        """Optimize visual content for specific platform."""
        optimization_result = {
            'platform': platform,
            'current_scores': {},
            'optimization_recommendations': [],
            'predicted_improvements': {},
            'optimized_parameters': {},
            'compatibility_score': 0.0
        }
        
        try:
            if platform not in self.platform_analyzers:
                logger.warning(f"Unsupported platform: {platform}")
                return optimization_result
            
            # Analyze current visual characteristics
            current_analysis = self._analyze_current_visuals(frames, platform)
            optimization_result['current_scores'] = current_analysis
            
            # Get platform-specific analyzer
            analyzer = self.platform_analyzers[platform]
            
            # Analyze platform compatibility
            compatibility = analyzer.analyze_compatibility(frames, current_analysis)
            optimization_result['compatibility_score'] = float(compatibility['overall_score'])
            
            # Generate optimization recommendations
            recommendations = self._generate_optimization_recommendations(
                current_analysis, platform, compatibility
            )
            optimization_result['optimization_recommendations'] = recommendations
            
            # Predict improvements
            improvements = self._predict_optimization_improvements(
                current_analysis, recommendations, platform
            )
            optimization_result['predicted_improvements'] = improvements
            
            # Calculate optimized parameters
            optimized_params = self._calculate_optimized_parameters(
                current_analysis, recommendations, platform
            )
            optimization_result['optimized_parameters'] = optimized_params
            
            # Learn from engagement data
            if engagement_data:
                self._learn_from_engagement(optimization_result, engagement_data, platform)
            
        except Exception as e:
            logger.error(f"Error in platform optimization: {e}")
            optimization_result['error'] = str(e)
        
        return optimization_result
    
    def _analyze_current_visuals(self, frames: List[np.ndarray], platform: str) -> Dict[str, float]:
        """Analyze current visual characteristics."""
        analysis = {}
        
        if not frames:
            return analysis
        
        # Analyze representative frame (middle frame)
        frame = frames[len(frames) // 2]
        
        # Color analysis
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        analysis['saturation'] = float(np.mean(hsv[:, :, 1]) / 255.0)
        analysis['brightness'] = float(np.mean(hsv[:, :, 2]) / 255.0)
        
        # Contrast analysis
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        analysis['contrast'] = float(np.std(gray) / 255.0)
        
        # Aspect ratio analysis
        h, w = frame.shape[:2]
        analysis['aspect_ratio'] = float(w / h)
        
        # Motion analysis across frames
        if len(frames) > 1:
            motion_scores = []
            for i in range(1, len(frames)):
                prev_gray = cv2.cvtColor(frames[i-1], cv2.COLOR_BGR2GRAY)
                curr_gray = cv2.cvtColor(frames[i], cv2.COLOR_BGR2GRAY)
                diff = cv2.absdiff(prev_gray, curr_gray)
                motion_score = np.mean(diff) / 255.0
                motion_scores.append(motion_score)
            
            analysis['motion_level'] = float(np.mean(motion_scores))
        else:
            analysis['motion_level'] = 0.0
        
        # Composition analysis
        analysis['composition_score'] = self._analyze_composition_quality(frame)
        
        # Visual complexity
        analysis['visual_complexity'] = self._calculate_visual_complexity(frame)
        
        # Edge density
        edges = cv2.Canny(gray, 50, 150)
        analysis['edge_density'] = float(np.sum(edges > 0) / edges.size)
        
        return analysis
    
    def _analyze_composition_quality(self, frame: np.ndarray) -> float:
        """Analyze composition quality of frame."""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape
        
        # Rule of thirds score
        thirds_score = self._calculate_rule_of_thirds_score(gray)
        
        # Balance score
        balance_score = self._calculate_balance_score(gray)
        
        # Overall composition
        composition_score = (thirds_score * 0.6 + balance_score * 0.4)
        return float(composition_score)
    
    def _calculate_rule_of_thirds_score(self, gray: np.ndarray) -> float:
        """Calculate rule of thirds adherence score."""
        h, w = gray.shape
        
        # Define thirds lines
        v_lines = [w // 3, 2 * w // 3]
        h_lines = [h // 3, 2 * h // 3]
        
        # Edge detection
        edges = cv2.Canny(gray, 50, 150)
        
        # Check content near thirds lines
        line_width = 10
        scores = []
        
        for v_line in v_lines:
            x1, x2 = max(0, v_line - line_width // 2), min(w, v_line + line_width // 2)
            region = edges[:, x1:x2]
            if region.size > 0:
                scores.append(np.sum(region > 0) / region.size)
        
        for h_line in h_lines:
            y1, y2 = max(0, h_line - line_width // 2), min(h, h_line + line_width // 2)
            region = edges[y1:y2, :]
            if region.size > 0:
                scores.append(np.sum(region > 0) / region.size)
        
        return float(np.mean(scores)) if scores else 0.0
    
    def _calculate_balance_score(self, gray: np.ndarray) -> float:
        """Calculate visual balance score."""
        h, w = gray.shape
        
        # Split into quadrants
        quadrants = [
            gray[:h//2, :w//2],
            gray[:h//2, w//2:],
            gray[h//2:, :w//2],
            gray[h//2:, w//2:]
        ]
        
        weights = [np.mean(q) for q in quadrants]
        weight_std = np.std(weights)
        
        # Lower std = better balance
        balance_score = 1.0 - (weight_std / 127.5)
        return float(max(0.0, balance_score))
    
    def _calculate_visual_complexity(self, frame: np.ndarray) -> float:
        """Calculate visual complexity score."""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Texture variance
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        texture_variance = np.var(laplacian)
        
        # Edge density
        edges = cv2.Canny(gray, 50, 150)
        edge_density = np.sum(edges > 0) / edges.size
        
        # Color complexity
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        color_variance = np.var(hsv, axis=(0, 1))
        color_complexity = np.mean(color_variance) / 255.0
        
        # Combine measures
        complexity = (
            min(1.0, texture_variance / 1000.0) * 0.4 +
            edge_density * 0.3 +
            color_complexity * 0.3
        )
        
        return float(complexity)
    
    def _generate_optimization_recommendations(self, current_analysis: Dict[str, float],
                                             platform: str,
                                             compatibility: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate platform-specific optimization recommendations."""
        recommendations = []
        platform_prefs = self.platform_preferences[platform]
        
        # Saturation recommendations
        current_saturation = current_analysis.get('saturation', 0.5)
        target_saturation = platform_prefs['color_saturation']
        
        if abs(current_saturation - target_saturation) > 0.2:
            recommendations.append({
                'parameter': 'saturation',
                'current_value': float(current_saturation),
                'target_value': float(target_saturation),
                'priority': 'high' if abs(current_saturation - target_saturation) > 0.3 else 'medium',
                'description': f'Adjust saturation to {target_saturation:.2f} for {platform}',
                'expected_improvement': min(0.2, abs(current_saturation - target_saturation))
            })
        
        # Contrast recommendations
        current_contrast = current_analysis.get('contrast', 0.5)
        target_contrast = platform_prefs['contrast']
        
        if abs(current_contrast - target_contrast) > 0.15:
            recommendations.append({
                'parameter': 'contrast',
                'current_value': float(current_contrast),
                'target_value': float(target_contrast),
                'priority': 'medium',
                'description': f'Adjust contrast to {target_contrast:.2f} for {platform}',
                'expected_improvement': min(0.15, abs(current_contrast - target_contrast))
            })
        
        # Brightness recommendations
        current_brightness = current_analysis.get('brightness', 0.5)
        target_brightness = platform_prefs['brightness']
        
        if abs(current_brightness - target_brightness) > 0.15:
            recommendations.append({
                'parameter': 'brightness',
                'current_value': float(current_brightness),
                'target_value': float(target_brightness),
                'priority': 'medium',
                'description': f'Adjust brightness to {target_brightness:.2f} for {platform}',
                'expected_improvement': min(0.15, abs(current_brightness - target_brightness))
            })
        
        # Aspect ratio recommendations
        current_aspect = current_analysis.get('aspect_ratio', 1.0)
        target_aspect = platform_prefs['aspect_ratio'][0] / platform_prefs['aspect_ratio'][1]
        
        if abs(current_aspect - target_aspect) > 0.2:
            recommendations.append({
                'parameter': 'aspect_ratio',
                'current_value': float(current_aspect),
                'target_value': float(target_aspect),
                'priority': 'high',
                'description': f'Adjust aspect ratio to {platform_prefs["aspect_ratio"][0]}:{platform_prefs["aspect_ratio"][1]} for {platform}',
                'expected_improvement': 0.25
            })
        
        # Motion recommendations
        current_motion = current_analysis.get('motion_level', 0.0)
        motion_pref = platform_prefs['motion_preference']
        
        target_motion_ranges = {
            'low': (0.0, 0.3),
            'medium': (0.3, 0.6),
            'high': (0.6, 1.0)
        }
        
        target_range = target_motion_ranges.get(motion_pref, (0.3, 0.6))
        
        if not (target_range[0] <= current_motion <= target_range[1]):
            target_motion = (target_range[0] + target_range[1]) / 2
            recommendations.append({
                'parameter': 'motion_level',
                'current_value': float(current_motion),
                'target_value': float(target_motion),
                'priority': 'medium',
                'description': f'Adjust motion level to {motion_pref} for {platform}',
                'expected_improvement': 0.1
            })
        
        # Composition recommendations
        composition_score = current_analysis.get('composition_score', 0.5)
        if composition_score < 0.6:
            recommendations.append({
                'parameter': 'composition',
                'current_value': float(composition_score),
                'target_value': 0.8,
                'priority': 'medium',
                'description': f'Improve composition for {platform} {platform_prefs["composition_style"]} style',
                'expected_improvement': 0.12
            })
        
        return recommendations
    
    def _predict_optimization_improvements(self, current_analysis: Dict[str, float],
                                         recommendations: List[Dict[str, Any]],
                                         platform: str) -> Dict[str, float]:
        """Predict improvements from optimization recommendations."""
        improvements = {
            'engagement_improvement': 0.0,
            'platform_compatibility_improvement': 0.0,
            'overall_improvement': 0.0
        }
        
        # Extract features for prediction
        features = self._extract_optimization_features(current_analysis, recommendations, platform)
        features_tensor = torch.FloatTensor(features).unsqueeze(0).to(self.device)
        
        # Predict improvements using model
        with torch.no_grad():
            prediction = self.optimization_model(features_tensor)
            predicted_improvements = torch.sigmoid(prediction).squeeze().cpu().numpy()
        
        if len(predicted_improvements) >= 3:
            improvements['engagement_improvement'] = float(predicted_improvements[0])
            improvements['platform_compatibility_improvement'] = float(predicted_improvements[1])
            improvements['overall_improvement'] = float(predicted_improvements[2])
        else:
            # Fallback calculation
            total_expected = sum([rec['expected_improvement'] for rec in recommendations])
            improvements['engagement_improvement'] = min(0.3, total_expected * 0.8)
            improvements['platform_compatibility_improvement'] = min(0.4, total_expected)
            improvements['overall_improvement'] = min(0.25, total_expected * 0.6)
        
        return improvements
    
    def _extract_optimization_features(self, current_analysis: Dict[str, float],
                                     recommendations: List[Dict[str, Any]],
                                     platform: str) -> List[float]:
        """Extract features for optimization prediction."""
        features = []
        
        # Current analysis features
        features.extend([
            current_analysis.get('saturation', 0.5),
            current_analysis.get('brightness', 0.5),
            current_analysis.get('contrast', 0.5),
            current_analysis.get('aspect_ratio', 1.0),
            current_analysis.get('motion_level', 0.0),
            current_analysis.get('composition_score', 0.5),
            current_analysis.get('visual_complexity', 0.5),
            current_analysis.get('edge_density', 0.5)
        ])
        
        # Platform encoding
        platform_encoding = [0.0, 0.0, 0.0]
        if platform == 'tiktok':
            platform_encoding[0] = 1.0
        elif platform == 'instagram':
            platform_encoding[1] = 1.0
        elif platform == 'youtube':
            platform_encoding[2] = 1.0
        features.extend(platform_encoding)
        
        # Recommendation features
        num_recommendations = len(recommendations)
        high_priority_recs = sum(1 for rec in recommendations if rec['priority'] == 'high')
        total_expected_improvement = sum(rec['expected_improvement'] for rec in recommendations)
        
        features.extend([
            float(num_recommendations / 10.0),  # Normalize
            float(high_priority_recs / max(1, num_recommendations)),
            float(min(1.0, total_expected_improvement))
        ])
        
        # Pad to expected dimension
        target_dim = 32
        if len(features) < target_dim:
            features.extend([0.0] * (target_dim - len(features)))
        
        return features[:target_dim]
    
    def _calculate_optimized_parameters(self, current_analysis: Dict[str, float],
                                      recommendations: List[Dict[str, Any]],
                                      platform: str) -> Dict[str, float]:
        """Calculate optimized parameter values."""
        optimized = current_analysis.copy()
        
        # Apply recommendations
        for rec in recommendations:
            parameter = rec['parameter']
            target_value = rec['target_value']
            current_value = rec['current_value']
            
            # Apply gradual optimization (not full target immediately)
            optimization_factor = 0.7  # Apply 70% of the recommended change
            optimized_value = current_value + (target_value - current_value) * optimization_factor
            
            optimized[parameter] = float(optimized_value)
        
        return optimized
    
    def _learn_from_engagement(self, optimization_result: Dict[str, Any],
                             engagement_data: Dict[str, float],
                             platform: str):
        """Learn from engagement data to improve optimization accuracy."""
        try:
            engagement_score = engagement_data.get('overall_engagement', 0.5)
            
            learning_entry = {
                'engagement_score': engagement_score,
                'compatibility_score': optimization_result['compatibility_score'],
                'num_recommendations': len(optimization_result['optimization_recommendations']),
                'predicted_improvements': optimization_result['predicted_improvements'],
                'current_scores': optimization_result['current_scores'],
                'timestamp': np.datetime64('now')
            }
            
            self.optimization_history[platform].append(learning_entry)
            
            # Update platform performance tracking
            self.performance_tracker.update_performance(platform, learning_entry)
            
        except Exception as e:
            logger.error(f"Error learning from engagement data: {e}")


class PlatformOptimizationNet(nn.Module):
    """Neural network for predicting optimization improvements."""
    
    def __init__(self, input_dim: int = 32, output_dim: int = 3):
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
            
            nn.Linear(16, output_dim)
        )
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.network(x)


class TikTokVisualAnalyzer:
    """Analyzes visual content for TikTok optimization."""
    
    def analyze_compatibility(self, frames: List[np.ndarray], 
                            current_analysis: Dict[str, float]) -> Dict[str, Any]:
        """Analyze compatibility with TikTok preferences."""
        compatibility = {
            'aspect_ratio_score': 0.0,
            'color_vibrancy_score': 0.0,
            'motion_energy_score': 0.0,
            'overall_score': 0.0
        }
        
        # Aspect ratio score (prefer vertical 9:16)
        current_aspect = current_analysis.get('aspect_ratio', 1.0)
        target_aspect = 9 / 16
        aspect_diff = abs(current_aspect - target_aspect)
        compatibility['aspect_ratio_score'] = float(max(0.0, 1.0 - aspect_diff * 2))
        
        # Color vibrancy score (prefer high saturation)
        saturation = current_analysis.get('saturation', 0.5)
        compatibility['color_vibrancy_score'] = float(min(1.0, saturation * 1.5))
        
        # Motion energy score (prefer dynamic content)
        motion = current_analysis.get('motion_level', 0.0)
        compatibility['motion_energy_score'] = float(min(1.0, motion * 1.5))
        
        # Overall score
        compatibility['overall_score'] = float(
            compatibility['aspect_ratio_score'] * 0.4 +
            compatibility['color_vibrancy_score'] * 0.3 +
            compatibility['motion_energy_score'] * 0.3
        )
        
        return compatibility


class InstagramVisualAnalyzer:
    """Analyzes visual content for Instagram optimization."""
    
    def analyze_compatibility(self, frames: List[np.ndarray], 
                            current_analysis: Dict[str, float]) -> Dict[str, Any]:
        """Analyze compatibility with Instagram preferences."""
        compatibility = {
            'aspect_ratio_score': 0.0,
            'aesthetic_score': 0.0,
            'balance_score': 0.0,
            'overall_score': 0.0
        }
        
        # Aspect ratio score (prefer square 1:1 or 4:5)
        current_aspect = current_analysis.get('aspect_ratio', 1.0)
        target_aspects = [1.0, 0.8]  # 1:1 and 4:5
        aspect_scores = [max(0.0, 1.0 - abs(current_aspect - target) * 2) for target in target_aspects]
        compatibility['aspect_ratio_score'] = float(max(aspect_scores))
        
        # Aesthetic score (balanced saturation and brightness)
        saturation = current_analysis.get('saturation', 0.5)
        brightness = current_analysis.get('brightness', 0.5)
        aesthetic_saturation = 1.0 - abs(saturation - 0.6) * 2
        aesthetic_brightness = 1.0 - abs(brightness - 0.7) * 2
        compatibility['aesthetic_score'] = float((aesthetic_saturation + aesthetic_brightness) / 2)
        
        # Balance score (good composition)
        composition = current_analysis.get('composition_score', 0.5)
        compatibility['balance_score'] = float(composition)
        
        # Overall score
        compatibility['overall_score'] = float(
            compatibility['aspect_ratio_score'] * 0.3 +
            compatibility['aesthetic_score'] * 0.4 +
            compatibility['balance_score'] * 0.3
        )
        
        return compatibility


class YouTubeVisualAnalyzer:
    """Analyzes visual content for YouTube optimization."""
    
    def analyze_compatibility(self, frames: List[np.ndarray], 
                            current_analysis: Dict[str, float]) -> Dict[str, Any]:
        """Analyze compatibility with YouTube preferences."""
        compatibility = {
            'aspect_ratio_score': 0.0,
            'professional_quality_score': 0.0,
            'thumbnail_suitability_score': 0.0,
            'overall_score': 0.0
        }
        
        # Aspect ratio score (prefer 16:9)
        current_aspect = current_analysis.get('aspect_ratio', 1.0)
        target_aspect = 16 / 9
        aspect_diff = abs(current_aspect - target_aspect)
        compatibility['aspect_ratio_score'] = float(max(0.0, 1.0 - aspect_diff * 1.5))
        
        # Professional quality score
        contrast = current_analysis.get('contrast', 0.5)
        composition = current_analysis.get('composition_score', 0.5)
        professional_score = (contrast + composition) / 2
        compatibility['professional_quality_score'] = float(professional_score)
        
        # Thumbnail suitability (good composition, clear subject)
        visual_complexity = current_analysis.get('visual_complexity', 0.5)
        edge_density = current_analysis.get('edge_density', 0.5)
        thumbnail_score = (composition + (1.0 - visual_complexity) + edge_density) / 3
        compatibility['thumbnail_suitability_score'] = float(thumbnail_score)
        
        # Overall score
        compatibility['overall_score'] = float(
            compatibility['aspect_ratio_score'] * 0.35 +
            compatibility['professional_quality_score'] * 0.35 +
            compatibility['thumbnail_suitability_score'] * 0.3
        )
        
        return compatibility


class PlatformPerformanceTracker:
    """Tracks performance of platform optimizations."""
    
    def __init__(self):
        self.performance_data = defaultdict(list)
        self.optimization_effectiveness = {}
    
    def update_performance(self, platform: str, learning_entry: Dict[str, Any]):
        """Update performance tracking data."""
        self.performance_data[platform].append(learning_entry)
        
        # Update effectiveness metrics
        self._update_effectiveness_metrics(platform)
    
    def _update_effectiveness_metrics(self, platform: str):
        """Update optimization effectiveness metrics."""
        data = self.performance_data[platform]
        
        if len(data) < 5:
            return
        
        # Calculate correlation between predictions and actual performance
        recent_data = data[-20:]  # Use recent data
        
        predicted_improvements = [entry['predicted_improvements']['overall_improvement'] for entry in recent_data]
        actual_engagement = [entry['engagement_score'] for entry in recent_data]
        
        if len(predicted_improvements) >= 3 and len(actual_engagement) >= 3:
            correlation = np.corrcoef(predicted_improvements, actual_engagement)[0, 1]
            
            if not np.isnan(correlation):
                self.optimization_effectiveness[platform] = {
                    'prediction_accuracy': float(abs(correlation)),
                    'average_improvement': float(np.mean(predicted_improvements)),
                    'average_engagement': float(np.mean(actual_engagement)),
                    'sample_size': len(recent_data)
                }
    
    def get_effectiveness_metrics(self, platform: str) -> Dict[str, float]:
        """Get effectiveness metrics for platform."""
        return self.optimization_effectiveness.get(platform, {
            'prediction_accuracy': 0.5,
            'average_improvement': 0.0,
            'average_engagement': 0.5,
            'sample_size': 0
        })