"""
Comparative Analyzer

Provides comparative analysis between multiple clips, versions, and performance metrics.
"""

import logging
import numpy as np
from typing import Dict, List, Optional, Any
from datetime import datetime
from .clip_performance_analytics_engine import ClipPerformanceData

class ComparativeAnalyzer:
    """Comparative analysis system"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.logger.info("ComparativeAnalyzer initialized")
    
    def compare_clips(self, clips_data: List[ClipPerformanceData]) -> Dict[str, Any]:
        """Compare multiple clips performance"""
        
        if len(clips_data) < 2:
            return {}
        
        # Extract metrics
        viral_scores = [clip.viral_score for clip in clips_data]
        confidence_scores = [clip.confidence_score for clip in clips_data]
        
        # Platform comparisons
        platform_comparisons = self._compare_platforms(clips_data)
        
        # Best and worst performers
        best_clip = max(clips_data, key=lambda c: c.viral_score)
        worst_clip = min(clips_data, key=lambda c: c.viral_score)
        
        return {
            'total_clips': len(clips_data),
            'viral_score_stats': {
                'mean': np.mean(viral_scores),
                'std': np.std(viral_scores),
                'min': min(viral_scores),
                'max': max(viral_scores)
            },
            'best_performer': {
                'clip_id': best_clip.clip_id,
                'viral_score': best_clip.viral_score,
                'confidence': best_clip.confidence_score
            },
            'worst_performer': {
                'clip_id': worst_clip.clip_id,
                'viral_score': worst_clip.viral_score,
                'confidence': worst_clip.confidence_score
            },
            'platform_comparisons': platform_comparisons,
            'improvement_opportunities': self._identify_improvement_opportunities(clips_data)
        }
    
    def _compare_platforms(self, clips_data: List[ClipPerformanceData]) -> Dict[str, Any]:
        """Compare platform performance across clips"""
        platform_scores = {}
        
        for clip in clips_data:
            for platform, score in clip.platform_metrics.items():
                if platform not in platform_scores:
                    platform_scores[platform] = []
                if isinstance(score, dict):
                    platform_scores[platform].append(score.get('optimization_score', 0))
                else:
                    platform_scores[platform].append(score)
        
        platform_stats = {}
        for platform, scores in platform_scores.items():
            if scores:
                platform_stats[platform] = {
                    'mean': np.mean(scores),
                    'std': np.std(scores),
                    'count': len(scores)
                }
        
        return platform_stats
    
    def _identify_improvement_opportunities(self, clips_data: List[ClipPerformanceData]) -> List[str]:
        """Identify improvement opportunities from comparison"""
        opportunities = []
        
        # Find common weak areas
        low_viral_count = len([c for c in clips_data if c.viral_score < 0.6])
        if low_viral_count > len(clips_data) * 0.5:
            opportunities.append("Focus on viral elements - more than 50% of clips have low viral scores")
        
        # Pattern correlation analysis
        pattern_scores = [max(c.pattern_correlation.values()) if c.pattern_correlation else 0 
                         for c in clips_data]
        if np.mean(pattern_scores) < 0.6:
            opportunities.append("Improve pattern utilization - low correlation with successful patterns")
        
        return opportunities