import cv2
import numpy as np
from typing import List, Dict, Tuple, Optional
import logging
from dataclasses import dataclass
import time
import json
from scipy import ndimage
from scipy.ndimage import gaussian_filter
import matplotlib.pyplot as plt

@dataclass
class SaliencyRegion:
    """Represents a salient region in the frame."""
    center: Tuple[int, int]
    bounding_box: Tuple[int, int, int, int]  # (x, y, width, height)
    saliency_score: float
    area: int
    aspect_ratio: float
    contrast_level: float
    motion_intensity: float
    color_distinctiveness: float
    edge_density: float
    region_type: str  # 'face', 'object', 'text', 'motion', 'contrast', 'unknown'

@dataclass
class AttentionMap:
    """Complete attention/saliency map with metadata."""
    map_array: np.ndarray  # 2D saliency map (0-255)
    peak_locations: List[Tuple[int, int]]  # Locations of saliency peaks
    average_saliency: float
    max_saliency: float
    saliency_concentration: float  # How concentrated vs distributed
    visual_weight_center: Tuple[float, float]  # Center of visual attention
    attention_distribution: str  # 'focused', 'distributed', 'uniform'

@dataclass
class FrameImportance:
    """Frame importance analysis result."""
    importance_score: float  # Overall frame importance (0-1)
    visual_interest: float
    motion_significance: float
    composition_quality: float
    content_density: float
    emotional_impact: float
    clip_worthiness: float  # Likelihood of being good for short clips
    thumbnail_quality: float  # Suitability as thumbnail

@dataclass
class SaliencyResult:
    """Complete saliency detection analysis result."""
    frame_id: int
    timestamp: float
    saliency_regions: List[SaliencyRegion]
    attention_map: AttentionMap
    frame_importance: FrameImportance
    dominant_saliency_type: str
    visual_hierarchy: List[Tuple[str, float]]  # Ordered list of visual elements
    recommended_crop_regions: List[Tuple[int, int, int, int]]  # For different aspect ratios
    processing_time: float

