"""
Movement Pattern Learner
=======================

Learns movement patterns that drive engagement and viral success.
Analyzes camera movements, subject movements, and visual flow patterns
to understand what types of motion contribute to video performance.
"""

from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import torch
import torch.nn as nn
import cv2
import logging
from collections import defaultdict

logger = logging.getLogger(__name__)


class MovementPatternLearner:
    """Learns movement patterns that drive engagement."""
    
    def __init__(self, model_path: Optional[str] = None):
        """Initialize movement pattern learner."""
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Initialize analysis components
        self.movement_classifier = self._init_movement_classifier(model_path)
        self.optical_flow_analyzer = OpticalFlowAnalyzer()
        self.camera_movement_detector = CameraMovementDetector()
        self.subject_movement_tracker = SubjectMovementTracker()
        self.rhythm_analyzer = MovementRhythmAnalyzer()
        
        # Learning data
        self.movement_patterns = defaultdict(list)
        self.engagement_correlations = {}
        
    def _init_movement_classifier(self, model_path: Optional[str]) -> nn.Module:
        """Initialize movement classification model."""
        model = MovementClassificationNet()
        
        if model_path:
            try:
                model.load_state_dict(torch.load(model_path, map_location=self.device))
                logger.info(f"Loaded movement model from {model_path}")
            except Exception as e:
                logger.warning(f"Could not load model from {model_path}: {e}")
        
        model.to(self.device)
        model.eval()
        return model
    
    def learn_movement_patterns(self, frames: List[np.ndarray],
                              engagement_data: Optional[Dict[str, float]] = None,
                              platform: str = 'general') -> Dict[str, Any]:
        """Learn movement patterns from video frames."""
        analysis = {
            'movement_types': [],
            'flow_analysis': {},
            'camera_movements': [],
            'subject_movements': [],
            'rhythm_analysis': {},
            'engagement_correlation': 0.0,
            'viral_patterns': [],
            'recommendations': []
        }
        
        try:
            if len(frames) < 2:
                logger.warning("Need at least 2 frames for movement analysis")
                return analysis
            
            # Analyze optical flow
            flow_analysis = self.optical_flow_analyzer.analyze_sequence(frames)
            analysis['flow_analysis'] = flow_analysis
            
            # Detect camera movements
            camera_movements = self.camera_movement_detector.detect_movements(frames)
            analysis['camera_movements'] = camera_movements
            
            # Track subject movements
            subject_movements = self.subject_movement_tracker.track_movements(frames)
            analysis['subject_movements'] = subject_movements
            
            # Analyze movement rhythm
            rhythm_analysis = self.rhythm_analyzer.analyze_rhythm(frames, flow_analysis)
            analysis['rhythm_analysis'] = rhythm_analysis
            
            # Classify movement types
            movement_types = self._classify_movement_types(frames, flow_analysis)
            analysis['movement_types'] = movement_types
            
            # Calculate engagement correlation
            engagement_correlation = self._calculate_engagement_correlation(
                movement_types, camera_movements, platform
            )
            analysis['engagement_correlation'] = engagement_correlation
            
            # Identify viral patterns
            viral_patterns = self._identify_viral_patterns(
                movement_types, camera_movements, subject_movements, platform
            )
            analysis['viral_patterns'] = viral_patterns
            
            # Generate recommendations
            recommendations = self._generate_movement_recommendations(
                analysis, platform
            )
            analysis['recommendations'] = recommendations
            
            # Learn from engagement data
            if engagement_data:
                self._learn_from_engagement(analysis, engagement_data, platform)
            
        except Exception as e:
            logger.error(f"Error in movement pattern learning: {e}")
            analysis['error'] = str(e)
        
        return analysis
    
    def _classify_movement_types(self, frames: List[np.ndarray], 
                               flow_analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Classify types of movement in the sequence."""
        movement_types = []
        
        for i in range(1, len(frames)):
            # Extract movement features
            features = self._extract_movement_features(frames, i, flow_analysis)
            features_tensor = torch.FloatTensor(features).unsqueeze(0).to(self.device)
            
            # Classify movement
            with torch.no_grad():
                prediction = self.movement_classifier(features_tensor)
                movement_probs = torch.softmax(prediction, dim=1)
            
            # Decode predictions
            movement_categories = [
                'static', 'slow_pan', 'fast_pan', 'tilt', 'zoom_in', 'zoom_out',
                'rotation', 'shake', 'smooth_tracking', 'handheld', 'stabilized'
            ]
            
            probs = movement_probs.squeeze().cpu().numpy()
            top_indices = np.argsort(probs)[-3:][::-1]
            
            classified_movements = []
            for idx in top_indices:
                if idx < len(movement_categories):
                    classified_movements.append({
                        'type': movement_categories[idx],
                        'confidence': float(probs[idx])
                    })
            
            movement_types.append({
                'frame_index': i,
                'movements': classified_movements,
                'primary_movement': classified_movements[0]['type'] if classified_movements else 'static',
                'confidence': classified_movements[0]['confidence'] if classified_movements else 0.0
            })
        
        return movement_types
    
    def _extract_movement_features(self, frames: List[np.ndarray], frame_index: int,
                                 flow_analysis: Dict[str, Any]) -> List[float]:
        """Extract movement features for classification."""
        features = []
        
        if frame_index >= len(frames) or frame_index < 1:
            return [0.0] * 32
        
        prev_frame = frames[frame_index - 1]
        curr_frame = frames[frame_index]
        
        # Calculate optical flow
        gray1 = cv2.cvtColor(prev_frame, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.cvtColor(curr_frame, cv2.COLOR_BGR2GRAY)
        
        flow = cv2.calcOpticalFlowFarneback(
            gray1, gray2, None, 0.5, 3, 15, 3, 5, 1.2, 0
        )
        
        # Flow magnitude and direction
        magnitude = np.sqrt(flow[:, :, 0]**2 + flow[:, :, 1]**2)
        angle = np.arctan2(flow[:, :, 1], flow[:, :, 0])
        
        # Basic flow statistics
        features.extend([
            float(np.mean(magnitude)),
            float(np.std(magnitude)),
            float(np.max(magnitude)),
            float(np.percentile(magnitude, 95))
        ])
        
        # Direction statistics
        features.extend([
            float(np.mean(angle)),
            float(np.std(angle)),
            float(np.mean(np.cos(angle))),
            float(np.mean(np.sin(angle)))
        ])
        
        # Spatial distribution
        h, w = magnitude.shape
        quadrants = [
            magnitude[:h//2, :w//2],
            magnitude[:h//2, w//2:],
            magnitude[h//2:, :w//2],
            magnitude[h//2:, w//2:]
        ]
        
        quad_means = [float(np.mean(q)) for q in quadrants]
        features.extend(quad_means)
        
        # Movement consistency
        significant_motion = magnitude > np.mean(magnitude)
        motion_coverage = float(np.sum(significant_motion) / magnitude.size)
        features.append(motion_coverage)
        
        # Dominant direction analysis
        if np.sum(significant_motion) > 0:
            dominant_angles = angle[significant_motion]
            # Check for dominant horizontal/vertical movement
            horizontal_motion = np.sum(np.abs(np.cos(dominant_angles)) > 0.8)
            vertical_motion = np.sum(np.abs(np.sin(dominant_angles)) > 0.8)
            
            features.extend([
                float(horizontal_motion / len(dominant_angles)),
                float(vertical_motion / len(dominant_angles))
            ])
        else:
            features.extend([0.0, 0.0])
        
        # Zoom detection
        center_y, center_x = h // 2, w // 2
        center_region = magnitude[center_y-20:center_y+20, center_x-20:center_x+20]
        edge_regions = [
            magnitude[:20, :], magnitude[-20:, :],
            magnitude[:, :20], magnitude[:, -20:]
        ]
        
        center_motion = np.mean(center_region) if center_region.size > 0 else 0.0
        edge_motion = np.mean([np.mean(region) for region in edge_regions])
        
        zoom_indicator = float(abs(center_motion - edge_motion))
        features.append(zoom_indicator)
        
        # Pad to expected dimension
        target_dim = 32
        if len(features) < target_dim:
            features.extend([0.0] * (target_dim - len(features)))
        
        return features[:target_dim]
    
    def _calculate_engagement_correlation(self, movement_types: List[Dict[str, Any]],
                                        camera_movements: List[Dict[str, Any]],
                                        platform: str) -> float:
        """Calculate correlation between movements and engagement."""
        # Get historical correlation data
        correlation_data = self.engagement_correlations.get(platform, {})
        
        if not correlation_data:
            return 0.5  # No data yet
        
        # Calculate weighted correlation based on movement types
        total_correlation = 0.0
        total_weight = 0.0
        
        for movement_data in movement_types:
            movement_type = movement_data['primary_movement']
            confidence = movement_data['confidence']
            
            type_correlation = correlation_data.get(movement_type, 0.5)
            total_correlation += type_correlation * confidence
            total_weight += confidence
        
        return total_correlation / total_weight if total_weight > 0 else 0.5
    
    def _identify_viral_patterns(self, movement_types: List[Dict[str, Any]],
                               camera_movements: List[Dict[str, Any]],
                               subject_movements: List[Dict[str, Any]],
                               platform: str) -> List[Dict[str, Any]]:
        """Identify movement patterns associated with viral content."""
        viral_patterns = []
        
        # Get platform-specific viral patterns
        platform_patterns = self._get_platform_viral_patterns(platform)
        
        # Analyze movement sequence for viral patterns
        movement_sequence = [mv['primary_movement'] for mv in movement_types]
        
        # Check for specific viral patterns
        for pattern_name, pattern_info in platform_patterns.items():
            pattern_score = self._match_pattern(movement_sequence, pattern_info['sequence'])
            
            if pattern_score > 0.6:
                viral_patterns.append({
                    'pattern_name': pattern_name,
                    'score': float(pattern_score),
                    'description': pattern_info['description'],
                    'viral_potential': pattern_info['viral_potential']
                })
        
        # Check for rhythm-based viral patterns
        rhythm_patterns = self._identify_rhythm_viral_patterns(movement_types)
        viral_patterns.extend(rhythm_patterns)
        
        return viral_patterns
    
    def _get_platform_viral_patterns(self, platform: str) -> Dict[str, Dict[str, Any]]:
        """Get platform-specific viral movement patterns."""
        patterns = {
            'tiktok': {
                'quick_cuts': {
                    'sequence': ['fast_pan', 'static', 'fast_pan'],
                    'description': 'Quick cuts with fast pans',
                    'viral_potential': 0.8
                },
                'smooth_tracking': {
                    'sequence': ['smooth_tracking', 'smooth_tracking'],
                    'description': 'Smooth tracking shots',
                    'viral_potential': 0.7
                },
                'zoom_reveal': {
                    'sequence': ['zoom_out', 'static'],
                    'description': 'Zoom out reveal',
                    'viral_potential': 0.6
                }
            },
            'instagram': {
                'aesthetic_pan': {
                    'sequence': ['slow_pan', 'static'],
                    'description': 'Aesthetic slow pan',
                    'viral_potential': 0.7
                },
                'smooth_zoom': {
                    'sequence': ['zoom_in', 'static'],
                    'description': 'Smooth zoom transition',
                    'viral_potential': 0.6
                }
            },
            'youtube': {
                'professional_tracking': {
                    'sequence': ['smooth_tracking', 'smooth_tracking', 'static'],
                    'description': 'Professional tracking shot',
                    'viral_potential': 0.6
                },
                'cinematic_pan': {
                    'sequence': ['slow_pan', 'static', 'slow_pan'],
                    'description': 'Cinematic panning sequence',
                    'viral_potential': 0.5
                }
            }
        }
        
        return patterns.get(platform, patterns['youtube'])
    
    def _match_pattern(self, sequence: List[str], pattern: List[str]) -> float:
        """Match movement sequence against a viral pattern."""
        if len(sequence) < len(pattern):
            return 0.0
        
        best_match = 0.0
        
        # Sliding window approach
        for i in range(len(sequence) - len(pattern) + 1):
            window = sequence[i:i+len(pattern)]
            matches = sum(1 for a, b in zip(window, pattern) if a == b)
            match_score = matches / len(pattern)
            best_match = max(best_match, match_score)
        
        return best_match
    
    def _identify_rhythm_viral_patterns(self, movement_types: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Identify rhythm-based viral patterns."""
        rhythm_patterns = []
        
        # Extract movement intensities
        intensities = []
        for mv in movement_types:
            movement_type = mv['primary_movement']
            # Map movement types to intensity scores
            intensity_map = {
                'static': 0.0,
                'slow_pan': 0.3,
                'fast_pan': 0.8,
                'tilt': 0.4,
                'zoom_in': 0.6,
                'zoom_out': 0.6,
                'rotation': 0.7,
                'shake': 0.9,
                'smooth_tracking': 0.5,
                'handheld': 0.6,
                'stabilized': 0.4
            }
            intensity = intensity_map.get(movement_type, 0.5)
            intensities.append(intensity)
        
        # Analyze rhythm patterns
        if len(intensities) >= 4:
            # Check for beat-like patterns
            beat_pattern = self._detect_beat_pattern(intensities)
            if beat_pattern['strength'] > 0.6:
                rhythm_patterns.append({
                    'pattern_name': 'beat_sync',
                    'score': beat_pattern['strength'],
                    'description': 'Movement synced to beat-like rhythm',
                    'viral_potential': 0.7
                })
            
            # Check for build-up patterns
            buildup_pattern = self._detect_buildup_pattern(intensities)
            if buildup_pattern['strength'] > 0.6:
                rhythm_patterns.append({
                    'pattern_name': 'intensity_buildup',
                    'score': buildup_pattern['strength'],
                    'description': 'Intensity builds up over time',
                    'viral_potential': 0.6
                })
        
        return rhythm_patterns
    
    def _detect_beat_pattern(self, intensities: List[float]) -> Dict[str, float]:
        """Detect beat-like patterns in movement intensities."""
        if len(intensities) < 4:
            return {'strength': 0.0}
        
        # Look for periodic patterns
        # Simple approach: check for alternating high/low intensities
        high_threshold = np.mean(intensities) + np.std(intensities) * 0.5
        low_threshold = np.mean(intensities) - np.std(intensities) * 0.5
        
        beats = []
        for intensity in intensities:
            if intensity > high_threshold:
                beats.append(1)
            elif intensity < low_threshold:
                beats.append(-1)
            else:
                beats.append(0)
        
        # Calculate pattern strength
        transitions = 0
        for i in range(1, len(beats)):
            if beats[i] != beats[i-1] and beats[i] != 0 and beats[i-1] != 0:
                transitions += 1
        
        # Normalize by possible transitions
        max_transitions = len(beats) - 1
        pattern_strength = transitions / max_transitions if max_transitions > 0 else 0.0
        
        return {'strength': float(pattern_strength)}
    
    def _detect_buildup_pattern(self, intensities: List[float]) -> Dict[str, float]:
        """Detect buildup patterns in movement intensities."""
        if len(intensities) < 3:
            return {'strength': 0.0}
        
        # Calculate trend strength
        x = np.arange(len(intensities))
        correlation = np.corrcoef(x, intensities)[0, 1]
        
        # Positive correlation indicates buildup
        buildup_strength = max(0.0, correlation)
        
        return {'strength': float(buildup_strength)}
    
    def _generate_movement_recommendations(self, analysis: Dict[str, Any],
                                         platform: str) -> List[Dict[str, Any]]:
        """Generate movement-based recommendations."""
        recommendations = []
        
        # Engagement correlation recommendations
        engagement_correlation = analysis.get('engagement_correlation', 0.5)
        if engagement_correlation < 0.6:
            recommendations.append({
                'category': 'movement_engagement',
                'priority': 'high',
                'suggestion': 'Improve movement patterns for better engagement',
                'specific_actions': [
                    'Use more dynamic camera movements',
                    'Add smooth tracking shots',
                    'Consider rhythmic movement patterns'
                ],
                'expected_improvement': 0.2
            })
        
        # Platform-specific recommendations
        platform_recs = self._get_platform_movement_recommendations(analysis, platform)
        recommendations.extend(platform_recs)
        
        # Viral pattern recommendations
        viral_patterns = analysis.get('viral_patterns', [])
        if not viral_patterns:
            recommendations.append({
                'category': 'viral_patterns',
                'priority': 'medium',
                'suggestion': 'Incorporate viral movement patterns',
                'specific_actions': [
                    'Add quick cut sequences',
                    'Use zoom reveals',
                    'Create rhythmic movement patterns'
                ],
                'expected_improvement': 0.15
            })
        
        return recommendations
    
    def _get_platform_movement_recommendations(self, analysis: Dict[str, Any],
                                             platform: str) -> List[Dict[str, Any]]:
        """Get platform-specific movement recommendations."""
        recommendations = []
        
        movement_types = analysis.get('movement_types', [])
        if not movement_types:
            return recommendations
        
        dominant_movements = [mv['primary_movement'] for mv in movement_types]
        movement_counts = {}
        for movement in dominant_movements:
            movement_counts[movement] = movement_counts.get(movement, 0) + 1
        
        if platform == 'tiktok':
            # TikTok prefers dynamic, engaging movements
            static_count = movement_counts.get('static', 0)
            if static_count > len(movement_types) * 0.5:
                recommendations.append({
                    'category': 'platform_tiktok',
                    'priority': 'high',
                    'suggestion': 'Add more dynamic movements for TikTok',
                    'specific_actions': [
                        'Reduce static shots',
                        'Add quick pans and zooms',
                        'Use handheld camera movement'
                    ],
                    'expected_improvement': 0.25
                })
        
        elif platform == 'instagram':
            # Instagram prefers smooth, aesthetic movements
            rough_movements = movement_counts.get('shake', 0) + movement_counts.get('handheld', 0)
            if rough_movements > len(movement_types) * 0.3:
                recommendations.append({
                    'category': 'platform_instagram',
                    'priority': 'medium',
                    'suggestion': 'Use smoother movements for Instagram aesthetic',
                    'specific_actions': [
                        'Stabilize camera movements',
                        'Use slow, smooth pans',
                        'Add elegant zoom transitions'
                    ],
                    'expected_improvement': 0.15
                })
        
        elif platform == 'youtube':
            # YouTube prefers professional, cinematic movements
            unprofessional_movements = movement_counts.get('shake', 0) + movement_counts.get('handheld', 0)
            if unprofessional_movements > len(movement_types) * 0.2:
                recommendations.append({
                    'category': 'platform_youtube',
                    'priority': 'medium',
                    'suggestion': 'Use more professional movements for YouTube',
                    'specific_actions': [
                        'Stabilize all camera movements',
                        'Use professional tracking shots',
                        'Add cinematic pans and tilts'
                    ],
                    'expected_improvement': 0.12
                })
        
        return recommendations
    
    def _learn_from_engagement(self, analysis: Dict[str, Any],
                             engagement_data: Dict[str, float],
                             platform: str):
        """Learn from engagement data to improve movement pattern detection."""
        try:
            engagement_score = engagement_data.get('overall_engagement', 0.5)
            
            # Store movement pattern data
            movement_types = analysis.get('movement_types', [])
            for mv_data in movement_types:
                movement_type = mv_data['primary_movement']
                confidence = mv_data['confidence']
                
                learning_entry = {
                    'engagement': engagement_score,
                    'confidence': confidence,
                    'timestamp': np.datetime64('now')
                }
                
                pattern_key = f"{platform}_{movement_type}"
                self.movement_patterns[pattern_key].append(learning_entry)
            
            # Update engagement correlations
            self._update_engagement_correlations(platform)
            
        except Exception as e:
            logger.error(f"Error learning from engagement data: {e}")
    
    def _update_engagement_correlations(self, platform: str):
        """Update movement-engagement correlations."""
        if platform not in self.engagement_correlations:
            self.engagement_correlations[platform] = {}
        
        # Calculate correlations for each movement type
        for pattern_key, entries in self.movement_patterns.items():
            if pattern_key.startswith(f"{platform}_") and len(entries) >= 5:
                movement_type = pattern_key.replace(f"{platform}_", "")
                
                # Get recent entries
                recent_entries = entries[-30:]
                
                # Calculate weighted average engagement
                total_engagement = 0.0
                total_weight = 0.0
                
                for entry in recent_entries:
                    weight = entry['confidence']
                    total_engagement += entry['engagement'] * weight
                    total_weight += weight
                
                if total_weight > 0:
                    avg_engagement = total_engagement / total_weight
                    self.engagement_correlations[platform][movement_type] = float(avg_engagement)


class MovementClassificationNet(nn.Module):
    """Neural network for movement type classification."""
    
    def __init__(self, input_dim: int = 32, num_movement_types: int = 11):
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
            
            nn.Linear(16, num_movement_types)
        )
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.network(x)


