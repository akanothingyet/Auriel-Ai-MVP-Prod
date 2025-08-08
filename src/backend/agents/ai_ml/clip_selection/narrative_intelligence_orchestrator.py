"""Narrative Intelligence Orchestrator for Checkpoint 7.1.

This module orchestrates all narrative intelligence components to provide
comprehensive story analysis that surpasses OpusClip's capabilities.
"""

import asyncio
import logging
from typing import List, Dict, Tuple, Optional, Any
from dataclasses import dataclass, field
from enum import Enum
import numpy as np
import json
from datetime import datetime

from .story_arc_analyzer import StoryArcAnalyzer, StoryArc
from .character_development_tracker import CharacterDevelopmentTracker, CharacterArc
from .plot_point_identifier import PlotPointIdentifier, PlotStructure
from .emotional_journey_mapper import EmotionalJourneyMapper, EmotionalJourney
from .cliffhanger_detector import CliffhangerDetector, CliffhangerAnalysis
from ..core.base_model import BaseModel
from ..core.gpu_manager import GPUManager


class AnalysisMode(Enum):
    """Analysis modes for different content types."""
    FULL_ANALYSIS = "full_analysis"          # Complete narrative analysis
    QUICK_ANALYSIS = "quick_analysis"        # Fast analysis for real-time
    CLIP_FOCUSED = "clip_focused"           # Optimized for clip generation
    STORY_FOCUSED = "story_focused"         # Deep narrative analysis
    CHARACTER_FOCUSED = "character_focused" # Character-driven analysis


@dataclass
class NarrativeInsights:
    """Complete narrative intelligence insights."""
    story_arc: Optional[StoryArc] = None
    character_arcs: List[CharacterArc] = field(default_factory=list)
    plot_structure: Optional[PlotStructure] = None
    emotional_journey: Optional[EmotionalJourney] = None
    cliffhanger_analysis: Optional[CliffhangerAnalysis] = None
    
    # Aggregated metrics
    overall_engagement_score: float = 0.0
    narrative_quality_score: float = 0.0
    viral_potential_score: float = 0.0
    retention_prediction: float = 0.0
    
    # Optimization recommendations
    optimal_clip_segments: List[Tuple[float, float, str]] = field(default_factory=list)
    improvement_suggestions: List[str] = field(default_factory=list)
    competitive_advantages: List[str] = field(default_factory=list)
    
    # Metadata
    analysis_timestamp: str = ""
    processing_time: float = 0.0
    analysis_mode: AnalysisMode = AnalysisMode.FULL_ANALYSIS


