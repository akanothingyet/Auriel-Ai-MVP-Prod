"""
Intelligent Visual Learning System
==================================

Main orchestrator for the visual learning system. Coordinates all visual intelligence,
style learning, and adaptive enhancement components to provide comprehensive
visual optimization for video content across platforms.
"""

from typing import Dict, List, Any, Optional, Tuple, Union
import numpy as np
import torch
import cv2
import logging
from collections import defaultdict
import asyncio
from concurrent.futures import ThreadPoolExecutor, as_completed

# Import visual learning components
from .color_success_analyzer import ColorSuccessAnalyzer
from .style_trend_detector import StyleTrendDetector
from .aesthetic_scorer import AestheticScorer
from .composition_effectiveness_analyzer import CompositionEffectivenessAnalyzer
from .movement_pattern_learner import MovementPatternLearner
from .transition_effectiveness_analyzer import TransitionEffectivenessAnalyzer
from .platform_visual_optimizer import PlatformVisualOptimizer
from .filter_effectiveness_analyzer import FilterEffectivenessAnalyzer
from .lut_optimizer import LUTOptimizer
from .platform_style_preferences import PlatformStylePreferences
from .auto_visual_adjuster import AutoVisualAdjuster
from .style_matcher import StyleMatcher
from .trend_aligner import TrendAligner

logger = logging.getLogger(__name__)