class OpticalFlowAnalyzer:
    """Analyzes optical flow patterns."""
    
    def analyze_sequence(self, frames: List[np.ndarray]) -> Dict[str, Any]:
        """Analyze optical flow across frame sequence."""
        if len(frames) < 2:
            return {}
        
        flows = []
        for i in range(1, len(frames)):
            flow = self._calculate_optical_flow(frames[i-1], frames[i])
            flows.append(flow)
        
        return {
            'flow_magnitudes': [float(np.mean(np.sqrt(f[:,:,0]**2 + f[:,:,1]**2))) for f in flows],
            'flow_directions': [float(np.mean(np.arctan2(f[:,:,1], f[:,:,0]))) for f in flows],
            'flow_consistency': self._calculate_flow_consistency(flows)
        }
    
    def _calculate_optical_flow(self, frame1: np.ndarray, frame2: np.ndarray) -> np.ndarray:
        """Calculate optical flow between frames."""
        gray1 = cv2.cvtColor(frame1, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.cvtColor(frame2, cv2.COLOR_BGR2GRAY)
        
        return cv2.calcOpticalFlowFarneback(
            gray1, gray2, None, 0.5, 3, 15, 3, 5, 1.2, 0
        )
    
    def _calculate_flow_consistency(self, flows: List[np.ndarray]) -> float:
        """Calculate consistency of flow across frames."""
        if len(flows) < 2:
            return 1.0
        
        magnitudes = [np.mean(np.sqrt(f[:,:,0]**2 + f[:,:,1]**2)) for f in flows]
        return float(1.0 - np.std(magnitudes) / (np.mean(magnitudes) + 1e-6))


class CameraMovementDetector:
    """Detects camera movement patterns."""
    
    def detect_movements(self, frames: List[np.ndarray]) -> List[Dict[str, Any]]:
        """Detect camera movements."""
        movements = []
        
        for i in range(1, len(frames)):
            movement = self._detect_single_movement(frames[i-1], frames[i])
            movement['frame_index'] = i
            movements.append(movement)
        
        return movements
    
    def _detect_single_movement(self, frame1: np.ndarray, frame2: np.ndarray) -> Dict[str, Any]:
        """Detect movement between two frames."""
        # Calculate global motion vectors
        gray1 = cv2.cvtColor(frame1, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.cvtColor(frame2, cv2.COLOR_BGR2GRAY)
        
        # Use feature matching for global motion estimation
        orb = cv2.ORB_create()
        kp1, des1 = orb.detectAndCompute(gray1, None)
        kp2, des2 = orb.detectAndCompute(gray2, None)
        
        movement_type = 'static'
        confidence = 0.0
        
        if des1 is not None and des2 is not None and len(des1) > 10 and len(des2) > 10:
            # Match features
            bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
            matches = bf.match(des1, des2)
            
            if len(matches) > 10:
                # Calculate dominant motion
                src_pts = np.float32([kp1[m.queryIdx].pt for m in matches]).reshape(-1, 1, 2)
                dst_pts = np.float32([kp2[m.trainIdx].pt for m in matches]).reshape(-1, 1, 2)
                
                # Calculate motion vectors
                motion_vectors = dst_pts - src_pts
                avg_motion = np.mean(motion_vectors, axis=0)[0]
                
                # Classify movement type
                motion_magnitude = np.linalg.norm(avg_motion)
                
                if motion_magnitude > 5:  # Threshold for significant movement
                    movement_type = self._classify_camera_movement(avg_motion)
                    confidence = min(1.0, motion_magnitude / 50.0)
        
        return {
            'movement_type': movement_type,
            'confidence': float(confidence)
        }
    
    def _classify_camera_movement(self, motion_vector: np.ndarray) -> str:
        """Classify camera movement based on motion vector."""
        x, y = motion_vector
        magnitude = np.linalg.norm(motion_vector)
        
        if magnitude < 5:
            return 'static'
        
        # Determine primary direction
        angle = np.arctan2(y, x)
        
        # Classify based on angle and magnitude
        if abs(x) > abs(y) * 2:  # Primarily horizontal
            return 'pan'
        elif abs(y) > abs(x) * 2:  # Primarily vertical
            return 'tilt'
        else:
            return 'diagonal'


class SubjectMovementTracker:
    """Tracks subject movement patterns."""
    
    def track_movements(self, frames: List[np.ndarray]) -> List[Dict[str, Any]]:
        """Track subject movements across frames."""
        movements = []
        
        # Simple approach using background subtraction
        if len(frames) >= 3:
            # Create background model
            bg_subtractor = cv2.createBackgroundSubtractorMOG2()
            
            for i, frame in enumerate(frames):
                fg_mask = bg_subtractor.apply(frame)
                
                # Analyze foreground movement
                movement_data = self._analyze_foreground_movement(fg_mask, i)
                movements.append(movement_data)
        
        return movements
    
    def _analyze_foreground_movement(self, fg_mask: np.ndarray, frame_index: int) -> Dict[str, Any]:
        """Analyze movement in foreground mask."""
        # Calculate movement metrics
        total_pixels = fg_mask.size
        moving_pixels = np.sum(fg_mask > 0)
        movement_ratio = moving_pixels / total_pixels
        
        # Find contours for movement regions
        contours, _ = cv2.findContours(fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        movement_regions = len([c for c in contours if cv2.contourArea(c) > 100])
        
        return {
            'frame_index': frame_index,
            'movement_ratio': float(movement_ratio),
            'movement_regions': movement_regions,
            'movement_intensity': float(movement_ratio * min(1.0, movement_regions / 5))
        }


class MovementRhythmAnalyzer:
    """Analyzes rhythm patterns in movement."""
    
    def analyze_rhythm(self, frames: List[np.ndarray], flow_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze movement rhythm patterns."""
        if 'flow_magnitudes' not in flow_analysis:
            return {}
        
        magnitudes = flow_analysis['flow_magnitudes']
        
        if len(magnitudes) < 4:
            return {}
        
        # Analyze rhythm characteristics
        rhythm_analysis = {
            'tempo': self._calculate_tempo(magnitudes),
            'rhythm_strength': self._calculate_rhythm_strength(magnitudes),
            'pattern_type': self._identify_rhythm_pattern(magnitudes)
        }
        
        return rhythm_analysis
    
    def _calculate_tempo(self, magnitudes: List[float]) -> float:
        """Calculate movement tempo."""
        # Simple tempo calculation based on changes
        changes = 0
        threshold = np.mean(magnitudes)
        
        for i in range(1, len(magnitudes)):
            if (magnitudes[i] > threshold) != (magnitudes[i-1] > threshold):
                changes += 1
        
        # Normalize by sequence length
        tempo = changes / (len(magnitudes) - 1) if len(magnitudes) > 1 else 0.0
        return float(tempo)
    
    def _calculate_rhythm_strength(self, magnitudes: List[float]) -> float:
        """Calculate strength of rhythmic pattern."""
        if len(magnitudes) < 4:
            return 0.0
        
        # Use autocorrelation to detect periodicity
        normalized = np.array(magnitudes) - np.mean(magnitudes)
        autocorr = np.correlate(normalized, normalized, mode='full')
        autocorr = autocorr[autocorr.size // 2:]
        
        # Find peaks in autocorrelation
        if len(autocorr) > 2:
            max_correlation = np.max(autocorr[1:]) / autocorr[0] if autocorr[0] != 0 else 0.0
            return float(max(0.0, max_correlation))
        
        return 0.0
    
    def _identify_rhythm_pattern(self, magnitudes: List[float]) -> str:
        """Identify type of rhythm pattern."""
        if len(magnitudes) < 4:
            return 'insufficient_data'
        
        # Analyze pattern characteristics
        mean_magnitude = np.mean(magnitudes)
        std_magnitude = np.std(magnitudes)
        
        # Coefficient of variation
        cv = std_magnitude / mean_magnitude if mean_magnitude > 0 else 0
        
        if cv < 0.3:
            return 'steady'
        elif cv < 0.6:
            return 'moderate_variation'
        else:
            return 'high_variation'