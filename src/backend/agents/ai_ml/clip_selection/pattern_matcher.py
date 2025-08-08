"""Success Pattern Matching Algorithm.

This module matches video segments against known successful patterns to identify
high-potential clips.
"""

import numpy as np
from typing import List, Dict, Tuple, Optional, Any
from dataclasses import dataclass
import logging
from datetime import datetime

from ..core.base_model import BaseModel
from ..patterns.pattern_database import PatternDatabase
from ..patterns.pattern_recognizer import PatternRecognizer, PatternType


@dataclass
class PatternMatch:
    """Represents a match between content and a successful pattern."""
    pattern_id: str
    pattern_type: PatternType
    match_score: float
    confidence: float
    time_range: Tuple[float, float]
    success_metrics: Dict[str, float]
    adjustments_needed: List[str]


class SuccessPatternMatcher(BaseModel):
    """Matches content against successful patterns."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.logger = logging.getLogger(__name__)
        
        # Initialize pattern components
        self.pattern_db = PatternDatabase(config)
        self.pattern_recognizer = PatternRecognizer(config)
        
        # Match thresholds
        self.min_match_score = self.config.get('min_match_score', 0.7)
        self.min_confidence = self.config.get('min_confidence', 0.6)
        
    def match_patterns(self, video_features: Dict[str, np.ndarray],
                      timestamps: np.ndarray,
                      target_platform: Optional[str] = None) -> List[PatternMatch]:
        """Match video segments against successful patterns.
        
        Args:
            video_features: Dictionary of video features
            timestamps: Array of timestamps
            target_platform: Optional platform to optimize for
            
        Returns:
            List of pattern matches sorted by match score
        """
        # Extract patterns from video
        detected_patterns = self.pattern_recognizer.recognize_patterns(video_features)
        
        # Get successful patterns from database
        if target_platform:
            successful_patterns = self.pattern_db.get_patterns_by_platform(target_platform)
        else:
            successful_patterns = self.pattern_db.get_top_patterns(limit=100)
            
        # Match detected patterns against successful ones
        matches = []
        
        for detected in detected_patterns:
            for successful in successful_patterns:
                match = self._calculate_pattern_match(detected, successful)
                
                if match and match.match_score >= self.min_match_score:
                    matches.append(match)
                    
        # Sort by match score
        matches.sort(key=lambda x: x.match_score * x.confidence, reverse=True)
        
        # Deduplicate overlapping matches
        matches = self._deduplicate_matches(matches)
        
        return matches
        
    def _calculate_pattern_match(self, detected: Dict[str, Any],
                               successful: Dict[str, Any]) -> Optional[PatternMatch]:
        """Calculate match between detected and successful pattern."""
        # Check if pattern types match
        if detected.get('pattern_type') != successful.get('pattern_type'):
            return None
            
        # Calculate feature similarity
        detected_features = detected.get('features', {})
        successful_features = successful.get('features', {})
        
        similarity_scores = []
        
        # Compare each feature
        for feature_name in set(detected_features.keys()) | set(successful_features.keys()):
            if feature_name in detected_features and feature_name in successful_features:
                similarity = self._calculate_feature_similarity(
                    detected_features[feature_name],
                    successful_features[feature_name]
                )
                similarity_scores.append(similarity)
                
        if not similarity_scores:
            return None
            
        # Calculate overall match score
        match_score = np.mean(similarity_scores)
        
        # Calculate confidence based on pattern success history
        confidence = self._calculate_match_confidence(successful, match_score)
        
        # Identify adjustments needed
        adjustments = self._identify_adjustments(detected, successful)
        
        return PatternMatch(
            pattern_id=successful.get('pattern_id', 'unknown'),
            pattern_type=PatternType(successful.get('pattern_type')),
            match_score=float(match_score),
            confidence=float(confidence),
            time_range=(
                detected.get('start_time', 0),
                detected.get('end_time', 0)
            ),
            success_metrics=successful.get('performance_metrics', {}),
            adjustments_needed=adjustments
        )
        
    def _calculate_feature_similarity(self, feature1: Any, feature2: Any) -> float:
        """Calculate similarity between two features."""
        if isinstance(feature1, (int, float)) and isinstance(feature2, (int, float)):
            # Numerical features
            max_val = max(abs(feature1), abs(feature2), 1.0)
            return 1.0 - abs(feature1 - feature2) / max_val
            
        elif isinstance(feature1, np.ndarray) and isinstance(feature2, np.ndarray):
            # Vector features
            if feature1.shape == feature2.shape:
                # Cosine similarity
                dot_product = np.dot(feature1.flatten(), feature2.flatten())
                norm1 = np.linalg.norm(feature1)
                norm2 = np.linalg.norm(feature2)
                
                if norm1 > 0 and norm2 > 0:
                    return (dot_product / (norm1 * norm2) + 1) / 2  # Scale to [0, 1]
                else:
                    return 0.0
            else:
                return 0.0
                
        elif isinstance(feature1, str) and isinstance(feature2, str):
            # String features
            return 1.0 if feature1 == feature2 else 0.0
            
        else:
            # Unknown feature types
            return 0.5
            
    def _calculate_match_confidence(self, pattern: Dict[str, Any],
                                  match_score: float) -> float:
        """Calculate confidence in pattern match."""
        # Base confidence on match score
        confidence = match_score
        
        # Boost confidence based on pattern success rate
        success_rate = pattern.get('success_rate', 0.5)
        confidence *= (0.5 + 0.5 * success_rate)
        
        # Boost confidence based on number of successful instances
        instance_count = pattern.get('instance_count', 0)
        instance_factor = min(1.0, instance_count / 100)  # Cap at 100 instances
        confidence *= (0.7 + 0.3 * instance_factor)
        
        # Reduce confidence for old patterns
        pattern_age = (datetime.now() - pattern.get('last_updated', datetime.now())).days
        age_factor = max(0.5, 1.0 - pattern_age / 365)  # Decay over a year
        confidence *= age_factor
        
        return min(1.0, confidence)
        
    def _identify_adjustments(self, detected: Dict[str, Any],
                            successful: Dict[str, Any]) -> List[str]:
        """Identify adjustments needed to match successful pattern."""
        adjustments = []
        
        detected_features = detected.get('features', {})
        successful_features = successful.get('features', {})
        
        # Check duration
        detected_duration = detected.get('duration', 0)
        successful_duration = successful.get('duration', 0)
        
        if detected_duration > 0 and successful_duration > 0:
            duration_diff = abs(detected_duration - successful_duration) / successful_duration
            if duration_diff > 0.2:  # More than 20% difference
                if detected_duration > successful_duration:
                    adjustments.append(f"Reduce duration by {duration_diff:.0%}")
                else:
                    adjustments.append(f"Increase duration by {duration_diff:.0%}")
                    
        # Check key features
        for feature_name, successful_value in successful_features.items():
            if feature_name not in detected_features:
                adjustments.append(f"Add {feature_name} element")
            else:
                detected_value = detected_features[feature_name]
                if isinstance(successful_value, (int, float)) and isinstance(detected_value, (int, float)):
                    if detected_value < successful_value * 0.8:
                        adjustments.append(f"Increase {feature_name} intensity")
                    elif detected_value > successful_value * 1.2:
                        adjustments.append(f"Reduce {feature_name} intensity")
                        
        return adjustments[:5]  # Limit to top 5 adjustments
        
    def _deduplicate_matches(self, matches: List[PatternMatch]) -> List[PatternMatch]:
        """Remove overlapping pattern matches, keeping the best ones."""
        if len(matches) <= 1:
            return matches
            
        # Sort by time range start
        matches.sort(key=lambda x: x.time_range[0])
        
        deduplicated = []
        
        for match in matches:
            # Check if this match overlaps with any existing match
            overlap = False
            
            for existing in deduplicated:
                # Calculate overlap
                overlap_start = max(match.time_range[0], existing.time_range[0])
                overlap_end = min(match.time_range[1], existing.time_range[1])
                
                if overlap_end > overlap_start:
                    # There is overlap
                    overlap_duration = overlap_end - overlap_start
                    match_duration = match.time_range[1] - match.time_range[0]
                    
                    # If significant overlap (>50%), keep the better match
                    if overlap_duration / match_duration > 0.5:
                        overlap = True
                        
                        # Replace if this match is better
                        if (match.match_score * match.confidence > 
                            existing.match_score * existing.confidence):
                            deduplicated.remove(existing)
                            deduplicated.append(match)
                        break
                        
            if not overlap:
                deduplicated.append(match)
                
        return deduplicated
        
    def find_best_segments(self, pattern_matches: List[PatternMatch],
                          desired_duration: float = 30.0,
                          max_segments: int = 5) -> List[Tuple[float, float]]:
        """Find the best video segments based on pattern matches.
        
        Args:
            pattern_matches: List of pattern matches
            desired_duration: Desired segment duration in seconds
            max_segments: Maximum number of segments to return
            
        Returns:
            List of (start_time, end_time) tuples
        """
        if not pattern_matches:
            return []
            
        segments = []
        
        for match in pattern_matches[:max_segments * 2]:  # Consider more matches
            # Extend segment to desired duration if needed
            current_duration = match.time_range[1] - match.time_range[0]
            
            if current_duration < desired_duration:
                # Extend symmetrically
                extension = (desired_duration - current_duration) / 2
                start_time = max(0, match.time_range[0] - extension)
                end_time = match.time_range[1] + extension
            else:
                # Use original range
                start_time = match.time_range[0]
                end_time = match.time_range[1]
                
            segments.append((start_time, end_time))
            
        # Remove overlapping segments
        segments = self._merge_overlapping_segments(segments)
        
        return segments[:max_segments]
        
    def _merge_overlapping_segments(self, segments: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
        """Merge overlapping segments."""
        if len(segments) <= 1:
            return segments
            
        # Sort by start time
        segments.sort(key=lambda x: x[0])
        
        merged = [segments[0]]
        
        for current in segments[1:]:
            last = merged[-1]
            
            # Check if segments overlap or are close
            if current[0] <= last[1] + 1.0:  # Within 1 second
                # Merge segments
                merged[-1] = (last[0], max(last[1], current[1]))
            else:
                # No overlap, add as new segment
                merged.append(current)
                
        return merged