class IntelligentVisualLearningSystem:
    """Main orchestrator for intelligent visual learning and optimization."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize the intelligent visual learning system."""
        self.config = config or {}
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Initialize core components
        self._init_visual_intelligence_components()
        self._init_style_learning_components()
        self._init_adaptive_enhancement_components()
        
        # Learning and performance tracking
        self.performance_history = defaultdict(list)
        self.optimization_cache = {}
        self.platform_insights = {}
        
        # System configuration
        self.max_workers = self.config.get('max_workers', 4)
        self.cache_enabled = self.config.get('cache_enabled', True)
        self.async_processing = self.config.get('async_processing', True)
        
        logger.info("Intelligent Visual Learning System initialized successfully")
    
    def _init_visual_intelligence_components(self):
        """Initialize visual intelligence components."""
        model_paths = self.config.get('model_paths', {})
        
        self.color_analyzer = ColorSuccessAnalyzer(
            model_path=model_paths.get('color_success')
        )
        self.style_detector = StyleTrendDetector(
            model_path=model_paths.get('style_trend')
        )
        self.aesthetic_scorer = AestheticScorer(
            model_path=model_paths.get('aesthetic_scoring')
        )
        self.composition_analyzer = CompositionEffectivenessAnalyzer(
            model_path=model_paths.get('composition_effectiveness')
        )
        self.movement_learner = MovementPatternLearner(
            model_path=model_paths.get('movement_pattern')
        )
        self.transition_analyzer = TransitionEffectivenessAnalyzer(
            model_path=model_paths.get('transition_effectiveness')
        )
        self.platform_optimizer = PlatformVisualOptimizer(
            model_path=model_paths.get('platform_optimization')
        )
        
        logger.info("Visual intelligence components initialized")
    
    def _init_style_learning_components(self):
        """Initialize style learning components."""
        model_paths = self.config.get('model_paths', {})
        
        self.filter_analyzer = FilterEffectivenessAnalyzer(
            model_path=model_paths.get('filter_effectiveness')
        )
        self.lut_optimizer = LUTOptimizer(
            model_path=model_paths.get('lut_optimization')
        )
        self.style_preferences = PlatformStylePreferences(
            model_path=model_paths.get('style_preferences')
        )
        
        logger.info("Style learning components initialized")
    
    def _init_adaptive_enhancement_components(self):
        """Initialize adaptive enhancement components."""
        model_paths = self.config.get('model_paths', {})
        
        self.visual_adjuster = AutoVisualAdjuster(
            model_path=model_paths.get('visual_adjustment')
        )
        self.style_matcher = StyleMatcher(
            model_path=model_paths.get('style_matching')
        )
        self.trend_aligner = TrendAligner(
            model_path=model_paths.get('trend_alignment')
        )
        
        logger.info("Adaptive enhancement components initialized")
    
    async def analyze_and_optimize_video(self, 
                                       frames: List[np.ndarray],
                                       platform: str = 'general',
                                       content_type: str = 'general',
                                       audience_data: Optional[Dict[str, Any]] = None,
                                       engagement_data: Optional[Dict[str, float]] = None,
                                       optimization_level: str = 'comprehensive') -> Dict[str, Any]:
        """
        Main entry point for video analysis and optimization.
        
        Args:
            frames: List of video frames as numpy arrays
            platform: Target platform ('tiktok', 'instagram', 'youtube', 'general')
            content_type: Type of content ('beauty', 'food', 'travel', etc.)
            audience_data: Information about target audience
            engagement_data: Historical engagement metrics
            optimization_level: 'basic', 'standard', 'comprehensive'
        
        Returns:
            Comprehensive analysis and optimization results
        """
        try:
            logger.info(f"Starting visual analysis and optimization for {platform}")
            
            # Check cache first
            cache_key = self._generate_cache_key(frames, platform, content_type, optimization_level)
            if self.cache_enabled and cache_key in self.optimization_cache:
                logger.info("Returning cached optimization results")
                return self.optimization_cache[cache_key]
            
            # Comprehensive analysis and optimization
            if optimization_level == 'comprehensive':
                result = await self._comprehensive_analysis(
                    frames, platform, content_type, audience_data, engagement_data
                )
            elif optimization_level == 'standard':
                result = await self._standard_analysis(
                    frames, platform, content_type, engagement_data
                )
            else:  # basic
                result = await self._basic_analysis(frames, platform, content_type)
            
            # Cache results
            if self.cache_enabled:
                self.optimization_cache[cache_key] = result
            
            # Learn from engagement data
            if engagement_data:
                await self._learn_from_engagement_async(result, engagement_data, platform, content_type)
            
            logger.info("Visual analysis and optimization completed successfully")
            return result
            
        except Exception as e:
            logger.error(f"Error in visual analysis and optimization: {e}")
            return {
                'error': str(e),
                'analysis_completed': False,
                'optimization_recommendations': []
            }
    
    async def _comprehensive_analysis(self,
                                    frames: List[np.ndarray],
                                    platform: str,
                                    content_type: str,
                                    audience_data: Optional[Dict[str, Any]],
                                    engagement_data: Optional[Dict[str, float]]) -> Dict[str, Any]:
        """Perform comprehensive visual analysis using all components."""
        
        # Prepare analysis tasks
        analysis_tasks = []
        
        if self.async_processing:
            # Run analyses in parallel
            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                # Visual Intelligence analyses
                future_color = executor.submit(
                    self.color_analyzer.analyze_color_success, frames, engagement_data, platform
                )
                future_style = executor.submit(
                    self.style_detector.analyze_style_trends, frames, platform, engagement_data
                )
                future_aesthetic = executor.submit(
                    self.aesthetic_scorer.score_aesthetic_appeal, frames, platform, engagement_data
                )
                future_composition = executor.submit(
                    self.composition_analyzer.analyze_composition_effectiveness, frames, engagement_data
                )
                future_movement = executor.submit(
                    self.movement_learner.analyze_movement_patterns, frames, engagement_data
                )
                future_transition = executor.submit(
                    self.transition_analyzer.analyze_transition_effectiveness, frames, engagement_data
                )
                future_platform = executor.submit(
                    self.platform_optimizer.optimize_for_platform, frames, platform, engagement_data
                )
                
                # Style Learning analyses
                future_filter = executor.submit(
                    self.filter_analyzer.analyze_filter_effectiveness, frames, engagement_data, platform
                )
                future_lut = executor.submit(
                    self.lut_optimizer.optimize_lut_for_content, frames, engagement_data, platform, content_type
                )
                future_style_prefs = executor.submit(
                    self.style_preferences.analyze_style_preferences, frames, platform, engagement_data
                )
                
                # Adaptive Enhancement analyses
                future_adjustment = executor.submit(
                    self.visual_adjuster.auto_adjust_visual_parameters, frames, engagement_data, platform, content_type
                )
                future_style_match = executor.submit(
                    self.style_matcher.match_optimal_style, frames, content_type, platform, audience_data, engagement_data
                )
                future_trend = executor.submit(
                    self.trend_aligner.align_with_trends, frames, platform, content_type, engagement_data
                )
                
                # Collect results
                futures = {
                    'color_analysis': future_color,
                    'style_analysis': future_style,
                    'aesthetic_analysis': future_aesthetic,
                    'composition_analysis': future_composition,
                    'movement_analysis': future_movement,
                    'transition_analysis': future_transition,
                    'platform_analysis': future_platform,
                    'filter_analysis': future_filter,
                    'lut_analysis': future_lut,
                    'style_preferences': future_style_prefs,
                    'visual_adjustment': future_adjustment,
                    'style_matching': future_style_match,
                    'trend_alignment': future_trend
                }
                
                results = {}
                for name, future in futures.items():
                    try:
                        results[name] = future.result(timeout=30)  # 30 second timeout
                    except Exception as e:
                        logger.error(f"Error in {name}: {e}")
                        results[name] = {'error': str(e)}
        else:
            # Run analyses sequentially
            results = await self._run_sequential_analysis(
                frames, platform, content_type, audience_data, engagement_data
            )
        
        # Synthesize comprehensive recommendations
        comprehensive_result = await self._synthesize_comprehensive_results(
            results, frames, platform, content_type, audience_data
        )
        
        return comprehensive_result
    
    async def _standard_analysis(self,
                               frames: List[np.ndarray],
                               platform: str,
                               content_type: str,
                               engagement_data: Optional[Dict[str, float]]) -> Dict[str, Any]:
        """Perform standard analysis using core components."""
        
        results = {}
        
        # Core visual intelligence
        results['color_analysis'] = self.color_analyzer.analyze_color_success(
            frames, engagement_data, platform
        )
        results['aesthetic_analysis'] = self.aesthetic_scorer.score_aesthetic_appeal(
            frames, platform, engagement_data
        )
        results['platform_analysis'] = self.platform_optimizer.optimize_for_platform(
            frames, platform, engagement_data
        )
        
        # Essential style learning
        results['filter_analysis'] = self.filter_analyzer.analyze_filter_effectiveness(
            frames, engagement_data, platform
        )
        results['style_preferences'] = self.style_preferences.analyze_style_preferences(
            frames, platform, engagement_data
        )
        
        # Key adaptive enhancement
        results['visual_adjustment'] = self.visual_adjuster.auto_adjust_visual_parameters(
            frames, engagement_data, platform, content_type
        )
        results['style_matching'] = self.style_matcher.match_optimal_style(
            frames, content_type, platform, None, engagement_data
        )
        
        # Synthesize standard recommendations
        standard_result = await self._synthesize_standard_results(
            results, frames, platform, content_type
        )
        
        return standard_result
    
    async def _basic_analysis(self,
                            frames: List[np.ndarray],
                            platform: str,
                            content_type: str) -> Dict[str, Any]:
        """Perform basic analysis using minimal components."""
        
        results = {}
        
        # Basic visual analysis
        results['aesthetic_analysis'] = self.aesthetic_scorer.score_aesthetic_appeal(
            frames, platform, None
        )
        results['platform_analysis'] = self.platform_optimizer.optimize_for_platform(
            frames, platform, None
        )
        results['visual_adjustment'] = self.visual_adjuster.auto_adjust_visual_parameters(
            frames, None, platform, content_type
        )
        
        # Synthesize basic recommendations
        basic_result = await self._synthesize_basic_results(
            results, frames, platform, content_type
        )
        
        return basic_result
    
    async def _run_sequential_analysis(self,
                                     frames: List[np.ndarray],
                                     platform: str,
                                     content_type: str,
                                     audience_data: Optional[Dict[str, Any]],
                                     engagement_data: Optional[Dict[str, float]]) -> Dict[str, Any]:
        """Run all analyses sequentially."""
        results = {}
        
        # Visual Intelligence
        results['color_analysis'] = self.color_analyzer.analyze_color_success(
            frames, engagement_data, platform
        )
        results['style_analysis'] = self.style_detector.analyze_style_trends(
            frames, platform, engagement_data
        )
        results['aesthetic_analysis'] = self.aesthetic_scorer.score_aesthetic_appeal(
            frames, platform, engagement_data
        )
        results['composition_analysis'] = self.composition_analyzer.analyze_composition_effectiveness(
            frames, engagement_data
        )
        results['movement_analysis'] = self.movement_learner.analyze_movement_patterns(
            frames, engagement_data
        )
        results['transition_analysis'] = self.transition_analyzer.analyze_transition_effectiveness(
            frames, engagement_data
        )
        results['platform_analysis'] = self.platform_optimizer.optimize_for_platform(
            frames, platform, engagement_data
        )
        
        # Style Learning
        results['filter_analysis'] = self.filter_analyzer.analyze_filter_effectiveness(
            frames, engagement_data, platform
        )
        results['lut_analysis'] = self.lut_optimizer.optimize_lut_for_content(
            frames, engagement_data, platform, content_type
        )
        results['style_preferences'] = self.style_preferences.analyze_style_preferences(
            frames, platform, engagement_data
        )
        
        # Adaptive Enhancement
        results['visual_adjustment'] = self.visual_adjuster.auto_adjust_visual_parameters(
            frames, engagement_data, platform, content_type
        )
        results['style_matching'] = self.style_matcher.match_optimal_style(
            frames, content_type, platform, audience_data, engagement_data
        )
        results['trend_alignment'] = self.trend_aligner.align_with_trends(
            frames, platform, content_type, engagement_data
        )
        
        return results
    
    async def _synthesize_comprehensive_results(self,
                                              results: Dict[str, Any],
                                              frames: List[np.ndarray],
                                              platform: str,
                                              content_type: str,
                                              audience_data: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """Synthesize comprehensive analysis results into actionable insights."""
        
        comprehensive_result = {
            'analysis_summary': {},
            'optimization_recommendations': [],
            'visual_adjustments': {},
            'performance_predictions': {},
            'implementation_guide': {},
            'raw_analyses': results
        }
        
        # Synthesize analysis summary
        comprehensive_result['analysis_summary'] = self._create_analysis_summary(results)
        
        # Generate prioritized recommendations
        comprehensive_result['optimization_recommendations'] = self._generate_prioritized_recommendations(
            results, platform, content_type
        )
        
        # Combine visual adjustments
        comprehensive_result['visual_adjustments'] = self._combine_visual_adjustments(results)
        
        # Predict performance improvements
        comprehensive_result['performance_predictions'] = self._predict_performance_improvements(
            results, platform, content_type
        )
        
        # Create implementation guide
        comprehensive_result['implementation_guide'] = self._create_implementation_guide(
            comprehensive_result['optimization_recommendations'], platform
        )
        
        return comprehensive_result
    
    async def _synthesize_standard_results(self,
                                         results: Dict[str, Any],
                                         frames: List[np.ndarray],
                                         platform: str,
                                         content_type: str) -> Dict[str, Any]:
        """Synthesize standard analysis results."""
        
        standard_result = {
            'analysis_summary': self._create_analysis_summary(results),
            'optimization_recommendations': self._generate_standard_recommendations(results, platform),
            'visual_adjustments': self._combine_visual_adjustments(results),
            'performance_predictions': self._predict_basic_performance(results),
            'raw_analyses': results
        }
        
        return standard_result
    
    async def _synthesize_basic_results(self,
                                      results: Dict[str, Any],
                                      frames: List[np.ndarray],
                                      platform: str,
                                      content_type: str) -> Dict[str, Any]:
        """Synthesize basic analysis results."""
        
        basic_result = {
            'analysis_summary': self._create_basic_summary(results),
            'optimization_recommendations': self._generate_basic_recommendations(results, platform),
            'visual_adjustments': self._extract_basic_adjustments(results),
            'raw_analyses': results
        }
        
        return basic_result
    
    def _create_analysis_summary(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Create comprehensive analysis summary."""
        summary = {
            'overall_quality_score': 0.0,
            'platform_compatibility': 0.0,
            'style_alignment': 0.0,
            'trend_alignment': 0.0,
            'improvement_potential': 0.0,
            'key_strengths': [],
            'key_weaknesses': [],
            'priority_areas': []
        }
        
        scores = []
        
        # Extract scores from each analysis
        if 'aesthetic_analysis' in results:
            aesthetic_score = results['aesthetic_analysis'].get('overall_score', 0.5)
            scores.append(aesthetic_score)
            summary['overall_quality_score'] = float(aesthetic_score)
        
        if 'platform_analysis' in results:
            platform_score = results['platform_analysis'].get('compatibility_score', 0.5)
            scores.append(platform_score)
            summary['platform_compatibility'] = float(platform_score)
        
        if 'style_preferences' in results:
            style_score = results['style_preferences'].get('platform_alignment', 0.5)
            summary['style_alignment'] = float(style_score)
        
        if 'trend_alignment' in results:
            trend_score = results['trend_alignment'].get('current_trend_analysis', {}).get('overall_score', 0.5)
            summary['trend_alignment'] = float(trend_score)
        
        # Calculate improvement potential
        if scores:
            current_avg = np.mean(scores)
            potential_max = 0.9  # Realistic maximum
            summary['improvement_potential'] = float(max(0.0, potential_max - current_avg))
        
        # Identify strengths and weaknesses
        summary['key_strengths'] = self._identify_strengths(results)
        summary['key_weaknesses'] = self._identify_weaknesses(results)
        summary['priority_areas'] = self._identify_priority_areas(results)
        
        return summary
    
    def _generate_prioritized_recommendations(self,
                                            results: Dict[str, Any],
                                            platform: str,
                                            content_type: str) -> List[Dict[str, Any]]:
        """Generate prioritized optimization recommendations."""
        all_recommendations = []
        
        # Collect recommendations from all analyses
        for analysis_name, analysis_result in results.items():
            if isinstance(analysis_result, dict) and 'recommendations' in analysis_result:
                recommendations = analysis_result['recommendations']
                for rec in recommendations:
                    rec['source_analysis'] = analysis_name
                    all_recommendations.append(rec)
            elif isinstance(analysis_result, dict) and 'optimization_recommendations' in analysis_result:
                recommendations = analysis_result['optimization_recommendations']
                for rec in recommendations:
                    rec['source_analysis'] = analysis_name
                    all_recommendations.append(rec)
        
        # Prioritize recommendations
        prioritized = self._prioritize_recommendations(all_recommendations, platform, content_type)
        
        return prioritized[:10]  # Return top 10 recommendations
    
    def _prioritize_recommendations(self,
                                  recommendations: List[Dict[str, Any]],
                                  platform: str,
                                  content_type: str) -> List[Dict[str, Any]]:
        """Prioritize recommendations by impact and feasibility."""
        
        for rec in recommendations:
            # Calculate priority score
            impact = rec.get('expected_improvement', 0.1)
            priority_weight = {'high': 1.0, 'medium': 0.7, 'low': 0.4}.get(rec.get('priority', 'medium'), 0.7)
            feasibility = {'easy': 1.0, 'medium': 0.8, 'hard': 0.5}.get(
                rec.get('implementation_difficulty', 'medium'), 0.8
            )
            
            rec['priority_score'] = float(impact * priority_weight * feasibility)
        
        # Sort by priority score
        recommendations.sort(key=lambda x: x.get('priority_score', 0.0), reverse=True)
        
        return recommendations
    
    def _combine_visual_adjustments(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Combine visual adjustments from different analyses."""
        combined_adjustments = {
            'color_adjustments': {},
            'filter_adjustments': {},
            'lut_adjustments': {},
            'composition_adjustments': {},
            'platform_adjustments': {},
            'style_adjustments': {},
            'trend_adjustments': {}
        }
        
        # Extract adjustments from each analysis
        if 'visual_adjustment' in results:
            adjustment_data = results['visual_adjustment']
            if 'applied_adjustments' in adjustment_data:
                combined_adjustments['color_adjustments'].update(
                    adjustment_data['applied_adjustments']
                )
        
        if 'lut_analysis' in results:
            lut_data = results['lut_analysis']
            if 'lut_adjustments' in lut_data:
                combined_adjustments['lut_adjustments'].update(
                    lut_data['lut_adjustments']
                )
        
        if 'platform_analysis' in results:
            platform_data = results['platform_analysis']
            if 'optimized_parameters' in platform_data:
                combined_adjustments['platform_adjustments'].update(
                    platform_data['optimized_parameters']
                )
        
        if 'style_matching' in results:
            style_data = results['style_matching']
            if 'style_parameters' in style_data:
                combined_adjustments['style_adjustments'].update(
                    style_data['style_parameters']
                )
        
        if 'trend_alignment' in results:
            trend_data = results['trend_alignment']
            if 'trend_adjustments' in trend_data:
                combined_adjustments['trend_adjustments'].update(
                    trend_data['trend_adjustments']
                )
        
        return combined_adjustments
    
    def _predict_performance_improvements(self,
                                        results: Dict[str, Any],
                                        platform: str,
                                        content_type: str) -> Dict[str, Any]:
        """Predict performance improvements from optimizations."""
        predictions = {
            'engagement_improvement': 0.0,
            'platform_performance_boost': 0.0,
            'style_alignment_boost': 0.0,
            'trend_alignment_boost': 0.0,
            'overall_improvement': 0.0,
            'confidence_score': 0.0
        }
        
        improvements = []
        
        # Collect improvement predictions from analyses
        for analysis_name, analysis_result in results.items():
            if isinstance(analysis_result, dict):
                if 'predicted_improvement' in analysis_result:
                    improvements.append(analysis_result['predicted_improvement'])
                elif 'expected_performance' in analysis_result:
                    improvements.append(analysis_result['expected_performance'])
                elif 'predicted_improvements' in analysis_result:
                    improvement_data = analysis_result['predicted_improvements']
                    if isinstance(improvement_data, dict):
                        if 'overall_improvement' in improvement_data:
                            improvements.append(improvement_data['overall_improvement'])
        
        # Calculate overall improvement prediction
        if improvements:
            # Use weighted average (avoid over-optimistic predictions)
            predictions['overall_improvement'] = float(np.mean(improvements) * 0.8)
            predictions['confidence_score'] = float(min(1.0, len(improvements) / 5.0))  # More analyses = higher confidence
        
        # Specific area improvements
        if 'platform_analysis' in results:
            platform_data = results['platform_analysis']
            predictions['platform_performance_boost'] = float(
                platform_data.get('predicted_improvements', {}).get('platform_compatibility_improvement', 0.0)
            )
        
        if 'style_matching' in results:
            style_data = results['style_matching']
            predictions['style_alignment_boost'] = float(
                style_data.get('expected_performance', 0.0)
            )
        
        if 'trend_alignment' in results:
            trend_data = results['trend_alignment']
            predictions['trend_alignment_boost'] = float(
                trend_data.get('predicted_trend_boost', 0.0)
            )
        
        return predictions
    
    def _create_implementation_guide(self,
                                   recommendations: List[Dict[str, Any]],
                                   platform: str) -> Dict[str, Any]:
        """Create step-by-step implementation guide."""
        guide = {
            'quick_wins': [],
            'medium_term_improvements': [],
            'advanced_optimizations': [],
            'platform_specific_tips': [],
            'estimated_timeline': {},
            'required_tools': []
        }
        
        # Categorize recommendations by implementation difficulty and impact
        for rec in recommendations:
            difficulty = rec.get('implementation_difficulty', 'medium')
            impact = rec.get('expected_improvement', 0.1)
            
            if difficulty == 'easy' and impact > 0.1:
                guide['quick_wins'].append({
                    'action': rec.get('description', 'Optimization action'),
                    'steps': rec.get('specific_actions', []),
                    'expected_impact': float(impact),
                    'time_estimate': '5-15 minutes'
                })
            elif difficulty == 'medium':
                guide['medium_term_improvements'].append({
                    'action': rec.get('description', 'Optimization action'),
                    'steps': rec.get('specific_actions', []),
                    'expected_impact': float(impact),
                    'time_estimate': '30-60 minutes'
                })
            elif difficulty == 'hard':
                guide['advanced_optimizations'].append({
                    'action': rec.get('description', 'Optimization action'),
                    'steps': rec.get('specific_actions', []),
                    'expected_impact': float(impact),
                    'time_estimate': '2+ hours'
                })
        
        # Add platform-specific tips
        platform_tips = {
            'tiktok': [
                'Focus on vibrant, eye-catching visuals',
                'Optimize for vertical aspect ratio (9:16)',
                'Use trending effects and filters',
                'Ensure good mobile viewing experience'
            ],
            'instagram': [
                'Maintain aesthetic consistency',
                'Use warm, appealing color tones',
                'Optimize for square or 4:5 aspect ratio',
                'Consider Instagram filter styles'
            ],
            'youtube': [
                'Prioritize professional quality',
                'Optimize for 16:9 aspect ratio',
                'Ensure good thumbnail appearance',
                'Maintain brand consistency'
            ]
        }
        
        guide['platform_specific_tips'] = platform_tips.get(platform, platform_tips['youtube'])
        
        # Estimate timeline
        guide['estimated_timeline'] = {
            'immediate_improvements': f"{len(guide['quick_wins'])} actions (1-2 hours)",
            'short_term_goals': f"{len(guide['medium_term_improvements'])} actions (1-2 days)",
            'long_term_goals': f"{len(guide['advanced_optimizations'])} actions (1-2 weeks)"
        }
        
        return guide
    
    def _generate_cache_key(self,
                          frames: List[np.ndarray],
                          platform: str,
                          content_type: str,
                          optimization_level: str) -> str:
        """Generate cache key for optimization results."""
        # Use frame hash, platform, content type, and optimization level
        frame_hash = hash(tuple(frame.data.tobytes() for frame in frames[:3]))  # Use first 3 frames
        return f"{frame_hash}_{platform}_{content_type}_{optimization_level}"
    
    async def _learn_from_engagement_async(self,
                                         result: Dict[str, Any],
                                         engagement_data: Dict[str, float],
                                         platform: str,
                                         content_type: str):
        """Learn from engagement data asynchronously."""
        try:
            # Update performance history
            performance_entry = {
                'engagement_data': engagement_data,
                'optimization_result': result,
                'platform': platform,
                'content_type': content_type,
                'timestamp': np.datetime64('now')
            }
            
            self.performance_history[f"{platform}_{content_type}"].append(performance_entry)
            
            # Update platform insights
            await self._update_platform_insights(platform, engagement_data, result)
            
        except Exception as e:
            logger.error(f"Error in learning from engagement: {e}")
    
    async def _update_platform_insights(self,
                                      platform: str,
                                      engagement_data: Dict[str, float],
                                      result: Dict[str, Any]):
        """Update insights about platform performance."""
        if platform not in self.platform_insights:
            self.platform_insights[platform] = {
                'average_engagement': 0.0,
                'successful_strategies': [],
                'improvement_areas': [],
                'optimization_effectiveness': 0.0
            }
        
        # Update average engagement
        engagement_score = engagement_data.get('overall_engagement', 0.5)
        current_avg = self.platform_insights[platform]['average_engagement']
        
        # Simple moving average update
        alpha = 0.1  # Learning rate
        self.platform_insights[platform]['average_engagement'] = (
            current_avg * (1 - alpha) + engagement_score * alpha
        )
        
        # Identify successful strategies
        if engagement_score > 0.7:
            recommendations = result.get('optimization_recommendations', [])
            for rec in recommendations[:3]:  # Top 3 recommendations
                strategy = rec.get('description', 'Unknown strategy')
                if strategy not in self.platform_insights[platform]['successful_strategies']:
                    self.platform_insights[platform]['successful_strategies'].append(strategy)
    
    # Utility methods for analysis synthesis
    def _identify_strengths(self, results: Dict[str, Any]) -> List[str]:
        """Identify key strengths from analysis results."""
        strengths = []
        
        # Check aesthetic scores
        if 'aesthetic_analysis' in results:
            aesthetic_data = results['aesthetic_analysis']
            if aesthetic_data.get('overall_score', 0.0) > 0.7:
                strengths.append("Strong aesthetic appeal")
        
        # Check platform compatibility
        if 'platform_analysis' in results:
            platform_data = results['platform_analysis']
            if platform_data.get('compatibility_score', 0.0) > 0.7:
                strengths.append("Good platform compatibility")
        
        # Check composition quality
        if 'composition_analysis' in results:
            comp_data = results['composition_analysis']
            if comp_data.get('overall_effectiveness', 0.0) > 0.7:
                strengths.append("Effective composition")
        
        return strengths
    
    def _identify_weaknesses(self, results: Dict[str, Any]) -> List[str]:
        """Identify key weaknesses from analysis results."""
        weaknesses = []
        
        # Check for low scores
        if 'aesthetic_analysis' in results:
            aesthetic_data = results['aesthetic_analysis']
            if aesthetic_data.get('overall_score', 1.0) < 0.5:
                weaknesses.append("Poor aesthetic appeal")
        
        if 'platform_analysis' in results:
            platform_data = results['platform_analysis']
            if platform_data.get('compatibility_score', 1.0) < 0.5:
                weaknesses.append("Poor platform optimization")
        
        if 'trend_alignment' in results:
            trend_data = results['trend_alignment']
            trend_score = trend_data.get('current_trend_analysis', {}).get('overall_score', 1.0)
            if trend_score < 0.5:
                weaknesses.append("Outdated visual trends")
        
        return weaknesses
    
    def _identify_priority_areas(self, results: Dict[str, Any]) -> List[str]:
        """Identify priority improvement areas."""
        priority_areas = []
        
        # Collect all recommendations and find most common categories
        categories = defaultdict(int)
        
        for analysis_result in results.values():
            if isinstance(analysis_result, dict):
                recommendations = analysis_result.get('recommendations', [])
                for rec in recommendations:
                    if rec.get('priority') == 'high':
                        category = rec.get('category', 'general')
                        categories[category] += 1
        
        # Sort by frequency
        sorted_categories = sorted(categories.items(), key=lambda x: x[1], reverse=True)
        priority_areas = [category for category, count in sorted_categories[:3]]
        
        return priority_areas
    
    def _generate_standard_recommendations(self, results: Dict[str, Any], platform: str) -> List[Dict[str, Any]]:
        """Generate standard level recommendations."""
        recommendations = []
        
        # Extract key recommendations from core analyses
        if 'aesthetic_analysis' in results:
            aesthetic_recs = results['aesthetic_analysis'].get('recommendations', [])
            recommendations.extend(aesthetic_recs[:3])
        
        if 'platform_analysis' in results:
            platform_recs = results['platform_analysis'].get('optimization_recommendations', [])
            recommendations.extend(platform_recs[:3])
        
        if 'visual_adjustment' in results:
            adjustment_recs = results['visual_adjustment'].get('recommendations', [])
            recommendations.extend(adjustment_recs[:2])
        
        return recommendations[:8]  # Return top 8
    
    def _generate_basic_recommendations(self, results: Dict[str, Any], platform: str) -> List[Dict[str, Any]]:
        """Generate basic level recommendations."""
        recommendations = []
        
        # Extract essential recommendations
        if 'aesthetic_analysis' in results:
            aesthetic_recs = results['aesthetic_analysis'].get('recommendations', [])
            recommendations.extend(aesthetic_recs[:2])
        
        if 'platform_analysis' in results:
            platform_recs = results['platform_analysis'].get('optimization_recommendations', [])
            recommendations.extend(platform_recs[:2])
        
        return recommendations[:4]  # Return top 4
    
    def _create_basic_summary(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Create basic analysis summary."""
        summary = {
            'overall_score': 0.5,
            'platform_compatibility': 0.5,
            'key_recommendation': 'Improve visual quality'
        }
        
        if 'aesthetic_analysis' in results:
            summary['overall_score'] = float(results['aesthetic_analysis'].get('overall_score', 0.5))
        
        if 'platform_analysis' in results:
            summary['platform_compatibility'] = float(results['platform_analysis'].get('compatibility_score', 0.5))
        
        return summary
    
    def _extract_basic_adjustments(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Extract basic visual adjustments."""
        adjustments = {}
        
        if 'visual_adjustment' in results:
            adjustment_data = results['visual_adjustment']
            if 'applied_adjustments' in adjustment_data:
                adjustments.update(adjustment_data['applied_adjustments'])
        
        return adjustments
    
    def _predict_basic_performance(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Predict basic performance improvements."""
        predictions = {
            'overall_improvement': 0.1,
            'confidence': 0.6
        }
        
        improvements = []
        for analysis_result in results.values():
            if isinstance(analysis_result, dict):
                if 'predicted_improvement' in analysis_result:
                    improvements.append(analysis_result['predicted_improvement'])
        
        if improvements:
            predictions['overall_improvement'] = float(np.mean(improvements) * 0.7)
        
        return predictions
    
    # Public utility methods
    def get_platform_insights(self, platform: str) -> Dict[str, Any]:
        """Get insights for specific platform."""
        return self.platform_insights.get(platform, {
            'average_engagement': 0.5,
            'successful_strategies': [],
            'improvement_areas': [],
            'optimization_effectiveness': 0.5
        })
    
    def get_performance_history(self, platform: str, content_type: str) -> List[Dict[str, Any]]:
        """Get performance history for platform and content type."""
        key = f"{platform}_{content_type}"
        return self.performance_history.get(key, [])
    
    def clear_cache(self):
        """Clear optimization cache."""
        self.optimization_cache.clear()
        logger.info("Optimization cache cleared")
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get system status and health information."""
        return {
            'components_initialized': True,
            'cache_size': len(self.optimization_cache),
            'performance_entries': sum(len(entries) for entries in self.performance_history.values()),
            'platform_insights_count': len(self.platform_insights),
            'device': str(self.device),
            'async_processing': self.async_processing,
            'max_workers': self.max_workers
        }