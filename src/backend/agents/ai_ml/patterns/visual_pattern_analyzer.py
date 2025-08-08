"""
Visual Pattern Analyzer
======================

Analyzes visual patterns in video content including color schemes, composition,
transitions, movements, and visual rhythms.
"""

from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import cv2
from collections import defaultdict
import torch
import torch.nn as nn
from sklearn.cluster import KMeans
from scipy.spatial.distance import cdist
import colorsys

from .pattern_types import VisualPatternType, PatternMetadata, PatternCategory
from ..core.base_analyzer import BaseAnalyzer
import logging

logger = logging.getLogger(__name__)


class VisualPatternAnalyzer(BaseAnalyzer):
    """Analyzes visual patterns in video content."""
    
    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize visual pattern analyzer.
        
        Args:
            model_path: Path to pre-trained visual model
        """
        super().__init__()
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Initialize visual feature extractor
        self.feature_extractor = self._init_feature_extractor(model_path)
        
        # Pattern-specific analyzers
        self.color_analyzer = ColorSchemeAnalyzer()
        self.composition_analyzer = CompositionAnalyzer()
        self.transition_analyzer = TransitionAnalyzer()
        self.movement_analyzer = MovementAnalyzer()
        
        # Pattern detection thresholds
        self.thresholds = {
            'color_dominance': 0.3,
            'composition_balance': 0.7,
            'transition_smoothness': 0.8,
            'movement_coherence': 0.6
        }
    
    def _init_feature_extractor(self, model_path: Optional[str]) -> nn.Module:
        """Initialize visual feature extraction model."""
        # Use a pre-trained ResNet for feature extraction
        model = torch.hub.load('pytorch/vision:v0.10.0', 'resnet50', pretrained=True)
        model = nn.Sequential(*list(model.children())[:-1])  # Remove final classification layer
        model.to(self.device)
        model.eval()
        return model
    
    def analyze(self, video_frames: List[np.ndarray]) -> Dict[str, Any]:
        """
        Analyze visual patterns in video frames.
        
        Args:
            video_frames: List of video frames as numpy arrays
            
        Returns:
            Dictionary of detected visual patterns
        """
        patterns = {
            'color_schemes': [],
            'compositions': [],
            'transitions': [],
            'movements': [],
            'visual_rhythms': [],
            'summary': {}
        }
        
        # Analyze color patterns
        color_patterns = self.color_analyzer.analyze_frames(video_frames)
        patterns['color_schemes'] = color_patterns['patterns']
        
        # Analyze composition
        composition_patterns = self.composition_analyzer.analyze_frames(video_frames)
        patterns['compositions'] = composition_patterns['patterns']
        
        # Analyze transitions
        if len(video_frames) > 1:
            transition_patterns = self.transition_analyzer.analyze_transitions(video_frames)
            patterns['transitions'] = transition_patterns['patterns']
        
        # Analyze movement
        if len(video_frames) > 1:
            movement_patterns = self.movement_analyzer.analyze_movement(video_frames)
            patterns['movements'] = movement_patterns['patterns']
        
        # Extract visual rhythm
        patterns['visual_rhythms'] = self._analyze_visual_rhythm(video_frames)
        
        # Generate summary
        patterns['summary'] = self._generate_pattern_summary(patterns)
        
        return patterns
    
    def extract_features(self, frames: List[np.ndarray]) -> np.ndarray:
        """Extract deep visual features from frames."""
        features = []
        
        with torch.no_grad():
            for frame in frames:
                # Preprocess frame
                frame_tensor = self._preprocess_frame(frame)
                frame_tensor = frame_tensor.unsqueeze(0).to(self.device)
                
                # Extract features
                feature = self.feature_extractor(frame_tensor)
                features.append(feature.squeeze().cpu().numpy())
        
        return np.array(features)
    
    def _preprocess_frame(self, frame: np.ndarray) -> torch.Tensor:
        """Preprocess frame for feature extraction."""
        # Resize to model input size
        frame = cv2.resize(frame, (224, 224))
        
        # Convert to RGB if needed
        if len(frame.shape) == 2:
            frame = cv2.cvtColor(frame, cv2.COLOR_GRAY2RGB)
        elif frame.shape[2] == 4:
            frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2RGB)
        elif frame.shape[2] == 3:
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Normalize
        frame = frame.astype(np.float32) / 255.0
        mean = np.array([0.485, 0.456, 0.406])
        std = np.array([0.229, 0.224, 0.225])
        frame = (frame - mean) / std
        
        # Convert to tensor
        return torch.from_numpy(frame.transpose(2, 0, 1)).float()
    
    def _analyze_visual_rhythm(self, frames: List[np.ndarray]) -> List[Dict[str, Any]]:
        """Analyze visual rhythm and pacing."""
        if len(frames) < 2:
            return []
        
        rhythms = []
        
        # Calculate frame differences
        differences = []
        for i in range(1, len(frames)):
            diff = cv2.absdiff(frames[i-1], frames[i])
            differences.append(np.mean(diff))
        
        # Find rhythm patterns
        if differences:
            # Detect peaks (high activity)
            peaks = self._find_peaks(differences)
            
            # Calculate rhythm metrics
            avg_diff = np.mean(differences)
            rhythm_variance = np.var(differences)
            
            rhythms.append({
                'type': VisualPatternType.VISUAL_RHYTHM.value,
                'metrics': {
                    'average_change': float(avg_diff),
                    'variance': float(rhythm_variance),
                    'peak_count': len(peaks),
                    'rhythm_score': float(1.0 / (1.0 + rhythm_variance))  # Higher score for consistent rhythm
                },
                'peak_frames': peaks
            })
        
        return rhythms
    
    def _find_peaks(self, values: List[float], threshold_factor: float = 1.5) -> List[int]:
        """Find peaks in a sequence of values."""
        if not values:
            return []
        
        mean_val = np.mean(values)
        threshold = mean_val * threshold_factor
        
        peaks = []
        for i in range(1, len(values) - 1):
            if values[i] > threshold and values[i] > values[i-1] and values[i] > values[i+1]:
                peaks.append(i)
        
        return peaks
    
    def _generate_pattern_summary(self, patterns: Dict[str, Any]) -> Dict[str, Any]:
        """Generate summary of detected patterns."""
        summary = {
            'dominant_colors': [],
            'composition_style': 'unknown',
            'transition_style': 'unknown',
            'movement_intensity': 'low',
            'visual_complexity': 0.0
        }
        
        # Summarize color schemes
        if patterns['color_schemes']:
            dominant_schemes = sorted(
                patterns['color_schemes'],
                key=lambda x: x.get('dominance', 0),
                reverse=True
            )[:3]
            summary['dominant_colors'] = [s['colors'][0] for s in dominant_schemes]
        
        # Determine composition style
        if patterns['compositions']:
            comp_types = [c['type'] for c in patterns['compositions']]
            if comp_types:
                summary['composition_style'] = max(set(comp_types), key=comp_types.count)
        
        # Determine transition style
        if patterns['transitions']:
            trans_types = [t['type'] for t in patterns['transitions']]
            if trans_types:
                summary['transition_style'] = max(set(trans_types), key=trans_types.count)
        
        # Calculate movement intensity
        if patterns['movements']:
            avg_magnitude = np.mean([m['magnitude'] for m in patterns['movements']])
            if avg_magnitude > 50:
                summary['movement_intensity'] = 'high'
            elif avg_magnitude > 20:
                summary['movement_intensity'] = 'medium'
        
        # Calculate visual complexity
        complexity_factors = [
            len(patterns['color_schemes']) / 10.0,
            len(patterns['transitions']) / 5.0,
            len(patterns['movements']) / 10.0
        ]
        summary['visual_complexity'] = min(1.0, np.mean(complexity_factors))
        
        return summary
    
    def create_pattern_metadata(self, 
                              pattern_data: Dict[str, Any],
                              pattern_id: str) -> PatternMetadata:
        """Create pattern metadata for storage."""
        # Calculate success metrics based on pattern characteristics
        success_metrics = {
            'engagement_score': pattern_data.get('engagement_potential', 0.5),
            'viral_score': pattern_data.get('viral_potential', 0.5),
            'success_score': pattern_data.get('overall_score', 0.5)
        }
        
        # Extract pattern features for embedding
        feature_vector = self._extract_pattern_features(pattern_data)
        
        metadata = PatternMetadata(
            pattern_id=pattern_id,
            category=PatternCategory.VISUAL,
            subcategory=pattern_data['type'],
            name=pattern_data.get('name', f"Visual Pattern {pattern_id}"),
            description=pattern_data.get('description', ''),
            platforms=pattern_data.get('platforms', ['tiktok', 'instagram', 'youtube']),
            content_types=pattern_data.get('content_types', ['general']),
            success_metrics=success_metrics,
            feature_vector=feature_vector,
            tags=pattern_data.get('tags', []),
            confidence_score=pattern_data.get('confidence', 0.8)
        )
        
        return metadata
    
    def _extract_pattern_features(self, pattern_data: Dict[str, Any]) -> np.ndarray:
        """Extract feature vector from pattern data."""
        features = []
        
        # Add pattern type encoding
        pattern_type = pattern_data.get('type', 'unknown')
        type_encoding = self._encode_pattern_type(pattern_type)
        features.extend(type_encoding)
        
        # Add numerical features
        numerical_features = [
            pattern_data.get('dominance', 0.0),
            pattern_data.get('complexity', 0.0),
            pattern_data.get('consistency', 0.0),
            pattern_data.get('impact', 0.0),
            pattern_data.get('duration', 0.0),
            pattern_data.get('frequency', 0.0)
        ]
        features.extend(numerical_features)
        
        # Pad to expected dimension (256 for visual patterns)
        target_dim = 256
        if len(features) < target_dim:
            features.extend([0.0] * (target_dim - len(features)))
        
        return np.array(features[:target_dim], dtype=np.float32)
    
    def _encode_pattern_type(self, pattern_type: str) -> List[float]:
        """One-hot encode pattern type."""
        all_types = [t.value for t in VisualPatternType]
        encoding = [0.0] * len(all_types)
        
        if pattern_type in all_types:
            idx = all_types.index(pattern_type)
            encoding[idx] = 1.0
        
        return encoding


class ColorSchemeAnalyzer:
    """Analyzes color schemes and palettes in video frames."""
    
    def analyze_frames(self, frames: List[np.ndarray]) -> Dict[str, Any]:
        """Analyze color patterns across frames."""
        patterns = {'patterns': []}
        
        for i, frame in enumerate(frames):
            # Extract dominant colors
            dominant_colors = self._extract_dominant_colors(frame)
            
            # Analyze color harmony
            harmony = self._analyze_color_harmony(dominant_colors)
            
            # Detect color scheme type
            scheme_type = self._detect_color_scheme_type(dominant_colors)
            
            if dominant_colors:
                patterns['patterns'].append({
                    'type': VisualPatternType.COLOR_SCHEME.value,
                    'frame_index': i,
                    'colors': dominant_colors,
                    'harmony_score': harmony,
                    'scheme_type': scheme_type,
                    'dominance': self._calculate_color_dominance(frame, dominant_colors[0])
                })
        
        return patterns
    
    def _extract_dominant_colors(self, frame: np.ndarray, n_colors: int = 5) -> List[Tuple[int, int, int]]:
        """Extract dominant colors using K-means clustering."""
        # Resize for faster processing
        small_frame = cv2.resize(frame, (100, 100))
        pixels = small_frame.reshape(-1, 3)
        
        # Apply K-means
        kmeans = KMeans(n_clusters=n_colors, random_state=42, n_init=10)
        kmeans.fit(pixels)
        
        # Get color centers
        colors = kmeans.cluster_centers_.astype(int)
        
        # Sort by frequency
        labels = kmeans.labels_
        color_counts = np.bincount(labels)
        sorted_indices = np.argsort(-color_counts)
        
        dominant_colors = [tuple(colors[i]) for i in sorted_indices]
        return dominant_colors
    
    def _analyze_color_harmony(self, colors: List[Tuple[int, int, int]]) -> float:
        """Analyze color harmony score."""
        if len(colors) < 2:
            return 1.0
        
        # Convert to HSV for harmony analysis
        hsv_colors = []
        for color in colors:
            rgb = np.array(color) / 255.0
            hsv = colorsys.rgb_to_hsv(*rgb)
            hsv_colors.append(hsv)
        
        # Calculate hue differences
        hue_diffs = []
        for i in range(len(hsv_colors)):
            for j in range(i + 1, len(hsv_colors)):
                diff = abs(hsv_colors[i][0] - hsv_colors[j][0])
                # Handle circular hue
                diff = min(diff, 1.0 - diff)
                hue_diffs.append(diff)
        
        # Harmony score based on hue relationships
        if hue_diffs:
            avg_diff = np.mean(hue_diffs)
            # Good harmony at 0 (monochromatic), 0.5 (complementary), 0.33/0.67 (triadic)
            harmony_targets = [0.0, 0.33, 0.5, 0.67]
            min_distance = min(abs(avg_diff - target) for target in harmony_targets)
            harmony_score = 1.0 - (min_distance * 2)  # Normalize to 0-1
            return float(max(0, min(1, harmony_score)))
        
        return 0.5
    
    def _detect_color_scheme_type(self, colors: List[Tuple[int, int, int]]) -> str:
        """Detect the type of color scheme."""
        if not colors:
            return 'unknown'
        
        if len(colors) == 1:
            return 'monochromatic'
        
        # Convert to HSV
        hsv_colors = []
        for color in colors[:3]:  # Analyze top 3 colors
            rgb = np.array(color) / 255.0
            hsv = colorsys.rgb_to_hsv(*rgb)
            hsv_colors.append(hsv)
        
        # Analyze hue relationships
        hues = [c[0] for c in hsv_colors]
        hue_range = max(hues) - min(hues)
        
        if hue_range < 0.1:
            return 'monochromatic'
        elif 0.45 < hue_range < 0.55:
            return 'complementary'
        elif 0.3 < hue_range < 0.4 or 0.6 < hue_range < 0.7:
            return 'triadic'
        elif hue_range < 0.25:
            return 'analogous'
        else:
            return 'mixed'
    
    def _calculate_color_dominance(self, frame: np.ndarray, dominant_color: Tuple[int, int, int]) -> float:
        """Calculate how dominant a color is in the frame."""
        # Create color mask
        color_array = np.array(dominant_color)
        diff = np.abs(frame.astype(np.float32) - color_array)
        mask = np.all(diff < 30, axis=2)  # Tolerance of 30
        
        dominance = np.sum(mask) / (frame.shape[0] * frame.shape[1])
        return float(dominance)


class CompositionAnalyzer:
    """Analyzes visual composition patterns."""
    
    def analyze_frames(self, frames: List[np.ndarray]) -> Dict[str, Any]:
        """Analyze composition patterns in frames."""
        patterns = {'patterns': []}
        
        for i, frame in enumerate(frames):
            # Analyze rule of thirds
            thirds_score = self._analyze_rule_of_thirds(frame)
            
            # Analyze symmetry
            symmetry_score = self._analyze_symmetry(frame)
            
            # Analyze balance
            balance_score = self._analyze_balance(frame)
            
            # Determine composition type
            comp_type = self._determine_composition_type(thirds_score, symmetry_score, balance_score)
            
            patterns['patterns'].append({
                'type': VisualPatternType.COMPOSITION.value,
                'frame_index': i,
                'composition_type': comp_type,
                'thirds_score': float(thirds_score),
                'symmetry_score': float(symmetry_score),
                'balance_score': float(balance_score),
                'overall_score': float(np.mean([thirds_score, symmetry_score, balance_score]))
            })
        
        return patterns
    
    def _analyze_rule_of_thirds(self, frame: np.ndarray) -> float:
        """Analyze adherence to rule of thirds."""
        h, w = frame.shape[:2]
        
        # Define thirds lines
        v_third_1 = w // 3
        v_third_2 = 2 * w // 3
        h_third_1 = h // 3
        h_third_2 = 2 * h // 3
        
        # Convert to grayscale for edge detection
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 50, 150)
        
        # Check edge density near thirds lines
        thirds_regions = [
            edges[:, v_third_1-5:v_third_1+5],
            edges[:, v_third_2-5:v_third_2+5],
            edges[h_third_1-5:h_third_1+5, :],
            edges[h_third_2-5:h_third_2+5, :]
        ]
        
        scores = []
        for region in thirds_regions:
            if region.size > 0:
                density = np.sum(region > 0) / region.size
                scores.append(density)
        
        return np.mean(scores) if scores else 0.0
    
    def _analyze_symmetry(self, frame: np.ndarray) -> float:
        """Analyze visual symmetry."""
        h, w = frame.shape[:2]
        
        # Vertical symmetry
        left_half = frame[:, :w//2]
        right_half = cv2.flip(frame[:, w//2:], 1)
        
        # Resize to ensure same dimensions
        min_width = min(left_half.shape[1], right_half.shape[1])
        left_half = left_half[:, :min_width]
        right_half = right_half[:, :min_width]
        
        # Calculate similarity
        if left_half.shape == right_half.shape:
            diff = cv2.absdiff(left_half, right_half)
            v_symmetry = 1.0 - (np.mean(diff) / 255.0)
        else:
            v_symmetry = 0.0
        
        # Horizontal symmetry
        top_half = frame[:h//2, :]
        bottom_half = cv2.flip(frame[h//2:, :], 0)
        
        min_height = min(top_half.shape[0], bottom_half.shape[0])
        top_half = top_half[:min_height, :]
        bottom_half = bottom_half[:min_height, :]
        
        if top_half.shape == bottom_half.shape:
            diff = cv2.absdiff(top_half, bottom_half)
            h_symmetry = 1.0 - (np.mean(diff) / 255.0)
        else:
            h_symmetry = 0.0
        
        return max(v_symmetry, h_symmetry)
    
    def _analyze_balance(self, frame: np.ndarray) -> float:
        """Analyze visual balance."""
        h, w = frame.shape[:2]
        
        # Convert to grayscale
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Calculate visual weight distribution
        # Split into quadrants
        quadrants = [
            gray[:h//2, :w//2],      # Top-left
            gray[:h//2, w//2:],      # Top-right
            gray[h//2:, :w//2],      # Bottom-left
            gray[h//2:, w//2:]       # Bottom-right
        ]
        
        # Calculate average intensity for each quadrant
        weights = [np.mean(q) for q in quadrants]
        
        # Balance score based on weight distribution
        weight_std = np.std(weights)
        max_possible_std = 127.5  # Maximum possible standard deviation
        
        balance_score = 1.0 - (weight_std / max_possible_std)
        return float(balance_score)
    
    def _determine_composition_type(self, thirds: float, symmetry: float, balance: float) -> str:
        """Determine the type of composition."""
        if symmetry > 0.8:
            return 'symmetric'
        elif thirds > 0.7:
            return 'rule_of_thirds'
        elif balance > 0.8:
            return 'balanced'
        elif thirds < 0.3 and symmetry < 0.3:
            return 'dynamic'
        else:
            return 'mixed'


class TransitionAnalyzer:
    """Analyzes transition patterns between frames."""
    
    def analyze_transitions(self, frames: List[np.ndarray]) -> Dict[str, Any]:
        """Analyze transitions between consecutive frames."""
        patterns = {'patterns': []}
        
        for i in range(1, len(frames)):
            # Detect transition type
            trans_type, confidence = self._detect_transition_type(frames[i-1], frames[i])
            
            # Calculate transition smoothness
            smoothness = self._calculate_smoothness(frames[i-1], frames[i])
            
            # Measure transition speed
            speed = self._measure_transition_speed(frames[i-1], frames[i])
            
            if trans_type != 'none':
                patterns['patterns'].append({
                    'type': VisualPatternType.TRANSITION.value,
                    'transition_type': trans_type,
                    'frame_index': i,
                    'confidence': float(confidence),
                    'smoothness': float(smoothness),
                    'speed': float(speed)
                })
        
        return patterns
    
    def _detect_transition_type(self, frame1: np.ndarray, frame2: np.ndarray) -> Tuple[str, float]:
        """Detect the type of transition between frames."""
        # Calculate frame difference
        diff = cv2.absdiff(frame1, frame2)
        diff_mean = np.mean(diff)
        
        # Hard cut detection
        if diff_mean > 100:
            return 'cut', 0.9
        
        # Fade detection
        gray1 = cv2.cvtColor(frame1, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.cvtColor(frame2, cv2.COLOR_BGR2GRAY)
        
        mean1 = np.mean(gray1)
        mean2 = np.mean(gray2)
        
        if abs(mean1 - mean2) > 50 and diff_mean < 50:
            if mean2 < mean1:
                return 'fade_out', 0.8
            else:
                return 'fade_in', 0.8
        
        # Wipe detection (simplified)
        h_diff = np.mean(diff, axis=0)
        v_diff = np.mean(diff, axis=1)
        
        if np.std(h_diff) > np.std(v_diff) * 2:
            return 'horizontal_wipe', 0.6
        elif np.std(v_diff) > np.std(h_diff) * 2:
            return 'vertical_wipe', 0.6
        
        # Dissolve detection
        if 20 < diff_mean < 60:
            return 'dissolve', 0.7
        
        return 'none', 0.0
    
    def _calculate_smoothness(self, frame1: np.ndarray, frame2: np.ndarray) -> float:
        """Calculate transition smoothness."""
        # Optical flow for smoothness estimation
        gray1 = cv2.cvtColor(frame1, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.cvtColor(frame2, cv2.COLOR_BGR2GRAY)
        
        # Calculate optical flow
        flow = cv2.calcOpticalFlowFarneback(
            gray1, gray2, None, 0.5, 3, 15, 3, 5, 1.2, 0
        )
        
        # Smoothness based on flow consistency
        flow_magnitude = np.sqrt(flow[:, :, 0]**2 + flow[:, :, 1]**2)
        flow_std = np.std(flow_magnitude)
        
        # Lower std means smoother transition
        smoothness = 1.0 / (1.0 + flow_std)
        return smoothness
    
    def _measure_transition_speed(self, frame1: np.ndarray, frame2: np.ndarray) -> float:
        """Measure the speed of transition."""
        diff = cv2.absdiff(frame1, frame2)
        speed = np.mean(diff) / 255.0
        return speed


class MovementAnalyzer:
    """Analyzes movement patterns in video."""
    
    def analyze_movement(self, frames: List[np.ndarray]) -> Dict[str, Any]:
        """Analyze movement patterns across frames."""
        patterns = {'patterns': []}
        
        for i in range(1, len(frames)):
            # Calculate optical flow
            flow = self._calculate_optical_flow(frames[i-1], frames[i])
            
            # Analyze movement characteristics
            movement_data = self._analyze_flow_characteristics(flow, i)
            
            if movement_data['magnitude'] > 0.5:  # Threshold for significant movement
                patterns['patterns'].append(movement_data)
        
        return patterns
    
    def _calculate_optical_flow(self, frame1: np.ndarray, frame2: np.ndarray) -> np.ndarray:
        """Calculate dense optical flow between frames."""
        gray1 = cv2.cvtColor(frame1, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.cvtColor(frame2, cv2.COLOR_BGR2GRAY)
        
        flow = cv2.calcOpticalFlowFarneback(
            gray1, gray2, None, 0.5, 3, 15, 3, 5, 1.2, 0
        )
        
        return flow
    
    def _analyze_flow_characteristics(self, flow: np.ndarray, frame_index: int) -> Dict[str, Any]:
        """Analyze characteristics of optical flow."""
        # Calculate magnitude and angle
        magnitude = np.sqrt(flow[:, :, 0]**2 + flow[:, :, 1]**2)
        angle = np.arctan2(flow[:, :, 1], flow[:, :, 0])
        
        # Movement statistics
        avg_magnitude = np.mean(magnitude)
        max_magnitude = np.max(magnitude)
        
        # Dominant direction
        avg_angle = np.mean(angle[magnitude > avg_magnitude])
        
        # Movement type classification
        movement_type = self._classify_movement(flow, magnitude, angle)
        
        return {
            'type': VisualPatternType.MOVEMENT.value,
            'frame_index': frame_index,
            'movement_type': movement_type,
            'magnitude': float(avg_magnitude),
            'max_magnitude': float(max_magnitude),
            'dominant_direction': float(avg_angle),
            'coverage': float(np.sum(magnitude > 1) / magnitude.size)  # Percentage of frame with movement
        }
    
    def _classify_movement(self, flow: np.ndarray, magnitude: np.ndarray, angle: np.ndarray) -> str:
        """Classify the type of movement."""
        # Get significant movement regions
        significant_mask = magnitude > np.mean(magnitude) + np.std(magnitude)
        
        if np.sum(significant_mask) < 0.01 * magnitude.size:
            return 'static'
        
        # Analyze flow patterns
        significant_angles = angle[significant_mask]
        
        # Check for uniform direction (pan/tilt)
        angle_std = np.std(significant_angles)
        if angle_std < 0.5:
            avg_angle = np.mean(significant_angles)
            if -0.5 < avg_angle < 0.5 or abs(avg_angle - np.pi) < 0.5:
                return 'horizontal_pan'
            elif abs(avg_angle - np.pi/2) < 0.5 or abs(avg_angle + np.pi/2) < 0.5:
                return 'vertical_tilt'
        
        # Check for zoom (radial pattern)
        h, w = flow.shape[:2]
        center_y, center_x = h // 2, w // 2
        
        y_coords, x_coords = np.ogrid[:h, :w]
        expected_angles = np.arctan2(y_coords - center_y, x_coords - center_x)
        
        angle_diff = np.abs(angle - expected_angles)
        angle_diff = np.minimum(angle_diff, 2 * np.pi - angle_diff)
        
        if np.mean(angle_diff[significant_mask]) < 0.5:
            return 'zoom'
        
        # Check for rotation
        perp_angles = expected_angles + np.pi / 2
        angle_diff = np.abs(angle - perp_angles)
        angle_diff = np.minimum(angle_diff, 2 * np.pi - angle_diff)
        
        if np.mean(angle_diff[significant_mask]) < 0.5:
            return 'rotation'
        
        # Default to complex movement
        return 'complex'