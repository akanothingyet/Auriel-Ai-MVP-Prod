"""Content-Aware Duration Intelligence System.

Main orchestrator that combines duration learning, prediction, and A/B testing
to optimize video clip durations for maximum engagement.
"""

import numpy as np
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
import logging
from datetime import datetime
import json

from .duration_learner import DurationLearner, DurationAnalysis
from .predictive_duration import PredictiveDurationSystem, DurationPrediction
from .ab_testing_duration import DurationABTestingFramework, DurationVariant


@dataclass
class DurationIntelligenceResult:
    """Complete duration intelligence analysis."""
    optimal_duration: float
    confidence_score: float
    duration_analysis: DurationAnalysis
    duration_prediction: DurationPrediction
    ab_test_variants: Optional[List[DurationVariant]]
    platform_recommendations: Dict[str, float]
    insights: List[str]
    optimization_path: List[str]


class ContentAwareDurationIntelligence:
    """Main content-aware duration intelligence system."""
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        self.logger = logging.getLogger(__name__)
        
        # Initialize subsystems
        self.duration_learner = DurationLearner(config)
        self.predictive_system = PredictiveDurationSystem(config)
        self.ab_testing = DurationABTestingFramework(config)
        
        # Cache for performance
        self.analysis_cache: Dict[str, DurationIntelligenceResult] = {}
        
        # Metrics tracking
        self.performance_metrics: List[Dict[str, Any]] = []
        
    def analyze_video_duration(
        self,
        video_id: str,
        video_features: Dict[str, Any],
        video_frames: List[np.ndarray],
        detected_hooks: List[Tuple[float, float]],
        target_platforms: List[str],
        audience_profile: Optional[Dict[str, float]] = None,
        enable_ab_testing: bool = True
    ) -> DurationIntelligenceResult:
        """Perform complete duration intelligence analysis."""
        try:
            # Check cache
            cache_key = f"{video_id}_{hash(str(target_platforms))}"
            if cache_key in self.analysis_cache:
                self.logger.info(f"Using cached duration analysis for {video_id}")
                return self.analysis_cache[cache_key]
                
            # Step 1: Duration Learning Analysis
            self.logger.info("Performing duration learning analysis...")
            duration_analysis = self.duration_learner.analyze_duration(
                video_features,
                target_platforms[0] if target_platforms else 'youtube',
                audience_profile
            )
            
            # Step 2: Predictive Duration Analysis
            self.logger.info("Running predictive duration system...")
            duration_prediction = self.predictive_system.predict_duration(
                video_features,
                video_frames,
                detected_hooks,
                target_platforms
            )
            
            # Step 3: Combine analyses for optimal duration
            optimal_duration = self._determine_optimal_duration(
                duration_analysis,
                duration_prediction,
                target_platforms[0] if target_platforms else 'youtube'
            )
            
            # Step 4: Generate A/B test variants if enabled
            ab_test_variants = None
            if enable_ab_testing:
                self.logger.info("Generating A/B test variants...")
                test_id, ab_test_variants = self.ab_testing.create_test(
                    video_id,
                    optimal_duration,
                    video_features,
                    target_platforms,
                    num_variants=3
                )
                
            # Step 5: Generate platform-specific recommendations
            platform_recommendations = self._generate_platform_recommendations(
                duration_analysis,
                duration_prediction,
                target_platforms
            )
            
            # Step 6: Generate insights
            insights = self._generate_insights(
                duration_analysis,
                duration_prediction,
                optimal_duration,
                video_features
            )
            
            # Step 7: Create optimization path
            optimization_path = self._create_optimization_path(
                video_features,
                optimal_duration,
                duration_prediction.story_endpoints
            )
            
            # Create result
            result = DurationIntelligenceResult(
                optimal_duration=optimal_duration,
                confidence_score=self._calculate_overall_confidence(
                    duration_analysis, duration_prediction
                ),
                duration_analysis=duration_analysis,
                duration_prediction=duration_prediction,
                ab_test_variants=ab_test_variants,
                platform_recommendations=platform_recommendations,
                insights=insights,
                optimization_path=optimization_path
            )
            
            # Cache result
            self.analysis_cache[cache_key] = result
            
            # Track performance
            self._track_performance(video_id, result)
            
            return result
            
        except Exception as e:
            self.logger.error(f"Duration intelligence analysis failed: {e}")
            # Return default result
            return self._create_default_result(video_id, target_platforms)
            
    def process_ab_test_results(
        self,
        test_id: str,
        variant_performances: Dict[str, Dict[str, float]]
    ) -> Dict[str, Any]:
        """Process A/B test results and update learning."""
        try:
            # Record performances
            for variant_id, metrics in variant_performances.items():
                self.ab_testing.record_performance(test_id, variant_id, metrics)
                
            # Analyze test
            test_result = self.ab_testing.analyze_test(test_id)
            
            # Complete test and integrate learnings
            completion_result = self.ab_testing.complete_test(
                test_id, self.duration_learner
            )
            
            # Update internal metrics
            self._update_learning_metrics(test_result)
            
            return {
                'test_id': test_id,
                'winner': test_result.winner,
                'confidence': test_result.confidence_level,
                'insights': test_result.insights,
                'recommendations': test_result.recommendations,
                'next_steps': self._determine_next_steps(test_result)
            }
            
        except Exception as e:
            self.logger.error(f"Failed to process A/B test results: {e}")
            return {'error': str(e)}
            
    def get_duration_recommendations(
        self,
        content_type: str,
        platform: str,
        audience_profile: Optional[Dict[str, float]] = None
    ) -> Dict[str, Any]:
        """Get duration recommendations without full video analysis."""
        try:
            # Create minimal features for analysis
            video_features = {
                'content_type': content_type,
                'feature_vector': np.zeros(64),
                'content_complexity': 0.5,
                'hook_strength': 0.5
            }
            
            # Get base recommendation from learner
            duration_analysis = self.duration_learner.analyze_duration(
                video_features,
                platform,
                audience_profile
            )
            
            # Get best practices from A/B testing
            best_practice = self.ab_testing.best_practice_evolver.get_recommendation(
                platform, video_features
            )
            
            recommendations = {
                'recommended_duration': duration_analysis.optimal_duration,
                'confidence': duration_analysis.confidence_score,
                'content_type': content_type,
                'platform': platform,
                'engagement_curve': duration_analysis.engagement_curve,
                'best_practice': best_practice,
                'tips': self._generate_duration_tips(content_type, platform)
            }
            
            return recommendations
            
        except Exception as e:
            self.logger.error(f"Failed to get duration recommendations: {e}")
            return {
                'recommended_duration': 180.0,
                'confidence': 0.5,
                'error': str(e)
            }
            
    def _determine_optimal_duration(
        self,
        analysis: DurationAnalysis,
        prediction: DurationPrediction,
        platform: str
    ) -> float:
        """Determine optimal duration from multiple analyses."""
        # Weight different predictions
        weights = {
            'learning_analysis': 0.4,
            'predictive_system': 0.4,
            'platform_optimal': 0.2
        }
        
        # Get platform optimal from analysis
        platform_optimal = analysis.platform_recommendations.get(
            platform, analysis.optimal_duration
        )
        
        # Calculate weighted average
        weighted_duration = (
            weights['learning_analysis'] * analysis.optimal_duration +
            weights['predictive_system'] * prediction.predicted_duration +
            weights['platform_optimal'] * platform_optimal
        )
        
        # Snap to story endpoint if close
        if prediction.story_endpoints:
            closest_endpoint = min(
                prediction.story_endpoints,
                key=lambda x: abs(x - weighted_duration)
            )
            
            if abs(closest_endpoint - weighted_duration) < 15.0:  # Within 15 seconds
                return closest_endpoint
                
        return weighted_duration
        
    def _generate_platform_recommendations(
        self,
        analysis: DurationAnalysis,
        prediction: DurationPrediction,
        platforms: List[str]
    ) -> Dict[str, float]:
        """Generate platform-specific duration recommendations."""
        recommendations = {}
        
        for platform in platforms:
            # Get base recommendation from analysis
            base_rec = analysis.platform_recommendations.get(platform, 180.0)
            
            # Apply platform constraints from prediction
            if platform in prediction.platform_constraints:
                min_dur, max_dur = prediction.platform_constraints[platform]
                base_rec = np.clip(base_rec, min_dur, max_dur)
                
            recommendations[platform] = base_rec
            
        return recommendations
        
    def _generate_insights(
        self,
        analysis: DurationAnalysis,
        prediction: DurationPrediction,
        optimal: float,
        features: Dict[str, Any]
    ) -> List[str]:
        """Generate actionable insights."""
        insights = []
        
        # Content type insight
        insights.append(
            f"Content identified as '{analysis.content_type_match}' - "
            f"typical duration {analysis.optimal_duration:.0f}s"
        )
        
        # Engagement insight
        avg_engagement = np.mean(analysis.engagement_curve) if analysis.engagement_curve else 0
        if avg_engagement > 0.7:
            insights.append("High predicted engagement throughout video")
        elif avg_engagement < 0.5:
            insights.append("Consider tighter editing to maintain engagement")
            
        # Story completion insight
        if prediction.story_endpoints:
            insights.append(
                f"Natural story endpoints at: {', '.join(f'{t:.0f}s' for t in prediction.story_endpoints[:3])}"
            )
            
        # Hook-payoff insight
        if prediction.hook_payoff_timing.get('avg_hook_to_payoff', 0) > 45:
            insights.append("Consider quicker payoffs for hooks")
            
        # Loop optimization insight
        if prediction.loop_points:
            insights.append(
                f"Loop opportunities at: {', '.join(f'{t:.0f}s' for t in prediction.loop_points[:2])}"
            )
            
        # Platform-specific insights
        if 'tiktok' in features.get('target_platforms', []):
            if optimal > 60:
                insights.append("Consider creating shorter version for TikTok")
                
        return insights
        
    def _create_optimization_path(
        self,
        features: Dict[str, Any],
        optimal: float,
        story_endpoints: List[float]
    ) -> List[str]:
        """Create step-by-step optimization path."""
        path = []
        
        # Step 1: Trim to optimal duration
        path.append(f"Trim video to {optimal:.0f} seconds")
        
        # Step 2: Ensure story completion
        if story_endpoints and optimal in story_endpoints:
            path.append("Duration aligns with natural story endpoint")
        else:
            path.append("Adjust pacing to complete story arc within duration")
            
        # Step 3: Platform optimization
        if features.get('target_platforms'):
            path.append(f"Optimize for {features['target_platforms'][0]} specifications")
            
        # Step 4: Hook placement
        if optimal > 30:
            path.append("Place strong hook within first 3 seconds")
            
        # Step 5: Test variations
        path.append("Run A/B tests with duration variants")
        
        return path
        
    def _calculate_overall_confidence(
        self,
        analysis: DurationAnalysis,
        prediction: DurationPrediction
    ) -> float:
        """Calculate overall confidence score."""
        # Average confidences from different systems
        confidences = [
            analysis.confidence_score,
            prediction.confidence_score
        ]
        
        # Boost confidence if predictions align
        if abs(analysis.optimal_duration - prediction.predicted_duration) < 10.0:
            confidences.append(0.9)
            
        return np.mean(confidences)
        
    def _create_default_result(
        self,
        video_id: str,
        platforms: List[str]
    ) -> DurationIntelligenceResult:
        """Create default result for error cases."""
        default_duration = 180.0  # 3 minutes default
        
        return DurationIntelligenceResult(
            optimal_duration=default_duration,
            confidence_score=0.5,
            duration_analysis=DurationAnalysis(
                optimal_duration=default_duration,
                confidence_score=0.5,
                success_probability=0.5,
                engagement_curve=[0.8, 0.7, 0.6, 0.5],
                platform_recommendations={p: default_duration for p in platforms},
                content_type_match='general',
                audience_retention_estimate=0.6
            ),
            duration_prediction=DurationPrediction(
                predicted_duration=default_duration,
                confidence_score=0.5,
                story_endpoints=[60.0, 120.0, 180.0],
                hook_payoff_timing={'avg_hook_to_payoff': 30.0},
                loop_points=[],
                platform_constraints={p: (0.0, 3600.0) for p in platforms},
                optimization_suggestions=["Using default duration due to analysis error"]
            ),
            ab_test_variants=None,
            platform_recommendations={p: default_duration for p in platforms},
            insights=["Duration analysis unavailable - using defaults"],
            optimization_path=["Use standard 3-minute duration"]
        )
        
    def _track_performance(self, video_id: str, result: DurationIntelligenceResult):
        """Track performance metrics."""
        metric = {
            'timestamp': datetime.now().isoformat(),
            'video_id': video_id,
            'optimal_duration': result.optimal_duration,
            'confidence': result.confidence_score,
            'has_ab_test': result.ab_test_variants is not None
        }
        
        self.performance_metrics.append(metric)
        
        # Keep only recent metrics
        if len(self.performance_metrics) > 1000:
            self.performance_metrics = self.performance_metrics[-1000:]
            
    def _update_learning_metrics(self, test_result):
        """Update learning metrics from test results."""
        if test_result.winner:
            # Feed winning variant back to learner
            self.logger.info(f"Updating duration learner with test winner: {test_result.winner}")
            
    def _determine_next_steps(self, test_result) -> List[str]:
        """Determine next steps after A/B test."""
        steps = []
        
        if test_result.winner:
            steps.append("Implement winning duration variant")
            steps.append("Monitor performance metrics")
            
            if test_result.confidence_level < 0.9:
                steps.append("Continue testing to increase confidence")
        else:
            steps.append("Collect more data for statistical significance")
            steps.append("Consider testing more extreme variations")
            
        return steps
        
    def _generate_duration_tips(self, content_type: str, platform: str) -> List[str]:
        """Generate practical duration tips."""
        tips = []
        
        # Content-specific tips
        content_tips = {
            'tutorial': [
                "Include complete step-by-step instructions",
                "Add chapter markers for longer tutorials",
                "Consider breaking into series if over 10 minutes"
            ],
            'vlog': [
                "Keep personal stories concise and engaging",
                "Use jump cuts to maintain pace",
                "End with call-to-action"
            ],
            'shorts': [
                "Front-load the most engaging content",
                "Design for sound-off viewing",
                "Create perfect loops when possible"
            ],
            'comedy': [
                "Quick setup and punchline",
                "Multiple jokes better than one long setup",
                "Test different timing variations"
            ]
        }
        
        # Platform-specific tips
        platform_tips = {
            'tiktok': [
                "Hook viewers in first 3 seconds",
                "Use trending audio for better reach",
                "15-30 seconds optimal for virality"
            ],
            'youtube': [
                "8-12 minutes good for mid-roll ads",
                "Longer content needs strong retention tactics",
                "Use end screens in last 20 seconds"
            ],
            'instagram_reels': [
                "30 seconds or less for maximum reach",
                "Vertical format essential",
                "Loop-friendly content performs well"
            ]
        }
        
        # Add relevant tips
        if content_type in content_tips:
            tips.extend(content_tips[content_type])
            
        if platform in platform_tips:
            tips.extend(platform_tips[platform])
            
        return tips[:5]  # Return top 5 tips
        
    def get_analytics(self) -> Dict[str, Any]:
        """Get analytics and insights from duration intelligence."""
        analytics = {
            'total_videos_analyzed': len(self.performance_metrics),
            'average_confidence': np.mean([m['confidence'] for m in self.performance_metrics]) if self.performance_metrics else 0,
            'ab_tests_created': len(self.ab_testing.active_tests),
            'learning_insights': self.duration_learner.get_duration_insights(),
            'ab_test_insights': self.ab_testing.learning_integrator.get_optimization_insights(),
            'best_practices': self._summarize_best_practices()
        }
        
        return analytics
        
    def _summarize_best_practices(self) -> Dict[str, List[str]]:
        """Summarize learned best practices."""
        practices = {}
        
        # Get platform best practices
        for platform in ['tiktok', 'youtube', 'instagram_reels']:
            recommendation = self.ab_testing.best_practice_evolver.get_recommendation(
                platform, {}
            )
            
            if recommendation:
                if platform not in practices:
                    practices[platform] = []
                    
                practices[platform].append(
                    f"Recommended duration: {recommendation['recommended_duration']:.0f}s "
                    f"(confidence: {recommendation['confidence']:.0%})"
                )
                
        return practices


# Alias for backward compatibility
DurationIntelligence = ContentAwareDurationIntelligence