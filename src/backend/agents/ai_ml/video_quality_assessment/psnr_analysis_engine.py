"""
PSNR Analysis Engine for Objective Video Quality Assessment
Provides Peak Signal-to-Noise Ratio analysis with advanced statistical metrics
"""

import numpy as np
import cv2
import logging
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
import matplotlib.pyplot as plt
from pathlib import Path
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class PSNRMetrics:
    """PSNR analysis results"""
    overall_psnr: float
    per_channel_psnr: Dict[str, float]
    frame_psnr_scores: List[float]
    statistical_metrics: Dict[str, float]
    quality_classification: str
    temporal_consistency: float

@dataclass
class AdvancedPSNRAnalysis:
    """Comprehensive PSNR analysis results"""
    luminance_psnr: float
    chrominance_psnr: float
    spatial_psnr_map: np.ndarray
    temporal_psnr_curve: List[float]
    noise_characteristics: Dict[str, float]
    quality_recommendations: List[str]

class PSNRAnalysisEngine:
    """
    Professional PSNR analysis engine for objective video quality assessment.
    Provides comprehensive signal-to-noise ratio analysis with statistical insights.
    """
    
    def __init__(self):
        """Initialize PSNR analysis engine"""
        self.psnr_thresholds = {
            'excellent': 45.0,
            'very_good': 35.0,
            'good': 25.0,
            'fair': 20.0,
            'poor': 15.0
        }
        
        # Analysis parameters
        self.enable_spatial_analysis = True
        self.enable_temporal_analysis = True
        self.enable_channel_analysis = True
        self.sample_rate = 1  # Analyze every frame
        
    def analyze_video_psnr(self, reference_path: str, distorted_path: str) -> PSNRMetrics:
        """
        Comprehensive PSNR analysis of video quality
        
        Args:
            reference_path: Path to reference (original) video
            distorted_path: Path to distorted (processed) video
            
        Returns:
            PSNRMetrics: Complete PSNR analysis results
        """
        try:
            # Load videos
            ref_cap = cv2.VideoCapture(reference_path)
            dist_cap = cv2.VideoCapture(distorted_path)
            
            if not ref_cap.isOpened() or not dist_cap.isOpened():
                raise ValueError("Cannot open video files")
            
            # Analyze frame by frame
            frame_psnrs = []
            channel_psnrs = {'R': [], 'G': [], 'B': []}
            frame_idx = 0
            
            while True:
                ret_ref, frame_ref = ref_cap.read()
                ret_dist, frame_dist = dist_cap.read()
                
                if not ret_ref or not ret_dist:
                    break
                
                # Skip frames based on sample rate
                if frame_idx % self.sample_rate != 0:
                    frame_idx += 1
                    continue
                
                # Calculate frame PSNR
                frame_psnr = self._calculate_frame_psnr(frame_ref, frame_dist)
                frame_psnrs.append(frame_psnr)
                
                # Calculate per-channel PSNR
                if self.enable_channel_analysis:
                    channel_psnr = self._calculate_channel_psnr(frame_ref, frame_dist)
                    for channel, psnr in channel_psnr.items():
                        channel_psnrs[channel].append(psnr)
                
                frame_idx += 1
            
            ref_cap.release()
            dist_cap.release()
            
            # Calculate overall metrics
            overall_psnr = np.mean(frame_psnrs) if frame_psnrs else 0.0
            per_channel_psnr = {
                channel: np.mean(scores) if scores else 0.0 
                for channel, scores in channel_psnrs.items()
            }
            
            # Statistical analysis
            statistical_metrics = self._calculate_statistical_metrics(frame_psnrs)
            
            # Quality classification
            quality_class = self._classify_psnr_quality(overall_psnr)
            
            # Temporal consistency analysis
            temporal_consistency = self._analyze_temporal_consistency(frame_psnrs)
            
            return PSNRMetrics(
                overall_psnr=overall_psnr,
                per_channel_psnr=per_channel_psnr,
                frame_psnr_scores=frame_psnrs,
                statistical_metrics=statistical_metrics,
                quality_classification=quality_class,
                temporal_consistency=temporal_consistency
            )
            
        except Exception as e:
            logger.error(f"PSNR analysis failed: {e}")
            return self._create_fallback_psnr_metrics()
    
    def _calculate_frame_psnr(self, ref_frame: np.ndarray, dist_frame: np.ndarray) -> float:
        """Calculate PSNR for a single frame"""
        # Convert to float for precision
        ref_float = ref_frame.astype(np.float64)
        dist_float = dist_frame.astype(np.float64)
        
        # Calculate MSE
        mse = np.mean((ref_float - dist_float) ** 2)
        
        if mse == 0:
            return 100.0  # Perfect match
        
        # Calculate PSNR
        max_pixel_value = 255.0
        psnr = 20 * np.log10(max_pixel_value / np.sqrt(mse))
        
        return max(0.0, psnr)
    
    def _calculate_channel_psnr(self, ref_frame: np.ndarray, dist_frame: np.ndarray) -> Dict[str, float]:
        """Calculate PSNR for individual color channels"""
        channel_names = ['B', 'G', 'R']  # OpenCV uses BGR
        channel_psnrs = {}
        
        for i, channel in enumerate(channel_names):
            ref_channel = ref_frame[:, :, i].astype(np.float64)
            dist_channel = dist_frame[:, :, i].astype(np.float64)
            
            mse = np.mean((ref_channel - dist_channel) ** 2)
            
            if mse == 0:
                psnr = 100.0
            else:
                psnr = 20 * np.log10(255.0 / np.sqrt(mse))
            
            channel_psnrs[channel] = max(0.0, psnr)
        
        return channel_psnrs
    
    def _calculate_statistical_metrics(self, psnr_scores: List[float]) -> Dict[str, float]:
        """Calculate statistical metrics for PSNR scores"""
        if not psnr_scores:
            return {}
        
        scores_array = np.array(psnr_scores)
        
        return {
            'mean': np.mean(scores_array),
            'median': np.median(scores_array),
            'std_dev': np.std(scores_array),
            'variance': np.var(scores_array),
            'min': np.min(scores_array),
            'max': np.max(scores_array),
            'range': np.max(scores_array) - np.min(scores_array),
            'p25': np.percentile(scores_array, 25),
            'p75': np.percentile(scores_array, 75),
            'p95': np.percentile(scores_array, 95),
            'coefficient_of_variation': np.std(scores_array) / max(np.mean(scores_array), 0.001)
        }
    
    def _analyze_temporal_consistency(self, psnr_scores: List[float]) -> float:
        """Analyze temporal consistency of PSNR scores"""
        if len(psnr_scores) < 2:
            return 1.0  # Perfect consistency for single frame
        
        # Calculate frame-to-frame variations
        variations = []
        for i in range(1, len(psnr_scores)):
            variation = abs(psnr_scores[i] - psnr_scores[i-1])
            variations.append(variation)
        
        # Consistency score (lower variation = higher consistency)
        avg_variation = np.mean(variations)
        consistency = max(0.0, 1.0 - (avg_variation / 20.0))  # Normalize to 0-1
        
        return consistency
    
    def _classify_psnr_quality(self, psnr_value: float) -> str:
        """Classify video quality based on PSNR value"""
        if psnr_value >= self.psnr_thresholds['excellent']:
            return 'Excellent'
        elif psnr_value >= self.psnr_thresholds['very_good']:
            return 'Very Good'
        elif psnr_value >= self.psnr_thresholds['good']:
            return 'Good'
        elif psnr_value >= self.psnr_thresholds['fair']:
            return 'Fair'
        elif psnr_value >= self.psnr_thresholds['poor']:
            return 'Poor'
        else:
            return 'Very Poor'
    
    def advanced_psnr_analysis(self, reference_path: str, distorted_path: str) -> AdvancedPSNRAnalysis:
        """
        Advanced PSNR analysis with spatial and temporal decomposition
        
        Args:
            reference_path: Path to reference video
            distorted_path: Path to distorted video
            
        Returns:
            AdvancedPSNRAnalysis: Comprehensive advanced analysis
        """
        try:
            ref_cap = cv2.VideoCapture(reference_path)
            dist_cap = cv2.VideoCapture(distorted_path)
            
            luminance_psnrs = []
            chrominance_psnrs = []
            temporal_curve = []
            spatial_maps = []
            
            frame_count = 0
            while frame_count < 100:  # Analyze first 100 frames for efficiency
                ret_ref, frame_ref = ref_cap.read()
                ret_dist, frame_dist = dist_cap.read()
                
                if not ret_ref or not ret_dist:
                    break
                
                # Convert to YUV for luminance/chrominance analysis
                ref_yuv = cv2.cvtColor(frame_ref, cv2.COLOR_BGR2YUV)
                dist_yuv = cv2.cvtColor(frame_dist, cv2.COLOR_BGR2YUV)
                
                # Luminance PSNR (Y channel)
                lum_psnr = self._calculate_channel_psnr_single(ref_yuv[:,:,0], dist_yuv[:,:,0])
                luminance_psnrs.append(lum_psnr)
                
                # Chrominance PSNR (U,V channels combined)
                chrom_psnr = (
                    self._calculate_channel_psnr_single(ref_yuv[:,:,1], dist_yuv[:,:,1]) +
                    self._calculate_channel_psnr_single(ref_yuv[:,:,2], dist_yuv[:,:,2])
                ) / 2
                chrominance_psnrs.append(chrom_psnr)
                
                # Overall frame PSNR for temporal curve
                frame_psnr = self._calculate_frame_psnr(frame_ref, frame_dist)
                temporal_curve.append(frame_psnr)
                
                # Spatial PSNR map (block-based analysis)
                if frame_count == 0:  # Only for first frame to save computation
                    spatial_map = self._calculate_spatial_psnr_map(frame_ref, frame_dist)
                    spatial_maps.append(spatial_map)
                
                frame_count += 1
            
            ref_cap.release()
            dist_cap.release()
            
            # Noise characteristics analysis
            noise_char = self._analyze_noise_characteristics(temporal_curve)
            
            # Quality recommendations
            recommendations = self._generate_advanced_recommendations(
                luminance_psnrs, chrominance_psnrs, temporal_curve, noise_char
            )
            
            return AdvancedPSNRAnalysis(
                luminance_psnr=np.mean(luminance_psnrs) if luminance_psnrs else 0.0,
                chrominance_psnr=np.mean(chrominance_psnrs) if chrominance_psnrs else 0.0,
                spatial_psnr_map=spatial_maps[0] if spatial_maps else np.array([]),
                temporal_psnr_curve=temporal_curve,
                noise_characteristics=noise_char,
                quality_recommendations=recommendations
            )
            
        except Exception as e:
            logger.error(f"Advanced PSNR analysis failed: {e}")
            return self._create_fallback_advanced_analysis()
    
    def _calculate_channel_psnr_single(self, ref_channel: np.ndarray, dist_channel: np.ndarray) -> float:
        """Calculate PSNR for a single channel"""
        mse = np.mean((ref_channel.astype(np.float64) - dist_channel.astype(np.float64)) ** 2)
        if mse == 0:
            return 100.0
        return 20 * np.log10(255.0 / np.sqrt(mse))
    
    def _calculate_spatial_psnr_map(self, ref_frame: np.ndarray, dist_frame: np.ndarray, block_size: int = 16) -> np.ndarray:
        """Calculate spatial PSNR map using block-based analysis"""
        h, w = ref_frame.shape[:2]
        psnr_map = np.zeros((h // block_size, w // block_size))
        
        for i in range(0, h - block_size, block_size):
            for j in range(0, w - block_size, block_size):
                ref_block = ref_frame[i:i+block_size, j:j+block_size]
                dist_block = dist_frame[i:i+block_size, j:j+block_size]
                
                block_psnr = self._calculate_frame_psnr(ref_block, dist_block)
                psnr_map[i//block_size, j//block_size] = block_psnr
        
        return psnr_map
    
    def _analyze_noise_characteristics(self, psnr_curve: List[float]) -> Dict[str, float]:
        """Analyze noise characteristics from temporal PSNR curve"""
        if len(psnr_curve) < 2:
            return {}
        
        # Calculate derivatives for noise analysis
        derivatives = np.diff(psnr_curve)
        
        # Noise metrics
        noise_variance = np.var(derivatives)
        noise_std = np.std(derivatives)
        high_freq_noise = np.sum(np.abs(derivatives) > np.std(derivatives)) / len(derivatives)
        
        # Trend analysis
        trend_slope = np.polyfit(range(len(psnr_curve)), psnr_curve, 1)[0]
        
        return {
            'noise_variance': noise_variance,
            'noise_std_dev': noise_std,
            'high_frequency_noise_ratio': high_freq_noise,
            'temporal_trend_slope': trend_slope,
            'signal_to_noise_ratio': np.mean(psnr_curve) / max(noise_std, 0.001)
        }
    
    def _generate_advanced_recommendations(self, lum_psnrs: List[float], chrom_psnrs: List[float], 
                                         temporal_curve: List[float], noise_char: Dict[str, float]) -> List[str]:
        """Generate advanced quality recommendations"""
        recommendations = []
        
        avg_lum = np.mean(lum_psnrs) if lum_psnrs else 0
        avg_chrom = np.mean(chrom_psnrs) if chrom_psnrs else 0
        
        if avg_lum < 25:
            recommendations.append("Luminance quality is low - consider increasing luma encoding quality")
        
        if avg_chrom < 20:
            recommendations.append("Chrominance quality is low - adjust chroma subsampling or encoding parameters")
        
        if avg_lum > avg_chrom + 10:
            recommendations.append("Chrominance degradation detected - balance luma/chroma encoding allocation")
        
        if noise_char.get('high_frequency_noise_ratio', 0) > 0.3:
            recommendations.append("High temporal noise detected - consider temporal filtering")
        
        if noise_char.get('temporal_trend_slope', 0) < -0.5:
            recommendations.append("Quality degradation over time - check encoding consistency")
        
        if len(recommendations) == 0:
            recommendations.append("PSNR analysis shows acceptable quality levels")
        
        return recommendations
    
    def batch_psnr_analysis(self, video_pairs: List[Tuple[str, str]]) -> List[PSNRMetrics]:
        """Analyze PSNR for multiple video pairs"""
        results = []
        
        for i, (ref_path, dist_path) in enumerate(video_pairs):
            logger.info(f"Analyzing PSNR for video pair {i+1}/{len(video_pairs)}")
            metrics = self.analyze_video_psnr(ref_path, dist_path)
            results.append(metrics)
        
        return results
    
    def export_analysis_report(self, metrics: PSNRMetrics, output_path: str):
        """Export PSNR analysis report to JSON"""
        report = {
            'overall_psnr': metrics.overall_psnr,
            'per_channel_psnr': metrics.per_channel_psnr,
            'statistical_metrics': metrics.statistical_metrics,
            'quality_classification': metrics.quality_classification,
            'temporal_consistency': metrics.temporal_consistency,
            'frame_count': len(metrics.frame_psnr_scores),
            'analysis_timestamp': str(pd.Timestamp.now()) if 'pd' in globals() else 'unknown'
        }
        
        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2)
    
    def _create_fallback_psnr_metrics(self) -> PSNRMetrics:
        """Create fallback PSNR metrics when analysis fails"""
        return PSNRMetrics(
            overall_psnr=0.0,
            per_channel_psnr={'R': 0.0, 'G': 0.0, 'B': 0.0},
            frame_psnr_scores=[],
            statistical_metrics={},
            quality_classification='Unknown',
            temporal_consistency=0.0
        )
    
    def _create_fallback_advanced_analysis(self) -> AdvancedPSNRAnalysis:
        """Create fallback advanced analysis when analysis fails"""
        return AdvancedPSNRAnalysis(
            luminance_psnr=0.0,
            chrominance_psnr=0.0,
            spatial_psnr_map=np.array([]),
            temporal_psnr_curve=[],
            noise_characteristics={},
            quality_recommendations=['PSNR analysis unavailable - manual assessment recommended']
        )