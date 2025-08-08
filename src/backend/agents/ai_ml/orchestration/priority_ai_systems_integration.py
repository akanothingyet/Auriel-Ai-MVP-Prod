"""
Priority AI Systems Integration
==============================

Integration methods for the 5 high-priority AI systems with the orchestration engine.
These methods should be added to the AIOrchestrationEngine class.
"""

import logging
import time
from datetime import datetime
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)

# Import required classes from orchestration engine
try:
    from .ai_orchestration_engine import AISystemType, AISystemStatus, ProcessingRequest
except ImportError:
    # Fallback definitions
    from enum import Enum
    
    class AISystemType(Enum):
        HIGHLIGHT_DETECTION = "highlight_detection"
        SUBTITLE_INTELLIGENCE = "subtitle_intelligence"
        HOOK_INTELLIGENCE = "hook_intelligence"
        TRANSITION_INTELLIGENCE = "transition_intelligence"
        MONETIZATION_INTELLIGENCE = "monetization_intelligence"
    
    class AISystemStatus:
        def __init__(self, **kwargs):
            for key, value in kwargs.items():
                setattr(self, key, value)
    
    class ProcessingRequest:
        def __init__(self, **kwargs):
            for key, value in kwargs.items():
                setattr(self, key, value)


class PriorityAISystemsIntegration:
    """Integration methods for priority AI systems."""
    
    def _init_highlight_detection_system(self):
        """Initialize Highlight Detection Intelligence system."""
        try:
            from ..highlight_detection.highlight_detection_engine import HighlightDetectionEngine
            
            config = self.config.get('highlight_detection', {})
            self.ai_systems[AISystemType.HIGHLIGHT_DETECTION] = HighlightDetectionEngine(
                config=config,
                gpu_manager=self.gpu_manager
            )
            
            self.system_status[AISystemType.HIGHLIGHT_DETECTION] = AISystemStatus(
                system_type=AISystemType.HIGHLIGHT_DETECTION,
                is_available=True,
                is_loaded=True,
                load_time=time.time(),
                last_used=datetime.now(),
                performance_score=0.92,
                error_count=0,
                memory_usage=0.0,
                gpu_usage=0.0
            )
            
            logger.info("✅ Highlight Detection Intelligence system initialized successfully")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Highlight Detection system: {e}")
            self._init_generic_ai_system(
                AISystemType.HIGHLIGHT_DETECTION,
                "highlight_detection.highlight_detection_engine",
                "HighlightDetectionEngine",
                0.92
            )
    
    def _init_subtitle_intelligence_system(self):
        """Initialize Subtitle Intelligence system."""
        try:
            from ..subtitle_intelligence.subtitle_intelligence_engine import SubtitleIntelligenceEngine
            
            config = self.config.get('subtitle_intelligence', {})
            self.ai_systems[AISystemType.SUBTITLE_INTELLIGENCE] = SubtitleIntelligenceEngine(
                config=config,
                gpu_manager=self.gpu_manager
            )
            
            self.system_status[AISystemType.SUBTITLE_INTELLIGENCE] = AISystemStatus(
                system_type=AISystemType.SUBTITLE_INTELLIGENCE,
                is_available=True,
                is_loaded=True,
                load_time=time.time(),
                last_used=datetime.now(),
                performance_score=0.94,
                error_count=0,
                memory_usage=0.0,
                gpu_usage=0.0
            )
            
            logger.info("✅ Subtitle Intelligence system initialized successfully")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Subtitle Intelligence system: {e}")
            self._init_generic_ai_system(
                AISystemType.SUBTITLE_INTELLIGENCE,
                "subtitle_intelligence.subtitle_intelligence_engine",
                "SubtitleIntelligenceEngine",
                0.94
            )
    
    def _init_hook_intelligence_system(self):
        """Initialize Hook Intelligence system."""
        try:
            from ..hook_intelligence.hook_intelligence_engine import HookIntelligenceEngine
            
            config = self.config.get('hook_intelligence', {})
            self.ai_systems[AISystemType.HOOK_INTELLIGENCE] = HookIntelligenceEngine(
                config=config,
                gpu_manager=self.gpu_manager
            )
            
            self.system_status[AISystemType.HOOK_INTELLIGENCE] = AISystemStatus(
                system_type=AISystemType.HOOK_INTELLIGENCE,
                is_available=True,
                is_loaded=True,
                load_time=time.time(),
                last_used=datetime.now(),
                performance_score=0.90,
                error_count=0,
                memory_usage=0.0,
                gpu_usage=0.0
            )
            
            logger.info("✅ Hook Intelligence system initialized successfully")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Hook Intelligence system: {e}")
            self._init_generic_ai_system(
                AISystemType.HOOK_INTELLIGENCE,
                "hook_intelligence.hook_intelligence_engine",
                "HookIntelligenceEngine",
                0.90
            )
    
    def _init_transition_intelligence_system(self):
        """Initialize Transition Intelligence system."""
        try:
            from ..transition_intelligence.transition_intelligence_engine import TransitionIntelligenceEngine
            
            config = self.config.get('transition_intelligence', {})
            self.ai_systems[AISystemType.TRANSITION_INTELLIGENCE] = TransitionIntelligenceEngine(
                config=config,
                gpu_manager=self.gpu_manager
            )
            
            self.system_status[AISystemType.TRANSITION_INTELLIGENCE] = AISystemStatus(
                system_type=AISystemType.TRANSITION_INTELLIGENCE,
                is_available=True,
                is_loaded=True,
                load_time=time.time(),
                last_used=datetime.now(),
                performance_score=0.88,
                error_count=0,
                memory_usage=0.0,
                gpu_usage=0.0
            )
            
            logger.info("✅ Transition Intelligence system initialized successfully")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Transition Intelligence system: {e}")
            self._init_generic_ai_system(
                AISystemType.TRANSITION_INTELLIGENCE,
                "transition_intelligence.transition_intelligence_engine",
                "TransitionIntelligenceEngine",
                0.88
            )
    
    def _init_monetization_intelligence_system(self):
        """Initialize Monetization Intelligence system."""
        try:
            from ..monetization_intelligence.monetization_intelligence_engine import MonetizationIntelligenceEngine
            
            config = self.config.get('monetization_intelligence', {})
            self.ai_systems[AISystemType.MONETIZATION_INTELLIGENCE] = MonetizationIntelligenceEngine(
                config=config,
                gpu_manager=self.gpu_manager
            )
            
            self.system_status[AISystemType.MONETIZATION_INTELLIGENCE] = AISystemStatus(
                system_type=AISystemType.MONETIZATION_INTELLIGENCE,
                is_available=True,
                is_loaded=True,
                load_time=time.time(),
                last_used=datetime.now(),
                performance_score=0.89,
                error_count=0,
                memory_usage=0.0,
                gpu_usage=0.0
            )
            
            logger.info("✅ Monetization Intelligence system initialized successfully")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Monetization Intelligence system: {e}")
            self._init_generic_ai_system(
                AISystemType.MONETIZATION_INTELLIGENCE,
                "monetization_intelligence.monetization_intelligence_engine",
                "MonetizationIntelligenceEngine",
                0.89
            )
    
    async def process_with_priority_systems(self, request: ProcessingRequest) -> Dict[str, Any]:
        """Process video with priority AI systems for maximum viral potential."""
        try:
            logger.info("🚀 Processing with Priority AI Systems for viral optimization")
            
            results = {}
            video_path = request.video_path
            
            # 1. Hook Intelligence - Analyze opening moments
            if AISystemType.HOOK_INTELLIGENCE in self.ai_systems:
                try:
                    hook_engine = self.ai_systems[AISystemType.HOOK_INTELLIGENCE]
                    hook_analysis = await hook_engine.analyze_hook_potential(
                        video_path,
                        transcript=request.metadata.get('transcript')
                    )
                    results['hook_analysis'] = {
                        'detections': hook_analysis,
                        'recommendations': hook_engine.generate_hook_recommendations(hook_analysis)
                    }
                    logger.info(f"✅ Hook analysis completed: {len(hook_analysis)} hooks detected")
                except Exception as e:
                    logger.error(f"❌ Hook Intelligence processing failed: {e}")
                    results['hook_analysis'] = {'error': str(e)}
            
            # 2. Highlight Detection - Find viral moments
            if AISystemType.HIGHLIGHT_DETECTION in self.ai_systems:
                try:
                    highlight_engine = self.ai_systems[AISystemType.HIGHLIGHT_DETECTION]
                    highlights = await highlight_engine.detect_highlights(video_path)
                    results['highlights'] = {
                        'detections': highlights,
                        'summary': highlight_engine.get_highlight_summary(highlights)
                    }
                    logger.info(f"✅ Highlight detection completed: {len(highlights)} highlights found")
                except Exception as e:
                    logger.error(f"❌ Highlight Detection processing failed: {e}")
                    results['highlights'] = {'error': str(e)}
            
            # 3. Subtitle Intelligence - Generate optimized subtitles
            if AISystemType.SUBTITLE_INTELLIGENCE in self.ai_systems:
                try:
                    subtitle_engine = self.ai_systems[AISystemType.SUBTITLE_INTELLIGENCE]
                    subtitles = await subtitle_engine.generate_subtitles(video_path)
                    results['subtitles'] = {
                        'segments': subtitles,
                        'analytics': subtitle_engine.get_subtitle_analytics(subtitles),
                        'srt_export': subtitle_engine.export_subtitles(subtitles, format='srt'),
                        'vtt_export': subtitle_engine.export_subtitles(subtitles, format='vtt')
                    }
                    logger.info(f"✅ Subtitle generation completed: {len(subtitles)} segments")
                except Exception as e:
                    logger.error(f"❌ Subtitle Intelligence processing failed: {e}")
                    results['subtitles'] = {'error': str(e)}
            
            # 4. Transition Intelligence - Analyze transitions
            if AISystemType.TRANSITION_INTELLIGENCE in self.ai_systems:
                try:
                    transition_engine = self.ai_systems[AISystemType.TRANSITION_INTELLIGENCE]
                    transitions = await transition_engine.analyze_transitions(video_path)
                    results['transitions'] = {
                        'analyses': transitions,
                        'recommendations': transition_engine.generate_optimization_recommendations(transitions)
                    }
                    logger.info(f"✅ Transition analysis completed: {len(transitions)} transitions analyzed")
                except Exception as e:
                    logger.error(f"❌ Transition Intelligence processing failed: {e}")
                    results['transitions'] = {'error': str(e)}
            
            # 5. Monetization Intelligence - Identify opportunities
            if AISystemType.MONETIZATION_INTELLIGENCE in self.ai_systems:
                try:
                    monetization_engine = self.ai_systems[AISystemType.MONETIZATION_INTELLIGENCE]
                    opportunities = await monetization_engine.analyze_monetization_opportunities(
                        video_path,
                        transcript=request.metadata.get('transcript'),
                        engagement_data=request.metadata.get('engagement_data'),
                        audience_data=request.metadata.get('audience_data')
                    )
                    results['monetization'] = {
                        'opportunities': opportunities,
                        'strategy': monetization_engine.generate_monetization_strategy(opportunities)
                    }
                    logger.info(f"✅ Monetization analysis completed: {len(opportunities)} opportunities found")
                except Exception as e:
                    logger.error(f"❌ Monetization Intelligence processing failed: {e}")
                    results['monetization'] = {'error': str(e)}
            
            # Generate combined viral optimization report
            results['viral_optimization_report'] = self._generate_viral_optimization_report(results)
            
            logger.info("🎯 Priority AI Systems processing completed successfully")
            return results
            
        except Exception as e:
            logger.error(f"❌ Priority AI Systems processing failed: {e}")
            return {'error': str(e), 'partial_results': results}
    
    def _generate_viral_optimization_report(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate comprehensive viral optimization report."""
        report = {
            'overall_viral_score': 0.0,
            'key_strengths': [],
            'improvement_areas': [],
            'quick_wins': [],
            'strategic_recommendations': [],
            'monetization_readiness': 0.0,
            'content_optimization_priority': []
        }
        
        try:
            # Analyze hook strength
            if 'hook_analysis' in results and 'detections' in results['hook_analysis']:
                hook_detections = results['hook_analysis']['detections']
                if hook_detections:
                    avg_hook_score = sum(h.retention_potential for h in hook_detections) / len(hook_detections)
                    report['overall_viral_score'] += avg_hook_score * 0.25  # 25% weight
                    
                    if avg_hook_score > 0.7:
                        report['key_strengths'].append("Strong hook detection with high retention potential")
                    else:
                        report['improvement_areas'].append("Hook optimization needed for better retention")
                        report['quick_wins'].append("Implement hook recommendations for opening moments")
            
            # Analyze highlight potential
            if 'highlights' in results and 'detections' in results['highlights']:
                highlights = results['highlights']['detections']
                if highlights:
                    avg_viral_score = sum(h.viral_potential for h in highlights) / len(highlights)
                    report['overall_viral_score'] += avg_viral_score * 0.25  # 25% weight
                    
                    if avg_viral_score > 0.6:
                        report['key_strengths'].append("High viral moment potential detected")
                    else:
                        report['improvement_areas'].append("Limited viral moments identified")
                        report['content_optimization_priority'].append("Create more engaging peak moments")
            
            # Analyze subtitle optimization
            if 'subtitles' in results and 'analytics' in results['subtitles']:
                subtitle_analytics = results['subtitles']['analytics']
                if 'avg_viral_score' in subtitle_analytics:
                    viral_score = subtitle_analytics['avg_viral_score']
                    report['overall_viral_score'] += viral_score * 0.2  # 20% weight
                    
                    if viral_score > 0.6:
                        report['key_strengths'].append("Subtitles optimized for viral engagement")
                    else:
                        report['quick_wins'].append("Enhance subtitle viral optimization")
            
            # Analyze transition quality
            if 'transitions' in results and 'analyses' in results['transitions']:
                transitions = results['transitions']['analyses']
                if transitions:
                    avg_quality = sum(t.quality_score for t in transitions) / len(transitions)
                    report['overall_viral_score'] += avg_quality * 0.15  # 15% weight
                    
                    if avg_quality > 0.7:
                        report['key_strengths'].append("Smooth transitions maintaining engagement")
                    else:
                        report['improvement_areas'].append("Transition optimization needed")
                        report['content_optimization_priority'].append("Improve video flow and transitions")
            
            # Analyze monetization readiness
            if 'monetization' in results and 'opportunities' in results['monetization']:
                opportunities = results['monetization']['opportunities']
                if opportunities:
                    avg_revenue_potential = sum(o.revenue_potential for o in opportunities) / len(opportunities)
                    report['monetization_readiness'] = avg_revenue_potential
                    report['overall_viral_score'] += avg_revenue_potential * 0.15  # 15% weight
                    
                    if avg_revenue_potential > 0.7:
                        report['key_strengths'].append("High monetization potential identified")
                    else:
                        report['strategic_recommendations'].append("Develop monetization strategy")
                    
                    # Add quick monetization wins
                    quick_opportunities = [o for o in opportunities if o.implementation_difficulty < 0.4]
                    if quick_opportunities:
                        report['quick_wins'].extend([
                            f"Implement {o.opportunity_type.value}" for o in quick_opportunities[:3]
                        ])
            
            # Generate strategic recommendations
            if report['overall_viral_score'] < 0.5:
                report['strategic_recommendations'].extend([
                    "Focus on content fundamentals before viral optimization",
                    "Improve hook and opening moments",
                    "Enhance highlight moments throughout content"
                ])
            elif report['overall_viral_score'] < 0.7:
                report['strategic_recommendations'].extend([
                    "Fine-tune existing strengths",
                    "Implement quick optimization wins",
                    "Develop monetization strategies"
                ])
            else:
                report['strategic_recommendations'].extend([
                    "Content is optimized for viral success",
                    "Focus on scaling and monetization",
                    "Maintain quality while increasing output"
                ])
            
            # Normalize overall score
            report['overall_viral_score'] = min(1.0, report['overall_viral_score'])
            
        except Exception as e:
            logger.error(f"Error generating viral optimization report: {e}")
            report['error'] = str(e)
        
        return report


# Integration method to add these methods to AIOrchestrationEngine
def integrate_priority_systems(orchestration_engine):
    """Integrate priority AI systems methods into the orchestration engine."""
    integration = PriorityAISystemsIntegration()
    
    # Add methods to the orchestration engine
    orchestration_engine._init_highlight_detection_system = integration._init_highlight_detection_system.__get__(orchestration_engine)
    orchestration_engine._init_subtitle_intelligence_system = integration._init_subtitle_intelligence_system.__get__(orchestration_engine)
    orchestration_engine._init_hook_intelligence_system = integration._init_hook_intelligence_system.__get__(orchestration_engine)
    orchestration_engine._init_transition_intelligence_system = integration._init_transition_intelligence_system.__get__(orchestration_engine)
    orchestration_engine._init_monetization_intelligence_system = integration._init_monetization_intelligence_system.__get__(orchestration_engine)
    orchestration_engine.process_with_priority_systems = integration.process_with_priority_systems.__get__(orchestration_engine)
    orchestration_engine._generate_viral_optimization_report = integration._generate_viral_optimization_report.__get__(orchestration_engine)
    
    logger.info("✅ Priority AI Systems integration completed")


# Export the integration function
__all__ = ['integrate_priority_systems', 'PriorityAISystemsIntegration']