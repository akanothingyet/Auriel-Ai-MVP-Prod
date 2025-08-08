"""
Artifact Detection Engine for Video Quality Assessment
Advanced detection and classification of video compression artifacts and quality issues
"""

import numpy as np
import cv2
import logging
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
import scipy.ndimage
from skimage import feature, filters, measure, morphology
import math

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class ArtifactDetection:
    """Individual artifact detection result"""
    artifact_type: str
    severity: float
    location: Tuple[int, int, int, int]  # bbox
    confidence: float
    description: str

@dataclass
class FrameArtifacts:
    """Artifacts detected in a single frame"""
    frame_number: int
    artifacts: List[ArtifactDetection]
    overall_quality_score: float
    artifact_density: float

@dataclass
class VideoArtifactAnalysis:
    """Complete video artifact analysis"""
    frame_artifacts: List[FrameArtifacts]
    artifact_statistics: Dict[str, int]
    temporal_artifacts: List[Dict[str, Any]]
    overall_artifact_score: float
    quality_recommendations: List[str]

class ArtifactDetectionEngine:
    """
    Advanced artifact detection engine for comprehensive video quality analysis.
    Detects compression artifacts, noise, blur, and other quality degradations.
    """
    
    def __init__(self):
        """Initialize artifact detection engine"""
        self.artifact_thresholds = {
            'blocking': 0.3,
            'ringing': 0.25,
            'blur': 0.4,
            'noise': 0.35,
            'mosquito_noise': 0.3,
            'color_bleeding': 0.3,
            'banding': 0.25,
            'aliasing': 0.2
        }
        
        # Detection parameters
        self.block_size = 8  # DCT block size for blocking artifacts
        self.enable_temporal_analysis = True
        self.enable_spatial_analysis = True
        self.sample_frames = 30  # Number of frames to analyze
        
    def analyze_video_artifacts(self, video_path: str) -> VideoArtifactAnalysis:
        """
        Comprehensive artifact analysis of video
        
        Args:
            video_path: Path to video file
            
        Returns:
            VideoArtifactAnalysis: Complete artifact analysis results
        """
        try:
            cap = cv2.VideoCapture(video_path)
            
            if not cap.isOpened():
                raise ValueError("Cannot open video file")
            
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            frame_step = max(1, total_frames // self.sample_frames)
            
            frame_artifacts_list = []
            artifact_stats = {}
            temporal_artifacts = []
            
            prev_frame = None
            frame_idx = 0
            
            while cap.isOpened():
                ret, frame = cap.read()
                if not ret:
                    break
                
                # Skip frames based on sampling
                if frame_idx % frame_step != 0:
                    frame_idx += 1
                    continue
                
                # Detect artifacts in current frame
                frame_artifacts = self._detect_frame_artifacts(frame, frame_idx)
                frame_artifacts_list.append(frame_artifacts)
                
                # Update artifact statistics
                for artifact in frame_artifacts.artifacts:
                    artifact_type = artifact.artifact_type
                    if artifact_type not in artifact_stats:
                        artifact_stats[artifact_type] = 0
                    artifact_stats[artifact_type] += 1
                
                # Temporal artifact detection
                if prev_frame is not None and self.enable_temporal_analysis:
                    temporal_artifact = self._detect_temporal_artifacts(prev_frame, frame, frame_idx)
                    if temporal_artifact:
                        temporal_artifacts.append(temporal_artifact)
                
                prev_frame = frame.copy()
                frame_idx += 1
                
                # Limit analysis for performance
                if len(frame_artifacts_list) >= self.sample_frames:
                    break
            
            cap.release()
            
            # Calculate overall artifact score
            overall_score = self._calculate_overall_artifact_score(frame_artifacts_list)
            
            # Generate recommendations
            recommendations = self._generate_artifact_recommendations(artifact_stats, overall_score)
            
            return VideoArtifactAnalysis(
                frame_artifacts=frame_artifacts_list,
                artifact_statistics=artifact_stats,
                temporal_artifacts=temporal_artifacts,
                overall_artifact_score=overall_score,
                quality_recommendations=recommendations
            )
            
        except Exception as e:
            logger.error(f"Video artifact analysis failed: {e}")
            return self._create_fallback_artifact_analysis()
    
    def _detect_frame_artifacts(self, frame: np.ndarray, frame_number: int) -> FrameArtifacts:
        """Detect artifacts in a single frame"""
        artifacts = []
        
        # Convert to different color spaces for analysis
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
        yuv = cv2.cvtColor(frame, cv2.COLOR_BGR2YUV)
        
        # Detect blocking artifacts
        blocking_artifacts = self._detect_blocking_artifacts(gray)
        artifacts.extend(blocking_artifacts)
        
        # Detect ringing artifacts
        ringing_artifacts = self._detect_ringing_artifacts(gray)
        artifacts.extend(ringing_artifacts)
        
        # Detect blur
        blur_artifacts = self._detect_blur_artifacts(gray)
        artifacts.extend(blur_artifacts)
        
        # Detect noise
        noise_artifacts = self._detect_noise_artifacts(gray)
        artifacts.extend(noise_artifacts)
        
        # Detect mosquito noise
        mosquito_artifacts = self._detect_mosquito_noise(gray)
        artifacts.extend(mosquito_artifacts)
        
        # Detect color bleeding
        color_bleeding = self._detect_color_bleeding(frame, lab)
        artifacts.extend(color_bleeding)
        
        # Detect banding artifacts
        banding_artifacts = self._detect_banding_artifacts(gray)
        artifacts.extend(banding_artifacts)
        
        # Detect aliasing
        aliasing_artifacts = self._detect_aliasing_artifacts(gray)
        artifacts.extend(aliasing_artifacts)
        
        # Calculate overall quality score for frame
        quality_score = self._calculate_frame_quality_score(artifacts)
        
        # Calculate artifact density
        artifact_density = len(artifacts) / (frame.shape[0] * frame.shape[1]) * 1000000  # per megapixel
        
        return FrameArtifacts(
            frame_number=frame_number,
            artifacts=artifacts,
            overall_quality_score=quality_score,
            artifact_density=artifact_density
        )
    
    def _detect_blocking_artifacts(self, gray_frame: np.ndarray) -> List[ArtifactDetection]:
        """Detect DCT blocking artifacts"""
        artifacts = []
        h, w = gray_frame.shape
        
        try:
            # Analyze block boundaries
            for y in range(self.block_size, h - self.block_size, self.block_size):
                for x in range(self.block_size, w - self.block_size, self.block_size):
                    # Extract block and surrounding area
                    block = gray_frame[y-4:y+12, x-4:x+12]
                    
                    if block.shape[0] < 16 or block.shape[1] < 16:
                        continue
                    
                    # Detect vertical blocking
                    vertical_diff = np.mean(np.abs(block[:, 7] - block[:, 8]))
                    horizontal_diff = np.mean(np.abs(block[7, :] - block[8, :]))
                    
                    # Check for blocking pattern
                    avg_diff = (vertical_diff + horizontal_diff) / 2
                    
                    if avg_diff > self.artifact_thresholds['blocking'] * 255:
                        severity = min(1.0, avg_diff / (self.artifact_thresholds['blocking'] * 255))
                        
                        artifacts.append(ArtifactDetection(
                            artifact_type='blocking',
                            severity=severity,
                            location=(x-4, y-4, 16, 16),
                            confidence=0.7 + 0.3 * severity,
                            description=f'DCT blocking artifact detected with severity {severity:.2f}'
                        ))
        
        except Exception as e:
            logger.error(f"Blocking detection failed: {e}")
        
        return artifacts
    
    def _detect_ringing_artifacts(self, gray_frame: np.ndarray) -> List[ArtifactDetection]:
        """Detect ringing artifacts around edges"""
        artifacts = []
        
        try:
            # Edge detection
            edges = cv2.Canny(gray_frame, 100, 200)
            
            # Morphological operations to find potential ringing areas
            kernel = np.ones((3, 3), np.uint8)
            dilated_edges = cv2.dilate(edges, kernel, iterations=2)
            
            # Find contours of edge regions
            contours, _ = cv2.findContours(dilated_edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            for contour in contours:
                x, y, w, h = cv2.boundingRect(contour)
                
                if w < 10 or h < 10:  # Skip very small regions
                    continue
                
                # Extract region around edge
                region = gray_frame[max(0, y-5):min(gray_frame.shape[0], y+h+5),
                                  max(0, x-5):min(gray_frame.shape[1], x+w+5)]
                
                # Analyze gradient variations (ringing signature)
                grad_x = cv2.Sobel(region, cv2.CV_64F, 1, 0, ksize=3)
                grad_y = cv2.Sobel(region, cv2.CV_64F, 0, 1, ksize=3)
                gradient_mag = np.sqrt(grad_x**2 + grad_y**2)
                
                # Look for oscillatory patterns
                gradient_std = np.std(gradient_mag)
                gradient_mean = np.mean(gradient_mag)
                
                if gradient_mean > 0:
                    ringing_indicator = gradient_std / gradient_mean
                    
                    if ringing_indicator > self.artifact_thresholds['ringing']:
                        severity = min(1.0, ringing_indicator / self.artifact_thresholds['ringing'])
                        
                        artifacts.append(ArtifactDetection(
                            artifact_type='ringing',
                            severity=severity,
                            location=(x, y, w, h),
                            confidence=0.6 + 0.4 * severity,
                            description=f'Ringing artifact near edges with severity {severity:.2f}'
                        ))
        
        except Exception as e:
            logger.error(f"Ringing detection failed: {e}")
        
        return artifacts
    
    def _detect_blur_artifacts(self, gray_frame: np.ndarray) -> List[ArtifactDetection]:
        """Detect blur artifacts"""
        artifacts = []
        
        try:
            # Calculate Laplacian variance (blur detection)
            laplacian = cv2.Laplacian(gray_frame, cv2.CV_64F)
            variance = laplacian.var()
            
            # Normalize variance
            normalized_variance = variance / (gray_frame.shape[0] * gray_frame.shape[1])
            
            if normalized_variance < self.artifact_thresholds['blur']:
                severity = 1.0 - (normalized_variance / self.artifact_thresholds['blur'])
                
                artifacts.append(ArtifactDetection(
                    artifact_type='blur',
                    severity=severity,
                    location=(0, 0, gray_frame.shape[1], gray_frame.shape[0]),
                    confidence=0.8,
                    description=f'Global blur detected with severity {severity:.2f}'
                ))
            
            # Local blur detection
            block_size = 32
            for y in range(0, gray_frame.shape[0] - block_size, block_size):
                for x in range(0, gray_frame.shape[1] - block_size, block_size):
                    block = gray_frame[y:y+block_size, x:x+block_size]
                    
                    block_laplacian = cv2.Laplacian(block, cv2.CV_64F)
                    block_variance = block_laplacian.var()
                    block_normalized = block_variance / (block_size * block_size)
                    
                    if block_normalized < self.artifact_thresholds['blur'] * 0.5:
                        severity = 1.0 - (block_normalized / (self.artifact_thresholds['blur'] * 0.5))
                        
                        artifacts.append(ArtifactDetection(
                            artifact_type='blur',
                            severity=severity,
                            location=(x, y, block_size, block_size),
                            confidence=0.7,
                            description=f'Local blur detected with severity {severity:.2f}'
                        ))
        
        except Exception as e:
            logger.error(f"Blur detection failed: {e}")
        
        return artifacts
    
    def _detect_noise_artifacts(self, gray_frame: np.ndarray) -> List[ArtifactDetection]:
        """Detect noise artifacts"""
        artifacts = []
        
        try:
            # Apply Gaussian filter to estimate noise
            filtered = cv2.GaussianBlur(gray_frame, (5, 5), 1.0)
            noise = gray_frame.astype(np.float32) - filtered.astype(np.float32)
            
            # Calculate noise statistics
            noise_std = np.std(noise)
            noise_mean = np.mean(np.abs(noise))
            
            if noise_std > self.artifact_thresholds['noise'] * 255:
                severity = min(1.0, noise_std / (self.artifact_thresholds['noise'] * 255))
                
                artifacts.append(ArtifactDetection(
                    artifact_type='noise',
                    severity=severity,
                    location=(0, 0, gray_frame.shape[1], gray_frame.shape[0]),
                    confidence=0.75,
                    description=f'Noise artifact detected with std={noise_std:.2f}'
                ))
            
            # Local noise analysis
            block_size = 32
            for y in range(0, gray_frame.shape[0] - block_size, block_size * 2):
                for x in range(0, gray_frame.shape[1] - block_size, block_size * 2):
                    block_noise = noise[y:y+block_size, x:x+block_size]
                    block_std = np.std(block_noise)
                    
                    if block_std > self.artifact_thresholds['noise'] * 255 * 1.5:
                        severity = min(1.0, block_std / (self.artifact_thresholds['noise'] * 255 * 1.5))
                        
                        artifacts.append(ArtifactDetection(
                            artifact_type='noise',
                            severity=severity,
                            location=(x, y, block_size, block_size),
                            confidence=0.6,
                            description=f'Local noise with std={block_std:.2f}'
                        ))
        
        except Exception as e:
            logger.error(f"Noise detection failed: {e}")
        
        return artifacts
    
    def _detect_mosquito_noise(self, gray_frame: np.ndarray) -> List[ArtifactDetection]:
        """Detect mosquito noise artifacts"""
        artifacts = []
        
        try:
            # Mosquito noise typically appears around strong edges
            edges = cv2.Canny(gray_frame, 50, 150)
            
            # Dilate edges to create search regions
            kernel = np.ones((5, 5), np.uint8)
            edge_regions = cv2.dilate(edges, kernel, iterations=1)
            
            # Apply high-pass filter to detect high-frequency noise
            blurred = cv2.GaussianBlur(gray_frame, (3, 3), 0.5)
            high_freq = gray_frame.astype(np.float32) - blurred.astype(np.float32)
            
            # Analyze high-frequency content in edge regions
            edge_mask = edge_regions > 0
            if np.sum(edge_mask) > 0:
                edge_high_freq = high_freq[edge_mask]
                mosquito_indicator = np.std(edge_high_freq)
                
                if mosquito_indicator > self.artifact_thresholds['mosquito_noise'] * 255:
                    severity = min(1.0, mosquito_indicator / (self.artifact_thresholds['mosquito_noise'] * 255))
                    
                    # Find bounding box of edge regions
                    coords = np.column_stack(np.where(edge_mask))
                    if len(coords) > 0:
                        y_min, x_min = coords.min(axis=0)
                        y_max, x_max = coords.max(axis=0)
                        
                        artifacts.append(ArtifactDetection(
                            artifact_type='mosquito_noise',
                            severity=severity,
                            location=(x_min, y_min, x_max-x_min, y_max-y_min),
                            confidence=0.65,
                            description=f'Mosquito noise around edges with severity {severity:.2f}'
                        ))
        
        except Exception as e:
            logger.error(f"Mosquito noise detection failed: {e}")
        
        return artifacts
    
    def _detect_color_bleeding(self, frame: np.ndarray, lab_frame: np.ndarray) -> List[ArtifactDetection]:
        """Detect color bleeding artifacts"""
        artifacts = []
        
        try:
            # Analyze chrominance channels
            a_channel = lab_frame[:, :, 1].astype(np.float32) - 128
            b_channel = lab_frame[:, :, 2].astype(np.float32) - 128
            
            # Calculate color gradients
            grad_a_x = cv2.Sobel(a_channel, cv2.CV_64F, 1, 0, ksize=3)
            grad_a_y = cv2.Sobel(a_channel, cv2.CV_64F, 0, 1, ksize=3)
            grad_b_x = cv2.Sobel(b_channel, cv2.CV_64F, 1, 0, ksize=3)
            grad_b_y = cv2.Sobel(b_channel, cv2.CV_64F, 0, 1, ksize=3)
            
            # Calculate chrominance gradient magnitude
            chroma_grad = np.sqrt(grad_a_x**2 + grad_a_y**2 + grad_b_x**2 + grad_b_y**2)
            
            # Find regions with high chrominance gradients (potential bleeding)
            threshold = self.artifact_thresholds['color_bleeding'] * 100
            bleeding_mask = chroma_grad > threshold
            
            if np.sum(bleeding_mask) > 100:  # Significant bleeding detected
                # Find contours of bleeding regions
                bleeding_uint8 = (bleeding_mask * 255).astype(np.uint8)
                contours, _ = cv2.findContours(bleeding_uint8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                
                for contour in contours:
                    x, y, w, h = cv2.boundingRect(contour)
                    
                    if w * h > 50:  # Skip very small regions
                        region_grad = chroma_grad[y:y+h, x:x+w]
                        severity = min(1.0, np.mean(region_grad) / threshold)
                        
                        artifacts.append(ArtifactDetection(
                            artifact_type='color_bleeding',
                            severity=severity,
                            location=(x, y, w, h),
                            confidence=0.6,
                            description=f'Color bleeding with severity {severity:.2f}'
                        ))
        
        except Exception as e:
            logger.error(f"Color bleeding detection failed: {e}")
        
        return artifacts
    
    def _detect_banding_artifacts(self, gray_frame: np.ndarray) -> List[ArtifactDetection]:
        """Detect color/intensity banding artifacts"""
        artifacts = []
        
        try:
            # Analyze intensity gradients
            grad_x = cv2.Sobel(gray_frame, cv2.CV_64F, 1, 0, ksize=3)
            grad_y = cv2.Sobel(gray_frame, cv2.CV_64F, 0, 1, ksize=3)
            gradient_mag = np.sqrt(grad_x**2 + grad_y**2)
            
            # Look for regular patterns indicating banding
            # Horizontal banding detection
            for y in range(10, gray_frame.shape[0] - 10, 5):
                row_profile = gray_frame[y, :]
                row_diff = np.diff(row_profile)
                
                # Check for sudden intensity changes (banding signature)
                band_threshold = self.artifact_thresholds['banding'] * 255
                band_locations = np.where(np.abs(row_diff) > band_threshold)[0]
                
                if len(band_locations) > 3:  # Multiple bands detected
                    # Check if bands are regularly spaced
                    band_spacing = np.diff(band_locations)
                    spacing_regularity = np.std(band_spacing) / max(np.mean(band_spacing), 1)
                    
                    if spacing_regularity < 0.3:  # Regular spacing indicates banding
                        severity = min(1.0, len(band_locations) / 10)
                        
                        artifacts.append(ArtifactDetection(
                            artifact_type='banding',
                            severity=severity,
                            location=(0, max(0, y-5), gray_frame.shape[1], 10),
                            confidence=0.7,
                            description=f'Horizontal banding detected with {len(band_locations)} bands'
                        ))
            
            # Vertical banding detection (similar logic)
            for x in range(10, gray_frame.shape[1] - 10, 5):
                col_profile = gray_frame[:, x]
                col_diff = np.diff(col_profile)
                
                band_threshold = self.artifact_thresholds['banding'] * 255
                band_locations = np.where(np.abs(col_diff) > band_threshold)[0]
                
                if len(band_locations) > 3:
                    band_spacing = np.diff(band_locations)
                    spacing_regularity = np.std(band_spacing) / max(np.mean(band_spacing), 1)
                    
                    if spacing_regularity < 0.3:
                        severity = min(1.0, len(band_locations) / 10)
                        
                        artifacts.append(ArtifactDetection(
                            artifact_type='banding',
                            severity=severity,
                            location=(max(0, x-5), 0, 10, gray_frame.shape[0]),
                            confidence=0.7,
                            description=f'Vertical banding detected with {len(band_locations)} bands'
                        ))
        
        except Exception as e:
            logger.error(f"Banding detection failed: {e}")
        
        return artifacts
    
    def _detect_aliasing_artifacts(self, gray_frame: np.ndarray) -> List[ArtifactDetection]:
        """Detect aliasing artifacts"""
        artifacts = []
        
        try:
            # Apply FFT to detect high-frequency aliasing
            f_transform = np.fft.fft2(gray_frame)
            f_shift = np.fft.fftshift(f_transform)
            magnitude_spectrum = np.abs(f_shift)
            
            # Analyze high-frequency content
            h, w = magnitude_spectrum.shape
            center_y, center_x = h // 2, w // 2
            
            # Create mask for high frequencies
            y, x = np.ogrid[:h, :w]
            mask = ((x - center_x)**2 + (y - center_y)**2) > (min(h, w) * 0.3)**2
            
            high_freq_energy = np.sum(magnitude_spectrum[mask])
            total_energy = np.sum(magnitude_spectrum)
            
            if total_energy > 0:
                high_freq_ratio = high_freq_energy / total_energy
                
                if high_freq_ratio > self.artifact_thresholds['aliasing']:
                    severity = min(1.0, high_freq_ratio / self.artifact_thresholds['aliasing'])
                    
                    artifacts.append(ArtifactDetection(
                        artifact_type='aliasing',
                        severity=severity,
                        location=(0, 0, gray_frame.shape[1], gray_frame.shape[0]),
                        confidence=0.5,
                        description=f'Aliasing detected with high-frequency ratio {high_freq_ratio:.3f}'
                    ))
        
        except Exception as e:
            logger.error(f"Aliasing detection failed: {e}")
        
        return artifacts
    
    def _detect_temporal_artifacts(self, prev_frame: np.ndarray, curr_frame: np.ndarray, frame_idx: int) -> Optional[Dict[str, Any]]:
        """Detect temporal artifacts between consecutive frames"""
        try:
            # Convert to grayscale
            prev_gray = cv2.cvtColor(prev_frame, cv2.COLOR_BGR2GRAY)
            curr_gray = cv2.cvtColor(curr_frame, cv2.COLOR_BGR2GRAY)
            
            # Frame difference
            frame_diff = cv2.absdiff(curr_gray, prev_gray)
            
            # Detect flickering (sudden intensity changes)
            flicker_metric = np.mean(frame_diff)
            
            # Detect temporal blocking (frame-to-frame blocking inconsistency)
            temporal_blocking = self._analyze_temporal_blocking(prev_gray, curr_gray)
            
            if flicker_metric > 30 or temporal_blocking > 0.5:
                return {
                    'type': 'temporal_artifact',
                    'frame_number': frame_idx,
                    'flicker_metric': flicker_metric,
                    'temporal_blocking': temporal_blocking,
                    'severity': min(1.0, max(flicker_metric / 30, temporal_blocking))
                }
        
        except Exception as e:
            logger.error(f"Temporal artifact detection failed: {e}")
        
        return None
    
    def _analyze_temporal_blocking(self, prev_frame: np.ndarray, curr_frame: np.ndarray) -> float:
        """Analyze temporal consistency of blocking artifacts"""
        try:
            block_size = 8
            blocking_diff = 0
            block_count = 0
            
            for y in range(0, prev_frame.shape[0] - block_size, block_size):
                for x in range(0, prev_frame.shape[1] - block_size, block_size):
                    # Extract blocks
                    prev_block = prev_frame[y:y+block_size, x:x+block_size]
                    curr_block = curr_frame[y:y+block_size, x:x+block_size]
                    
                    # Calculate block difference
                    block_diff = np.mean(np.abs(prev_block.astype(np.float32) - curr_block.astype(np.float32)))
                    
                    # Analyze block boundary consistency
                    if x > 0 and y > 0:  # Not at image borders
                        prev_boundary_diff = np.abs(np.mean(prev_block[0, :]) - np.mean(prev_frame[y-1, x:x+block_size]))
                        curr_boundary_diff = np.abs(np.mean(curr_block[0, :]) - np.mean(curr_frame[y-1, x:x+block_size]))
                        
                        boundary_inconsistency = abs(prev_boundary_diff - curr_boundary_diff)
                        blocking_diff += boundary_inconsistency
                        
                    block_count += 1
            
            return blocking_diff / max(block_count, 1) / 255
        
        except Exception as e:
            logger.error(f"Temporal blocking analysis failed: {e}")
            return 0.0
    
    def _calculate_frame_quality_score(self, artifacts: List[ArtifactDetection]) -> float:
        """Calculate overall quality score for frame based on artifacts"""
        if not artifacts:
            return 1.0
        
        # Weight different artifact types
        weights = {
            'blocking': 0.2,
            'ringing': 0.15,
            'blur': 0.25,
            'noise': 0.15,
            'mosquito_noise': 0.1,
            'color_bleeding': 0.05,
            'banding': 0.05,
            'aliasing': 0.05
        }
        
        total_degradation = 0
        for artifact in artifacts:
            weight = weights.get(artifact.artifact_type, 0.1)
            total_degradation += weight * artifact.severity * artifact.confidence
        
        # Convert degradation to quality score
        quality_score = max(0.0, 1.0 - total_degradation)
        return quality_score
    
    def _calculate_overall_artifact_score(self, frame_artifacts_list: List[FrameArtifacts]) -> float:
        """Calculate overall artifact score for entire video"""
        if not frame_artifacts_list:
            return 1.0
        
        quality_scores = [frame_artifacts.overall_quality_score for frame_artifacts in frame_artifacts_list]
        return np.mean(quality_scores)
    
    def _generate_artifact_recommendations(self, artifact_stats: Dict[str, int], overall_score: float) -> List[str]:
        """Generate recommendations based on detected artifacts"""
        recommendations = []
        
        total_artifacts = sum(artifact_stats.values())
        
        if overall_score < 0.5:
            recommendations.append("Video quality is severely degraded - consider reprocessing with higher quality settings")
        
        if 'blocking' in artifact_stats and artifact_stats['blocking'] > total_artifacts * 0.3:
            recommendations.append("Significant blocking artifacts detected - increase bitrate or use higher quality codec")
        
        if 'blur' in artifact_stats and artifact_stats['blur'] > 3:
            recommendations.append("Blur artifacts detected - check source quality and encoding sharpening settings")
        
        if 'noise' in artifact_stats and artifact_stats['noise'] > 5:
            recommendations.append("Noise artifacts detected - apply denoising or increase bitrate")
        
        if 'banding' in artifact_stats and artifact_stats['banding'] > 2:
            recommendations.append("Color banding detected - increase bit depth or apply dithering")
        
        if total_artifacts == 0:
            recommendations.append("No significant artifacts detected - video quality appears good")
        elif overall_score > 0.8:
            recommendations.append("Minor artifacts detected but overall quality is acceptable")
        
        return recommendations
    
    def _create_fallback_artifact_analysis(self) -> VideoArtifactAnalysis:
        """Create fallback artifact analysis when detection fails"""
        return VideoArtifactAnalysis(
            frame_artifacts=[],
            artifact_statistics={},
            temporal_artifacts=[],
            overall_artifact_score=0.5,
            quality_recommendations=['Artifact analysis unavailable - manual quality assessment recommended']
        )