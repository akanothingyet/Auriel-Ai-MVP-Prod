"""
Quality Optimizer
================

Optimizes overall visual quality through intelligent parameter adjustments.
Focuses on technical quality improvements while maintaining aesthetic appeal
and platform compatibility.
"""

from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import torch
import torch.nn as nn
import cv2
import logging
from collections import defaultdict

logger = logging.getLogger(__name__)


class QualityOptimizer:
    """Optimizes visual quality through intelligent parameter adjustments."""
    
    def __init__(self, model_path: Optional[str] = None):
        """Initialize quality optimizer."""
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Initialize components
        self.quality_assessment_model = self._init_quality_model(model_path)
        self.noise_reducer = NoiseReducer()
        self.sharpness_enhancer = SharpnessEnhancer()
        self.color_corrector = ColorCorrector()
        self.exposure_optimizer = ExposureOptimizer()
        
        # Quality metrics
        self.quality_thresholds = {
            'excellent': 0.9,
            'good': 0.7,
            'acceptable': 0.5,
            'poor': 0.3
        }
        
        # Learning data
        self.optimization_history = defaultdict(list)
        
    def _init_quality_model(self, model_path: Optional[str]) -> nn.Module:
        """Initialize quality assessment model."""
        model = QualityAssessmentNet()
        
        if model_path:
            try:
                model.load_state_dict(torch.load(model_path, map_location=self.device))
                logger.info(f"Loaded quality model from {model_path}")
            except Exception as e:
                logger.warning(f"Could not load model from {model_path}: {e}")
        
        model.to(self.device)
        model.eval()
        return model
    
    def optimize_quality(self, frames: List[np.ndarray],
                        target_quality: str = 'good',
                        platform: str = 'general',
                        engagement_data: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
        """Optimize visual quality of frames."""
        
        optimization_result = {
            'original_quality_scores': {},
            'optimized_frames': [],
            'quality_improvements': {},
            'optimization_steps': [],
            'final_quality_scores': {},
            'performance_impact': {}
        }
        
        try:
            if not frames:
                logger.warning("No frames provided for quality optimization")
                return optimization_result
            
            # Assess original quality
            original_scores = self._assess_quality(frames)
            optimization_result['original_quality_scores'] = original_scores
            
            # Determine optimization strategy
            strategy = self._determine_optimization_strategy(
                original_scores, target_quality, platform
            )
            
            # Apply optimizations
            optimized_frames = []
            optimization_steps = []
            
            for frame in frames:
                optimized_frame, steps = self._optimize_frame_quality(frame, strategy)
                optimized_frames.append(optimized_frame)
                optimization_steps.extend(steps)
            
            optimization_result['optimized_frames'] = optimized_frames
            optimization_result['optimization_steps'] = optimization_steps
            
            # Assess final quality
            final_scores = self._assess_quality(optimized_frames)
            optimization_result['final_quality_scores'] = final_scores
            
            # Calculate improvements
            improvements = self._calculate_quality_improvements(
                original_scores, final_scores
            )
            optimization_result['quality_improvements'] = improvements
            
            # Assess performance impact
            performance_impact = self._assess_performance_impact(
                optimization_steps, platform
            )
            optimization_result['performance_impact'] = performance_impact
            
            # Learn from engagement data
            if engagement_data:
                self._learn_from_engagement(optimization_result, engagement_data, platform)
            
        except Exception as e:
            logger.error(f"Error in quality optimization: {e}")
            optimization_result['error'] = str(e)
        
        return optimization_result
    
    def _assess_quality(self, frames: List[np.ndarray]) -> Dict[str, float]:
        """Assess quality of frames."""
        quality_scores = {
            'overall_quality': 0.0,
            'sharpness': 0.0,
            'noise_level': 0.0,
            'exposure': 0.0,
            'color_accuracy': 0.0,
            'contrast': 0.0
        }
        
        if not frames:
            return quality_scores
        
        # Sample frames for assessment
        sample_frames = frames[::max(1, len(frames) // 5)]  # Sample every 5th frame
        
        frame_scores = []
        for frame in sample_frames:
            frame_quality = self._assess_frame_quality(frame)
            frame_scores.append(frame_quality)
        
        # Calculate average scores
        if frame_scores:
            for metric in quality_scores.keys():
                values = [score[metric] for score in frame_scores]
                quality_scores[metric] = float(np.mean(values))
        
        return quality_scores
    
    def _assess_frame_quality(self, frame: np.ndarray) -> Dict[str, float]:
        """Assess quality of a single frame."""
        quality_metrics = {}
        
        # Convert to different color spaces for analysis
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        
        # Sharpness assessment
        quality_metrics['sharpness'] = self._calculate_sharpness(gray)
        
        # Noise level assessment
        quality_metrics['noise_level'] = self._calculate_noise_level(gray)
        
        # Exposure assessment
        quality_metrics['exposure'] = self._calculate_exposure_quality(gray)
        
        # Color accuracy assessment
        quality_metrics['color_accuracy'] = self._calculate_color_accuracy(frame, lab)
        
        # Contrast assessment
        quality_metrics['contrast'] = self._calculate_contrast_quality(gray)
        
        # Overall quality using neural network
        quality_metrics['overall_quality'] = self._calculate_overall_quality(frame)
        
        return quality_metrics
    
    def _calculate_sharpness(self, gray: np.ndarray) -> float:
        """Calculate sharpness metric."""
        # Laplacian variance method
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        sharpness_variance = np.var(laplacian)
        
        # Normalize to 0-1 scale
        normalized_sharpness = min(1.0, sharpness_variance / 1000.0)
        
        return float(normalized_sharpness)
    
    def _calculate_noise_level(self, gray: np.ndarray) -> float:
        """Calculate noise level (lower is better)."""
        # Use high-frequency content as noise indicator
        
        # Apply Gaussian blur and subtract from original
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        noise_map = cv2.absdiff(gray, blurred)
        
        # Calculate noise score
        noise_score = np.mean(noise_map) / 255.0
        
        # Invert so higher score means less noise
        quality_score = 1.0 - min(1.0, noise_score * 2)
        
        return float(quality_score)
    
    def _calculate_exposure_quality(self, gray: np.ndarray) -> float:
        """Calculate exposure quality."""
        # Calculate histogram
        hist = cv2.calcHist([gray], [0], None, [256], [0, 256])
        hist_normalized = hist.flatten() / np.sum(hist)
        
        # Check for good distribution
        # Penalize clipping in shadows and highlights
        shadow_clipping = hist_normalized[0] + hist_normalized[1] + hist_normalized[2]
        highlight_clipping = hist_normalized[-1] + hist_normalized[-2] + hist_normalized[-3]
        
        # Calculate dynamic range
        percentile_1 = np.percentile(gray, 1)
        percentile_99 = np.percentile(gray, 99)
        dynamic_range = (percentile_99 - percentile_1) / 255.0
        
        # Good exposure has low clipping and good dynamic range
        clipping_penalty = (shadow_clipping + highlight_clipping) * 2
        exposure_score = dynamic_range - clipping_penalty
        
        return float(max(0.0, min(1.0, exposure_score)))
    
    def _calculate_color_accuracy(self, frame: np.ndarray, lab: np.ndarray) -> float:
        """Calculate color accuracy metric."""
        # Check for color casts using LAB color space
        
        # Calculate mean a* and b* values
        a_mean = np.mean(lab[:, :, 1]) - 128  # Center around 0
        b_mean = np.mean(lab[:, :, 2]) - 128  # Center around 0
        
        # Calculate color cast magnitude
        color_cast = np.sqrt(a_mean**2 + b_mean**2)
        
        # Good color accuracy has minimal color cast
        accuracy_score = 1.0 - min(1.0, color_cast / 50.0)
        
        return float(accuracy_score)
    
    def _calculate_contrast_quality(self, gray: np.ndarray) -> float:
        """Calculate contrast quality."""
        # RMS contrast
        mean_luminance = np.mean(gray)
        rms_contrast = np.sqrt(np.mean((gray - mean_luminance) ** 2)) / 255.0
        
        # Good contrast is around 0.2-0.4 RMS
        optimal_contrast = 0.3
        contrast_diff = abs(rms_contrast - optimal_contrast)
        contrast_score = 1.0 - min(1.0, contrast_diff * 3)
        
        return float(contrast_score)
    
    def _calculate_overall_quality(self, frame: np.ndarray) -> float:
        """Calculate overall quality using neural network."""
        # Extract features for quality assessment
        features = self._extract_quality_features(frame)
        features_tensor = torch.FloatTensor(features).unsqueeze(0).to(self.device)
        
        with torch.no_grad():
            quality_prediction = self.quality_assessment_model(features_tensor)
            quality_score = torch.sigmoid(quality_prediction).item()
        
        return float(quality_score)
    
    def _extract_quality_features(self, frame: np.ndarray) -> List[float]:
        """Extract features for quality assessment."""
        features = []
        
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Basic statistics
        features.extend([
            float(np.mean(gray) / 255.0),
            float(np.std(gray) / 255.0),
            float(np.min(gray) / 255.0),
            float(np.max(gray) / 255.0)
        ])
        
        # Gradient features
        grad_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
        grad_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
        gradient_magnitude = np.sqrt(grad_x**2 + grad_y**2)
        
        features.extend([
            float(np.mean(gradient_magnitude) / 255.0),
            float(np.std(gradient_magnitude) / 255.0)
        ])
        
        # Laplacian features
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        features.extend([
            float(np.var(laplacian) / 1000.0),
            float(np.mean(np.abs(laplacian)) / 255.0)
        ])
        
        # Histogram features
        hist = cv2.calcHist([gray], [0], None, [16], [0, 256])
        hist_normalized = hist.flatten() / np.sum(hist)
        features.extend(hist_normalized.tolist())
        
        # Pad to expected dimension
        target_dim = 32
        if len(features) < target_dim:
            features.extend([0.0] * (target_dim - len(features)))
        
        return features[:target_dim]
    
    def _determine_optimization_strategy(self, quality_scores: Dict[str, float],
                                       target_quality: str,
                                       platform: str) -> Dict[str, Any]:
        """Determine optimization strategy based on current quality and targets."""
        target_threshold = self.quality_thresholds.get(target_quality, 0.7)
        
        strategy = {
            'target_threshold': target_threshold,
            'optimizations_needed': [],
            'priority_order': [],
            'platform_adjustments': {}
        }
        
        # Identify areas needing improvement
        for metric, score in quality_scores.items():
            if score < target_threshold:
                improvement_needed = target_threshold - score
                strategy['optimizations_needed'].append({
                    'metric': metric,
                    'current_score': score,
                    'target_score': target_threshold,
                    'improvement_needed': improvement_needed
                })
        
        # Sort by improvement needed (descending)
        strategy['optimizations_needed'].sort(
            key=lambda x: x['improvement_needed'], reverse=True
        )
        
        # Create priority order
        priority_mapping = {
            'overall_quality': 1,
            'sharpness': 2,
            'exposure': 3,
            'contrast': 4,
            'color_accuracy': 5,
            'noise_level': 6
        }
        
        strategy['priority_order'] = sorted(
            strategy['optimizations_needed'],
            key=lambda x: priority_mapping.get(x['metric'], 10)
        )
        
        # Platform-specific adjustments
        platform_adjustments = {
            'tiktok': {'sharpness_boost': 1.1, 'contrast_boost': 1.2},
            'instagram': {'color_boost': 1.1, 'noise_reduction': 1.2},
            'youtube': {'overall_boost': 1.1, 'professional_enhance': 1.1}
        }
        
        strategy['platform_adjustments'] = platform_adjustments.get(platform, {})
        
        return strategy
    
    def _optimize_frame_quality(self, frame: np.ndarray, 
                              strategy: Dict[str, Any]) -> Tuple[np.ndarray, List[Dict[str, Any]]]:
        """Optimize quality of a single frame."""
        optimized_frame = frame.copy()
        optimization_steps = []
        
        # Apply optimizations based on strategy
        for optimization in strategy['priority_order']:
            metric = optimization['metric']
            improvement_needed = optimization['improvement_needed']
            
            if improvement_needed > 0.1:  # Only apply if significant improvement needed
                step_result = self._apply_optimization(
                    optimized_frame, metric, improvement_needed, strategy
                )
                
                if step_result['success']:
                    optimized_frame = step_result['frame']
                    optimization_steps.append({
                        'metric': metric,
                        'operation': step_result['operation'],
                        'parameters': step_result['parameters'],
                        'improvement': step_result['improvement']
                    })
        
        return optimized_frame, optimization_steps
    
    def _apply_optimization(self, frame: np.ndarray, metric: str, 
                          improvement_needed: float,
                          strategy: Dict[str, Any]) -> Dict[str, Any]:
        """Apply specific optimization to frame."""
        
        result = {
            'success': False,
            'frame': frame,
            'operation': '',
            'parameters': {},
            'improvement': 0.0
        }
        
        try:
            if metric == 'sharpness':
                enhanced_frame = self.sharpness_enhancer.enhance_sharpness(
                    frame, strength=min(1.0, improvement_needed * 2)
                )
                result.update({
                    'success': True,
                    'frame': enhanced_frame,
                    'operation': 'sharpness_enhancement',
                    'parameters': {'strength': improvement_needed * 2}
                })
            
            elif metric == 'noise_level':
                denoised_frame = self.noise_reducer.reduce_noise(
                    frame, strength=min(1.0, improvement_needed * 1.5)
                )
                result.update({
                    'success': True,
                    'frame': denoised_frame,
                    'operation': 'noise_reduction',
                    'parameters': {'strength': improvement_needed * 1.5}
                })
            
            elif metric == 'exposure':
                corrected_frame = self.exposure_optimizer.optimize_exposure(
                    frame, adjustment=improvement_needed
                )
                result.update({
                    'success': True,
                    'frame': corrected_frame,
                    'operation': 'exposure_optimization',
                    'parameters': {'adjustment': improvement_needed}
                })
            
            elif metric == 'color_accuracy':
                corrected_frame = self.color_corrector.correct_colors(
                    frame, strength=improvement_needed
                )
                result.update({
                    'success': True,
                    'frame': corrected_frame,
                    'operation': 'color_correction',
                    'parameters': {'strength': improvement_needed}
                })
            
            elif metric == 'contrast':
                enhanced_frame = self._enhance_contrast(frame, improvement_needed)
                result.update({
                    'success': True,
                    'frame': enhanced_frame,
                    'operation': 'contrast_enhancement',
                    'parameters': {'improvement': improvement_needed}
                })
        
        except Exception as e:
            logger.error(f"Error applying {metric} optimization: {e}")
        
        return result
    
    def _enhance_contrast(self, frame: np.ndarray, improvement: float) -> np.ndarray:
        """Enhance contrast of frame."""
        # Convert to LAB color space
        lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
        l_channel = lab[:, :, 0]
        
        # Apply CLAHE (Contrast Limited Adaptive Histogram Equalization)
        clahe = cv2.createCLAHE(clipLimit=1.0 + improvement, tileGridSize=(8, 8))
        enhanced_l = clahe.apply(l_channel)
        
        # Reconstruct image
        lab[:, :, 0] = enhanced_l
        enhanced_frame = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
        
        return enhanced_frame
    
    def _calculate_quality_improvements(self, original_scores: Dict[str, float],
                                      final_scores: Dict[str, float]) -> Dict[str, float]:
        """Calculate quality improvements."""
        improvements = {}
        
        for metric in original_scores.keys():
            original = original_scores[metric]
            final = final_scores[metric]
            improvement = final - original
            improvements[metric] = float(improvement)
        
        return improvements
    
    def _assess_performance_impact(self, optimization_steps: List[Dict[str, Any]],
                                 platform: str) -> Dict[str, Any]:
        """Assess performance impact of optimizations."""
        impact = {
            'processing_time_estimate': 0.0,
            'quality_vs_performance_ratio': 0.0,
            'recommended_for_realtime': True,
            'optimization_count': len(optimization_steps)
        }
        
        # Estimate processing time based on operations
        time_estimates = {
            'sharpness_enhancement': 0.1,
            'noise_reduction': 0.3,
            'exposure_optimization': 0.1,
            'color_correction': 0.2,
            'contrast_enhancement': 0.15
        }
        
        total_time = 0.0
        for step in optimization_steps:
            operation = step['operation']
            total_time += time_estimates.get(operation, 0.1)
        
        impact['processing_time_estimate'] = float(total_time)
        
        # Determine if suitable for real-time
        impact['recommended_for_realtime'] = total_time < 0.5  # 500ms threshold
        
        # Calculate quality vs performance ratio
        total_improvement = sum(step.get('improvement', 0) for step in optimization_steps)
        if total_time > 0:
            impact['quality_vs_performance_ratio'] = float(total_improvement / total_time)
        
        return impact
    
    def _learn_from_engagement(self, optimization_result: Dict[str, Any],
                             engagement_data: Dict[str, float], platform: str):
        """Learn from engagement data to improve optimization."""
        try:
            engagement_score = engagement_data.get('overall_engagement', 0.5)
            
            learning_entry = {
                'engagement_score': engagement_score,
                'quality_improvements': optimization_result['quality_improvements'],
                'optimization_steps': optimization_result['optimization_steps'],
                'performance_impact': optimization_result['performance_impact'],
                'timestamp': np.datetime64('now')
            }
            
            self.optimization_history[platform].append(learning_entry)
            
        except Exception as e:
            logger.error(f"Error learning from engagement data: {e}")


class QualityAssessmentNet(nn.Module):
    """Neural network for quality assessment."""
    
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


class NoiseReducer:
    """Reduces noise in images."""
    
    def reduce_noise(self, frame: np.ndarray, strength: float = 0.5) -> np.ndarray:
        """Reduce noise in frame."""
        if strength <= 0:
            return frame
        
        # Use Non-local Means Denoising
        h = min(10, strength * 20)  # Filter strength
        denoised = cv2.fastNlMeansDenoisingColored(frame, None, h, h, 7, 21)
        
        # Blend with original based on strength
        alpha = min(1.0, strength)
        result = cv2.addWeighted(denoised, alpha, frame, 1 - alpha, 0)
        
        return result


class SharpnessEnhancer:
    """Enhances sharpness of images."""
    
    def enhance_sharpness(self, frame: np.ndarray, strength: float = 0.5) -> np.ndarray:
        """Enhance sharpness of frame."""
        if strength <= 0:
            return frame
        
        # Create sharpening kernel
        kernel = np.array([
            [-1, -1, -1],
            [-1,  9, -1],
            [-1, -1, -1]
        ]) * strength * 0.5
        
        # Add identity to kernel
        kernel[1, 1] += 1
        
        # Apply sharpening
        sharpened = cv2.filter2D(frame, -1, kernel)
        
        return np.clip(sharpened, 0, 255).astype(np.uint8)


class ColorCorrector:
    """Corrects color issues in images."""
    
    def correct_colors(self, frame: np.ndarray, strength: float = 0.5) -> np.ndarray:
        """Correct color issues in frame."""
        if strength <= 0:
            return frame
        
        # Convert to LAB color space
        lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
        
        # Separate channels
        l, a, b = cv2.split(lab)
        
        # Correct color cast by centering a* and b* channels
        a_mean = np.mean(a) - 128
        b_mean = np.mean(b) - 128
        
        # Apply correction
        correction_strength = strength * 0.5
        a_corrected = np.clip(a - a_mean * correction_strength, 0, 255).astype(np.uint8)
        b_corrected = np.clip(b - b_mean * correction_strength, 0, 255).astype(np.uint8)
        
        # Merge channels
        lab_corrected = cv2.merge([l, a_corrected, b_corrected])
        
        # Convert back to BGR
        corrected_frame = cv2.cvtColor(lab_corrected, cv2.COLOR_LAB2BGR)
        
        return corrected_frame


class ExposureOptimizer:
    """Optimizes exposure in images."""
    
    def optimize_exposure(self, frame: np.ndarray, adjustment: float = 0.0) -> np.ndarray:
        """Optimize exposure of frame."""
        if abs(adjustment) < 0.05:
            return frame
        
        # Convert to HSV for value adjustment
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        v_channel = hsv[:, :, 2].astype(np.float32)
        
        # Apply gamma correction based on adjustment
        gamma = 1.0 + adjustment * 2  # Convert adjustment to gamma
        gamma = max(0.3, min(3.0, gamma))  # Clamp gamma
        
        # Apply gamma correction
        v_corrected = np.power(v_channel / 255.0, 1.0 / gamma) * 255.0
        v_corrected = np.clip(v_corrected, 0, 255).astype(np.uint8)
        
        # Update V channel
        hsv[:, :, 2] = v_corrected
        
        # Convert back to BGR
        optimized_frame = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
        
        return optimized_frame