class NarrativeIntelligenceOrchestrator(BaseModel):
    """Orchestrates all narrative intelligence components for comprehensive analysis."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.logger = logging.getLogger(__name__)
        self.gpu_manager = GPUManager()
        
        # Initialize all narrative intelligence components
        self.story_analyzer = StoryArcAnalyzer(config)
        self.character_tracker = CharacterDevelopmentTracker(config)
        self.plot_identifier = PlotPointIdentifier(config)
        self.emotion_mapper = EmotionalJourneyMapper(config)
        self.cliffhanger_detector = CliffhangerDetector(config)
        
        # Configuration
        self.enable_async_processing = config.get('enable_async_processing', True)
        self.clip_duration_preferences = config.get('clip_durations', [15, 30, 60, 90])
        self.competitive_analysis_enabled = config.get('competitive_analysis', True)
        
        self.logger.info("Narrative Intelligence Orchestrator initialized with 5 AI systems")
        
    async def analyze_narrative(self, video_features: Dict[str, np.ndarray],
                              audio_features: Optional[np.ndarray] = None,
                              text_features: Optional[np.ndarray] = None,
                              face_features: Optional[np.ndarray] = None,
                              timestamps: Optional[np.ndarray] = None,
                              analysis_mode: AnalysisMode = AnalysisMode.FULL_ANALYSIS) -> NarrativeInsights:
        """Perform comprehensive narrative analysis using all AI systems.
        
        Args:
            video_features: Dictionary of video features
            audio_features: Optional audio features
            text_features: Optional text/dialogue features
            face_features: Optional face detection features
            timestamps: Array of timestamps
            analysis_mode: Analysis mode for optimization
            
        Returns:
            NarrativeInsights with complete analysis
        """
        start_time = datetime.now()
        
        if timestamps is None:
            timestamps = np.arange(len(video_features.get('visual_features', [])))
            
        self.logger.info(f"Starting narrative analysis in {analysis_mode.value} mode")
        
        # Determine which analyses to run based on mode
        analyses_to_run = self._determine_analyses(analysis_mode)
        
        # Run analyses (async if enabled)
        if self.enable_async_processing and len(analyses_to_run) > 1:
            results = await self._run_async_analyses(
                video_features, audio_features, text_features, face_features, 
                timestamps, analyses_to_run
            )
        else:
            results = await self._run_sequential_analyses(
                video_features, audio_features, text_features, face_features,
                timestamps, analyses_to_run
            )
            
        # Create comprehensive insights
        insights = self._create_narrative_insights(results, analysis_mode)
        
        # Calculate aggregated metrics
        self._calculate_aggregated_metrics(insights)
        
        # Generate optimal clip segments
        insights.optimal_clip_segments = self._generate_optimal_clips(insights)
        
        # Generate improvement suggestions
        insights.improvement_suggestions = self._generate_improvement_suggestions(insights)
        
        # Generate competitive advantages
        if self.competitive_analysis_enabled:
            insights.competitive_advantages = self._analyze_competitive_advantages(insights)
            
        # Set metadata
        processing_time = (datetime.now() - start_time).total_seconds()
        insights.analysis_timestamp = datetime.now().isoformat()
        insights.processing_time = processing_time
        insights.analysis_mode = analysis_mode
        
        self.logger.info(f"Narrative analysis completed in {processing_time:.2f}s")
        
        return insights
        
    def _determine_analyses(self, mode: AnalysisMode) -> List[str]:
        """Determine which analyses to run based on mode."""
        all_analyses = ['story', 'character', 'plot', 'emotion', 'cliffhanger']
        
        mode_configs = {
            AnalysisMode.FULL_ANALYSIS: all_analyses,
            AnalysisMode.QUICK_ANALYSIS: ['story', 'emotion', 'cliffhanger'],
            AnalysisMode.CLIP_FOCUSED: ['plot', 'emotion', 'cliffhanger'],
            AnalysisMode.STORY_FOCUSED: ['story', 'character', 'plot'],
            AnalysisMode.CHARACTER_FOCUSED: ['character', 'emotion', 'story']
        }
        
        return mode_configs.get(mode, all_analyses)
        
    async def _run_async_analyses(self, video_features: Dict[str, np.ndarray],
                                audio_features: Optional[np.ndarray],
                                text_features: Optional[np.ndarray],
                                face_features: Optional[np.ndarray],
                                timestamps: np.ndarray,
                                analyses_to_run: List[str]) -> Dict[str, Any]:
        """Run analyses asynchronously for better performance."""
        tasks = []
        
        if 'story' in analyses_to_run:
            tasks.append(self._async_story_analysis(video_features, timestamps))
            
        if 'character' in analyses_to_run:
            tasks.append(self._async_character_analysis(
                video_features, face_features, audio_features, timestamps
            ))
            
        if 'plot' in analyses_to_run:
            tasks.append(self._async_plot_analysis(
                video_features, audio_features, text_features, timestamps
            ))
            
        if 'emotion' in analyses_to_run:
            tasks.append(self._async_emotion_analysis(
                video_features, audio_features, face_features, text_features, timestamps
            ))
            
        if 'cliffhanger' in analyses_to_run:
            tasks.append(self._async_cliffhanger_analysis(
                video_features, audio_features, text_features, timestamps
            ))
            
        # Run all tasks concurrently
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Combine results
        combined_results = {}
        analysis_names = ['story', 'character', 'plot', 'emotion', 'cliffhanger']
        
        for i, (analysis_name, result) in enumerate(zip(analyses_to_run, results)):
            if isinstance(result, Exception):
                self.logger.error(f"Error in {analysis_name} analysis: {result}")
                combined_results[analysis_name] = None
            else:
                combined_results[analysis_name] = result
                
        return combined_results
        
    async def _run_sequential_analyses(self, video_features: Dict[str, np.ndarray],
                                     audio_features: Optional[np.ndarray],
                                     text_features: Optional[np.ndarray],
                                     face_features: Optional[np.ndarray],
                                     timestamps: np.ndarray,
                                     analyses_to_run: List[str]) -> Dict[str, Any]:
        """Run analyses sequentially."""
        results = {}
        
        try:
            if 'story' in analyses_to_run:
                results['story'] = self.story_analyzer.analyze_story_arc(video_features, timestamps)
                
            if 'character' in analyses_to_run:
                results['character'] = self.character_tracker.track_characters(
                    video_features, face_features, audio_features, timestamps
                )
                
            if 'plot' in analyses_to_run:
                results['plot'] = self.plot_identifier.identify_plot_points(
                    video_features, audio_features, text_features, timestamps
                )
                
            if 'emotion' in analyses_to_run:
                results['emotion'] = self.emotion_mapper.map_emotional_journey(
                    video_features, audio_features, face_features, text_features, timestamps
                )
                
            if 'cliffhanger' in analyses_to_run:
                results['cliffhanger'] = self.cliffhanger_detector.detect_cliffhangers(
                    video_features, audio_features, text_features, timestamps=timestamps
                )
        except Exception as e:
            self.logger.error(f"Error in sequential analysis: {e}")
            
        return results
        
    async def _async_story_analysis(self, video_features: Dict[str, np.ndarray],
                                  timestamps: np.ndarray) -> Any:
        """Async wrapper for story analysis."""
        return await asyncio.get_event_loop().run_in_executor(
            None, self.story_analyzer.analyze_story_arc, video_features, timestamps
        )
        
    async def _async_character_analysis(self, video_features: Dict[str, np.ndarray],
                                      face_features: Optional[np.ndarray],
                                      audio_features: Optional[np.ndarray],
                                      timestamps: np.ndarray) -> Any:
        """Async wrapper for character analysis."""
        return await asyncio.get_event_loop().run_in_executor(
            None, self.character_tracker.track_characters, 
            video_features, face_features, audio_features, timestamps
        )
        
    async def _async_plot_analysis(self, video_features: Dict[str, np.ndarray],
                                 audio_features: Optional[np.ndarray],
                                 text_features: Optional[np.ndarray],
                                 timestamps: np.ndarray) -> Any:
        """Async wrapper for plot analysis."""
        return await asyncio.get_event_loop().run_in_executor(
            None, self.plot_identifier.identify_plot_points,
            video_features, audio_features, text_features, timestamps
        )
        
    async def _async_emotion_analysis(self, video_features: Dict[str, np.ndarray],
                                    audio_features: Optional[np.ndarray],
                                    face_features: Optional[np.ndarray],
                                    text_features: Optional[np.ndarray],
                                    timestamps: np.ndarray) -> Any:
        """Async wrapper for emotion analysis."""
        return await asyncio.get_event_loop().run_in_executor(
            None, self.emotion_mapper.map_emotional_journey,
            video_features, audio_features, face_features, text_features, timestamps
        )
        
    async def _async_cliffhanger_analysis(self, video_features: Dict[str, np.ndarray],
                                        audio_features: Optional[np.ndarray],
                                        text_features: Optional[np.ndarray],
                                        timestamps: np.ndarray) -> Any:
        """Async wrapper for cliffhanger analysis."""
        return await asyncio.get_event_loop().run_in_executor(
            None, self.cliffhanger_detector.detect_cliffhangers,
            video_features, audio_features, text_features, None, timestamps
        )
        
    def _create_narrative_insights(self, results: Dict[str, Any],
                                 analysis_mode: AnalysisMode) -> NarrativeInsights:
        """Create comprehensive narrative insights from analysis results."""
        insights = NarrativeInsights()
        
        # Assign results
        insights.story_arc = results.get('story')
        insights.character_arcs = results.get('character', [])
        insights.plot_structure = results.get('plot')
        insights.emotional_journey = results.get('emotion')
        insights.cliffhanger_analysis = results.get('cliffhanger')
        
        return insights
        
    def _calculate_aggregated_metrics(self, insights: NarrativeInsights):
        """Calculate aggregated metrics from all analyses."""
        scores = []
        
        # Story arc quality
        if insights.story_arc:
            story_score = (insights.story_arc.resolution_score + 
                          insights.story_arc.engagement_prediction + 
                          insights.story_arc.narrative_coherence) / 3.0
            scores.append(story_score)
            
        # Character development quality
        if insights.character_arcs:
            char_scores = [arc.development_score * arc.engagement_impact 
                          for arc in insights.character_arcs]
            character_score = np.mean(char_scores) if char_scores else 0.5
            scores.append(character_score)
            
        # Plot structure quality
        if insights.plot_structure:
            plot_score = (insights.plot_structure.structure_quality + 
                         insights.plot_structure.engagement_potential) / 2.0
            scores.append(plot_score)
            
        # Emotional journey quality
        if insights.emotional_journey:
            emotion_score = (insights.emotional_journey.emotional_complexity + 
                           insights.emotional_journey.audience_resonance) / 2.0
            scores.append(emotion_score)
            
        # Cliffhanger effectiveness
        if insights.cliffhanger_analysis:
            cliff_score = (insights.cliffhanger_analysis.content_stickiness + 
                          insights.cliffhanger_analysis.binge_potential) / 2.0
            scores.append(cliff_score)
            
        # Calculate aggregated scores
        if scores:
            insights.overall_engagement_score = np.mean(scores)
            insights.narrative_quality_score = np.mean(scores)
            
            # Viral potential combines engagement with structural quality
            viral_factors = []
            if insights.story_arc:
                viral_factors.append(insights.story_arc.engagement_prediction)
            if insights.emotional_journey:
                viral_factors.append(insights.emotional_journey.audience_resonance)
            if insights.cliffhanger_analysis:
                viral_factors.append(insights.cliffhanger_analysis.content_stickiness)
                
            insights.viral_potential_score = np.mean(viral_factors) if viral_factors else 0.5
            
            # Retention prediction based on cliffhangers and engagement
            retention_factors = [insights.overall_engagement_score]
            if insights.cliffhanger_analysis:
                retention_factors.append(insights.cliffhanger_analysis.binge_potential)
                
            insights.retention_prediction = np.mean(retention_factors)
        else:
            insights.overall_engagement_score = 0.5
            insights.narrative_quality_score = 0.5
            insights.viral_potential_score = 0.5
            insights.retention_prediction = 0.5
            
    def _generate_optimal_clips(self, insights: NarrativeInsights) -> List[Tuple[float, float, str]]:
        """Generate optimal clip segments from all analyses."""
        all_clips = []
        
        # Story arc based clips
        if insights.story_arc:
            story_clips = self.story_analyzer.find_story_segments(insights.story_arc)
            for start, end in story_clips:
                all_clips.append((start, end, "Story arc segment"))
                
        # Plot point based clips
        if insights.plot_structure:
            for clip_start, clip_end, description in insights.plot_structure.optimal_clip_points:
                all_clips.append((clip_start, clip_end, f"Plot point: {description}"))
                
        # Emotional journey clips
        if insights.emotional_journey:
            emotion_clips = self.emotion_mapper.find_emotional_clip_points(insights.emotional_journey)
            for start, end, description in emotion_clips:
                all_clips.append((start, end, f"Emotional: {description}"))
                
        # Cliffhanger clips
        if insights.cliffhanger_analysis:
            cliff_clips = []
            for cliffhanger in insights.cliffhanger_analysis.individual_cliffhangers:
                if cliffhanger.optimization_score > 0.7:
                    start = max(0, cliffhanger.timestamp - 15)
                    end = cliffhanger.timestamp + 15
                    description = f"Cliffhanger: {cliffhanger.cliffhanger_type.value}"
                    cliff_clips.append((start, end, description))
            all_clips.extend(cliff_clips)
            
        # Remove duplicates and optimize
        optimal_clips = self._optimize_clip_segments(all_clips)
        
        return optimal_clips[:10]  # Return top 10 clips
        
    def _optimize_clip_segments(self, clips: List[Tuple[float, float, str]]) -> List[Tuple[float, float, str]]:
        """Optimize clip segments by merging overlaps and ranking."""
        if not clips:
            return []
            
        # Sort by start time
        sorted_clips = sorted(clips, key=lambda x: x[0])
        
        # Merge overlapping clips
        merged_clips = []
        current_clip = sorted_clips[0]
        
        for next_clip in sorted_clips[1:]:
            # Check for overlap
            if next_clip[0] <= current_clip[1]:
                # Merge clips
                end_time = max(current_clip[1], next_clip[1])
                combined_description = f"{current_clip[2]} + {next_clip[2]}"
                current_clip = (current_clip[0], end_time, combined_description)
            else:
                merged_clips.append(current_clip)
                current_clip = next_clip
                
        merged_clips.append(current_clip)
        
        # Rank clips by potential (prefer story and emotional clips)
        def clip_score(clip):
            description = clip[2].lower()
            duration = clip[1] - clip[0]
            
            score = 0.5  # Base score
            
            # Boost for story elements
            if 'story' in description or 'plot' in description:
                score += 0.3
            if 'emotional' in description:
                score += 0.2
            if 'cliffhanger' in description:
                score += 0.25
                
            # Prefer optimal duration clips
            for duration_pref in self.clip_duration_preferences:
                if abs(duration - duration_pref) < 5:
                    score += 0.1
                    break
                    
            return score
            
        # Sort by score and return
        return sorted(merged_clips, key=clip_score, reverse=True)
        
    def _generate_improvement_suggestions(self, insights: NarrativeInsights) -> List[str]:
        """Generate comprehensive improvement suggestions."""
        suggestions = []
        
        # Story arc improvements
        if insights.story_arc and insights.story_arc.narrative_coherence < 0.6:
            suggestions.append("Improve narrative coherence with clearer story structure")
            
        # Character development improvements
        if insights.character_arcs:
            well_developed = sum(1 for arc in insights.character_arcs if arc.development_score > 0.3)
            if well_developed == 0:
                suggestions.append("Add character development arcs for better audience connection")
                
        # Plot structure improvements
        if insights.plot_structure and insights.plot_structure.structure_quality < 0.5:
            suggestions.append("Strengthen plot structure with clearer beats and pacing")
            
        # Emotional journey improvements
        if insights.emotional_journey and insights.emotional_journey.emotional_complexity < 0.4:
            suggestions.append("Add emotional variety and transitions for better engagement")
            
        # Cliffhanger improvements
        if insights.cliffhanger_analysis and insights.cliffhanger_analysis.content_stickiness < 0.5:
            suggestions.append("Enhance cliffhangers to improve viewer retention")
            
        # Overall engagement improvements
        if insights.overall_engagement_score < 0.6:
            suggestions.append("Focus on high-impact moments and emotional peaks")
            
        # Viral potential improvements
        if insights.viral_potential_score < 0.5:
            suggestions.append("Create more shareable moments with surprise and emotional resonance")
            
        return suggestions
        
    def _analyze_competitive_advantages(self, insights: NarrativeInsights) -> List[str]:
        """Analyze competitive advantages over OpusClip."""
        advantages = []
        
        # Story analysis advantage
        if insights.story_arc:
            advantages.append(f"Story arc detection: {insights.story_arc.arc_type.value} with {insights.story_arc.narrative_coherence:.1%} coherence (OpusClip: basic scene detection)")
            
        # Character tracking advantage
        if insights.character_arcs:
            char_count = len(insights.character_arcs)
            advantages.append(f"Character development tracking: {char_count} characters analyzed (OpusClip: no character analysis)")
            
        # Plot point advantage
        if insights.plot_structure:
            plot_count = len(insights.plot_structure.plot_points)
            advantages.append(f"Plot structure analysis: {plot_count} plot points identified (OpusClip: basic highlight detection)")
            
        # Emotional intelligence advantage
        if insights.emotional_journey:
            emotion_complexity = insights.emotional_journey.emotional_complexity
            advantages.append(f"Emotional intelligence: {emotion_complexity:.1%} complexity with VAD analysis (OpusClip: no emotion analysis)")
            
        # Cliffhanger optimization advantage
        if insights.cliffhanger_analysis:
            cliff_count = len(insights.cliffhanger_analysis.individual_cliffhangers)
            stickiness = insights.cliffhanger_analysis.content_stickiness
            advantages.append(f"Cliffhanger optimization: {cliff_count} cliffhangers with {stickiness:.1%} stickiness (OpusClip: no retention optimization)")
            
        # Overall advantage summary
        total_systems = sum([
            1 if insights.story_arc else 0,
            1 if insights.character_arcs else 0,
            1 if insights.plot_structure else 0,
            1 if insights.emotional_journey else 0,
            1 if insights.cliffhanger_analysis else 0
        ])
        
        if total_systems >= 3:
            advantages.append(f"Multi-system AI analysis: {total_systems}/5 narrative intelligence systems vs OpusClip's single AI approach")
            
        return advantages
        
    def get_analysis_summary(self, insights: NarrativeInsights) -> Dict[str, Any]:
        """Get a comprehensive analysis summary."""
        return {
            'metadata': {
                'analysis_timestamp': insights.analysis_timestamp,
                'processing_time': insights.processing_time,
                'analysis_mode': insights.analysis_mode.value
            },
            'scores': {
                'overall_engagement': insights.overall_engagement_score,
                'narrative_quality': insights.narrative_quality_score,
                'viral_potential': insights.viral_potential_score,
                'retention_prediction': insights.retention_prediction
            },
            'analysis_components': {
                'story_arc': insights.story_arc is not None,
                'character_arcs': len(insights.character_arcs),
                'plot_structure': insights.plot_structure is not None,
                'emotional_journey': insights.emotional_journey is not None,
                'cliffhanger_analysis': insights.cliffhanger_analysis is not None
            },
            'optimization': {
                'optimal_clips_found': len(insights.optimal_clip_segments),
                'improvement_suggestions': len(insights.improvement_suggestions),
                'competitive_advantages': len(insights.competitive_advantages)
            }
        }
        
    def export_insights(self, insights: NarrativeInsights, format: str = 'json') -> str:
        """Export insights in specified format."""
        summary = self.get_analysis_summary(insights)
        
        # Add detailed information
        detailed_export = {
            'summary': summary,
            'optimal_clips': insights.optimal_clip_segments,
            'improvement_suggestions': insights.improvement_suggestions,
            'competitive_advantages': insights.competitive_advantages
        }
        
        if format.lower() == 'json':
            return json.dumps(detailed_export, indent=2, default=str)
        else:
            raise ValueError(f"Unsupported export format: {format}")