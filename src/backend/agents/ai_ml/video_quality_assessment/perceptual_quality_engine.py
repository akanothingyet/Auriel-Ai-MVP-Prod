"""
Perceptual Quality Engine for Human-Perceived Video Quality Assessment
Advanced models for perceptual quality scoring aligned with human visual perception
"""

import numpy as np
import cv2
import logging
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
import scipy.ndimage
from skimage import feature, filters, measure
import math

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class PerceptualMetrics:
    """Perceptual quality metrics"""
    overall_perceptual_score: float
    structural_similarity_index: float
    visual_information_fidelity: float
    multiscale_structural_similarity: float
    perceptual_hash_similarity: float
    visual_quality_assessment: Dict[str, float]

@dataclass
class HumanVisionModel:
    """Human vision model parameters"""
    contrast_sensitivity: float
    spatial_frequency_response: float
    temporal_sensitivity: float
    color_sensitivity: Dict[str, float]
    attention_weights: np.ndarray

@dataclass
class PerceptualAnalysisReport:
    """Comprehensive perceptual analysis report"""
    perceptual_metrics: PerceptualMetrics
    human_vision_scores: Dict[str, float]
    quality_degradation_analysis: Dict[str, float]
    viewing_condition_impact: Dict[str, float]
    perceptual_recommendations: List[str]

