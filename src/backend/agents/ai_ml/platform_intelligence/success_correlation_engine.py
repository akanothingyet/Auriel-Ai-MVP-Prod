"""
Cross-Platform Success Correlation Engine
=========================================

Advanced analytics engine that identifies and analyzes correlations between
successful content patterns across different social media platforms.
"""

import torch
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple, Any, Set
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
import logging
import json
import sqlite3
from collections import defaultdict, Counter
from scipy.stats import pearsonr, spearmanr
from scipy.cluster.hierarchy import dendrogram, linkage, fcluster
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_squared_error, r2_score

from ..core.base_model import BaseModel
from ..config.model_config import ModelConfig
from .algorithm_understanding import Platform
from .universal_viral_database import ViralPattern, ViralityLevel, PatternCategory

logger = logging.getLogger(__name__)


class CorrelationType(Enum):
    """Types of correlations between platforms."""
    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"
    COMPLEX = "complex"


class SuccessMetric(Enum):
    """Success metrics for correlation analysis."""
    VIRALITY_SCORE = "virality_score"
    ENGAGEMENT_RATE = "engagement_rate"
    REACH = "reach"
    SHARES = "shares"
    COMMENTS = "comments"
    LIKES = "likes"
    RETENTION_RATE = "retention_rate"
    CONVERSION_RATE = "conversion_rate"
    CLICK_THROUGH_RATE = "click_through_rate"


@dataclass
class PlatformCorrelation:
    """Correlation data between two platforms."""
    platform_a: Platform
    platform_b: Platform
    correlation_type: CorrelationType
    correlation_strength: float
    p_value: float
    sample_size: int
    confidence_interval: Tuple[float, float]
    metrics_correlated: Dict[SuccessMetric, float]
    temporal_stability: float
    last_calculated: datetime
    significance_level: float = 0.05


@dataclass
class SuccessPattern:
    """Pattern of success across platforms."""
    pattern_id: str
    pattern_name: str
    platforms_involved: Set[Platform]
    success_scores: Dict[Platform, float]
    correlation_matrix: np.ndarray
    key_features: Dict[str, Any]
    discovery_confidence: float
    temporal_consistency: float
    cross_platform_transferability: float
    last_updated: datetime


@dataclass
class CorrelationInsight:
    """Insight derived from correlation analysis."""
    insight_id: str
    insight_type: str
    title: str
    description: str
    platforms_involved: List[Platform]
    correlation_strength: float
    actionable_recommendations: List[str]
    supporting_evidence: Dict[str, Any]
    confidence_score: float
    business_impact: float
    discovery_date: datetime


