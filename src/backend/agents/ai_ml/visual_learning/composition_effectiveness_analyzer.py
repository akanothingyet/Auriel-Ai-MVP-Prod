"""
Composition Effectiveness Analyzer
=================================

Analyzes composition patterns and their effectiveness in driving engagement.
Learns which framing techniques, rule of thirds applications, and visual balance
patterns contribute most to video success.
"""

from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import torch
import torch.nn as nn
import cv2
import logging
from collections import defaultdict

logger = logging.getLogger(__name__)


class CompositionEffectivenessAnalyzer:
    """Analyzes composition patterns and their effectiveness."""
    
    def __init__(self, model_path: Optional[str] = None):
        """Initialize composition effectiveness analyzer."""
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Initialize analysis components
        self.composition_classifier = self._init_composition_classifier(model_path)
        self.rule_of_thirds_analyzer = RuleOfThirdsAnalyzer()
        self.visual_balance_analyzer = VisualBalanceAnalyzer()
        self.framing_analyzer = FramingAnalyzer()
        self.depth_analyzer = DepthAnalyzer()
        
        # Learning data
        self.effectiveness_data = defaultdict(list)
        self.composition_patterns = {}
        
    def _init_composition_classifier(self, model_path: Optional[str]) -> nn.Module:
        """Initialize composition classification model."""
        model = CompositionClassificationNet()
        
        if model_path:
            try:
                model.load_state_dict(torch.load(model_path, map_location=self.device))
                logger.info(f"Loaded composition model from {model_path}")
            except Exception as e:
                logger.warning(f"Could not load model from {model_path}: {e}")
        
        model.to(self.device)
        model.eval()
        return model
    
    def analyze_composition_effectiveness(self, frames: List[np.ndarray],
                                        engagement_data: Optional[Dict[str, float]] = None,
                                        platform: str = 'general') -> Dict[str, Any]:
        """Analyze composition effectiveness across frames."""
        analysis = {
            'composition_types': [],
            'effectiveness_scores': {},
            'rule_of_thirds_analysis': {},
            'balance_analysis': {},
            'framing_analysis': {},
            'depth_analysis': {},
            'overall_effectiveness': 0.0,
            'recommendations': []
        }
        
        try:
            # Analyze each frame
            frame_analyses = []
            for i, frame in enumerate(frames):
                frame_analysis = self._analyze_single_frame(frame, i)
                frame_analyses.append(frame_analysis)
            
            # Aggregate analyses
            analysis['composition_types'] = [fa['composition_type'] for fa in frame_analyses]
            
            # Rule of thirds analysis
            analysis['rule_of_thirds_analysis'] = self._aggregate_rule_of_thirds(frame_analyses)
            
            # Balance analysis
            analysis['balance_analysis'] = self._aggregate_balance_analysis(frame_analyses)
            
            # Framing analysis
            analysis['framing_analysis'] = self._aggregate_framing_analysis(frame_analyses)
            
            # Depth analysis
            analysis['depth_analysis'] = self._aggregate_depth_analysis(frame_analyses)
            
            # Calculate effectiveness scores
            effectiveness_scores = self._calculate_effectiveness_scores(frame_analyses, platform)
            analysis['effectiveness_scores'] = effectiveness_scores
            
            # Calculate overall effectiveness
            overall_effectiveness = self._calculate_overall_effectiveness(effectiveness_scores)
            analysis['overall_effectiveness'] = float(overall_effectiveness)
            
            # Generate recommendations
            recommendations = self._generate_composition_recommendations(
                frame_analyses, effectiveness_scores, platform
            )
            analysis['recommendations'] = recommendations
            
            # Learn from engagement data
            if engagement_data:
                self._learn_from_engagement(frame_analyses, engagement_data, platform)
            
        except Exception as e:
            logger.error(f"Error in composition effectiveness analysis: {e}")
            analysis['error'] = str(e)
        
        return analysis
    
    def _analyze_single_frame(self, frame: np.ndarray, frame_index: int) -> Dict[str, Any]:
        """Analyze composition of a single frame."""
        analysis = {'frame_index': frame_index}
        
        # Rule of thirds analysis
        rule_of_thirds_result = self.rule_of_thirds_analyzer.analyze(frame)
        analysis['rule_of_thirds'] = rule_of_thirds_result
        
        # Visual balance analysis
        balance_result = self.visual_balance_analyzer.analyze(frame)
        analysis['balance'] = balance_result
        
        # Framing analysis
        framing_result = self.framing_analyzer.analyze(frame)
        analysis['framing'] = framing_result
        
        # Depth analysis
        depth_result = self.depth_analyzer.analyze(frame)
        analysis['depth'] = depth_result
        
        # Classify composition type
        composition_type = self._classify_composition_type(frame, analysis)
        analysis['composition_type'] = composition_type
        
        return analysis
    
    def _classify_composition_type(self, frame: np.ndarray, frame_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Classify the type of composition."""
        # Extract features for classification
        features = self._extract_composition_features(frame, frame_analysis)
        features_tensor = torch.FloatTensor(features).unsqueeze(0).to(self.device)
        
        # Get prediction from model
        with torch.no_grad():
            prediction = self.composition_classifier(features_tensor)
            composition_probs = torch.softmax(prediction, dim=1)
        
        # Decode predictions
        composition_types = ['rule_of_thirds', 'centered', 'symmetrical', 'diagonal', 'frame_within_frame', 'leading_lines']
        probs = composition_probs.squeeze().cpu().numpy()
        
        # Get top predictions
        top_indices = np.argsort(probs)[-3:][::-1]
        predicted_types = []
        
        for idx in top_indices:
            if idx < len(composition_types):
                predicted_types.append({
                    'type': composition_types[idx],
                    'confidence': float(probs[idx])
                })
        
        return {
            'predicted_types': predicted_types,
            'primary_type': predicted_types[0]['type'] if predicted_types else 'unknown',
            'confidence': predicted_types[0]['confidence'] if predicted_types else 0.0
        }
    
    def _extract_composition_features(self, frame: np.ndarray, frame_analysis: Dict[str, Any]) -> List[float]:
        """Extract features for composition classification."""
        features = []
        
        # Rule of thirds features
        rot_analysis = frame_analysis.get('rule_of_thirds', {})
        features.extend([
            rot_analysis.get('intersection_score', 0.0),
            rot_analysis.get('line_adherence', 0.0),
            rot_analysis.get('overall_score', 0.0)
        ])
        
        # Balance features
        balance_analysis = frame_analysis.get('balance', {})
        features.extend([
            balance_analysis.get('horizontal_balance', 0.0),
            balance_analysis.get('vertical_balance', 0.0),
            balance_analysis.get('overall_balance', 0.0)
        ])
        
        # Framing features
        framing_analysis = frame_analysis.get('framing', {})
        features.extend([
            framing_analysis.get('edge_density', 0.0),
            framing_analysis.get('center_focus', 0.0),
            framing_analysis.get('frame_utilization', 0.0)
        ])
        
        # Depth features
        depth_analysis = frame_analysis.get('depth', {})
        features.extend([
            depth_analysis.get('depth_score', 0.0),
            depth_analysis.get('layering', 0.0),
            depth_analysis.get('perspective', 0.0)
        ])
        
        # Additional geometric features
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape
        
        # Aspect ratio
        features.append(w / h)
        
        # Symmetry measures
        v_symmetry = self._calculate_vertical_symmetry(gray)
        h_symmetry = self._calculate_horizontal_symmetry(gray)
        features.extend([v_symmetry, h_symmetry])
        
        # Edge distribution
        edges = cv2.Canny(gray, 50, 150)
        edge_density = np.sum(edges > 0) / edges.size
        features.append(edge_density)
        
        # Pad to expected dimension
        target_dim = 32
        if len(features) < target_dim:
            features.extend([0.0] * (target_dim - len(features)))
        
        return features[:target_dim]
    
    def _aggregate_rule_of_thirds(self, frame_analyses: List[Dict[str, Any]]) -> Dict[str, float]:
        """Aggregate rule of thirds analysis across frames."""
        if not frame_analyses:
            return {}
        
        rot_scores = []
        intersection_scores = []
        line_adherence_scores = []
        
        for analysis in frame_analyses:
            rot_data = analysis.get('rule_of_thirds', {})
            rot_scores.append(rot_data.get('overall_score', 0.0))
            intersection_scores.append(rot_data.get('intersection_score', 0.0))
            line_adherence_scores.append(rot_data.get('line_adherence', 0.0))
        
        return {
            'average_score': float(np.mean(rot_scores)),
            'consistency': float(1.0 - np.std(rot_scores)),
            'average_intersection_score': float(np.mean(intersection_scores)),
            'average_line_adherence': float(np.mean(line_adherence_scores)),
            'frames_following_rot': sum(1 for score in rot_scores if score > 0.6)
        }
    
    def _aggregate_balance_analysis(self, frame_analyses: List[Dict[str, Any]]) -> Dict[str, float]:
        """Aggregate balance analysis across frames."""
        if not frame_analyses:
            return {}
        
        h_balance_scores = []
        v_balance_scores = []
        overall_balance_scores = []
        
        for analysis in frame_analyses:
            balance_data = analysis.get('balance', {})
            h_balance_scores.append(balance_data.get('horizontal_balance', 0.0))
            v_balance_scores.append(balance_data.get('vertical_balance', 0.0))
            overall_balance_scores.append(balance_data.get('overall_balance', 0.0))
        
        return {
            'average_horizontal_balance': float(np.mean(h_balance_scores)),
            'average_vertical_balance': float(np.mean(v_balance_scores)),
            'average_overall_balance': float(np.mean(overall_balance_scores)),
            'balance_consistency': float(1.0 - np.std(overall_balance_scores))
        }
    
    def _aggregate_framing_analysis(self, frame_analyses: List[Dict[str, Any]]) -> Dict[str, float]:
        """Aggregate framing analysis across frames."""
        if not frame_analyses:
            return {}
        
        edge_densities = []
        center_focus_scores = []
        utilization_scores = []
        
        for analysis in frame_analyses:
            framing_data = analysis.get('framing', {})
            edge_densities.append(framing_data.get('edge_density', 0.0))
            center_focus_scores.append(framing_data.get('center_focus', 0.0))
            utilization_scores.append(framing_data.get('frame_utilization', 0.0))
        
        return {
            'average_edge_density': float(np.mean(edge_densities)),
            'average_center_focus': float(np.mean(center_focus_scores)),
            'average_frame_utilization': float(np.mean(utilization_scores)),
            'framing_consistency': float(1.0 - np.std(utilization_scores))
        }
    
    def _aggregate_depth_analysis(self, frame_analyses: List[Dict[str, Any]]) -> Dict[str, float]:
        """Aggregate depth analysis across frames."""
        if not frame_analyses:
            return {}
        
        depth_scores = []
        layering_scores = []
        perspective_scores = []
        
        for analysis in frame_analyses:
            depth_data = analysis.get('depth', {})
            depth_scores.append(depth_data.get('depth_score', 0.0))
            layering_scores.append(depth_data.get('layering', 0.0))
            perspective_scores.append(depth_data.get('perspective', 0.0))
        
        return {
            'average_depth_score': float(np.mean(depth_scores)),
            'average_layering': float(np.mean(layering_scores)),
            'average_perspective': float(np.mean(perspective_scores)),
            'depth_consistency': float(1.0 - np.std(depth_scores))
        }
    
    def _calculate_effectiveness_scores(self, frame_analyses: List[Dict[str, Any]], platform: str) -> Dict[str, float]:
        """Calculate effectiveness scores for different composition aspects."""
        effectiveness = {}
        
        # Rule of thirds effectiveness
        rot_analysis = self._aggregate_rule_of_thirds(frame_analyses)
        effectiveness['rule_of_thirds'] = self._calculate_rot_effectiveness(rot_analysis, platform)
        
        # Balance effectiveness
        balance_analysis = self._aggregate_balance_analysis(frame_analyses)
        effectiveness['balance'] = self._calculate_balance_effectiveness(balance_analysis, platform)
        
        # Framing effectiveness
        framing_analysis = self._aggregate_framing_analysis(frame_analyses)
        effectiveness['framing'] = self._calculate_framing_effectiveness(framing_analysis, platform)
        
        # Depth effectiveness
        depth_analysis = self._aggregate_depth_analysis(frame_analyses)
        effectiveness['depth'] = self._calculate_depth_effectiveness(depth_analysis, platform)
        
        # Composition type effectiveness
        composition_types = [fa['composition_type']['primary_type'] for fa in frame_analyses]
        effectiveness['composition_types'] = self._calculate_composition_type_effectiveness(composition_types, platform)
        
        return effectiveness
    
    def _calculate_rot_effectiveness(self, rot_analysis: Dict[str, float], platform: str) -> float:
        """Calculate rule of thirds effectiveness."""
        if not rot_analysis:
            return 0.5
        
        base_score = rot_analysis['average_score']
        consistency_bonus = rot_analysis['consistency'] * 0.2
        
        # Platform-specific adjustments
        platform_multiplier = {
            'instagram': 1.2,  # Instagram values good composition
            'youtube': 1.1,    # YouTube appreciates professional framing
            'tiktok': 0.9      # TikTok is more forgiving of rule breaking
        }.get(platform, 1.0)
        
        effectiveness = (base_score + consistency_bonus) * platform_multiplier
        return float(min(1.0, effectiveness))
    
    def _calculate_balance_effectiveness(self, balance_analysis: Dict[str, float], platform: str) -> float:
        """Calculate balance effectiveness."""
        if not balance_analysis:
            return 0.5
        
        base_score = balance_analysis['average_overall_balance']
        consistency_bonus = balance_analysis['balance_consistency'] * 0.15
        
        platform_multiplier = {
            'instagram': 1.15,
            'youtube': 1.1,
            'tiktok': 1.0
        }.get(platform, 1.0)
        
        effectiveness = (base_score + consistency_bonus) * platform_multiplier
        return float(min(1.0, effectiveness))
    
    def _calculate_framing_effectiveness(self, framing_analysis: Dict[str, float], platform: str) -> float:
        """Calculate framing effectiveness."""
        if not framing_analysis:
            return 0.5
        
        utilization_score = framing_analysis['average_frame_utilization']
        focus_score = framing_analysis['average_center_focus']
        consistency_bonus = framing_analysis['framing_consistency'] * 0.1
        
        base_score = (utilization_score * 0.6 + focus_score * 0.4)
        
        platform_multiplier = {
            'tiktok': 1.1,     # TikTok values efficient frame use
            'instagram': 1.05,
            'youtube': 1.0
        }.get(platform, 1.0)
        
        effectiveness = (base_score + consistency_bonus) * platform_multiplier
        return float(min(1.0, effectiveness))
    
    def _calculate_depth_effectiveness(self, depth_analysis: Dict[str, float], platform: str) -> float:
        """Calculate depth effectiveness."""
        if not depth_analysis:
            return 0.5
        
        depth_score = depth_analysis['average_depth_score']
        layering_score = depth_analysis['average_layering']
        
        base_score = (depth_score * 0.7 + layering_score * 0.3)
        
        platform_multiplier = {
            'youtube': 1.2,    # YouTube values cinematic depth
            'instagram': 1.1,
            'tiktok': 0.9
        }.get(platform, 1.0)
        
        effectiveness = base_score * platform_multiplier
        return float(min(1.0, effectiveness))
    
    def _calculate_composition_type_effectiveness(self, composition_types: List[str], platform: str) -> Dict[str, float]:
        """Calculate effectiveness for different composition types."""
        type_counts = {}
        for comp_type in composition_types:
            type_counts[comp_type] = type_counts.get(comp_type, 0) + 1
        
        # Get historical effectiveness data for platform
        historical_data = self.effectiveness_data.get(platform, [])
        
        type_effectiveness = {}
        for comp_type in set(composition_types):
            # Calculate effectiveness based on historical data or defaults
            if historical_data:
                # Calculate from historical data (simplified)
                type_scores = [entry['engagement'] for entry in historical_data 
                             if entry.get('composition_type') == comp_type]
                if type_scores:
                    type_effectiveness[comp_type] = float(np.mean(type_scores))
                else:
                    type_effectiveness[comp_type] = self._get_default_type_effectiveness(comp_type, platform)
            else:
                type_effectiveness[comp_type] = self._get_default_type_effectiveness(comp_type, platform)
        
        return type_effectiveness
    
    def _get_default_type_effectiveness(self, comp_type: str, platform: str) -> float:
        """Get default effectiveness score for composition type."""
        default_scores = {
            'tiktok': {
                'rule_of_thirds': 0.7,
                'centered': 0.8,
                'diagonal': 0.6,
                'frame_within_frame': 0.5,
                'leading_lines': 0.6,
                'symmetrical': 0.7
            },
            'instagram': {
                'rule_of_thirds': 0.8,
                'centered': 0.7,
                'diagonal': 0.6,
                'frame_within_frame': 0.7,
                'leading_lines': 0.7,
                'symmetrical': 0.8
            },
            'youtube': {
                'rule_of_thirds': 0.8,
                'centered': 0.6,
                'diagonal': 0.7,
                'frame_within_frame': 0.8,
                'leading_lines': 0.8,
                'symmetrical': 0.7
            }
        }
        
        platform_scores = default_scores.get(platform, default_scores['youtube'])
        return platform_scores.get(comp_type, 0.6)
    
    def _calculate_overall_effectiveness(self, effectiveness_scores: Dict[str, float]) -> float:
        """Calculate overall composition effectiveness."""
        weights = {
            'rule_of_thirds': 0.25,
            'balance': 0.25,
            'framing': 0.25,
            'depth': 0.15,
            'composition_types': 0.1
        }
        
        total_score = 0.0
        total_weight = 0.0
        
        for aspect, weight in weights.items():
            if aspect in effectiveness_scores:
                if aspect == 'composition_types':
                    # Average the composition type effectiveness scores
                    type_scores = effectiveness_scores[aspect]
                    if isinstance(type_scores, dict) and type_scores:
                        aspect_score = np.mean(list(type_scores.values()))
                    else:
                        aspect_score = 0.5
                else:
                    aspect_score = effectiveness_scores[aspect]
                
                total_score += aspect_score * weight
                total_weight += weight
        
        return total_score / total_weight if total_weight > 0 else 0.5
    
    def _generate_composition_recommendations(self, frame_analyses: List[Dict[str, Any]], 
                                            effectiveness_scores: Dict[str, float],
                                            platform: str) -> List[Dict[str, Any]]:
        """Generate composition improvement recommendations."""
        recommendations = []
        
        # Rule of thirds recommendations
        if effectiveness_scores.get('rule_of_thirds', 0.5) < 0.6:
            recommendations.append({
                'category': 'rule_of_thirds',
                'priority': 'medium',
                'suggestion': 'Apply rule of thirds more consistently for better composition',
                'specific_actions': [
                    'Place key subjects at intersection points',
                    'Align horizons with thirds lines',
                    'Use thirds grid during filming'
                ],
                'expected_improvement': 0.15
            })
        
        # Balance recommendations
        if effectiveness_scores.get('balance', 0.5) < 0.6:
            recommendations.append({
                'category': 'balance',
                'priority': 'medium',
                'suggestion': 'Improve visual balance for more pleasing composition',
                'specific_actions': [
                    'Balance visual weight across the frame',
                    'Consider symmetrical or asymmetrical balance',
                    'Pay attention to color and brightness distribution'
                ],
                'expected_improvement': 0.12
            })
        
        # Framing recommendations
        if effectiveness_scores.get('framing', 0.5) < 0.6:
            recommendations.append({
                'category': 'framing',
                'priority': 'high',
                'suggestion': 'Optimize framing for better frame utilization',
                'specific_actions': [
                    'Use full frame effectively',
                    'Avoid excessive empty space',
                    'Focus attention on key elements',
                    'Consider different shot sizes'
                ],
                'expected_improvement': 0.18
            })
        
        # Depth recommendations
        if effectiveness_scores.get('depth', 0.5) < 0.5:
            recommendations.append({
                'category': 'depth',
                'priority': 'low',
                'suggestion': 'Add depth and layering for more cinematic appeal',
                'specific_actions': [
                    'Use foreground, middle ground, background',
                    'Create depth with lighting',
                    'Use perspective lines',
                    'Consider shallow depth of field'
                ],
                'expected_improvement': 0.1
            })
        
        # Platform-specific recommendations
        platform_recs = self._get_platform_composition_recommendations(effectiveness_scores, platform)
        recommendations.extend(platform_recs)
        
        return recommendations
    
    def _get_platform_composition_recommendations(self, effectiveness_scores: Dict[str, float], platform: str) -> List[Dict[str, Any]]:
        """Get platform-specific composition recommendations."""
        recommendations = []
        
        if platform == 'tiktok':
            recommendations.append({
                'category': 'platform_tiktok',
                'priority': 'medium',
                'suggestion': 'Optimize for vertical format and mobile viewing',
                'specific_actions': [
                    'Use vertical 9:16 aspect ratio',
                    'Keep important elements in center',
                    'Ensure text is readable on small screens'
                ],
                'expected_improvement': 0.1
            })
        
        elif platform == 'instagram':
            recommendations.append({
                'category': 'platform_instagram',
                'priority': 'medium',
                'suggestion': 'Focus on aesthetic appeal and visual harmony',
                'specific_actions': [
                    'Ensure consistent visual style',
                    'Use pleasing color palettes',
                    'Consider square format optimization'
                ],
                'expected_improvement': 0.12
            })
        
        elif platform == 'youtube':
            recommendations.append({
                'category': 'platform_youtube',
                'priority': 'medium',
                'suggestion': 'Optimize for horizontal format and longer viewing',
                'specific_actions': [
                    'Use cinematic 16:9 aspect ratio',
                    'Apply professional composition techniques',
                    'Ensure thumbnail-worthy composition'
                ],
                'expected_improvement': 0.1
            })
        
        return recommendations
    
    def _learn_from_engagement(self, frame_analyses: List[Dict[str, Any]], 
                             engagement_data: Dict[str, float],
                             platform: str):
        """Learn from engagement data to improve effectiveness predictions."""
        try:
            engagement_score = engagement_data.get('overall_engagement', 0.5)
            
            # Extract composition characteristics
            for analysis in frame_analyses:
                composition_type = analysis['composition_type']['primary_type']
                
                learning_data = {
                    'engagement': engagement_score,
                    'composition_type': composition_type,
                    'rule_of_thirds_score': analysis['rule_of_thirds']['overall_score'],
                    'balance_score': analysis['balance']['overall_balance'],
                    'framing_score': analysis['framing']['frame_utilization'],
                    'depth_score': analysis['depth']['depth_score'],
                    'timestamp': np.datetime64('now')
                }
                
                self.effectiveness_data[platform].append(learning_data)
            
            # Update composition patterns
            self._update_composition_patterns(platform)
            
        except Exception as e:
            logger.error(f"Error learning from engagement data: {e}")
    
    def _update_composition_patterns(self, platform: str):
        """Update composition effectiveness patterns."""
        data = self.effectiveness_data.get(platform, [])
        if len(data) < 10:
            return
        
        # Analyze patterns in the data
        recent_data = data[-50:]  # Use recent data
        
        # Group by composition type
        type_performance = defaultdict(list)
        for entry in recent_data:
            comp_type = entry['composition_type']
            type_performance[comp_type].append(entry['engagement'])
        
        # Update patterns
        if platform not in self.composition_patterns:
            self.composition_patterns[platform] = {}
        
        for comp_type, performances in type_performance.items():
            if len(performances) >= 3:
                avg_performance = np.mean(performances)
                self.composition_patterns[platform][comp_type] = float(avg_performance)
    
    # Helper methods
    def _calculate_vertical_symmetry(self, gray: np.ndarray) -> float:
        """Calculate vertical symmetry score."""
        h, w = gray.shape
        left_half = gray[:, :w//2]
        right_half = cv2.flip(gray[:, w//2:], 1)
        
        min_width = min(left_half.shape[1], right_half.shape[1])
        if min_width > 0:
            left_half = left_half[:, :min_width]
            right_half = right_half[:, :min_width]
            
            diff = cv2.absdiff(left_half, right_half)
            symmetry = 1.0 - (np.mean(diff) / 255.0)
            return max(0.0, symmetry)
        
        return 0.0
    
    def _calculate_horizontal_symmetry(self, gray: np.ndarray) -> float:
        """Calculate horizontal symmetry score."""
        h, w = gray.shape
        top_half = gray[:h//2, :]
        bottom_half = cv2.flip(gray[h//2:, :], 0)
        
        min_height = min(top_half.shape[0], bottom_half.shape[0])
        if min_height > 0:
            top_half = top_half[:min_height, :]
            bottom_half = bottom_half[:min_height, :]
            
            diff = cv2.absdiff(top_half, bottom_half)
            symmetry = 1.0 - (np.mean(diff) / 255.0)
            return max(0.0, symmetry)
        
        return 0.0


class CompositionClassificationNet(nn.Module):
    """Neural network for composition type classification."""
    
    def __init__(self, input_dim: int = 32, num_types: int = 6):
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
            
            nn.Linear(16, num_types)
        )
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.network(x)


class RuleOfThirdsAnalyzer:
    """Analyzes rule of thirds adherence."""
    
    def analyze(self, frame: np.ndarray) -> Dict[str, float]:
        """Analyze rule of thirds in frame."""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape
        
        # Define thirds lines
        v_lines = [w // 3, 2 * w // 3]
        h_lines = [h // 3, 2 * h // 3]
        
        # Intersection points
        intersections = [
            (v_lines[0], h_lines[0]), (v_lines[1], h_lines[0]),
            (v_lines[0], h_lines[1]), (v_lines[1], h_lines[1])
        ]
        
        # Edge detection
        edges = cv2.Canny(gray, 50, 150)
        
        # Analyze intersection points
        intersection_score = self._analyze_intersections(edges, intersections)
        
        # Analyze line adherence
        line_adherence = self._analyze_line_adherence(edges, v_lines, h_lines)
        
        # Overall score
        overall_score = (intersection_score * 0.6 + line_adherence * 0.4)
        
        return {
            'intersection_score': float(intersection_score),
            'line_adherence': float(line_adherence),
            'overall_score': float(overall_score)
        }
    
    def _analyze_intersections(self, edges: np.ndarray, intersections: List[Tuple[int, int]]) -> float:
        """Analyze content near rule of thirds intersections."""
        scores = []
        region_size = 20
        
        for x, y in intersections:
            x1, y1 = max(0, x - region_size), max(0, y - region_size)
            x2, y2 = min(edges.shape[1], x + region_size), min(edges.shape[0], y + region_size)
            
            region = edges[y1:y2, x1:x2]
            if region.size > 0:
                interest_score = np.sum(region > 0) / region.size
                scores.append(interest_score)
        
        return np.mean(scores) if scores else 0.0
    
    def _analyze_line_adherence(self, edges: np.ndarray, v_lines: List[int], h_lines: List[int]) -> float:
        """Analyze edge alignment with rule of thirds lines."""
        line_width = 10
        scores = []
        
        # Vertical lines
        for v_line in v_lines:
            x1, x2 = max(0, v_line - line_width // 2), min(edges.shape[1], v_line + line_width // 2)
            region = edges[:, x1:x2]
            if region.size > 0:
                line_score = np.sum(region > 0) / region.size
                scores.append(line_score)
        
        # Horizontal lines
        for h_line in h_lines:
            y1, y2 = max(0, h_line - line_width // 2), min(edges.shape[0], h_line + line_width // 2)
            region = edges[y1:y2, :]
            if region.size > 0:
                line_score = np.sum(region > 0) / region.size
                scores.append(line_score)
        
        return np.mean(scores) if scores else 0.0


class VisualBalanceAnalyzer:
    """Analyzes visual balance in composition."""
    
    def analyze(self, frame: np.ndarray) -> Dict[str, float]:
        """Analyze visual balance."""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape
        
        # Horizontal balance
        left_half = gray[:, :w//2]
        right_half = gray[:, w//2:]
        horizontal_balance = self._calculate_balance(left_half, right_half)
        
        # Vertical balance
        top_half = gray[:h//2, :]
        bottom_half = gray[h//2:, :]
        vertical_balance = self._calculate_balance(top_half, bottom_half)
        
        # Overall balance
        overall_balance = (horizontal_balance + vertical_balance) / 2
        
        return {
            'horizontal_balance': float(horizontal_balance),
            'vertical_balance': float(vertical_balance),
            'overall_balance': float(overall_balance)
        }
    
    def _calculate_balance(self, region1: np.ndarray, region2: np.ndarray) -> float:
        """Calculate balance between two regions."""
        # Resize regions to same size for fair comparison
        min_h = min(region1.shape[0], region2.shape[0])
        min_w = min(region1.shape[1], region2.shape[1])
        
        region1 = region1[:min_h, :min_w]
        region2 = region2[:min_h, :min_w]
        
        # Calculate visual weights
        weight1 = np.mean(region1)
        weight2 = np.mean(region2)
        
        # Balance score (closer weights = better balance)
        if weight1 + weight2 > 0:
            balance = 1.0 - abs(weight1 - weight2) / (weight1 + weight2)
        else:
            balance = 1.0
        
        return max(0.0, balance)


class FramingAnalyzer:
    """Analyzes framing effectiveness."""
    
    def analyze(self, frame: np.ndarray) -> Dict[str, float]:
        """Analyze framing."""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape
        
        # Edge density
        edges = cv2.Canny(gray, 50, 150)
        edge_density = np.sum(edges > 0) / edges.size
        
        # Center focus
        center_region = gray[h//4:3*h//4, w//4:3*w//4]
        center_focus = np.mean(center_region) / 255.0
        
        # Frame utilization
        frame_utilization = self._calculate_frame_utilization(gray)
        
        return {
            'edge_density': float(edge_density),
            'center_focus': float(center_focus),
            'frame_utilization': float(frame_utilization)
        }
    
    def _calculate_frame_utilization(self, gray: np.ndarray) -> float:
        """Calculate how well the frame is utilized."""
        # Divide frame into grid and check content distribution
        h, w = gray.shape
        grid_size = 4
        
        cell_h, cell_w = h // grid_size, w // grid_size
        utilized_cells = 0
        
        for i in range(grid_size):
            for j in range(grid_size):
                y1, y2 = i * cell_h, min((i + 1) * cell_h, h)
                x1, x2 = j * cell_w, min((j + 1) * cell_w, w)
                
                cell = gray[y1:y2, x1:x2]
                if cell.size > 0:
                    # Check if cell has significant content
                    cell_variance = np.var(cell)
                    if cell_variance > 100:  # Threshold for "interesting" content
                        utilized_cells += 1
        
        utilization = utilized_cells / (grid_size * grid_size)
        return utilization


class DepthAnalyzer:
    """Analyzes depth and layering in composition."""
    
    def analyze(self, frame: np.ndarray) -> Dict[str, float]:
        """Analyze depth and layering."""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Depth estimation using blur analysis
        depth_score = self._estimate_depth(gray)
        
        # Layering detection
        layering = self._detect_layering(gray)
        
        # Perspective analysis
        perspective = self._analyze_perspective(gray)
        
        return {
            'depth_score': float(depth_score),
            'layering': float(layering),
            'perspective': float(perspective)
        }
    
    def _estimate_depth(self, gray: np.ndarray) -> float:
        """Estimate depth using blur gradient analysis."""
        # Apply different levels of blur and analyze variance
        blurs = []
        for kernel_size in [3, 7, 15]:
            blurred = cv2.GaussianBlur(gray, (kernel_size, kernel_size), 0)
            blur_variance = np.var(blurred)
            blurs.append(blur_variance)
        
        # Depth indicated by variance in blur levels
        if len(blurs) > 1:
            depth_indicator = np.std(blurs) / np.mean(blurs)
            depth_score = min(1.0, depth_indicator / 0.5)
        else:
            depth_score = 0.5
        
        return depth_score
    
    def _detect_layering(self, gray: np.ndarray) -> float:
        """Detect layering in the image."""
        # Use edge detection to identify distinct layers
        edges = cv2.Canny(gray, 50, 150)
        
        # Find contours as potential layer boundaries
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        # Score based on number and size of contours
        if contours:
            contour_areas = [cv2.contourArea(c) for c in contours]
            large_contours = [area for area in contour_areas if area > 100]
            layering_score = min(1.0, len(large_contours) / 5.0)
        else:
            layering_score = 0.0
        
        return layering_score
    
    def _analyze_perspective(self, gray: np.ndarray) -> float:
        """Analyze perspective and vanishing points."""
        # Use Hough line detection to find perspective lines
        edges = cv2.Canny(gray, 50, 150)
        
        try:
            lines = cv2.HoughLines(edges, 1, np.pi/180, threshold=50)
            
            if lines is not None and len(lines) > 3:
                # Analyze line convergence for perspective
                angles = []
                for line in lines:
                    rho, theta = line[0]
                    angles.append(theta)
                
                # Perspective indicated by varied line angles
                angle_variance = np.var(angles)
                perspective_score = min(1.0, angle_variance / (np.pi/4))
            else:
                perspective_score = 0.0
        except:
            perspective_score = 0.0
        
        return perspective_score