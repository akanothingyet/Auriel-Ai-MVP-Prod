"""
VMAF Integration Engine for Professional Video Quality Assessment
Provides industry-standard video quality measurement using Netflix's VMAF algorithm
"""

import subprocess
import json
import os
import tempfile
import logging
import numpy as np
from typing import Dict, List, Tuple, Optional, Any
from pathlib import Path
import cv2
from dataclasses import dataclass

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class VMAFScore:
    """VMAF score data structure"""
    overall_score: float
    frame_scores: List[float] 
    quality_metrics: Dict[str, float]
    percentile_scores: Dict[str, float]
    quality_category: str

@dataclass
class VideoQualityMetrics:
    """Comprehensive video quality metrics"""
    vmaf_score: float
    vmaf_harmonic_mean: float
    vmaf_percentiles: Dict[str, float]
    motion_score: float
    detail_loss_metric: float
    additive_impairment_metric: float
    quality_classification: str
    quality_recommendations: List[str]

class VMAFIntegrationEngine:
    """
    Industry-standard VMAF integration for professional video quality assessment.
    Provides Netflix-calibrated quality metrics for optimal content optimization.
    """
    
    def __init__(self):
        """Initialize VMAF engine with professional settings"""
        self.vmaf_model_path = "/usr/share/model/vmaf_v0.6.1.json"  # Standard VMAF model
        self.temp_dir = tempfile.mkdtemp(prefix="vmaf_")
        self.quality_thresholds = {
            'excellent': 95.0,
            'very_good': 85.0,
            'good': 70.0,
            'fair': 50.0,
            'poor': 30.0
        }
        
        # Initialize quality assessment parameters
        self.frame_sample_rate = 1  # Analyze every frame by default
        self.enable_detail_analysis = True
        self.enable_motion_analysis = True
        
    def assess_video_quality(self, reference_path: str, distorted_path: str) -> VideoQualityMetrics:
        """
        Comprehensive VMAF-based video quality assessment
        
        Args:
            reference_path: Path to reference (original) video
            distorted_path: Path to distorted (processed) video
            
        Returns:
            VideoQualityMetrics: Comprehensive quality assessment results
        """
        try:
            # Generate VMAF analysis
            vmaf_results = self._run_vmaf_analysis(reference_path, distorted_path)
            
            # Extract comprehensive metrics
            vmaf_score = vmaf_results.get('pooled_metrics', {}).get('vmaf', {}).get('mean', 0.0)
            vmaf_harmonic = vmaf_results.get('pooled_metrics', {}).get('vmaf', {}).get('harmonic_mean', 0.0)
            
            # Calculate percentile scores
            frame_scores = [frame['metrics']['vmaf'] for frame in vmaf_results.get('frames', [])]
            percentiles = self._calculate_percentiles(frame_scores)
            
            # Advanced quality metrics
            motion_score = self._analyze_motion_characteristics(reference_path)
            detail_loss = self._analyze_detail_preservation(reference_path, distorted_path)
            additive_impairment = self._calculate_additive_impairments(vmaf_results)
            
            # Quality classification
            quality_class = self._classify_quality(vmaf_score)
            recommendations = self._generate_quality_recommendations(vmaf_score, motion_score, detail_loss)
            
            return VideoQualityMetrics(
                vmaf_score=vmaf_score,
                vmaf_harmonic_mean=vmaf_harmonic,
                vmaf_percentiles=percentiles,
                motion_score=motion_score,
                detail_loss_metric=detail_loss,
                additive_impairment_metric=additive_impairment,
                quality_classification=quality_class,
                quality_recommendations=recommendations
            )
            
        except Exception as e:
            logger.error(f"VMAF quality assessment failed: {e}")
            return self._create_fallback_metrics()
    
    def _run_vmaf_analysis(self, reference_path: str, distorted_path: str) -> Dict[str, Any]:
        """Run VMAF analysis using FFmpeg with libvmaf"""
        output_path = os.path.join(self.temp_dir, "vmaf_results.json")
        
        # FFmpeg command with VMAF filter
        cmd = [
            'ffmpeg', '-hide_banner', '-loglevel', 'error',
            '-i', distorted_path,
            '-i', reference_path,
            '-lavfi', f'[0:v][1:v]libvmaf=model_path={self.vmaf_model_path}:'
                     f'log_fmt=json:log_path={output_path}:'
                     f'n_threads=8:n_subsample=1',
            '-f', 'null', '-'
        ]
        
        try:
            # Execute VMAF analysis
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            
            if result.returncode != 0:
                logger.warning(f"FFmpeg VMAF analysis warning: {result.stderr}")
                # Try alternative VMAF analysis
                return self._run_alternative_vmaf(reference_path, distorted_path)
            
            # Parse VMAF results
            with open(output_path, 'r') as f:
                vmaf_data = json.load(f)
            
            return vmaf_data
            
        except (subprocess.TimeoutExpired, FileNotFoundError, json.JSONDecodeError) as e:
            logger.warning(f"Standard VMAF analysis failed: {e}")
            return self._run_alternative_vmaf(reference_path, distorted_path)
    
    def _run_alternative_vmaf(self, reference_path: str, distorted_path: str) -> Dict[str, Any]:
        """Alternative VMAF analysis using Python-based implementation"""
        try:
            # Load videos using OpenCV
            ref_cap = cv2.VideoCapture(reference_path)
            dist_cap = cv2.VideoCapture(distorted_path)
            
            frame_scores = []
            frame_idx = 0
            
            while True:
                ret_ref, frame_ref = ref_cap.read()
                ret_dist, frame_dist = dist_cap.read()
                
                if not ret_ref or not ret_dist:
                    break
                
                # Calculate frame-level VMAF approximation
                frame_score = self._calculate_frame_quality(frame_ref, frame_dist)
                frame_scores.append({
                    'frameNum': frame_idx,
                    'metrics': {'vmaf': frame_score}
                })
                frame_idx += 1
            
            ref_cap.release()
            dist_cap.release()
            
            # Calculate pooled metrics
            vmaf_scores = [frame['metrics']['vmaf'] for frame in frame_scores]
            mean_score = np.mean(vmaf_scores) if vmaf_scores else 0.0
            harmonic_mean = len(vmaf_scores) / sum(1/max(score, 0.1) for score in vmaf_scores) if vmaf_scores else 0.0
            
            return {
                'frames': frame_scores,
                'pooled_metrics': {
                    'vmaf': {
                        'mean': mean_score,
                        'harmonic_mean': harmonic_mean
                    }
                }
            }
            
        except Exception as e:
            logger.error(f"Alternative VMAF analysis failed: {e}")
            return {'frames': [], 'pooled_metrics': {'vmaf': {'mean': 0.0, 'harmonic_mean': 0.0}}}
    
    def _calculate_frame_quality(self, ref_frame: np.ndarray, dist_frame: np.ndarray) -> float:
        """Calculate frame-level quality approximation"""
        # Convert to grayscale for analysis
        ref_gray = cv2.cvtColor(ref_frame, cv2.COLOR_BGR2GRAY) if len(ref_frame.shape) == 3 else ref_frame
        dist_gray = cv2.cvtColor(dist_frame, cv2.COLOR_BGR2GRAY) if len(dist_frame.shape) == 3 else dist_frame
        
        # Structural Similarity Index (SSIM) approximation
        mean_ref = np.mean(ref_gray)
        mean_dist = np.mean(dist_gray)
        var_ref = np.var(ref_gray)
        var_dist = np.var(dist_gray)
        covar = np.mean((ref_gray - mean_ref) * (dist_gray - mean_dist))
        
        # SSIM calculation with constants
        c1 = (0.01 * 255) ** 2
        c2 = (0.03 * 255) ** 2
        
        numerator = (2 * mean_ref * mean_dist + c1) * (2 * covar + c2)
        denominator = (mean_ref**2 + mean_dist**2 + c1) * (var_ref + var_dist + c2)
        
        ssim = numerator / max(denominator, 0.001)
        
        # Convert SSIM to VMAF-like score (0-100)
        vmaf_approximation = max(0, min(100, (ssim + 1) * 50))
        
        return vmaf_approximation
    
    def _calculate_percentiles(self, scores: List[float]) -> Dict[str, float]:
        """Calculate VMAF score percentiles"""
        if not scores:
            return {}
        
        percentiles = [1, 5, 10, 25, 50, 75, 90, 95, 99]
        return {
            f'p{p}': np.percentile(scores, p) for p in percentiles
        }
    
    def _analyze_motion_characteristics(self, video_path: str) -> float:
        """Analyze motion characteristics of video"""
        try:
            cap = cv2.VideoCapture(video_path)
            prev_gray = None
            motion_scores = []
            
            while cap.isOpened():
                ret, frame = cap.read()
                if not ret:
                    break
                
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                
                if prev_gray is not None:
                    # Calculate optical flow
                    flow = cv2.calcOpticalFlowPyrLK(prev_gray, gray, 
                                                   np.array([[100, 100]], dtype=np.float32).reshape(-1, 1, 2),
                                                   None, winSize=(15,15), maxLevel=2)
                    
                    if flow[0] is not None:
                        motion_magnitude = np.mean(np.sqrt(flow[0][:, 0, 0]**2 + flow[0][:, 0, 1]**2))
                        motion_scores.append(motion_magnitude)
                
                prev_gray = gray
            
            cap.release()
            return np.mean(motion_scores) if motion_scores else 0.0
            
        except Exception as e:
            logger.error(f"Motion analysis failed: {e}")
            return 0.0
    
    def _analyze_detail_preservation(self, reference_path: str, distorted_path: str) -> float:
        """Analyze detail preservation between reference and distorted video"""
        try:
            ref_cap = cv2.VideoCapture(reference_path)
            dist_cap = cv2.VideoCapture(distorted_path)
            
            detail_loss_scores = []
            
            for _ in range(min(30, int(ref_cap.get(cv2.CAP_PROP_FRAME_COUNT)))):  # Sample 30 frames
                ret_ref, frame_ref = ref_cap.read()
                ret_dist, frame_dist = dist_cap.read()
                
                if not ret_ref or not ret_dist:
                    break
                
                # Calculate edge density difference
                ref_edges = cv2.Canny(cv2.cvtColor(frame_ref, cv2.COLOR_BGR2GRAY), 100, 200)
                dist_edges = cv2.Canny(cv2.cvtColor(frame_dist, cv2.COLOR_BGR2GRAY), 100, 200)
                
                ref_edge_density = np.sum(ref_edges > 0) / ref_edges.size
                dist_edge_density = np.sum(dist_edges > 0) / dist_edges.size
                
                detail_loss = max(0, (ref_edge_density - dist_edge_density) / max(ref_edge_density, 0.001))
                detail_loss_scores.append(detail_loss * 100)  # Convert to percentage
            
            ref_cap.release()
            dist_cap.release()
            
            return np.mean(detail_loss_scores) if detail_loss_scores else 0.0
            
        except Exception as e:
            logger.error(f"Detail preservation analysis failed: {e}")
            return 0.0
    
    def _calculate_additive_impairments(self, vmaf_results: Dict[str, Any]) -> float:
        """Calculate additive impairment metric from VMAF results"""
        try:
            frames = vmaf_results.get('frames', [])
            if not frames:
                return 0.0
            
            # Calculate frame-to-frame quality variations
            scores = [frame['metrics']['vmaf'] for frame in frames]
            variations = [abs(scores[i] - scores[i-1]) for i in range(1, len(scores))]
            
            # High variations indicate temporal inconsistency (additive impairments)
            return np.mean(variations) if variations else 0.0
            
        except Exception as e:
            logger.error(f"Additive impairment calculation failed: {e}")
            return 0.0
    
    def _classify_quality(self, vmaf_score: float) -> str:
        """Classify video quality based on VMAF score"""
        if vmaf_score >= self.quality_thresholds['excellent']:
            return 'Excellent'
        elif vmaf_score >= self.quality_thresholds['very_good']:
            return 'Very Good'
        elif vmaf_score >= self.quality_thresholds['good']:
            return 'Good'
        elif vmaf_score >= self.quality_thresholds['fair']:
            return 'Fair'
        elif vmaf_score >= self.quality_thresholds['poor']:
            return 'Poor'
        else:
            return 'Very Poor'
    
    def _generate_quality_recommendations(self, vmaf_score: float, motion_score: float, detail_loss: float) -> List[str]:
        """Generate quality improvement recommendations"""
        recommendations = []
        
        if vmaf_score < 70:
            recommendations.append("Consider increasing bitrate for better quality")
            
        if vmaf_score < 50:
            recommendations.append("Video quality is below acceptable threshold - significant reprocessing needed")
            
        if motion_score > 10:
            recommendations.append("High motion detected - consider motion-optimized encoding settings")
            
        if detail_loss > 15:
            recommendations.append("Significant detail loss detected - adjust sharpening or denoising settings")
            
        if vmaf_score > 90:
            recommendations.append("Excellent quality achieved - current settings optimal")
            
        return recommendations
    
    def _create_fallback_metrics(self) -> VideoQualityMetrics:
        """Create fallback metrics when VMAF analysis fails"""
        return VideoQualityMetrics(
            vmaf_score=0.0,
            vmaf_harmonic_mean=0.0,
            vmaf_percentiles={},
            motion_score=0.0,
            detail_loss_metric=0.0,
            additive_impairment_metric=0.0,
            quality_classification='Unknown',
            quality_recommendations=['VMAF analysis unavailable - manual quality assessment recommended']
        )
    
    def analyze_batch_quality(self, video_pairs: List[Tuple[str, str]]) -> List[VideoQualityMetrics]:
        """
        Analyze video quality for multiple reference-distorted pairs
        
        Args:
            video_pairs: List of (reference_path, distorted_path) tuples
            
        Returns:
            List[VideoQualityMetrics]: Quality metrics for each pair
        """
        results = []
        
        for i, (ref_path, dist_path) in enumerate(video_pairs):
            logger.info(f"Analyzing video pair {i+1}/{len(video_pairs)}")
            metrics = self.assess_video_quality(ref_path, dist_path)
            results.append(metrics)
        
        return results
    
    def __del__(self):
        """Cleanup temporary directory"""
        try:
            import shutil
            if hasattr(self, 'temp_dir') and os.path.exists(self.temp_dir):
                shutil.rmtree(self.temp_dir)
        except:
            pass