class SuccessMetricsAnalyzer:
    """Analyzer for success metrics across platforms."""
    
    def __init__(self):
        """Initialize success metrics analyzer."""
        self.platform_metrics: Dict[Platform, Dict[str, List[float]]] = defaultdict(lambda: defaultdict(list))
        self.temporal_data: Dict[Platform, Dict[str, List[Tuple[datetime, float]]]] = defaultdict(lambda: defaultdict(list))
        self.normalized_metrics: Dict[Platform, Dict[str, List[float]]] = defaultdict(lambda: defaultdict(list))
        
    def add_success_data(self, platform: Platform, metrics: Dict[SuccessMetric, float], 
                        timestamp: datetime = None):
        """Add success data for a platform."""
        if timestamp is None:
            timestamp = datetime.now()
            
        for metric, value in metrics.items():
            metric_key = metric.value
            self.platform_metrics[platform][metric_key].append(value)
            self.temporal_data[platform][metric_key].append((timestamp, value))
    
    def normalize_metrics(self):
        """Normalize metrics across platforms for fair comparison."""
        scaler = StandardScaler()
        
        for platform in self.platform_metrics:
            for metric_key, values in self.platform_metrics[platform].items():
                if len(values) > 1:
                    values_array = np.array(values).reshape(-1, 1)
                    normalized = scaler.fit_transform(values_array).flatten()
                    self.normalized_metrics[platform][metric_key] = normalized.tolist()
                else:
                    self.normalized_metrics[platform][metric_key] = values
    
    def calculate_platform_correlation(self, platform_a: Platform, platform_b: Platform,
                                     metric: SuccessMetric) -> Optional[Tuple[float, float]]:
        """Calculate correlation between two platforms for a specific metric."""
        metric_key = metric.value
        
        # Get normalized data for both platforms
        data_a = self.normalized_metrics[platform_a].get(metric_key, [])
        data_b = self.normalized_metrics[platform_b].get(metric_key, [])
        
        if len(data_a) < 5 or len(data_b) < 5:  # Need minimum samples
            return None
        
        # Align data points (take minimum length)
        min_length = min(len(data_a), len(data_b))
        data_a = data_a[:min_length]
        data_b = data_b[:min_length]
        
        # Calculate Pearson correlation
        correlation, p_value = pearsonr(data_a, data_b)
        
        return correlation, p_value
    
    def get_platform_performance_summary(self, platform: Platform) -> Dict[str, Any]:
        """Get performance summary for a platform."""
        metrics_summary = {}
        
        for metric_key, values in self.platform_metrics[platform].items():
            if values:
                metrics_summary[metric_key] = {
                    "mean": np.mean(values),
                    "std": np.std(values),
                    "min": np.min(values),
                    "max": np.max(values),
                    "count": len(values)
                }
        
        return metrics_summary