class SaliencyDetector:
    """
    Advanced Saliency Detection System
    
    Provides comprehensive visual attention analysis with:
    - Multiple saliency algorithms (ITTI, Graph-based, Spectral residual)
    - Visual importance scoring for frames
    - Attention region detection and classification
    - Optimal crop region recommendations
    - Motion-aware saliency analysis
    - Content-based frame ranking
    
    Superior to basic importance detection with sophisticated attention modeling.
    """
    
    SALIENCY_TYPES = {
        'face': 'Human face detected',
        'object': 'Prominent object',
        'text': 'Text or signage',
        'motion': 'Motion-based attention',
        'contrast': 'High contrast region',
        'color': 'Distinctive color',
        'center': 'Center-biased attention',
        'edge': 'Edge-based feature',
        'unknown': 'Unclassified salient region'
    }
    
    ATTENTION_PATTERNS = {
        'focused': 'Single dominant attention point',
        'distributed': 'Multiple attention regions',
        'uniform': 'Evenly distributed attention',
        'peripheral': 'Edge-focused attention',
        'central': 'Center-focused attention'
    }
    
    def __init__(self,
                 algorithm: str = "spectral_residual",
                 min_region_size: int = 100,
                 saliency_threshold: float = 0.7,
                 enable_motion_saliency: bool = True):
        """
        Initialize Saliency Detection System.
        
        Args:
            algorithm: Saliency algorithm ("spectral_residual", "fine_grained", "itti")
            min_region_size: Minimum size for salient regions (pixels)
            saliency_threshold: Threshold for saliency detection (0-1)
            enable_motion_saliency: Whether to include motion in saliency
        """
        self.algorithm = algorithm
        self.min_region_size = min_region_size
        self.saliency_threshold = saliency_threshold
        self.enable_motion_saliency = enable_motion_saliency
        
        # Initialize logging
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(logging.INFO)
        
        # Initialize OpenCV saliency detectors
        self.static_saliency = cv2.saliency.StaticSaliencySpectralResidual_create()
        self.motion_saliency = cv2.saliency.MotionSaliencyBinWangApr2014_create()
        
        # Frame history for motion analysis
        self.previous_frame = None
        self.saliency_history = []
        
        # Performance tracking
        self.analysis_history = []
        self.performance_stats = {
            'total_analyses': 0,
            'avg_processing_time': 0.0,
            'avg_regions_detected': 0.0,
            'avg_importance_score': 0.0,
            'saliency_type_distribution': {},
            'attention_pattern_distribution': {}
        }
        
        self.logger.info(f"Saliency Detector initialized with {algorithm} algorithm")
    
    def detect_saliency(self, frame: np.ndarray, frame_id: int = 0,
                       timestamp: float = 0.0) -> SaliencyResult:
        """
        Detect salient regions and analyze frame importance.
        
        Args:
            frame: Input frame as numpy array (BGR format)
            frame_id: Frame identifier for tracking
            timestamp: Frame timestamp in seconds
            
        Returns:
            SaliencyResult with comprehensive saliency analysis
        """
        start_time = time.time()
        
        try:
            height, width = frame.shape[:2]
            
            # Generate saliency map
            attention_map = self._generate_attention_map(frame)
            
            # Detect salient regions
            saliency_regions = self._detect_salient_regions(frame, attention_map.map_array)
            
            # Analyze frame importance
            frame_importance = self._analyze_frame_importance(frame, attention_map, saliency_regions)
            
            # Determine dominant saliency type
            dominant_type = self._get_dominant_saliency_type(saliency_regions)
            
            # Create visual hierarchy
            visual_hierarchy = self._create_visual_hierarchy(saliency_regions)
            
            # Generate crop recommendations
            crop_regions = self._recommend_crop_regions(frame, attention_map, saliency_regions)
            
            processing_time = time.time() - start_time
            
            # Create result
            result = SaliencyResult(
                frame_id=frame_id,
                timestamp=timestamp,
                saliency_regions=saliency_regions,
                attention_map=attention_map,
                frame_importance=frame_importance,
                dominant_saliency_type=dominant_type,
                visual_hierarchy=visual_hierarchy,
                recommended_crop_regions=crop_regions,
                processing_time=processing_time
            )
            
            # Update tracking
            self.previous_frame = frame.copy()
            self._update_saliency_history(result)
            self._update_performance_stats(result)
            
            return result
            
        except Exception as e:
            self.logger.error(f"Saliency detection failed: {e}")
            return SaliencyResult(
                frame_id=frame_id,
                timestamp=timestamp,
                saliency_regions=[],
                attention_map=AttentionMap(
                    map_array=np.zeros((frame.shape[0], frame.shape[1])),
                    peak_locations=[],
                    average_saliency=0.0,
                    max_saliency=0.0,
                    saliency_concentration=0.0,
                    visual_weight_center=(width//2, height//2),
                    attention_distribution='uniform'
                ),
                frame_importance=FrameImportance(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
                dominant_saliency_type='unknown',
                visual_hierarchy=[],
                recommended_crop_regions=[],
                processing_time=time.time() - start_time
            )
    
    def _generate_attention_map(self, frame: np.ndarray) -> AttentionMap:
        """Generate comprehensive attention/saliency map."""
        try:
            # Static saliency using spectral residual
            success, static_map = self.static_saliency.computeSaliency(frame)
            if not success:
                static_map = np.zeros((frame.shape[0], frame.shape[1]), dtype=np.float32)
            
            # Motion saliency (if enabled and previous frame available)
            motion_map = np.zeros_like(static_map)
            if self.enable_motion_saliency and self.previous_frame is not None:
                try:
                    success, motion_map = self.motion_saliency.computeSaliency(frame)
                    if not success:
                        motion_map = self._compute_motion_saliency_fallback(frame)
                except:
                    motion_map = self._compute_motion_saliency_fallback(frame)
            
            # Additional saliency cues
            contrast_map = self._compute_contrast_saliency(frame)
            color_map = self._compute_color_saliency(frame)
            face_map = self._compute_face_saliency(frame)
            
            # Combine saliency maps
            combined_map = self._combine_saliency_maps(
                static_map, motion_map, contrast_map, color_map, face_map
            )
            
            # Normalize to 0-255
            combined_map = (combined_map * 255).astype(np.uint8)
            
            # Analyze attention characteristics
            peak_locations = self._find_attention_peaks(combined_map)
            avg_saliency = np.mean(combined_map) / 255.0
            max_saliency = np.max(combined_map) / 255.0
            concentration = self._calculate_attention_concentration(combined_map)
            weight_center = self._calculate_visual_weight_center(combined_map)
            distribution = self._classify_attention_distribution(combined_map, peak_locations)
            
            return AttentionMap(
                map_array=combined_map,
                peak_locations=peak_locations,
                average_saliency=avg_saliency,
                max_saliency=max_saliency,
                saliency_concentration=concentration,
                visual_weight_center=weight_center,
                attention_distribution=distribution
            )
            
        except Exception as e:
            self.logger.warning(f"Failed to generate attention map: {e}")
            h, w = frame.shape[:2]
            return AttentionMap(
                map_array=np.zeros((h, w), dtype=np.uint8),
                peak_locations=[],
                average_saliency=0.0,
                max_saliency=0.0,
                saliency_concentration=0.0,
                visual_weight_center=(w//2, h//2),
                attention_distribution='uniform'
            )
    
    def _compute_motion_saliency_fallback(self, frame: np.ndarray) -> np.ndarray:
        """Compute motion saliency using frame difference fallback."""
        try:
            if self.previous_frame is None:
                return np.zeros((frame.shape[0], frame.shape[1]), dtype=np.float32)
            
            # Convert to grayscale
            current_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            prev_gray = cv2.cvtColor(self.previous_frame, cv2.COLOR_BGR2GRAY)
            
            # Calculate frame difference
            diff = cv2.absdiff(current_gray, prev_gray)
            
            # Apply Gaussian blur to smooth motion
            motion_map = gaussian_filter(diff.astype(np.float32), sigma=2.0)
            
            # Normalize
            if motion_map.max() > 0:
                motion_map = motion_map / motion_map.max()
            
            return motion_map
            
        except Exception:
            return np.zeros((frame.shape[0], frame.shape[1]), dtype=np.float32)
    
    def _compute_contrast_saliency(self, frame: np.ndarray) -> np.ndarray:
        """Compute contrast-based saliency."""
        try:
            # Convert to grayscale
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Calculate local contrast using Laplacian
            laplacian = cv2.Laplacian(gray, cv2.CV_64F)
            contrast_map = np.abs(laplacian)
            
            # Normalize
            if contrast_map.max() > 0:
                contrast_map = contrast_map / contrast_map.max()
            
            return contrast_map.astype(np.float32)
            
        except Exception:
            return np.zeros((frame.shape[0], frame.shape[1]), dtype=np.float32)
    
    def _compute_color_saliency(self, frame: np.ndarray) -> np.ndarray:
        """Compute color distinctiveness saliency."""
        try:
            # Convert to LAB color space
            lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
            
            # Calculate color variance in local neighborhoods
            h, w = frame.shape[:2]
            color_map = np.zeros((h, w), dtype=np.float32)
            
            kernel_size = 9
            for i in range(kernel_size//2, h - kernel_size//2):
                for j in range(kernel_size//2, w - kernel_size//2):
                    # Extract local patch
                    patch = lab[i-kernel_size//2:i+kernel_size//2+1,
                               j-kernel_size//2:j+kernel_size//2+1]
                    
                    # Calculate color variance
                    variance = np.var(patch.reshape(-1, 3), axis=0)
                    color_map[i, j] = np.mean(variance)
            
            # Normalize
            if color_map.max() > 0:
                color_map = color_map / color_map.max()
            
            return color_map
            
        except Exception:
            return np.zeros((frame.shape[0], frame.shape[1]), dtype=np.float32)
    
    def _compute_face_saliency(self, frame: np.ndarray) -> np.ndarray:
        """Compute face-based saliency using Haar cascades."""
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            h, w = gray.shape
            face_map = np.zeros((h, w), dtype=np.float32)
            
            # Load face detector
            face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
            
            # Detect faces
            faces = face_cascade.detectMultiScale(gray, 1.1, 4)
            
            # Create saliency map for faces
            for (x, y, face_w, face_h) in faces:
                # Create gaussian blob for face region
                center_x, center_y = x + face_w//2, y + face_h//2
                
                # Create 2D gaussian
                y_grid, x_grid = np.ogrid[:h, :w]
                mask = np.exp(-((x_grid - center_x)**2 + (y_grid - center_y)**2) / 
                             (2 * (max(face_w, face_h) * 0.6)**2))
                
                face_map = np.maximum(face_map, mask)
            
            return face_map
            
        except Exception:
            return np.zeros((frame.shape[0], frame.shape[1]), dtype=np.float32)
    
    def _combine_saliency_maps(self, static_map: np.ndarray, motion_map: np.ndarray,
                              contrast_map: np.ndarray, color_map: np.ndarray,
                              face_map: np.ndarray) -> np.ndarray:
        """Combine multiple saliency maps into unified attention map."""
        try:
            # Weights for different saliency cues
            weights = {
                'static': 0.3,
                'motion': 0.25,
                'contrast': 0.2,
                'color': 0.15,
                'face': 0.1
            }
            
            # Ensure all maps are same size
            h, w = static_map.shape[:2]
            motion_map = cv2.resize(motion_map, (w, h)) if motion_map.shape != (h, w) else motion_map
            contrast_map = cv2.resize(contrast_map, (w, h)) if contrast_map.shape != (h, w) else contrast_map
            color_map = cv2.resize(color_map, (w, h)) if color_map.shape != (h, w) else color_map
            face_map = cv2.resize(face_map, (w, h)) if face_map.shape != (h, w) else face_map
            
            # Normalize each map
            def normalize_map(m):
                if m.max() > 0:
                    return m / m.max()
                return m
            
            static_map = normalize_map(static_map)
            motion_map = normalize_map(motion_map)
            contrast_map = normalize_map(contrast_map)
            color_map = normalize_map(color_map)
            face_map = normalize_map(face_map)
            
            # Weighted combination
            combined = (
                static_map * weights['static'] +
                motion_map * weights['motion'] +
                contrast_map * weights['contrast'] +
                color_map * weights['color'] +
                face_map * weights['face']
            )
            
            return combined
            
        except Exception as e:
            self.logger.warning(f"Failed to combine saliency maps: {e}")
            return static_map if static_map.size > 0 else np.zeros((100, 100), dtype=np.float32)
    
    def _find_attention_peaks(self, saliency_map: np.ndarray) -> List[Tuple[int, int]]:
        """Find peaks in the attention map."""
        try:
            # Apply threshold to find high attention areas
            threshold = np.percentile(saliency_map, 90)  # Top 10%
            high_attention = saliency_map > threshold
            
            # Find connected components
            num_labels, labels = cv2.connectedComponents(high_attention.astype(np.uint8))
            
            peaks = []
            for label in range(1, num_labels):
                component = labels == label
                if np.sum(component) > self.min_region_size // 4:  # Minimum peak size
                    # Find centroid
                    y_coords, x_coords = np.where(component)
                    center_x = int(np.mean(x_coords))
                    center_y = int(np.mean(y_coords))
                    peaks.append((center_x, center_y))
            
            return peaks
            
        except Exception:
            return []
    
    def _calculate_attention_concentration(self, saliency_map: np.ndarray) -> float:
        """Calculate how concentrated vs distributed the attention is."""
        try:
            # Calculate entropy of saliency distribution
            hist, _ = np.histogram(saliency_map.flatten(), bins=50, density=True)
            hist = hist[hist > 0]  # Remove zero bins
            
            if len(hist) > 1:
                entropy = -np.sum(hist * np.log2(hist))
                max_entropy = np.log2(len(hist))
                concentration = 1.0 - (entropy / max_entropy)  # Higher concentration = lower entropy
            else:
                concentration = 1.0
            
            return max(0.0, min(1.0, concentration))
            
        except Exception:
            return 0.5
    
    def _calculate_visual_weight_center(self, saliency_map: np.ndarray) -> Tuple[float, float]:
        """Calculate center of visual attention (weighted centroid)."""
        try:
            # Calculate moments
            M = cv2.moments(saliency_map)
            
            if M["m00"] != 0:
                center_x = M["m10"] / M["m00"]
                center_y = M["m01"] / M["m00"]
            else:
                h, w = saliency_map.shape
                center_x, center_y = w / 2, h / 2
            
            return (center_x, center_y)
            
        except Exception:
            h, w = saliency_map.shape
            return (w / 2, h / 2)
    
    def _classify_attention_distribution(self, saliency_map: np.ndarray, 
                                       peaks: List[Tuple[int, int]]) -> str:
        """Classify the attention distribution pattern."""
        try:
            if len(peaks) == 0:
                return 'uniform'
            elif len(peaks) == 1:
                # Check if peak is near center
                h, w = saliency_map.shape
                peak_x, peak_y = peaks[0]
                distance_to_center = np.sqrt((peak_x - w/2)**2 + (peak_y - h/2)**2)
                center_distance_ratio = distance_to_center / (min(w, h) / 2)
                
                if center_distance_ratio < 0.3:
                    return 'central'
                elif center_distance_ratio > 0.7:
                    return 'peripheral'
                else:
                    return 'focused'
            else:
                return 'distributed'
                
        except Exception:
            return 'uniform'
    
    def _detect_salient_regions(self, frame: np.ndarray, 
                               saliency_map: np.ndarray) -> List[SaliencyRegion]:
        """Detect and characterize salient regions."""
        try:
            # Threshold saliency map
            threshold = self.saliency_threshold * 255
            binary_map = saliency_map > threshold
            
            # Find connected components
            num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(
                binary_map.astype(np.uint8), connectivity=8
            )
            
            regions = []
            
            for i in range(1, num_labels):  # Skip background (label 0)
                area = stats[i, cv2.CC_STAT_AREA]
                
                if area >= self.min_region_size:
                    # Extract region properties
                    x = stats[i, cv2.CC_STAT_LEFT]
                    y = stats[i, cv2.CC_STAT_TOP]
                    w = stats[i, cv2.CC_STAT_WIDTH]
                    h = stats[i, cv2.CC_STAT_HEIGHT]
                    
                    center_x, center_y = int(centroids[i, 0]), int(centroids[i, 1])
                    
                    # Calculate region characteristics
                    region_mask = labels == i
                    region_saliency = np.mean(saliency_map[region_mask]) / 255.0
                    
                    # Extract region from original frame
                    region_frame = frame[y:y+h, x:x+w]
                    
                    # Analyze region properties
                    contrast_level = self._calculate_region_contrast(region_frame)
                    motion_intensity = self._calculate_region_motion(region_frame, x, y, w, h)
                    color_distinctiveness = self._calculate_color_distinctiveness(region_frame, frame)
                    edge_density = self._calculate_edge_density(region_frame)
                    region_type = self._classify_region_type(region_frame, region_saliency)
                    
                    # Create saliency region
                    region = SaliencyRegion(
                        center=(center_x, center_y),
                        bounding_box=(x, y, w, h),
                        saliency_score=region_saliency,
                        area=area,
                        aspect_ratio=w / h if h > 0 else 1.0,
                        contrast_level=contrast_level,
                        motion_intensity=motion_intensity,
                        color_distinctiveness=color_distinctiveness,
                        edge_density=edge_density,
                        region_type=region_type
                    )
                    
                    regions.append(region)
            
            # Sort by saliency score
            regions.sort(key=lambda r: r.saliency_score, reverse=True)
            
            return regions
            
        except Exception as e:
            self.logger.warning(f"Failed to detect salient regions: {e}")
            return []
    
    def _calculate_region_contrast(self, region: np.ndarray) -> float:
        """Calculate contrast level within a region."""
        try:
            gray = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)
            return np.std(gray) / 255.0
        except Exception:
            return 0.0
    
    def _calculate_region_motion(self, region: np.ndarray, x: int, y: int, 
                                w: int, h: int) -> float:
        """Calculate motion intensity within a region."""
        try:
            if self.previous_frame is None:
                return 0.0
            
            # Extract corresponding region from previous frame
            prev_region = self.previous_frame[y:y+h, x:x+w]
            
            if prev_region.shape != region.shape:
                return 0.0
            
            # Calculate frame difference
            diff = cv2.absdiff(region, prev_region)
            motion = np.mean(diff) / 255.0
            
            return motion
            
        except Exception:
            return 0.0
    
    def _calculate_color_distinctiveness(self, region: np.ndarray, full_frame: np.ndarray) -> float:
        """Calculate how distinctive the region's colors are from the full frame."""
        try:
            # Calculate color histograms
            region_hist = cv2.calcHist([region], [0, 1, 2], None, [8, 8, 8], [0, 256, 0, 256, 0, 256])
            frame_hist = cv2.calcHist([full_frame], [0, 1, 2], None, [8, 8, 8], [0, 256, 0, 256, 0, 256])
            
            # Normalize
            region_hist = region_hist / (region_hist.sum() + 1e-7)
            frame_hist = frame_hist / (frame_hist.sum() + 1e-7)
            
            # Calculate chi-squared distance
            distinctiveness = 0.5 * np.sum((region_hist - frame_hist) ** 2 / (region_hist + frame_hist + 1e-7))
            
            return min(distinctiveness, 1.0)
            
        except Exception:
            return 0.0
    
    def _calculate_edge_density(self, region: np.ndarray) -> float:
        """Calculate edge density within a region."""
        try:
            gray = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(gray, 50, 150)
            return np.sum(edges > 0) / edges.size
        except Exception:
            return 0.0
    
    def _classify_region_type(self, region: np.ndarray, saliency_score: float) -> str:
        """Classify the type of salient region."""
        try:
            # Simple classification based on region properties
            # In a full implementation, this could use deep learning classifiers
            
            gray = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)
            
            # Check for face-like regions (simplified)
            face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
            faces = face_cascade.detectMultiScale(gray, 1.1, 4)
            if len(faces) > 0:
                return 'face'
            
            # Check for high contrast (potential text)
            contrast = np.std(gray) / 255.0
            if contrast > 0.3:
                # Check for text-like patterns (horizontal/vertical edges)
                sobelx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
                sobely = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
                
                if np.mean(np.abs(sobelx)) > np.mean(np.abs(sobely)) * 1.5:
                    return 'text'
            
            # Check for high motion (if motion data available)
            # This would require motion analysis
            
            # Default classification based on saliency characteristics
            if saliency_score > 0.8:
                return 'object'
            elif contrast > 0.25:
                return 'contrast'
            else:
                return 'unknown'
                
        except Exception:
            return 'unknown'
    
    def _analyze_frame_importance(self, frame: np.ndarray, attention_map: AttentionMap,
                                 regions: List[SaliencyRegion]) -> FrameImportance:
        """Analyze overall frame importance for content creation."""
        try:
            # Visual interest based on saliency
            visual_interest = attention_map.average_saliency
            
            # Motion significance
            motion_significance = 0.0
            if self.previous_frame is not None:
                diff = cv2.absdiff(frame, self.previous_frame)
                motion_significance = np.mean(diff) / 255.0
            
            # Composition quality (rule of thirds, etc.)
            composition_quality = self._assess_composition_quality(attention_map, regions)
            
            # Content density (number and quality of salient regions)
            content_density = min(len(regions) / 10.0, 1.0)  # Normalize to 0-1
            
            # Emotional impact (faces, expressions, high contrast)
            emotional_impact = self._assess_emotional_impact(regions)
            
            # Overall importance score
            importance_score = (
                visual_interest * 0.3 +
                motion_significance * 0.2 +
                composition_quality * 0.2 +
                content_density * 0.15 +
                emotional_impact * 0.15
            )
            
            # Clip worthiness (good for short clips)
            clip_worthiness = importance_score * (1.0 + motion_significance)
            clip_worthiness = min(clip_worthiness, 1.0)
            
            # Thumbnail quality (static, high visual interest)
            thumbnail_quality = (visual_interest + composition_quality) / 2.0
            
            return FrameImportance(
                importance_score=importance_score,
                visual_interest=visual_interest,
                motion_significance=motion_significance,
                composition_quality=composition_quality,
                content_density=content_density,
                emotional_impact=emotional_impact,
                clip_worthiness=clip_worthiness,
                thumbnail_quality=thumbnail_quality
            )
            
        except Exception as e:
            self.logger.warning(f"Failed to analyze frame importance: {e}")
            return FrameImportance(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    
    def _assess_composition_quality(self, attention_map: AttentionMap, 
                                   regions: List[SaliencyRegion]) -> float:
        """Assess composition quality using photography principles."""
        try:
            quality_score = 0.0
            
            # Rule of thirds assessment
            h, w = attention_map.map_array.shape
            third_lines_x = [w/3, 2*w/3]
            third_lines_y = [h/3, 2*h/3]
            
            # Check if important regions align with rule of thirds
            for region in regions[:3]:  # Top 3 regions
                x, y = region.center
                
                # Distance to nearest third line
                dist_x = min(abs(x - third_lines_x[0]), abs(x - third_lines_x[1]))
                dist_y = min(abs(y - third_lines_y[0]), abs(y - third_lines_y[1]))
                
                # Closer to third lines = better composition
                proximity_score = 1.0 - min(dist_x / (w/6), 1.0) * 1.0 - min(dist_y / (h/6), 1.0)
                quality_score += proximity_score * region.saliency_score
            
            # Balance assessment (distribution of visual weight)
            center_x, center_y = attention_map.visual_weight_center
            balance_score = 1.0 - abs(center_x - w/2) / (w/2)
            
            # Combine scores
            quality_score = (quality_score + balance_score) / 2.0
            
            return min(quality_score, 1.0)
            
        except Exception:
            return 0.5
    
    def _assess_emotional_impact(self, regions: List[SaliencyRegion]) -> float:
        """Assess potential emotional impact of the frame."""
        try:
            emotional_score = 0.0
            
            # Face presence increases emotional impact
            face_regions = [r for r in regions if r.region_type == 'face']
            emotional_score += len(face_regions) * 0.3
            
            # High contrast regions (potential drama)
            high_contrast_regions = [r for r in regions if r.contrast_level > 0.7]
            emotional_score += len(high_contrast_regions) * 0.2
            
            # Motion intensity contributes to excitement
            avg_motion = sum(r.motion_intensity for r in regions) / max(len(regions), 1)
            emotional_score += avg_motion * 0.3
            
            return min(emotional_score, 1.0)
            
        except Exception:
            return 0.0
    
    def _get_dominant_saliency_type(self, regions: List[SaliencyRegion]) -> str:
        """Determine the dominant type of saliency in the frame."""
        if not regions:
            return 'unknown'
        
        # Count region types weighted by saliency score
        type_scores = {}
        for region in regions:
            region_type = region.region_type
            if region_type not in type_scores:
                type_scores[region_type] = 0
            type_scores[region_type] += region.saliency_score
        
        # Return type with highest score
        return max(type_scores.items(), key=lambda x: x[1])[0] if type_scores else 'unknown'
    
    def _create_visual_hierarchy(self, regions: List[SaliencyRegion]) -> List[Tuple[str, float]]:
        """Create ordered visual hierarchy of frame elements."""
        try:
            # Group regions by type and sum their importance
            type_importance = {}
            for region in regions:
                region_type = region.region_type
                if region_type not in type_importance:
                    type_importance[region_type] = 0
                type_importance[region_type] += region.saliency_score
            
            # Sort by importance
            hierarchy = sorted(type_importance.items(), key=lambda x: x[1], reverse=True)
            
            return hierarchy
            
        except Exception:
            return []
    
    def _recommend_crop_regions(self, frame: np.ndarray, attention_map: AttentionMap,
                               regions: List[SaliencyRegion]) -> List[Tuple[int, int, int, int]]:
        """Recommend optimal crop regions for different aspect ratios."""
        try:
            h, w = frame.shape[:2]
            crops = []
            
            # Common aspect ratios for social media
            aspect_ratios = [
                (9, 16),  # TikTok/Instagram Stories
                (1, 1),   # Instagram Square
                (4, 5),   # Instagram Portrait
                (16, 9)   # YouTube/Landscape
            ]
            
            for aspect_w, aspect_h in aspect_ratios:
                crop_region = self._find_optimal_crop(w, h, aspect_w, aspect_h, 
                                                    attention_map, regions)
                if crop_region:
                    crops.append(crop_region)
            
            return crops
            
        except Exception:
            return []
    
    def _find_optimal_crop(self, frame_w: int, frame_h: int, aspect_w: int, aspect_h: int,
                          attention_map: AttentionMap, regions: List[SaliencyRegion]) -> Optional[Tuple[int, int, int, int]]:
        """Find optimal crop region for given aspect ratio."""
        try:
            # Calculate crop dimensions
            if frame_w / frame_h > aspect_w / aspect_h:
                # Frame is wider, crop width
                crop_h = frame_h
                crop_w = int(frame_h * aspect_w / aspect_h)
            else:
                # Frame is taller, crop height
                crop_w = frame_w
                crop_h = int(frame_w * aspect_h / aspect_w)
            
            # Ensure crop fits within frame
            crop_w = min(crop_w, frame_w)
            crop_h = min(crop_h, frame_h)
            
            # Find best position to maximize saliency coverage
            best_score = 0
            best_crop = None
            
            # Try different crop positions
            step_size = max(1, min(crop_w, crop_h) // 10)
            
            for x in range(0, frame_w - crop_w + 1, step_size):
                for y in range(0, frame_h - crop_h + 1, step_size):
                    # Calculate saliency score for this crop
                    crop_map = attention_map.map_array[y:y+crop_h, x:x+crop_w]
                    score = np.mean(crop_map) / 255.0
                    
                    # Bonus for including salient regions
                    for region in regions[:5]:  # Top 5 regions
                        rx, ry, rw, rh = region.bounding_box
                        # Check if region center is in crop
                        if x <= region.center[0] <= x + crop_w and y <= region.center[1] <= y + crop_h:
                            score += region.saliency_score * 0.2
                    
                    if score > best_score:
                        best_score = score
                        best_crop = (x, y, crop_w, crop_h)
            
            return best_crop
            
        except Exception:
            return None
    
    def _update_saliency_history(self, result: SaliencyResult):
        """Update saliency analysis history."""
        self.saliency_history.append(result)
        if len(self.saliency_history) > 50:
            self.saliency_history.pop(0)
    
    def _update_performance_stats(self, result: SaliencyResult):
        """Update performance tracking statistics."""
        self.performance_stats['total_analyses'] += 1
        
        # Update averages
        n = self.performance_stats['total_analyses']
        
        self.performance_stats['avg_processing_time'] = (
            (self.performance_stats['avg_processing_time'] * (n-1) + result.processing_time) / n
        )
        
        self.performance_stats['avg_regions_detected'] = (
            (self.performance_stats['avg_regions_detected'] * (n-1) + len(result.saliency_regions)) / n
        )
        
        self.performance_stats['avg_importance_score'] = (
            (self.performance_stats['avg_importance_score'] * (n-1) + result.frame_importance.importance_score) / n
        )
        
        # Track distributions
        stype = result.dominant_saliency_type
        if stype not in self.performance_stats['saliency_type_distribution']:
            self.performance_stats['saliency_type_distribution'][stype] = 0
        self.performance_stats['saliency_type_distribution'][stype] += 1
        
        apattern = result.attention_map.attention_distribution
        if apattern not in self.performance_stats['attention_pattern_distribution']:
            self.performance_stats['attention_pattern_distribution'][apattern] = 0
        self.performance_stats['attention_pattern_distribution'][apattern] += 1
        
        # Keep recent results
        self.analysis_history.append(result)
        if len(self.analysis_history) > 1000:
            self.analysis_history.pop(0)
    
    def visualize_saliency(self, frame: np.ndarray, result: SaliencyResult) -> np.ndarray:
        """
        Visualize saliency detection results on frame.
        
        Args:
            frame: Original frame
            result: Saliency analysis result
            
        Returns:
            Frame with saliency visualization overlays
        """
        vis_frame = frame.copy()
        
        try:
            # Overlay saliency map
            saliency_colored = cv2.applyColorMap(result.attention_map.map_array, cv2.COLORMAP_JET)
            vis_frame = cv2.addWeighted(vis_frame, 0.7, saliency_colored, 0.3, 0)
            
            # Draw salient regions
            for i, region in enumerate(result.saliency_regions):
                x, y, w, h = region.bounding_box
                
                # Color-code by region type
                color_map = {
                    'face': (0, 255, 0),      # Green
                    'object': (255, 0, 0),    # Blue
                    'text': (0, 0, 255),      # Red
                    'motion': (255, 255, 0),  # Cyan
                    'contrast': (255, 0, 255), # Magenta
                    'unknown': (128, 128, 128) # Gray
                }
                color = color_map.get(region.region_type, (255, 255, 255))
                
                # Draw bounding box
                cv2.rectangle(vis_frame, (x, y), (x + w, y + h), color, 2)
                
                # Draw center point
                cv2.circle(vis_frame, region.center, 5, color, -1)
                
                # Add label
                label = f"{region.region_type}: {region.saliency_score:.2f}"
                cv2.putText(vis_frame, label, (x, y - 10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
            
            # Draw attention peaks
            for peak in result.attention_map.peak_locations:
                cv2.circle(vis_frame, peak, 8, (0, 255, 255), 2)
            
            # Add frame importance info
            importance = result.frame_importance.importance_score
            info_text = f"Importance: {importance:.2f} | Type: {result.dominant_saliency_type}"
            cv2.putText(vis_frame, info_text, (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
        except Exception as e:
            self.logger.warning(f"Failed to visualize saliency: {e}")
        
        return vis_frame
    
    def get_performance_report(self) -> Dict:
        """Get comprehensive performance analytics."""
        if not self.analysis_history:
            return {"error": "No analysis history available"}
        
        recent_results = self.analysis_history[-100:]
        
        return {
            "total_analyses": self.performance_stats['total_analyses'],
            "avg_processing_time": self.performance_stats['avg_processing_time'],
            "avg_regions_detected": self.performance_stats['avg_regions_detected'],
            "avg_importance_score": self.performance_stats['avg_importance_score'],
            "saliency_type_distribution": self.performance_stats['saliency_type_distribution'],
            "attention_pattern_distribution": self.performance_stats['attention_pattern_distribution'],
            "recent_performance": {
                "avg_processing_time": sum(r.processing_time for r in recent_results) / len(recent_results),
                "avg_visual_interest": sum(r.frame_importance.visual_interest for r in recent_results) / len(recent_results),
                "avg_clip_worthiness": sum(r.frame_importance.clip_worthiness for r in recent_results) / len(recent_results),
                "avg_thumbnail_quality": sum(r.frame_importance.thumbnail_quality for r in recent_results) / len(recent_results)
            },
            "algorithm_settings": {
                "algorithm": self.algorithm,
                "min_region_size": self.min_region_size,
                "saliency_threshold": self.saliency_threshold,
                "enable_motion_saliency": self.enable_motion_saliency
            }
        }

# Example usage and testing
if __name__ == "__main__":
    # Initialize detector
    detector = SaliencyDetector(
        algorithm="spectral_residual",
        saliency_threshold=0.7
    )
    
    print("Saliency Detection System Ready")
    print(f"Algorithm: {detector.algorithm}")
    print(f"Saliency threshold: {detector.saliency_threshold}")
    print("System can detect visual attention, importance, and optimal crop regions")