class PerceptualQualityEngine:
    """
    Advanced perceptual quality assessment engine modeling human visual perception.
    Implements state-of-the-art perceptual quality metrics and human vision models.
    """
    
    def __init__(self):
        """Initialize perceptual quality engine"""
        self.quality_thresholds = {
            'excellent': 0.95,
            'very_good': 0.85,
            'good': 0.70,
            'fair': 0.50,
            'poor': 0.30
        }
        
        # Human Vision System parameters
        self.hvs_params = {
            'luminance_adaptation': 0.5,
            'contrast_sensitivity_peak': 3.0,  # cycles per degree
            'temporal_sensitivity_peak': 8.0,  # Hz
            'color_opponent_weights': {'rg': 0.3, 'by': 0.15, 'luminance': 0.55}
        }
        
        # Initialize perceptual models
        self.enable_ssim = True
        self.enable_vif = True
        self.enable_ms_ssim = True
        self.enable_perceptual_hash = True
        
    def analyze_perceptual_quality(self, reference_path: str, distorted_path: str) -> PerceptualAnalysisReport:
        """
        Comprehensive perceptual quality analysis
        
        Args:
            reference_path: Path to reference video
            distorted_path: Path to distorted video
            
        Returns:
            PerceptualAnalysisReport: Complete perceptual analysis
        """
        try:
            # Load and analyze videos
            ref_cap = cv2.VideoCapture(reference_path)
            dist_cap = cv2.VideoCapture(distorted_path)
            
            if not ref_cap.isOpened() or not dist_cap.isOpened():
                raise ValueError("Cannot open video files")
            
            # Collect perceptual metrics
            perceptual_scores = []
            ssim_scores = []
            vif_scores = []
            ms_ssim_scores = []
            phash_similarities = []
            
            frame_count = 0
            max_frames = 50  # Sample 50 frames for efficiency
            
            while frame_count < max_frames:
                ret_ref, frame_ref = ref_cap.read()
                ret_dist, frame_dist = dist_cap.read()
                
                if not ret_ref or not ret_dist:
                    break
                
                # Calculate perceptual metrics for frame
                frame_metrics = self._analyze_frame_perceptual_quality(frame_ref, frame_dist)
                
                perceptual_scores.append(frame_metrics['overall_score'])
                ssim_scores.append(frame_metrics['ssim'])
                vif_scores.append(frame_metrics['vif'])
                ms_ssim_scores.append(frame_metrics['ms_ssim'])
                phash_similarities.append(frame_metrics['phash_similarity'])
                
                frame_count += 1
            
            ref_cap.release()
            dist_cap.release()
            
            # Calculate overall metrics
            perceptual_metrics = PerceptualMetrics(
                overall_perceptual_score=np.mean(perceptual_scores) if perceptual_scores else 0.0,
                structural_similarity_index=np.mean(ssim_scores) if ssim_scores else 0.0,
                visual_information_fidelity=np.mean(vif_scores) if vif_scores else 0.0,
                multiscale_structural_similarity=np.mean(ms_ssim_scores) if ms_ssim_scores else 0.0,
                perceptual_hash_similarity=np.mean(phash_similarities) if phash_similarities else 0.0,
                visual_quality_assessment=self._calculate_visual_quality_metrics(perceptual_scores)
            )
            
            # Human vision model analysis
            hvs_scores = self._analyze_human_vision_model(reference_path, distorted_path)
            
            # Quality degradation analysis
            degradation_analysis = self._analyze_quality_degradation(
                ssim_scores, vif_scores, ms_ssim_scores
            )
            
            # Viewing condition impact
            viewing_impact = self._analyze_viewing_condition_impact(perceptual_metrics)
            
            # Generate recommendations
            recommendations = self._generate_perceptual_recommendations(
                perceptual_metrics, hvs_scores, degradation_analysis
            )
            
            return PerceptualAnalysisReport(
                perceptual_metrics=perceptual_metrics,
                human_vision_scores=hvs_scores,
                quality_degradation_analysis=degradation_analysis,
                viewing_condition_impact=viewing_impact,
                perceptual_recommendations=recommendations
            )
            
        except Exception as e:
            logger.error(f"Perceptual quality analysis failed: {e}")
            return self._create_fallback_perceptual_report()
    
    def _analyze_frame_perceptual_quality(self, ref_frame: np.ndarray, dist_frame: np.ndarray) -> Dict[str, float]:
        """Analyze perceptual quality for a single frame"""
        # Convert to grayscale for most analyses
        ref_gray = cv2.cvtColor(ref_frame, cv2.COLOR_BGR2GRAY)
        dist_gray = cv2.cvtColor(dist_frame, cv2.COLOR_BGR2GRAY)
        
        # SSIM calculation
        ssim_score = self._calculate_ssim(ref_gray, dist_gray)
        
        # VIF calculation
        vif_score = self._calculate_vif(ref_gray, dist_gray)
        
        # Multi-scale SSIM
        ms_ssim_score = self._calculate_ms_ssim(ref_frame, dist_frame)
        
        # Perceptual hash similarity
        phash_similarity = self._calculate_perceptual_hash_similarity(ref_gray, dist_gray)
        
        # Overall perceptual score (weighted combination)
        overall_score = (
            0.4 * ssim_score +
            0.3 * vif_score +
            0.2 * ms_ssim_score +
            0.1 * phash_similarity
        )
        
        return {
            'overall_score': overall_score,
            'ssim': ssim_score,
            'vif': vif_score,
            'ms_ssim': ms_ssim_score,
            'phash_similarity': phash_similarity
        }
    
    def _calculate_ssim(self, ref_img: np.ndarray, dist_img: np.ndarray) -> float:
        """Calculate Structural Similarity Index (SSIM)"""
        # SSIM parameters
        k1, k2 = 0.01, 0.03
        L = 255  # Dynamic range
        c1 = (k1 * L) ** 2
        c2 = (k2 * L) ** 2
        
        # Convert to float
        ref_img = ref_img.astype(np.float64)
        dist_img = dist_img.astype(np.float64)
        
        # Calculate means
        mu1 = cv2.GaussianBlur(ref_img, (11, 11), 1.5)
        mu2 = cv2.GaussianBlur(dist_img, (11, 11), 1.5)
        
        mu1_sq = mu1 ** 2
        mu2_sq = mu2 ** 2
        mu1_mu2 = mu1 * mu2
        
        # Calculate variances and covariance
        sigma1_sq = cv2.GaussianBlur(ref_img ** 2, (11, 11), 1.5) - mu1_sq
        sigma2_sq = cv2.GaussianBlur(dist_img ** 2, (11, 11), 1.5) - mu2_sq
        sigma12 = cv2.GaussianBlur(ref_img * dist_img, (11, 11), 1.5) - mu1_mu2
        
        # SSIM calculation
        numerator = (2 * mu1_mu2 + c1) * (2 * sigma12 + c2)
        denominator = (mu1_sq + mu2_sq + c1) * (sigma1_sq + sigma2_sq + c2)
        
        ssim_map = numerator / denominator
        ssim_score = np.mean(ssim_map)
        
        return max(0.0, min(1.0, (ssim_score + 1) / 2))  # Normalize to [0,1]
    
    def _calculate_vif(self, ref_img: np.ndarray, dist_img: np.ndarray) -> float:
        """Calculate Visual Information Fidelity (VIF)"""
        try:
            # Convert to float
            ref_img = ref_img.astype(np.float64)
            dist_img = dist_img.astype(np.float64)
            
            # Multi-scale analysis
            scales = 4
            vif_values = []
            
            ref_scale = ref_img
            dist_scale = dist_img
            
            for scale in range(scales):
                # Calculate local statistics
                mu1 = cv2.GaussianBlur(ref_scale, (3, 3), 0.5)
                mu2 = cv2.GaussianBlur(dist_scale, (3, 3), 0.5)
                
                sigma1_sq = cv2.GaussianBlur(ref_scale ** 2, (3, 3), 0.5) - mu1 ** 2
                sigma2_sq = cv2.GaussianBlur(dist_scale ** 2, (3, 3), 0.5) - mu2 ** 2
                sigma12 = cv2.GaussianBlur(ref_scale * dist_scale, (3, 3), 0.5) - mu1 * mu2
                
                # Avoid division by zero
                sigma1_sq = np.maximum(sigma1_sq, 1e-10)
                sigma2_sq = np.maximum(sigma2_sq, 1e-10)
                
                # VIF calculation for this scale
                g = sigma12 / sigma1_sq
                sv_sq = sigma2_sq - g * sigma12
                
                # Information content
                g = np.maximum(g, 0)
                sv_sq = np.maximum(sv_sq, 1e-10)
                
                vif_val = np.sum(np.log10(1 + g ** 2 * sigma1_sq / sv_sq)) / np.sum(np.log10(1 + sigma1_sq))
                vif_values.append(max(0.0, min(1.0, vif_val)))
                
                # Downsample for next scale
                ref_scale = cv2.resize(ref_scale, (ref_scale.shape[1]//2, ref_scale.shape[0]//2))
                dist_scale = cv2.resize(dist_scale, (dist_scale.shape[1]//2, dist_scale.shape[0]//2))
                
                if ref_scale.shape[0] < 16 or ref_scale.shape[1] < 16:
                    break
            
            return np.mean(vif_values) if vif_values else 0.0
            
        except Exception as e:
            logger.error(f"VIF calculation failed: {e}")
            return 0.0
    
    def _calculate_ms_ssim(self, ref_frame: np.ndarray, dist_frame: np.ndarray) -> float:
        """Calculate Multi-Scale Structural Similarity Index (MS-SSIM)"""
        try:
            scales = 5
            weights = np.array([0.0448, 0.2856, 0.3001, 0.2363, 0.1333])  # Standard weights
            
            ref_img = cv2.cvtColor(ref_frame, cv2.COLOR_BGR2GRAY).astype(np.float64)
            dist_img = cv2.cvtColor(dist_frame, cv2.COLOR_BGR2GRAY).astype(np.float64)
            
            ms_ssim_values = []
            
            for scale in range(scales):
                ssim_value = self._calculate_ssim(ref_img, dist_img)
                ms_ssim_values.append(ssim_value)
                
                # Downsample for next scale
                if scale < scales - 1:
                    ref_img = cv2.resize(ref_img, (ref_img.shape[1]//2, ref_img.shape[0]//2))
                    dist_img = cv2.resize(dist_img, (dist_img.shape[1]//2, dist_img.shape[0]//2))
                
                if ref_img.shape[0] < 16 or ref_img.shape[1] < 16:
                    break
            
            # Weighted combination
            ms_ssim_values = np.array(ms_ssim_values[:len(weights)])
            weights = weights[:len(ms_ssim_values)]
            weights = weights / np.sum(weights)  # Normalize weights
            
            ms_ssim = np.prod(np.power(ms_ssim_values, weights))
            return max(0.0, min(1.0, ms_ssim))
            
        except Exception as e:
            logger.error(f"MS-SSIM calculation failed: {e}")
            return 0.0
    
    def _calculate_perceptual_hash_similarity(self, ref_img: np.ndarray, dist_img: np.ndarray) -> float:
        """Calculate perceptual hash similarity"""
        try:
            # Resize images to 8x8 for perceptual hashing
            ref_small = cv2.resize(ref_img, (8, 8))
            dist_small = cv2.resize(dist_img, (8, 8))
            
            # Calculate average pixel values
            ref_avg = np.mean(ref_small)
            dist_avg = np.mean(dist_small)
            
            # Generate binary hash
            ref_hash = (ref_small > ref_avg).astype(int).flatten()
            dist_hash = (dist_small > dist_avg).astype(int).flatten()
            
            # Calculate Hamming distance
            hamming_distance = np.sum(ref_hash != dist_hash)
            
            # Convert to similarity (0-1 scale)
            similarity = 1.0 - (hamming_distance / 64.0)
            
            return max(0.0, min(1.0, similarity))
            
        except Exception as e:
            logger.error(f"Perceptual hash calculation failed: {e}")
            return 0.0
    
    def _analyze_human_vision_model(self, reference_path: str, distorted_path: str) -> Dict[str, float]:
        """Analyze quality using human vision system model"""
        try:
            # Load sample frames
            ref_cap = cv2.VideoCapture(reference_path)
            dist_cap = cv2.VideoCapture(distorted_path)
            
            ret_ref, frame_ref = ref_cap.read()
            ret_dist, frame_dist = dist_cap.read()
            
            ref_cap.release()
            dist_cap.release()
            
            if not ret_ref or not ret_dist:
                return {}
            
            # Convert to LAB color space (more perceptually uniform)
            ref_lab = cv2.cvtColor(frame_ref, cv2.COLOR_BGR2LAB)
            dist_lab = cv2.cvtColor(frame_dist, cv2.COLOR_BGR2LAB)
            
            # Luminance channel analysis
            luminance_score = self._analyze_luminance_perception(ref_lab[:,:,0], dist_lab[:,:,0])
            
            # Color perception analysis
            color_score = self._analyze_color_perception(ref_lab, dist_lab)
            
            # Spatial frequency analysis
            spatial_freq_score = self._analyze_spatial_frequency_response(
                cv2.cvtColor(frame_ref, cv2.COLOR_BGR2GRAY),
                cv2.cvtColor(frame_dist, cv2.COLOR_BGR2GRAY)
            )
            
            # Contrast sensitivity
            contrast_score = self._analyze_contrast_sensitivity(frame_ref, frame_dist)
            
            return {
                'luminance_perception': luminance_score,
                'color_perception': color_score,
                'spatial_frequency_response': spatial_freq_score,
                'contrast_sensitivity': contrast_score,
                'overall_hvs_score': (luminance_score + color_score + spatial_freq_score + contrast_score) / 4
            }
            
        except Exception as e:
            logger.error(f"Human vision model analysis failed: {e}")
            return {}
    
    def _analyze_luminance_perception(self, ref_lum: np.ndarray, dist_lum: np.ndarray) -> float:
        """Analyze luminance perception differences"""
        # Weber's law implementation
        ref_lum = ref_lum.astype(np.float64) / 255.0
        dist_lum = dist_lum.astype(np.float64) / 255.0
        
        # Just noticeable difference threshold
        jnd_threshold = 0.02  # 2% Weber fraction
        
        luminance_diff = np.abs(ref_lum - dist_lum)
        noticeable_diff = luminance_diff > (jnd_threshold * ref_lum)
        
        # Perceptual luminance score
        perception_score = 1.0 - (np.sum(noticeable_diff) / noticeable_diff.size)
        
        return max(0.0, min(1.0, perception_score))
    
    def _analyze_color_perception(self, ref_lab: np.ndarray, dist_lab: np.ndarray) -> float:
        """Analyze color perception using opponent color channels"""
        # Extract opponent color channels
        ref_a = ref_lab[:,:,1].astype(np.float64) - 128  # Green-Red
        ref_b = ref_lab[:,:,2].astype(np.float64) - 128  # Blue-Yellow
        
        dist_a = dist_lab[:,:,1].astype(np.float64) - 128
        dist_b = dist_lab[:,:,2].astype(np.float64) - 128
        
        # Color difference in opponent space
        delta_a = np.abs(ref_a - dist_a)
        delta_b = np.abs(ref_b - dist_b)
        
        # Perceptual color difference
        color_diff = np.sqrt(delta_a**2 + delta_b**2)
        
        # Normalize and convert to similarity
        max_diff = np.sqrt(256**2 + 256**2)  # Maximum possible difference
        color_similarity = 1.0 - (np.mean(color_diff) / max_diff)
        
        return max(0.0, min(1.0, color_similarity))
    
    def _analyze_spatial_frequency_response(self, ref_img: np.ndarray, dist_img: np.ndarray) -> float:
        """Analyze spatial frequency response"""
        # Apply Gabor filters at different frequencies
        frequencies = [0.1, 0.3, 0.5, 0.7]  # Cycles per pixel
        orientations = [0, np.pi/4, np.pi/2, 3*np.pi/4]
        
        responses = []
        
        for freq in frequencies:
            for orient in orientations:
                # Generate Gabor filter
                kernel = cv2.getGaborKernel((21, 21), 5, orient, 2*np.pi/freq, 0.5, 0, ktype=cv2.CV_32F)
                
                # Apply filter
                ref_response = cv2.filter2D(ref_img, cv2.CV_8UC3, kernel)
                dist_response = cv2.filter2D(dist_img, cv2.CV_8UC3, kernel)
                
                # Calculate response similarity
                response_similarity = self._calculate_ssim(ref_response, dist_response)
                responses.append(response_similarity)
        
        return np.mean(responses) if responses else 0.0
    
    def _analyze_contrast_sensitivity(self, ref_frame: np.ndarray, dist_frame: np.ndarray) -> float:
        """Analyze contrast sensitivity function"""
        # Convert to grayscale
        ref_gray = cv2.cvtColor(ref_frame, cv2.COLOR_BGR2GRAY)
        dist_gray = cv2.cvtColor(dist_frame, cv2.COLOR_BGR2GRAY)
        
        # Calculate local contrast
        ref_contrast = cv2.Laplacian(ref_gray, cv2.CV_64F)
        dist_contrast = cv2.Laplacian(dist_gray, cv2.CV_64F)
        
        # Contrast similarity
        contrast_diff = np.abs(ref_contrast - dist_contrast)
        max_contrast = np.maximum(np.abs(ref_contrast), np.abs(dist_contrast))
        
        # Avoid division by zero
        mask = max_contrast > 1e-10
        contrast_similarity = np.ones_like(contrast_diff)
        contrast_similarity[mask] = 1.0 - (contrast_diff[mask] / max_contrast[mask])
        
        return np.mean(contrast_similarity)
    
    def _calculate_visual_quality_metrics(self, perceptual_scores: List[float]) -> Dict[str, float]:
        """Calculate visual quality assessment metrics"""
        if not perceptual_scores:
            return {}
        
        scores = np.array(perceptual_scores)
        
        return {
            'mean_opinion_score': np.mean(scores) * 5,  # Convert to 5-point MOS scale
            'differential_mean_opinion_score': (np.mean(scores) - 0.5) * 10,  # DMOS scale
            'video_quality_metric': np.mean(scores),
            'temporal_consistency': 1.0 - np.std(scores),  # Lower variance = higher consistency
            'quality_variation_index': np.std(scores) / max(np.mean(scores), 0.001)
        }
    
    def _analyze_quality_degradation(self, ssim_scores: List[float], vif_scores: List[float], 
                                   ms_ssim_scores: List[float]) -> Dict[str, float]:
        """Analyze quality degradation patterns"""
        degradation = {}
        
        if ssim_scores:
            degradation['structural_degradation'] = max(0, 1.0 - np.mean(ssim_scores))
        
        if vif_scores:
            degradation['information_loss'] = max(0, 1.0 - np.mean(vif_scores))
        
        if ms_ssim_scores:
            degradation['multiscale_degradation'] = max(0, 1.0 - np.mean(ms_ssim_scores))
        
        # Overall degradation
        all_scores = ssim_scores + vif_scores + ms_ssim_scores
        if all_scores:
            degradation['overall_degradation'] = max(0, 1.0 - np.mean(all_scores))
        
        return degradation
    
    def _analyze_viewing_condition_impact(self, metrics: PerceptualMetrics) -> Dict[str, float]:
        """Analyze impact of different viewing conditions"""
        # Simulate different viewing conditions
        conditions = {}
        
        # Mobile viewing (small screen, lower quality tolerance)
        conditions['mobile_viewing'] = min(1.0, metrics.overall_perceptual_score * 1.1)
        
        # Desktop viewing (high quality expected)
        conditions['desktop_viewing'] = metrics.overall_perceptual_score
        
        # TV/streaming (intermediate quality tolerance)
        conditions['tv_streaming'] = min(1.0, metrics.overall_perceptual_score * 1.05)
        
        # Low-bandwidth conditions
        conditions['low_bandwidth'] = min(1.0, metrics.overall_perceptual_score * 0.9)
        
        return conditions
    
    def _generate_perceptual_recommendations(self, metrics: PerceptualMetrics, hvs_scores: Dict[str, float],
                                           degradation: Dict[str, float]) -> List[str]:
        """Generate perceptual quality recommendations"""
        recommendations = []
        
        if metrics.overall_perceptual_score < 0.7:
            recommendations.append("Overall perceptual quality is below good threshold - consider quality optimization")
        
        if metrics.structural_similarity_index < 0.8:
            recommendations.append("Structural similarity is low - check for blurring or detail loss")
        
        if hvs_scores.get('color_perception', 0) < 0.7:
            recommendations.append("Color perception quality is low - adjust color encoding parameters")
        
        if degradation.get('information_loss', 0) > 0.3:
            recommendations.append("Significant information loss detected - increase bitrate or adjust encoding settings")
        
        if hvs_scores.get('contrast_sensitivity', 0) < 0.7:
            recommendations.append("Contrast sensitivity issues detected - adjust gamma or contrast settings")
        
        if len(recommendations) == 0:
            recommendations.append("Perceptual quality analysis shows acceptable quality levels")
        
        return recommendations
    
    def _create_fallback_perceptual_report(self) -> PerceptualAnalysisReport:
        """Create fallback perceptual analysis report"""
        fallback_metrics = PerceptualMetrics(
            overall_perceptual_score=0.0,
            structural_similarity_index=0.0,
            visual_information_fidelity=0.0,
            multiscale_structural_similarity=0.0,
            perceptual_hash_similarity=0.0,
            visual_quality_assessment={}
        )
        
        return PerceptualAnalysisReport(
            perceptual_metrics=fallback_metrics,
            human_vision_scores={},
            quality_degradation_analysis={},
            viewing_condition_impact={},
            perceptual_recommendations=['Perceptual analysis unavailable - manual assessment recommended']
        )