class CrossPlatformCorrelationAnalyzer:
    """Main analyzer for cross-platform correlations."""
    
    def __init__(self, db_path: str = "correlations.db"):
        """Initialize correlation analyzer."""
        self.db_path = db_path
        self.metrics_analyzer = SuccessMetricsAnalyzer()
        
        # Storage for correlations and insights
        self.platform_correlations: Dict[str, PlatformCorrelation] = {}
        self.success_patterns: Dict[str, SuccessPattern] = {}
        self.correlation_insights: List[CorrelationInsight] = []
        
        # Analysis parameters
        self.min_sample_size = 10
        self.significance_level = 0.05
        self.correlation_threshold = 0.3
        
        # Initialize database
        self._initialize_database()
        
        logger.info("Cross-platform correlation analyzer initialized")
    
    def _initialize_database(self):
        """Initialize SQLite database for storing correlations."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Platform correlations table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS platform_correlations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    platform_a TEXT NOT NULL,
                    platform_b TEXT NOT NULL,
                    correlation_type TEXT NOT NULL,
                    correlation_strength REAL NOT NULL,
                    p_value REAL NOT NULL,
                    sample_size INTEGER NOT NULL,
                    metrics_correlated TEXT,
                    temporal_stability REAL NOT NULL,
                    last_calculated TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Success patterns table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS success_patterns (
                    pattern_id TEXT PRIMARY KEY,
                    pattern_name TEXT NOT NULL,
                    platforms_involved TEXT NOT NULL,
                    success_scores TEXT NOT NULL,
                    key_features TEXT,
                    discovery_confidence REAL NOT NULL,
                    temporal_consistency REAL NOT NULL,
                    cross_platform_transferability REAL NOT NULL,
                    last_updated TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Correlation insights table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS correlation_insights (
                    insight_id TEXT PRIMARY KEY,
                    insight_type TEXT NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT,
                    platforms_involved TEXT NOT NULL,
                    correlation_strength REAL NOT NULL,
                    recommendations TEXT,
                    supporting_evidence TEXT,
                    confidence_score REAL NOT NULL,
                    business_impact REAL NOT NULL,
                    discovery_date TEXT NOT NULL
                )
            """)
            
            conn.commit()
    
    def analyze_viral_patterns(self, viral_patterns: List[ViralPattern]) -> Dict[str, Any]:
        """Analyze correlations from viral patterns data."""
        logger.info(f"Analyzing {len(viral_patterns)} viral patterns for correlations")
        
        # Extract success data from viral patterns
        for pattern in viral_patterns:
            # Create synthetic timestamp based on discovery date
            timestamp = pattern.discovery_date
            
            for platform, performance in pattern.platform_performance.items():
                metrics = {
                    SuccessMetric.VIRALITY_SCORE: pattern.virality_score,
                    SuccessMetric.ENGAGEMENT_RATE: performance,
                    SuccessMetric.REACH: performance * 1.2,  # Synthetic scaling
                    SuccessMetric.RETENTION_RATE: pattern.success_rate
                }
                
                self.metrics_analyzer.add_success_data(platform, metrics, timestamp)
        
        # Normalize metrics
        self.metrics_analyzer.normalize_metrics()
        
        # Calculate platform correlations
        correlations_found = self._calculate_all_platform_correlations()
        
        # Discover success patterns
        success_patterns = self._discover_success_patterns()
        
        # Generate insights
        insights = self._generate_correlation_insights()
        
        analysis_results = {
            "total_patterns_analyzed": len(viral_patterns),
            "platform_correlations_found": len(correlations_found),
            "success_patterns_discovered": len(success_patterns),
            "insights_generated": len(insights),
            "correlation_summary": self._summarize_correlations(),
            "recommendations": self._generate_recommendations()
        }
        
        logger.info(f"Correlation analysis complete: {len(correlations_found)} correlations found")
        
        return analysis_results
    
    def _calculate_all_platform_correlations(self) -> List[PlatformCorrelation]:
        """Calculate correlations between all platform pairs."""
        correlations = []
        platforms = list(Platform)
        
        for i, platform_a in enumerate(platforms):
            for platform_b in platforms[i+1:]:
                correlation = self._calculate_platform_pair_correlation(platform_a, platform_b)
                if correlation:
                    correlations.append(correlation)
                    correlation_key = f"{platform_a.value}_{platform_b.value}"
                    self.platform_correlations[correlation_key] = correlation
        
        # Store correlations in database
        for correlation in correlations:
            self._store_correlation(correlation)
        
        return correlations
    
    def _calculate_platform_pair_correlation(self, platform_a: Platform, 
                                           platform_b: Platform) -> Optional[PlatformCorrelation]:
        """Calculate correlation between a specific platform pair."""
        try:
            metrics_correlations = {}
            correlation_strengths = []
            p_values = []
            sample_sizes = []
            
            # Calculate correlation for each success metric
            for metric in SuccessMetric:
                result = self.metrics_analyzer.calculate_platform_correlation(
                    platform_a, platform_b, metric
                )
                
                if result:
                    correlation, p_value = result
                    metrics_correlations[metric] = correlation
                    correlation_strengths.append(abs(correlation))
                    p_values.append(p_value)
                    
                    # Get sample size
                    data_a = self.metrics_analyzer.normalized_metrics[platform_a].get(metric.value, [])
                    data_b = self.metrics_analyzer.normalized_metrics[platform_b].get(metric.value, [])
                    sample_size = min(len(data_a), len(data_b))
                    sample_sizes.append(sample_size)
            
            if not correlation_strengths:
                return None
            
            # Calculate overall correlation strength
            overall_correlation = np.mean(correlation_strengths)
            overall_p_value = np.mean(p_values)
            overall_sample_size = int(np.mean(sample_sizes))
            
            # Determine correlation type
            positive_correlations = sum(1 for corr in metrics_correlations.values() if corr > 0.3)
            negative_correlations = sum(1 for corr in metrics_correlations.values() if corr < -0.3)
            
            if positive_correlations > negative_correlations:
                correlation_type = CorrelationType.POSITIVE
            elif negative_correlations > positive_correlations:
                correlation_type = CorrelationType.NEGATIVE
            elif positive_correlations == negative_correlations and positive_correlations > 0:
                correlation_type = CorrelationType.COMPLEX
            else:
                correlation_type = CorrelationType.NEUTRAL
            
            # Calculate confidence interval (simplified)
            margin_of_error = 1.96 / np.sqrt(max(overall_sample_size - 3, 1))
            confidence_interval = (
                max(overall_correlation - margin_of_error, -1.0),
                min(overall_correlation + margin_of_error, 1.0)
            )
            
            # Calculate temporal stability (simplified)
            temporal_stability = max(0.5, 1.0 - np.std(list(metrics_correlations.values())))
            
            return PlatformCorrelation(
                platform_a=platform_a,
                platform_b=platform_b,
                correlation_type=correlation_type,
                correlation_strength=overall_correlation,
                p_value=overall_p_value,
                sample_size=overall_sample_size,
                confidence_interval=confidence_interval,
                metrics_correlated=metrics_correlations,
                temporal_stability=temporal_stability,
                last_calculated=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"Error calculating correlation between {platform_a.value} and {platform_b.value}: {str(e)}")
            return None
    
    def _discover_success_patterns(self) -> List[SuccessPattern]:
        """Discover cross-platform success patterns."""
        patterns = []
        
        # Group patterns by similar performance profiles
        platform_performance_data = {}
        
        for platform in Platform:
            performance_data = []
            for metric_key, values in self.metrics_analyzer.normalized_metrics[platform].items():
                if values:
                    performance_data.append(np.mean(values))
            platform_performance_data[platform] = performance_data
        
        if not platform_performance_data:
            return patterns
        
        # Find platforms with similar performance patterns
        platforms_list = list(platform_performance_data.keys())
        similarity_matrix = np.zeros((len(platforms_list), len(platforms_list)))
        
        for i, platform_a in enumerate(platforms_list):
            for j, platform_b in enumerate(platforms_list):
                if i != j:
                    data_a = platform_performance_data[platform_a]
                    data_b = platform_performance_data[platform_b]
                    
                    if len(data_a) == len(data_b) and len(data_a) > 0:
                        correlation, _ = pearsonr(data_a, data_b)
                        similarity_matrix[i, j] = abs(correlation) if not np.isnan(correlation) else 0
        
        # Perform hierarchical clustering
        try:
            linkage_matrix = linkage(similarity_matrix, method='ward')
            cluster_labels = fcluster(linkage_matrix, t=0.7, criterion='distance')
            
            # Group platforms by cluster
            clusters = defaultdict(list)
            for i, label in enumerate(cluster_labels):
                clusters[label].append(platforms_list[i])
            
            # Create success patterns for each cluster
            for cluster_id, cluster_platforms in clusters.items():
                if len(cluster_platforms) >= 2:  # Need at least 2 platforms
                    pattern = self._create_success_pattern(cluster_platforms, cluster_id)
                    if pattern:
                        patterns.append(pattern)
                        self.success_patterns[pattern.pattern_id] = pattern
                        
        except Exception as e:
            logger.error(f"Error in clustering: {str(e)}")
        
        return patterns
    
    def _create_success_pattern(self, platforms: List[Platform], cluster_id: int) -> Optional[SuccessPattern]:
        """Create a success pattern from a cluster of platforms."""
        try:
            pattern_id = f"success_pattern_{cluster_id}_{datetime.now().timestamp()}"
            
            # Calculate success scores for each platform
            success_scores = {}
            for platform in platforms:
                platform_metrics = self.metrics_analyzer.platform_metrics[platform]
                if platform_metrics:
                    # Average all metrics as overall success score
                    all_values = []
                    for values in platform_metrics.values():
                        all_values.extend(values)
                    success_scores[platform] = np.mean(all_values) if all_values else 0.0
                else:
                    success_scores[platform] = 0.0
            
            # Calculate correlation matrix
            n_platforms = len(platforms)
            correlation_matrix = np.eye(n_platforms)
            
            for i, platform_a in enumerate(platforms):
                for j, platform_b in enumerate(platforms):
                    if i != j:
                        correlation_key = f"{platform_a.value}_{platform_b.value}"
                        reverse_key = f"{platform_b.value}_{platform_a.value}"
                        
                        if correlation_key in self.platform_correlations:
                            correlation_matrix[i, j] = self.platform_correlations[correlation_key].correlation_strength
                        elif reverse_key in self.platform_correlations:
                            correlation_matrix[i, j] = self.platform_correlations[reverse_key].correlation_strength
            
            # Extract key features
            key_features = {
                "average_success_score": np.mean(list(success_scores.values())),
                "success_variance": np.var(list(success_scores.values())),
                "strongest_platform": max(success_scores, key=success_scores.get).value,
                "platform_count": len(platforms),
                "average_correlation": np.mean(correlation_matrix[correlation_matrix != 1.0]) if n_platforms > 1 else 0.0
            }
            
            # Calculate confidence metrics
            discovery_confidence = min(key_features["average_correlation"] + 0.5, 1.0)
            temporal_consistency = 0.8  # Simplified calculation
            
            # Calculate transferability
            transferability = key_features["average_correlation"] * 0.8 + (key_features["platform_count"] / len(Platform)) * 0.2
            
            return SuccessPattern(
                pattern_id=pattern_id,
                pattern_name=f"Cross-platform Success Cluster {cluster_id}",
                platforms_involved=set(platforms),
                success_scores=success_scores,
                correlation_matrix=correlation_matrix,
                key_features=key_features,
                discovery_confidence=discovery_confidence,
                temporal_consistency=temporal_consistency,
                cross_platform_transferability=transferability,
                last_updated=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"Error creating success pattern: {str(e)}")
            return None
    
    def _generate_correlation_insights(self) -> List[CorrelationInsight]:
        """Generate actionable insights from correlation analysis."""
        insights = []
        
        # Insight 1: Strong positive correlations
        strong_positive_correlations = [
            corr for corr in self.platform_correlations.values()
            if corr.correlation_type == CorrelationType.POSITIVE and corr.correlation_strength > 0.7
        ]
        
        if strong_positive_correlations:
            platforms_involved = []
            for corr in strong_positive_correlations[:3]:  # Top 3
                platforms_involved.extend([corr.platform_a, corr.platform_b])
            
            insight = CorrelationInsight(
                insight_id=f"insight_positive_{datetime.now().timestamp()}",
                insight_type="opportunity",
                title="Strong Cross-Platform Success Correlation",
                description=f"Found {len(strong_positive_correlations)} platform pairs with strong positive correlation",
                platforms_involved=list(set(platforms_involved)),
                correlation_strength=np.mean([corr.correlation_strength for corr in strong_positive_correlations]),
                actionable_recommendations=[
                    "Use successful content from one platform as template for others",
                    "Apply similar optimization strategies across correlated platforms",
                    "Cross-promote content between strongly correlated platforms"
                ],
                supporting_evidence={
                    "correlations_found": len(strong_positive_correlations),
                    "average_strength": np.mean([corr.correlation_strength for corr in strong_positive_correlations]),
                    "statistical_significance": np.mean([corr.p_value for corr in strong_positive_correlations])
                },
                confidence_score=0.9,
                business_impact=0.8,
                discovery_date=datetime.now()
            )
            insights.append(insight)
        
        # Insight 2: Negative correlations (contrarian opportunities)
        negative_correlations = [
            corr for corr in self.platform_correlations.values()
            if corr.correlation_type == CorrelationType.NEGATIVE and abs(corr.correlation_strength) > 0.5
        ]
        
        if negative_correlations:
            insight = CorrelationInsight(
                insight_id=f"insight_negative_{datetime.now().timestamp()}",
                insight_type="contrarian_opportunity",
                title="Contrarian Success Opportunities",
                description=f"Found {len(negative_correlations)} platform pairs with negative correlation - what fails on one might succeed on another",
                platforms_involved=[corr.platform_a for corr in negative_correlations] + [corr.platform_b for corr in negative_correlations],
                correlation_strength=np.mean([abs(corr.correlation_strength) for corr in negative_correlations]),
                actionable_recommendations=[
                    "Test content that performs poorly on one platform on negatively correlated platforms",
                    "Develop platform-specific strategies for negatively correlated pairs",
                    "Use failed content as insight for what might work elsewhere"
                ],
                supporting_evidence={
                    "negative_correlations": len(negative_correlations),
                    "average_strength": np.mean([abs(corr.correlation_strength) for corr in negative_correlations])
                },
                confidence_score=0.7,
                business_impact=0.6,
                discovery_date=datetime.now()
            )
            insights.append(insight)
        
        # Insight 3: Complex correlation patterns
        high_transferability_patterns = [
            pattern for pattern in self.success_patterns.values()
            if pattern.cross_platform_transferability > 0.7
        ]
        
        if high_transferability_patterns:
            insight = CorrelationInsight(
                insight_id=f"insight_transferable_{datetime.now().timestamp()}",
                insight_type="optimization",
                title="High Cross-Platform Transferability Patterns",
                description=f"Identified {len(high_transferability_patterns)} success patterns with high transferability",
                platforms_involved=list(set().union(*[pattern.platforms_involved for pattern in high_transferability_patterns])),
                correlation_strength=np.mean([pattern.cross_platform_transferability for pattern in high_transferability_patterns]),
                actionable_recommendations=[
                    "Focus optimization efforts on highly transferable patterns",
                    "Create templates based on transferable success patterns",
                    "Use these patterns as foundation for multi-platform campaigns"
                ],
                supporting_evidence={
                    "patterns_identified": len(high_transferability_patterns),
                    "average_transferability": np.mean([pattern.cross_platform_transferability for pattern in high_transferability_patterns])
                },
                confidence_score=0.85,
                business_impact=0.9,
                discovery_date=datetime.now()
            )
            insights.append(insight)
        
        # Store insights
        for insight in insights:
            self.correlation_insights.append(insight)
            self._store_insight(insight)
        
        return insights
    
    def _store_correlation(self, correlation: PlatformCorrelation):
        """Store correlation in database."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT OR REPLACE INTO platform_correlations 
                    (platform_a, platform_b, correlation_type, correlation_strength, p_value, 
                     sample_size, metrics_correlated, temporal_stability, last_calculated)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    correlation.platform_a.value,
                    correlation.platform_b.value,
                    correlation.correlation_type.value,
                    correlation.correlation_strength,
                    correlation.p_value,
                    correlation.sample_size,
                    json.dumps({k.value: v for k, v in correlation.metrics_correlated.items()}),
                    correlation.temporal_stability,
                    correlation.last_calculated.isoformat()
                ))
                conn.commit()
        except Exception as e:
            logger.error(f"Error storing correlation: {str(e)}")
    
    def _store_insight(self, insight: CorrelationInsight):
        """Store insight in database."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT OR REPLACE INTO correlation_insights VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    insight.insight_id,
                    insight.insight_type,
                    insight.title,
                    insight.description,
                    json.dumps([p.value for p in insight.platforms_involved]),
                    insight.correlation_strength,
                    json.dumps(insight.actionable_recommendations),
                    json.dumps(insight.supporting_evidence),
                    insight.confidence_score,
                    insight.business_impact,
                    insight.discovery_date.isoformat()
                ))
                conn.commit()
        except Exception as e:
            logger.error(f"Error storing insight: {str(e)}")
    
    def _summarize_correlations(self) -> Dict[str, Any]:
        """Summarize correlation findings."""
        if not self.platform_correlations:
            return {"status": "no_correlations_found"}
        
        correlations_by_type = Counter(corr.correlation_type.value for corr in self.platform_correlations.values())
        
        strong_correlations = [
            corr for corr in self.platform_correlations.values()
            if abs(corr.correlation_strength) > 0.7
        ]
        
        return {
            "total_correlations": len(self.platform_correlations),
            "correlations_by_type": dict(correlations_by_type),
            "strong_correlations": len(strong_correlations),
            "average_correlation_strength": np.mean([abs(corr.correlation_strength) for corr in self.platform_correlations.values()]),
            "most_correlated_pair": max(
                self.platform_correlations.values(),
                key=lambda x: abs(x.correlation_strength)
            ).__dict__ if self.platform_correlations else None
        }
    
    def _generate_recommendations(self) -> List[str]:
        """Generate actionable recommendations from analysis."""
        recommendations = []
        
        # Analyze correlation patterns
        positive_correlations = [
            corr for corr in self.platform_correlations.values()
            if corr.correlation_type == CorrelationType.POSITIVE and corr.correlation_strength > 0.6
        ]
        
        if positive_correlations:
            most_correlated_platforms = max(positive_correlations, key=lambda x: x.correlation_strength)
            recommendations.append(
                f"Prioritize content optimization between {most_correlated_platforms.platform_a.value} "
                f"and {most_correlated_platforms.platform_b.value} (correlation: {most_correlated_platforms.correlation_strength:.3f})"
            )
        
        # Success pattern recommendations
        if self.success_patterns:
            best_pattern = max(self.success_patterns.values(), key=lambda x: x.cross_platform_transferability)
            platform_names = [p.value for p in best_pattern.platforms_involved]
            recommendations.append(
                f"Focus on success patterns involving {', '.join(platform_names)} "
                f"(transferability: {best_pattern.cross_platform_transferability:.3f})"
            )
        
        # General recommendations
        recommendations.extend([
            "Implement cross-platform A/B testing for correlated platforms",
            "Create unified content templates based on correlation insights",
            "Monitor correlation changes over time to adapt strategies",
            "Use negative correlations to identify platform-specific opportunities"
        ])
        
        return recommendations
    
    def generate_correlation_report(self) -> Dict[str, Any]:
        """Generate comprehensive correlation analysis report."""
        report = {
            "analysis_summary": {
                "total_platforms_analyzed": len(Platform),
                "correlations_calculated": len(self.platform_correlations),
                "success_patterns_found": len(self.success_patterns),
                "insights_generated": len(self.correlation_insights),
                "analysis_date": datetime.now().isoformat()
            },
            "correlation_summary": self._summarize_correlations(),
            "top_insights": [
                {
                    "title": insight.title,
                    "description": insight.description,
                    "confidence": insight.confidence_score,
                    "business_impact": insight.business_impact,
                    "recommendations": insight.actionable_recommendations
                }
                for insight in sorted(self.correlation_insights, key=lambda x: x.confidence_score * x.business_impact, reverse=True)[:5]
            ],
            "platform_performance_rankings": self._rank_platforms_by_performance(),
            "recommendations": self._generate_recommendations(),
            "next_steps": [
                "Implement recommended optimization strategies",
                "Set up monitoring for correlation changes",
                "Test cross-platform content strategies",
                "Schedule regular correlation analysis updates"
            ]
        }
        
        return report
    
    def _rank_platforms_by_performance(self) -> Dict[str, Any]:
        """Rank platforms by overall performance metrics."""
        platform_scores = {}
        
        for platform in Platform:
            metrics = self.metrics_analyzer.platform_performance_summary.get(platform, {})
            if metrics:
                # Calculate overall score from metrics
                scores = []
                for metric_data in metrics.values():
                    if isinstance(metric_data, dict) and 'mean' in metric_data:
                        scores.append(metric_data['mean'])
                
                platform_scores[platform.value] = np.mean(scores) if scores else 0.0
            else:
                platform_scores[platform.value] = 0.0
        
        # Sort platforms by score
        ranked_platforms = sorted(platform_scores.items(), key=lambda x: x[1], reverse=True)
        
        return {
            "rankings": ranked_platforms,
            "top_performer": ranked_platforms[0] if ranked_platforms else None,
            "performance_spread": max(platform_scores.values()) - min(platform_scores.values()) if platform_scores else 0
        }


def create_success_correlation_engine(db_path: str = "cross_platform_correlations.db") -> CrossPlatformCorrelationAnalyzer:
    """Create and initialize cross-platform success correlation engine."""
    engine = CrossPlatformCorrelationAnalyzer(db_path)
    
    logger.info("Cross-platform success correlation engine created and initialized")
    
    return engine