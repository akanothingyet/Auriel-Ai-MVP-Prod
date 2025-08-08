"""
Compression Optimization Engine for Video Quality vs File Size Balance
Advanced algorithms for optimal compression settings and rate-distortion optimization
"""

import subprocess
import json
import numpy as np
import cv2
import os
import tempfile
import logging
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from pathlib import Path
import math

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class CompressionSettings:
    """Compression configuration parameters"""
    codec: str
    bitrate: int
    crf: int
    preset: str
    profile: str
    level: str
    pixel_format: str
    gop_size: int
    b_frames: int

@dataclass
class RateDistortionPoint:
    """Rate-distortion optimization point"""
    bitrate: float
    quality_score: float
    file_size: int
    psnr: float
    ssim: float
    vmaf: float
    compression_efficiency: float

@dataclass
class OptimizationResults:
    """Compression optimization results"""
    optimal_settings: CompressionSettings
    rate_distortion_curve: List[RateDistortionPoint]
    quality_analysis: Dict[str, float]
    size_analysis: Dict[str, float]
    efficiency_metrics: Dict[str, float]
    recommendations: List[str]

class CompressionOptimizationEngine:
    """
    Advanced compression optimization engine for optimal quality-size balance.
    Implements rate-distortion optimization and adaptive encoding strategies.
    """
    
    def __init__(self):
        """Initialize compression optimization engine"""
        self.temp_dir = tempfile.mkdtemp(prefix="compression_opt_")
        
        # Codec configurations
        self.codec_configs = {
            'h264': {
                'encoder': 'libx264',
                'presets': ['ultrafast', 'superfast', 'veryfast', 'faster', 'fast', 'medium', 'slow', 'slower', 'veryslow'],
                'profiles': ['baseline', 'main', 'high'],
                'crf_range': (18, 28),
                'max_bitrate': 50000
            },
            'h265': {
                'encoder': 'libx265',
                'presets': ['ultrafast', 'superfast', 'veryfast', 'faster', 'fast', 'medium', 'slow', 'slower', 'veryslow'],
                'profiles': ['main', 'main10'],
                'crf_range': (20, 30),
                'max_bitrate': 25000
            },
            'av1': {
                'encoder': 'libaom-av1',
                'presets': ['0', '1', '2', '3', '4', '5', '6', '7', '8'],
                'profiles': ['main'],
                'crf_range': (25, 35),
                'max_bitrate': 15000
            }
        }
        
        # Platform-specific optimization targets
        self.platform_targets = {
            'tiktok': {'max_size_mb': 287, 'max_duration': 180, 'aspect_ratio': '9:16'},
            'instagram': {'max_size_mb': 100, 'max_duration': 60, 'aspect_ratio': '1:1'},
            'youtube': {'max_size_mb': 2048, 'max_duration': 3600, 'aspect_ratio': '16:9'},
            'twitter': {'max_size_mb': 512, 'max_duration': 140, 'aspect_ratio': '16:9'}
        }
        
    def optimize_compression(self, input_path: str, target_platform: str = 'youtube',
                           target_quality: float = 0.85, target_size_mb: Optional[float] = None) -> OptimizationResults:
        """
        Optimize compression settings for target platform and quality requirements
        
        Args:
            input_path: Path to input video
            target_platform: Target platform ('tiktok', 'instagram', 'youtube', 'twitter')
            target_quality: Target quality score (0.0-1.0)
            target_size_mb: Target file size in MB (optional)
            
        Returns:
            OptimizationResults: Comprehensive optimization results
        """
        try:
            # Get video information
            video_info = self._analyze_video_properties(input_path)
            
            # Set optimization targets
            platform_config = self.platform_targets.get(target_platform, self.platform_targets['youtube'])
            if target_size_mb is None:
                target_size_mb = platform_config['max_size_mb']
            
            # Generate rate-distortion curve
            rd_curve = self._generate_rate_distortion_curve(input_path, video_info)
            
            # Find optimal settings
            optimal_settings = self._find_optimal_settings(rd_curve, target_quality, target_size_mb, video_info)
            
            # Detailed analysis
            quality_analysis = self._analyze_quality_metrics(rd_curve)
            size_analysis = self._analyze_size_metrics(rd_curve, target_size_mb)
            efficiency_metrics = self._calculate_efficiency_metrics(rd_curve)
            
            # Generate recommendations
            recommendations = self._generate_optimization_recommendations(
                optimal_settings, quality_analysis, size_analysis, platform_config
            )
            
            return OptimizationResults(
                optimal_settings=optimal_settings,
                rate_distortion_curve=rd_curve,
                quality_analysis=quality_analysis,
                size_analysis=size_analysis,
                efficiency_metrics=efficiency_metrics,
                recommendations=recommendations
            )
            
        except Exception as e:
            logger.error(f"Compression optimization failed: {e}")
            return self._create_fallback_optimization_results()
    
    def _analyze_video_properties(self, video_path: str) -> Dict[str, Any]:
        """Analyze video properties for optimization"""
        try:
            # Use FFprobe to get video information
            cmd = [
                'ffprobe', '-v', 'quiet', '-print_format', 'json', '-show_format', '-show_streams', video_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            
            if result.returncode == 0:
                probe_data = json.loads(result.stdout)
                
                # Extract video stream information
                video_stream = next((s for s in probe_data['streams'] if s['codec_type'] == 'video'), {})
                format_data = probe_data.get('format', {})
                
                return {
                    'width': int(video_stream.get('width', 1920)),
                    'height': int(video_stream.get('height', 1080)),
                    'fps': eval(video_stream.get('r_frame_rate', '30/1')),
                    'duration': float(format_data.get('duration', 0)),
                    'bitrate': int(format_data.get('bit_rate', 5000000)),
                    'size': int(format_data.get('size', 0)),
                    'codec': video_stream.get('codec_name', 'unknown'),
                    'pixel_format': video_stream.get('pix_fmt', 'yuv420p'),
                    'profile': video_stream.get('profile', 'main'),
                    'level': video_stream.get('level', 31)
                }
            else:
                # Fallback using OpenCV
                cap = cv2.VideoCapture(video_path)
                width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                fps = cap.get(cv2.CAP_PROP_FPS)
                frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                duration = frame_count / max(fps, 1)
                cap.release()
                
                file_size = os.path.getsize(video_path)
                bitrate = int((file_size * 8) / max(duration, 1))
                
                return {
                    'width': width,
                    'height': height,
                    'fps': fps,
                    'duration': duration,
                    'bitrate': bitrate,
                    'size': file_size,
                    'codec': 'unknown',
                    'pixel_format': 'yuv420p',
                    'profile': 'main',
                    'level': 31
                }
                
        except Exception as e:
            logger.error(f"Video analysis failed: {e}")
            return {
                'width': 1920, 'height': 1080, 'fps': 30, 'duration': 60,
                'bitrate': 5000000, 'size': 37500000, 'codec': 'unknown',
                'pixel_format': 'yuv420p', 'profile': 'main', 'level': 31
            }
    
    def _generate_rate_distortion_curve(self, input_path: str, video_info: Dict[str, Any]) -> List[RateDistortionPoint]:
        """Generate rate-distortion optimization curve"""
        rd_points = []
        
        # Test different compression settings
        test_configs = self._generate_test_configurations(video_info)
        
        for i, config in enumerate(test_configs[:8]):  # Limit to 8 test points
            logger.info(f"Testing compression configuration {i+1}/{min(len(test_configs), 8)}")
            
            try:
                # Encode with current configuration
                test_output = os.path.join(self.temp_dir, f"test_{i}.mp4")
                success = self._encode_video(input_path, test_output, config)
                
                if success:
                    # Measure quality and size
                    file_size = os.path.getsize(test_output)
                    bitrate = (file_size * 8) / video_info['duration'] / 1000  # kbps
                    
                    # Calculate quality metrics (simplified for performance)
                    quality_metrics = self._measure_quality_fast(input_path, test_output)
                    
                    # Calculate compression efficiency
                    efficiency = quality_metrics['overall_quality'] / max(bitrate / 1000, 0.001)
                    
                    rd_point = RateDistortionPoint(
                        bitrate=bitrate,
                        quality_score=quality_metrics['overall_quality'],
                        file_size=file_size,
                        psnr=quality_metrics.get('psnr', 0),
                        ssim=quality_metrics.get('ssim', 0),
                        vmaf=quality_metrics.get('vmaf', 0),
                        compression_efficiency=efficiency
                    )
                    
                    rd_points.append(rd_point)
                    
                    # Cleanup
                    if os.path.exists(test_output):
                        os.remove(test_output)
                
            except Exception as e:
                logger.warning(f"Test configuration {i} failed: {e}")
                continue
        
        # Sort by bitrate
        rd_points.sort(key=lambda x: x.bitrate)
        
        return rd_points
    
    def _generate_test_configurations(self, video_info: Dict[str, Any]) -> List[CompressionSettings]:
        """Generate test compression configurations"""
        configs = []
        
        # Determine appropriate codec based on resolution and requirements
        resolution = video_info['width'] * video_info['height']
        
        if resolution >= 3840 * 2160:  # 4K
            primary_codec = 'h265'
        elif resolution >= 1920 * 1080:  # HD
            primary_codec = 'h264'
        else:  # Lower resolution
            primary_codec = 'h264'
        
        codec_config = self.codec_configs[primary_codec]
        
        # Generate configurations with different CRF values
        crf_values = list(range(codec_config['crf_range'][0], codec_config['crf_range'][1] + 1, 2))
        presets = ['fast', 'medium', 'slow']
        
        for crf in crf_values[:6]:  # Limit CRF tests
            for preset in presets[:2]:  # Limit preset tests
                config = CompressionSettings(
                    codec=primary_codec,
                    bitrate=0,  # CRF mode
                    crf=crf,
                    preset=preset,
                    profile=codec_config['profiles'][0],
                    level='4.1',
                    pixel_format='yuv420p',
                    gop_size=int(video_info['fps'] * 2),  # 2-second GOP
                    b_frames=2
                )
                configs.append(config)
        
        return configs[:12]  # Limit total configurations
    
    def _encode_video(self, input_path: str, output_path: str, config: CompressionSettings) -> bool:
        """Encode video with specified configuration"""
        try:
            encoder = self.codec_configs[config.codec]['encoder']
            
            # Build FFmpeg command
            cmd = [
                'ffmpeg', '-y', '-i', input_path,
                '-c:v', encoder,
                '-preset', config.preset,
                '-crf', str(config.crf),
                '-profile:v', config.profile,
                '-pix_fmt', config.pixel_format,
                '-g', str(config.gop_size),
                '-bf', str(config.b_frames),
                '-movflags', '+faststart',
                '-t', '30',  # Limit to 30 seconds for testing
                output_path
            ]
            
            # Execute encoding
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            
            return result.returncode == 0 and os.path.exists(output_path)
            
        except Exception as e:
            logger.error(f"Video encoding failed: {e}")
            return False
    
    def _measure_quality_fast(self, reference_path: str, test_path: str) -> Dict[str, float]:
        """Fast quality measurement for optimization"""
        try:
            # Sample a few frames for quick quality assessment
            ref_cap = cv2.VideoCapture(reference_path)
            test_cap = cv2.VideoCapture(test_path)
            
            ssim_scores = []
            psnr_scores = []
            
            # Analyze 5 frames evenly distributed
            frame_count = min(int(ref_cap.get(cv2.CAP_PROP_FRAME_COUNT)), 
                            int(test_cap.get(cv2.CAP_PROP_FRAME_COUNT)))
            
            for i in range(0, frame_count, max(frame_count // 5, 1))[:5]:
                ref_cap.set(cv2.CAP_PROP_POS_FRAMES, i)
                test_cap.set(cv2.CAP_PROP_POS_FRAMES, i)
                
                ret_ref, frame_ref = ref_cap.read()
                ret_test, frame_test = test_cap.read()
                
                if ret_ref and ret_test:
                    # Quick SSIM calculation
                    ssim = self._calculate_quick_ssim(frame_ref, frame_test)
                    ssim_scores.append(ssim)
                    
                    # Quick PSNR calculation
                    psnr = self._calculate_quick_psnr(frame_ref, frame_test)
                    psnr_scores.append(psnr)
            
            ref_cap.release()
            test_cap.release()
            
            # Calculate average scores
            avg_ssim = np.mean(ssim_scores) if ssim_scores else 0.0
            avg_psnr = np.mean(psnr_scores) if psnr_scores else 0.0
            
            # Overall quality score (weighted combination)
            overall_quality = (0.7 * avg_ssim + 0.3 * min(avg_psnr / 40, 1.0))
            
            return {
                'overall_quality': overall_quality,
                'ssim': avg_ssim,
                'psnr': avg_psnr,
                'vmaf': overall_quality * 100  # Approximate VMAF
            }
            
        except Exception as e:
            logger.error(f"Quality measurement failed: {e}")
            return {'overall_quality': 0.5, 'ssim': 0.5, 'psnr': 25, 'vmaf': 50}
    
    def _calculate_quick_ssim(self, img1: np.ndarray, img2: np.ndarray) -> float:
        """Quick SSIM calculation"""
        # Convert to grayscale
        gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY) if len(img1.shape) == 3 else img1
        gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY) if len(img2.shape) == 3 else img2
        
        # Calculate means
        mu1 = np.mean(gray1)
        mu2 = np.mean(gray2)
        
        # Calculate variances and covariance
        var1 = np.var(gray1)
        var2 = np.var(gray2)
        cov = np.mean((gray1 - mu1) * (gray2 - mu2))
        
        # SSIM constants
        c1 = 0.01 ** 2
        c2 = 0.03 ** 2
        
        # SSIM calculation
        numerator = (2 * mu1 * mu2 + c1) * (2 * cov + c2)
        denominator = (mu1**2 + mu2**2 + c1) * (var1 + var2 + c2)
        
        ssim = numerator / max(denominator, 1e-10)
        return max(0.0, min(1.0, ssim))
    
    def _calculate_quick_psnr(self, img1: np.ndarray, img2: np.ndarray) -> float:
        """Quick PSNR calculation"""
        mse = np.mean((img1.astype(np.float64) - img2.astype(np.float64)) ** 2)
        if mse == 0:
            return 100.0
        
        psnr = 20 * math.log10(255.0 / math.sqrt(mse))
        return max(0.0, psnr)
    
    def _find_optimal_settings(self, rd_curve: List[RateDistortionPoint], target_quality: float,
                             target_size_mb: float, video_info: Dict[str, Any]) -> CompressionSettings:
        """Find optimal compression settings based on targets"""
        if not rd_curve:
            return self._get_default_settings()
        
        # Convert target size to bytes
        target_size_bytes = target_size_mb * 1024 * 1024
        
        # Find best point balancing quality and size
        best_point = None
        best_score = -1
        
        for point in rd_curve:
            # Quality score (how close to target quality)
            quality_score = 1.0 - abs(point.quality_score - target_quality)
            
            # Size score (prefer smaller files if quality is met)
            size_score = 1.0 if point.file_size <= target_size_bytes else target_size_bytes / point.file_size
            
            # Combined score with quality preference
            combined_score = 0.7 * quality_score + 0.3 * size_score
            
            if combined_score > best_score:
                best_score = combined_score
                best_point = point
        
        if best_point is None:
            return self._get_default_settings()
        
        # Determine settings that would produce this quality/size
        return self._reverse_engineer_settings(best_point, video_info)
    
    def _reverse_engineer_settings(self, rd_point: RateDistortionPoint, video_info: Dict[str, Any]) -> CompressionSettings:
        """Reverse engineer compression settings from rate-distortion point"""
        # Determine codec based on efficiency and file size
        resolution = video_info['width'] * video_info['height']
        
        if resolution >= 1920 * 1080:
            codec = 'h265' if rd_point.compression_efficiency > 0.5 else 'h264'
        else:
            codec = 'h264'
        
        # Estimate CRF based on quality score
        codec_config = self.codec_configs[codec]
        crf_range = codec_config['crf_range']
        
        # Map quality score to CRF (inverse relationship)
        crf = int(crf_range[1] - (rd_point.quality_score * (crf_range[1] - crf_range[0])))
        crf = max(crf_range[0], min(crf_range[1], crf))
        
        return CompressionSettings(
            codec=codec,
            bitrate=int(rd_point.bitrate),
            crf=crf,
            preset='medium',
            profile=codec_config['profiles'][0],
            level='4.1',
            pixel_format='yuv420p',
            gop_size=int(video_info['fps'] * 2),
            b_frames=2
        )
    
    def _get_default_settings(self) -> CompressionSettings:
        """Get default compression settings"""
        return CompressionSettings(
            codec='h264',
            bitrate=5000,
            crf=23,
            preset='medium',
            profile='main',
            level='4.1',
            pixel_format='yuv420p',
            gop_size=60,
            b_frames=2
        )
    
    def _analyze_quality_metrics(self, rd_curve: List[RateDistortionPoint]) -> Dict[str, float]:
        """Analyze quality metrics from rate-distortion curve"""
        if not rd_curve:
            return {}
        
        quality_scores = [p.quality_score for p in rd_curve]
        psnr_scores = [p.psnr for p in rd_curve]
        ssim_scores = [p.ssim for p in rd_curve]
        
        return {
            'max_quality': max(quality_scores),
            'min_quality': min(quality_scores),
            'avg_quality': np.mean(quality_scores),
            'quality_range': max(quality_scores) - min(quality_scores),
            'max_psnr': max(psnr_scores),
            'avg_psnr': np.mean(psnr_scores),
            'max_ssim': max(ssim_scores),
            'avg_ssim': np.mean(ssim_scores)
        }
    
    def _analyze_size_metrics(self, rd_curve: List[RateDistortionPoint], target_size_mb: float) -> Dict[str, float]:
        """Analyze file size metrics from rate-distortion curve"""
        if not rd_curve:
            return {}
        
        file_sizes = [p.file_size for p in rd_curve]
        bitrates = [p.bitrate for p in rd_curve]
        target_size_bytes = target_size_mb * 1024 * 1024
        
        return {
            'min_size_mb': min(file_sizes) / (1024 * 1024),
            'max_size_mb': max(file_sizes) / (1024 * 1024),
            'avg_size_mb': np.mean(file_sizes) / (1024 * 1024),
            'size_reduction_ratio': min(file_sizes) / max(file_sizes),
            'target_achievable': any(size <= target_size_bytes for size in file_sizes),
            'min_bitrate_kbps': min(bitrates),
            'max_bitrate_kbps': max(bitrates),
            'avg_bitrate_kbps': np.mean(bitrates)
        }
    
    def _calculate_efficiency_metrics(self, rd_curve: List[RateDistortionPoint]) -> Dict[str, float]:
        """Calculate compression efficiency metrics"""
        if not rd_curve:
            return {}
        
        efficiencies = [p.compression_efficiency for p in rd_curve]
        
        return {
            'max_efficiency': max(efficiencies),
            'avg_efficiency': np.mean(efficiencies),
            'efficiency_variance': np.var(efficiencies),
            'rate_distortion_slope': self._calculate_rd_slope(rd_curve),
            'optimal_operating_point': max(efficiencies)
        }
    
    def _calculate_rd_slope(self, rd_curve: List[RateDistortionPoint]) -> float:
        """Calculate rate-distortion curve slope"""
        if len(rd_curve) < 2:
            return 0.0
        
        # Sort by bitrate
        sorted_curve = sorted(rd_curve, key=lambda x: x.bitrate)
        
        # Calculate average slope
        slopes = []
        for i in range(1, len(sorted_curve)):
            delta_quality = sorted_curve[i].quality_score - sorted_curve[i-1].quality_score
            delta_rate = sorted_curve[i].bitrate - sorted_curve[i-1].bitrate
            
            if delta_rate > 0:
                slope = delta_quality / delta_rate
                slopes.append(slope)
        
        return np.mean(slopes) if slopes else 0.0
    
    def _generate_optimization_recommendations(self, settings: CompressionSettings, 
                                             quality_analysis: Dict[str, float],
                                             size_analysis: Dict[str, float],
                                             platform_config: Dict[str, Any]) -> List[str]:
        """Generate compression optimization recommendations"""
        recommendations = []
        
        # Quality-based recommendations
        if quality_analysis.get('avg_quality', 0) < 0.7:
            recommendations.append("Consider increasing bitrate or decreasing CRF for better quality")
        
        # Size-based recommendations
        if size_analysis.get('avg_size_mb', 0) > platform_config['max_size_mb']:
            recommendations.append(f"File size exceeds {platform_config['max_size_mb']}MB limit - reduce bitrate or increase compression")
        
        # Codec recommendations
        if settings.codec == 'h264' and quality_analysis.get('avg_quality', 0) > 0.9:
            recommendations.append("Consider H.265 codec for better compression efficiency at high quality")
        
        # Preset recommendations
        if settings.preset in ['ultrafast', 'superfast'] and quality_analysis.get('avg_quality', 0) < 0.8:
            recommendations.append("Use slower preset (medium/slow) for better quality at same bitrate")
        
        if len(recommendations) == 0:
            recommendations.append("Current compression settings appear optimal for target requirements")
        
        return recommendations
    
    def _create_fallback_optimization_results(self) -> OptimizationResults:
        """Create fallback optimization results"""
        default_settings = self._get_default_settings()
        
        return OptimizationResults(
            optimal_settings=default_settings,
            rate_distortion_curve=[],
            quality_analysis={},
            size_analysis={},
            efficiency_metrics={},
            recommendations=['Compression optimization unavailable - using default settings']
        )
    
    def __del__(self):
        """Cleanup temporary directory"""
        try:
            import shutil
            if hasattr(self, 'temp_dir') and os.path.exists(self.temp_dir):
                shutil.rmtree(self.temp_dir)
        except:
            pass