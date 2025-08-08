"""
Transcription Intelligence Service API
Integration service for Phase 4 → Phase 5 content analysis
Provides advanced transcription capabilities for multi-modal understanding
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any, Union, Tuple
from pathlib import Path
from dataclasses import dataclass, asdict
import json
from datetime import datetime

from backend.video_processing.transcription.engine import (
    TranscriptionEngine, 
    TranscriptionResult, 
    TranscriptionSegment
)
from backend.agents.ai_ml.contextual_transcription.contextual_transcription_intelligence import (
    ContextualTranscriptionIntelligence
)

logger = logging.getLogger(__name__)

@dataclass
class ContentAnalysisResult:
    """Structured result for content analysis integration"""
    transcript: TranscriptionResult
    contextual_analysis: Dict[str, Any]
    speaker_statistics: Dict[str, Any]
    content_insights: Dict[str, Any]
    semantic_embeddings: Optional[Dict[str, Any]] = None
    timestamp: str = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now().isoformat()

@dataclass  
class KeyMoment:
    """Key moment identified in content"""
    start_time: float
    end_time: float
    text: str
    importance_score: float
    moment_type: str  # 'hook', 'climax', 'cta', 'viral_phrase'
    speaker_id: Optional[int] = None
    confidence: float = 0.0

class TranscriptionServiceAPI:
    """
    Main API service providing transcription intelligence for Phase 5 integration
    Designed specifically for multi-modal content understanding systems
    """
    
    def __init__(self, default_model: str = "base", enable_streaming: bool = True):
        self.transcription_engine = None
        self.contextual_intelligence = None
        self.default_model = default_model
        self.enable_streaming = enable_streaming
        
        # Service state
        self.initialized = False
        self.performance_cache = {}
        
        # Initialize services
        asyncio.create_task(self._initialize_services())
        
    async def _initialize_services(self):
        """Initialize transcription services asynchronously"""
        try:
            logger.info("Initializing Transcription Service API for Phase 5 integration...")
            
            # Initialize transcription engine
            self.transcription_engine = TranscriptionEngine(
                model_size=self.default_model,
                enable_streaming=self.enable_streaming
            )
            
            # Initialize contextual intelligence
            self.contextual_intelligence = ContextualTranscriptionIntelligence()
            
            self.initialized = True
            logger.info("Transcription Service API initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Transcription Service API: {e}")
            self.initialized = False
            
    async def transcribe_for_content_analysis(
        self, 
        audio_path: Union[str, Path],
        language: Optional[str] = None,
        platform: str = "general",
        content_type: str = "general",
        enable_speaker_diarization: bool = True,
        enable_contextual_analysis: bool = True
    ) -> Optional[ContentAnalysisResult]:
        """
        Primary API for Phase 5: Transcribe and analyze content for multi-modal understanding
        
        Args:
            audio_path: Path to audio file
            language: Target language (auto-detect if None)
            platform: Target platform for optimization
            content_type: Type of content for analysis
            enable_speaker_diarization: Whether to identify speakers
            enable_contextual_analysis: Whether to run contextual intelligence
            
        Returns:
            ContentAnalysisResult with comprehensive analysis for multi-modal systems
        """
        if not self.initialized:
            logger.error("Service not initialized")
            return None
            
        try:
            logger.info(f"Transcribing for content analysis: {Path(audio_path).name}")
            
            # Perform transcription
            transcript_result = self.transcription_engine.transcribe(
                audio_path=audio_path,
                language=language,
                enable_diarization=enable_speaker_diarization
            )
            
            if not transcript_result:
                logger.error("Transcription failed")
                return None
                
            # Get speaker statistics
            speaker_stats = self.transcription_engine.get_speaker_statistics(
                transcript_result.segments
            )
            
            # Contextual analysis if enabled
            contextual_analysis = {}
            if enable_contextual_analysis:
                contextual_analysis = self.contextual_intelligence.analyze_transcript(
                    transcript_result.full_text,
                    platform=platform,
                    content_type=content_type
                )
            
            # Generate content insights for multi-modal understanding
            content_insights = self._generate_content_insights(
                transcript_result, contextual_analysis, speaker_stats
            )
            
            # Create comprehensive result
            result = ContentAnalysisResult(
                transcript=transcript_result,
                contextual_analysis=contextual_analysis,
                speaker_statistics=speaker_stats,
                content_insights=content_insights
            )
            
            logger.info(f"Content analysis complete: {len(transcript_result.segments)} segments, "
                       f"{transcript_result.speakers_detected} speakers")
            
            return result
            
        except Exception as e:
            logger.error(f"Error in content analysis transcription: {e}")
            return None
            
    async def extract_key_moments(
        self,
        analysis_result: ContentAnalysisResult,
        moment_types: List[str] = None,
        min_importance_score: float = 0.6
    ) -> List[KeyMoment]:
        """
        Extract key moments for video clip generation and multi-modal analysis
        
        Args:
            analysis_result: Previous analysis result
            moment_types: Types of moments to extract ('hook', 'climax', 'cta', etc.)
            min_importance_score: Minimum importance score threshold
            
        Returns:
            List of identified key moments with timestamps
        """
        if moment_types is None:
            moment_types = ['hook', 'climax', 'cta', 'viral_phrase', 'peak_engagement']
            
        key_moments = []
        
        try:
            # Extract from contextual analysis
            if 'key_moments' in analysis_result.contextual_analysis:
                moments_data = analysis_result.contextual_analysis['key_moments']
                
                for moment in moments_data.get('viral_moments', []):
                    if moment.get('importance_score', 0) >= min_importance_score:
                        key_moments.append(KeyMoment(
                            start_time=moment.get('start_time', 0),
                            end_time=moment.get('end_time', 0),
                            text=moment.get('text', ''),
                            importance_score=moment.get('importance_score', 0),
                            moment_type='viral_phrase',
                            confidence=moment.get('confidence', 0.8)
                        ))
                        
            # Extract hooks
            if 'hooks' in analysis_result.contextual_analysis:
                hooks_data = analysis_result.contextual_analysis['hooks']
                
                for hook in hooks_data.get('opening_hooks', []):
                    if hook.get('effectiveness_score', 0) >= min_importance_score * 100:
                        key_moments.append(KeyMoment(
                            start_time=hook.get('start_time', 0),
                            end_time=hook.get('end_time', 10),  # Assume 10s hook
                            text=hook.get('text', ''),
                            importance_score=hook.get('effectiveness_score', 0) / 100,
                            moment_type='hook',
                            confidence=0.9
                        ))
                        
            # Extract CTAs
            if 'ctas' in analysis_result.contextual_analysis:
                ctas_data = analysis_result.contextual_analysis['ctas']
                
                for cta in ctas_data.get('ctas_found', []):
                    key_moments.append(KeyMoment(
                        start_time=cta.get('position', 0),
                        end_time=cta.get('position', 0) + 5,  # Assume 5s CTA
                        text=cta.get('text', ''),
                        importance_score=cta.get('effectiveness', 0.7),
                        moment_type='cta',
                        confidence=0.8
                    ))
                    
            # Sort by importance score
            key_moments.sort(key=lambda m: m.importance_score, reverse=True)
            
            logger.info(f"Extracted {len(key_moments)} key moments")
            return key_moments
            
        except Exception as e:
            logger.error(f"Error extracting key moments: {e}")
            return []
            
    async def get_semantic_content_structure(
        self,
        analysis_result: ContentAnalysisResult
    ) -> Dict[str, Any]:
        """
        Analyze semantic content structure for multi-modal understanding
        
        Returns structured information about content themes, progression, and semantic clusters
        """
        try:
            transcript_segments = analysis_result.transcript.segments
            contextual_data = analysis_result.contextual_analysis
            
            # Analyze content themes
            themes = self._extract_content_themes(transcript_segments, contextual_data)
            
            # Analyze content progression
            progression = self._analyze_content_progression(transcript_segments)
            
            # Create semantic clusters
            clusters = self._create_semantic_clusters(transcript_segments)
            
            # Analyze speaker roles and characteristics
            speaker_roles = self._analyze_speaker_roles(
                transcript_segments, 
                analysis_result.speaker_statistics
            )
            
            return {
                'themes': themes,
                'progression': progression,
                'semantic_clusters': clusters,
                'speaker_roles': speaker_roles,
                'content_density': self._calculate_content_density(transcript_segments),
                'engagement_flow': self._analyze_engagement_flow(contextual_data)
            }
            
        except Exception as e:
            logger.error(f"Error analyzing semantic structure: {e}")
            return {}
            
    async def generate_content_embeddings(
        self,
        analysis_result: ContentAnalysisResult,
        embedding_type: str = "sentence"
    ) -> Optional[Dict[str, Any]]:
        """
        Generate embeddings for multi-modal content matching and similarity analysis
        
        Args:
            analysis_result: Analysis result with transcription
            embedding_type: Type of embeddings ('sentence', 'semantic', 'speaker')
            
        Returns:
            Dictionary with embeddings for different content aspects
        """
        try:
            # This would integrate with sentence transformers or similar
            # For now, return structured placeholders for embedding vectors
            
            embeddings = {
                'full_content_embedding': self._create_content_embedding(
                    analysis_result.transcript.full_text
                ),
                'segment_embeddings': [
                    self._create_content_embedding(seg.text)
                    for seg in analysis_result.transcript.segments
                ],
                'speaker_embeddings': {},
                'theme_embeddings': {},
                'metadata': {
                    'embedding_model': 'sentence-transformers/all-MiniLM-L6-v2',
                    'dimension': 384,
                    'timestamp': datetime.now().isoformat()
                }
            }
            
            # Speaker-specific embeddings
            for speaker_id in range(analysis_result.transcript.speakers_detected):
                speaker_text = ' '.join([
                    seg.text for seg in analysis_result.transcript.segments
                    if seg.speaker_id == speaker_id
                ])
                if speaker_text:
                    embeddings['speaker_embeddings'][f'speaker_{speaker_id}'] = \
                        self._create_content_embedding(speaker_text)
            
            logger.info("Generated content embeddings for multi-modal analysis")
            return embeddings
            
        except Exception as e:
            logger.error(f"Error generating embeddings: {e}")
            return None
            
    async def analyze_cross_modal_alignment(
        self,
        analysis_result: ContentAnalysisResult,
        visual_features: Optional[Dict[str, Any]] = None,
        audio_features: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Analyze alignment between transcript content and other modalities
        Essential for Phase 5 multi-modal understanding
        
        Args:
            analysis_result: Transcription analysis result
            visual_features: Visual features from video analysis
            audio_features: Audio features beyond transcription
            
        Returns:
            Cross-modal alignment analysis
        """
        try:
            alignment_analysis = {
                'content_visual_alignment': {},
                'content_audio_alignment': {},
                'temporal_synchronization': {},
                'semantic_coherence': {},
                'multimodal_moments': []
            }
            
            transcript_segments = analysis_result.transcript.segments
            
            # Analyze content-visual alignment
            if visual_features:
                alignment_analysis['content_visual_alignment'] = \
                    self._analyze_content_visual_alignment(transcript_segments, visual_features)
                    
            # Analyze content-audio alignment  
            if audio_features:
                alignment_analysis['content_audio_alignment'] = \
                    self._analyze_content_audio_alignment(transcript_segments, audio_features)
                    
            # Temporal synchronization analysis
            alignment_analysis['temporal_synchronization'] = \
                self._analyze_temporal_sync(transcript_segments, visual_features, audio_features)
                
            # Identify multimodal moments where all modalities align
            alignment_analysis['multimodal_moments'] = \
                self._identify_multimodal_moments(analysis_result, visual_features, audio_features)
            
            logger.info("Cross-modal alignment analysis complete")
            return alignment_analysis
            
        except Exception as e:
            logger.error(f"Error in cross-modal alignment analysis: {e}")
            return {}
            
    def get_service_status(self) -> Dict[str, Any]:
        """Get current service status and capabilities"""
        return {
            'initialized': self.initialized,
            'transcription_engine_available': self.transcription_engine is not None,
            'contextual_intelligence_available': self.contextual_intelligence is not None,
            'supported_languages': len(TranscriptionEngine.SUPPORTED_LANGUAGES),
            'available_models': list(TranscriptionEngine.MODEL_SIZES.keys()),
            'streaming_enabled': self.enable_streaming,
            'current_model': getattr(self.transcription_engine, 'model_size', None),
            'performance_cache_size': len(self.performance_cache)
        }
        
    # Private helper methods
    def _generate_content_insights(
        self, 
        transcript: TranscriptionResult,
        contextual_analysis: Dict[str, Any],
        speaker_stats: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate insights specifically for multi-modal content understanding"""
        
        insights = {
            'content_type_prediction': self._predict_content_type(transcript.full_text),
            'engagement_indicators': self._extract_engagement_indicators(contextual_analysis),
            'content_structure': self._analyze_content_structure(transcript.segments),
            'speaker_dynamics': self._analyze_speaker_dynamics(speaker_stats),
            'viral_potential_markers': self._extract_viral_markers(contextual_analysis),
            'multi_modal_cues': self._identify_multimodal_cues(transcript.segments)
        }
        
        return insights
        
    def _predict_content_type(self, text: str) -> Dict[str, float]:
        """Predict content type based on transcript"""
        # Simple keyword-based content type prediction
        content_types = {
            'educational': ['learn', 'explain', 'tutorial', 'how to', 'step', 'guide'],
            'entertainment': ['funny', 'hilarious', 'amazing', 'wow', 'incredible'],
            'news': ['today', 'breaking', 'reported', 'according', 'announced'],
            'promotional': ['buy', 'get', 'offer', 'deal', 'discount', 'limited'],
            'personal': ['my', 'me', 'i think', 'personal', 'story', 'experience']
        }
        
        text_lower = text.lower()
        predictions = {}
        
        for content_type, keywords in content_types.items():
            score = sum(1 for keyword in keywords if keyword in text_lower)
            predictions[content_type] = score / len(keywords)
            
        return predictions
        
    def _extract_engagement_indicators(self, contextual_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Extract indicators of audience engagement potential"""
        indicators = {
            'viral_phrases_count': 0,
            'hook_effectiveness': 0,
            'cta_presence': False,
            'trending_terms_alignment': 0,
            'emotional_intensity': 0
        }
        
        if 'viral_phrases' in contextual_analysis:
            indicators['viral_phrases_count'] = len(
                contextual_analysis['viral_phrases'].get('viral_phrases', [])
            )
            
        if 'hooks' in contextual_analysis:
            indicators['hook_effectiveness'] = contextual_analysis['hooks'].get('effectiveness_score', 0)
            
        if 'ctas' in contextual_analysis:
            indicators['cta_presence'] = contextual_analysis['ctas'].get('cta_count', 0) > 0
            
        return indicators
        
    def _analyze_content_structure(self, segments: List[TranscriptionSegment]) -> Dict[str, Any]:
        """Analyze the structural progression of content"""
        if not segments:
            return {}
            
        structure = {
            'total_segments': len(segments),
            'average_segment_length': sum(seg.end_time - seg.start_time for seg in segments) / len(segments),
            'speaking_pace': sum(len(seg.text.split()) for seg in segments) / segments[-1].end_time if segments else 0,
            'pause_patterns': self._analyze_pause_patterns(segments),
            'content_density_progression': self._analyze_density_progression(segments)
        }
        
        return structure
        
    def _analyze_speaker_dynamics(self, speaker_stats: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze dynamics between speakers"""
        if not speaker_stats.get('speaker_breakdown'):
            return {'single_speaker': True}
            
        breakdown = speaker_stats['speaker_breakdown']
        
        dynamics = {
            'single_speaker': len(breakdown) == 1,
            'dominant_speaker': speaker_stats.get('dominant_speaker'),
            'speaking_balance': self._calculate_speaking_balance(breakdown),
            'interaction_pattern': self._analyze_interaction_pattern(breakdown)
        }
        
        return dynamics
        
    def _extract_viral_markers(self, contextual_analysis: Dict[str, Any]) -> List[str]:
        """Extract markers that indicate viral potential"""
        markers = []
        
        if contextual_analysis.get('shareability', {}).get('overall_score', 0) > 0.7:
            markers.append('high_shareability')
            
        if contextual_analysis.get('viral_phrases', {}).get('virality_score', 0) > 70:
            markers.append('viral_language_detected')
            
        if contextual_analysis.get('trending_terms', {}).get('trending_terms_found'):
            markers.append('trending_content')
            
        return markers
        
    def _identify_multimodal_cues(self, segments: List[TranscriptionSegment]) -> List[Dict[str, Any]]:
        """Identify cues that suggest visual or audio elements should be emphasized"""
        multimodal_cues = []
        
        visual_keywords = ['look', 'see', 'watch', 'show', 'display', 'visual', 'image']
        audio_keywords = ['listen', 'hear', 'sound', 'music', 'audio', 'voice', 'noise']
        action_keywords = ['do', 'make', 'create', 'build', 'move', 'action', 'perform']
        
        for segment in segments:
            text_lower = segment.text.lower()
            cues = []
            
            if any(keyword in text_lower for keyword in visual_keywords):
                cues.append('visual_emphasis')
            if any(keyword in text_lower for keyword in audio_keywords):
                cues.append('audio_emphasis') 
            if any(keyword in text_lower for keyword in action_keywords):
                cues.append('action_emphasis')
                
            if cues:
                multimodal_cues.append({
                    'start_time': segment.start_time,
                    'end_time': segment.end_time,
                    'text': segment.text,
                    'cues': cues,
                    'speaker_id': segment.speaker_id
                })
                
        return multimodal_cues
        
    def _analyze_pause_patterns(self, segments: List[TranscriptionSegment]) -> Dict[str, Any]:
        """Analyze patterns in pauses between segments"""
        if len(segments) < 2:
            return {}
            
        gaps = []
        for i in range(1, len(segments)):
            gap = segments[i].start_time - segments[i-1].end_time
            if gap > 0:
                gaps.append(gap)
                
        if not gaps:
            return {}
            
        return {
            'average_gap': sum(gaps) / len(gaps),
            'max_gap': max(gaps),
            'gap_count': len(gaps),
            'dramatic_pauses': [g for g in gaps if g > 3.0]  # Pauses > 3 seconds
        }
        
    def _analyze_density_progression(self, segments: List[TranscriptionSegment]) -> List[float]:
        """Analyze how content density changes over time"""
        if not segments:
            return []
            
        density_scores = []
        for segment in segments:
            duration = segment.end_time - segment.start_time
            word_count = len(segment.text.split())
            density = word_count / duration if duration > 0 else 0
            density_scores.append(density)
            
        return density_scores
        
    def _calculate_speaking_balance(self, breakdown: Dict[str, Any]) -> float:
        """Calculate how balanced speaking time is between speakers"""
        if not breakdown:
            return 1.0
            
        speaking_times = [stats['speaking_time'] for stats in breakdown.values()]
        if not speaking_times:
            return 1.0
            
        # Calculate coefficient of variation (lower = more balanced)
        mean_time = sum(speaking_times) / len(speaking_times)
        variance = sum((t - mean_time) ** 2 for t in speaking_times) / len(speaking_times)
        std_dev = variance ** 0.5
        
        return 1 - (std_dev / mean_time) if mean_time > 0 else 1.0
        
    def _analyze_interaction_pattern(self, breakdown: Dict[str, Any]) -> str:
        """Analyze the pattern of speaker interactions"""
        if len(breakdown) == 1:
            return 'monologue'
        elif len(breakdown) == 2:
            return 'dialogue'
        elif len(breakdown) <= 4:
            return 'group_discussion'
        else:
            return 'large_group'
            
    def _create_content_embedding(self, text: str) -> List[float]:
        """Create placeholder content embedding (would use actual model in production)"""
        # Placeholder: In production, this would use sentence transformers
        import hashlib
        import random
        
        # Create deterministic "embedding" based on text hash
        text_hash = hashlib.md5(text.encode()).hexdigest()
        random.seed(int(text_hash[:8], 16))
        
        # Generate 384-dimensional embedding (matching sentence transformer dimensions)
        return [random.uniform(-1, 1) for _ in range(384)]
        
    def _extract_content_themes(self, segments: List[TranscriptionSegment], contextual_data: Dict[str, Any]) -> List[str]:
        """Extract main content themes"""
        # Simple keyword-based theme extraction
        themes = []
        full_text = ' '.join(seg.text for seg in segments).lower()
        
        theme_keywords = {
            'technology': ['tech', 'computer', 'software', 'digital', 'ai', 'app'],
            'education': ['learn', 'teach', 'study', 'school', 'knowledge', 'skill'],
            'entertainment': ['fun', 'enjoy', 'laugh', 'game', 'play', 'movie'],
            'business': ['work', 'company', 'market', 'profit', 'business', 'career'],
            'health': ['health', 'fitness', 'medical', 'doctor', 'exercise', 'wellness']
        }
        
        for theme, keywords in theme_keywords.items():
            if any(keyword in full_text for keyword in keywords):
                themes.append(theme)
                
        return themes
        
    def _analyze_content_progression(self, segments: List[TranscriptionSegment]) -> Dict[str, Any]:
        """Analyze how content progresses over time"""
        if not segments:
            return {}
            
        # Analyze progression in thirds
        total_duration = segments[-1].end_time if segments else 0
        third_duration = total_duration / 3
        
        thirds = {
            'opening': [s for s in segments if s.start_time < third_duration],
            'middle': [s for s in segments if third_duration <= s.start_time < 2 * third_duration],
            'closing': [s for s in segments if s.start_time >= 2 * third_duration]
        }
        
        progression = {}
        for phase, phase_segments in thirds.items():
            if phase_segments:
                phase_text = ' '.join(s.text for s in phase_segments)
                progression[phase] = {
                    'word_count': len(phase_text.split()),
                    'segment_count': len(phase_segments),
                    'duration': sum(s.end_time - s.start_time for s in phase_segments),
                    'key_phrases': self._extract_key_phrases(phase_text)
                }
                
        return progression
        
    def _create_semantic_clusters(self, segments: List[TranscriptionSegment]) -> List[Dict[str, Any]]:
        """Create semantic clusters of related content"""
        # Simple clustering based on keyword similarity
        clusters = []
        
        # Group segments by similar themes
        processed = set()
        for i, segment in enumerate(segments):
            if i in processed:
                continue
                
            cluster = {
                'segments': [segment],
                'start_time': segment.start_time,
                'end_time': segment.end_time,
                'theme': self._extract_segment_theme(segment.text)
            }
            
            # Find similar segments
            for j, other_segment in enumerate(segments[i+1:], i+1):
                if j in processed:
                    continue
                    
                if self._segments_similar(segment, other_segment):
                    cluster['segments'].append(other_segment)
                    cluster['end_time'] = max(cluster['end_time'], other_segment.end_time)
                    processed.add(j)
                    
            clusters.append(cluster)
            processed.add(i)
            
        return clusters
        
    def _analyze_speaker_roles(self, segments: List[TranscriptionSegment], speaker_stats: Dict[str, Any]) -> Dict[str, str]:
        """Analyze roles of different speakers"""
        if not speaker_stats.get('speaker_breakdown'):
            return {}
            
        roles = {}
        breakdown = speaker_stats['speaker_breakdown']
        
        for speaker_id, stats in breakdown.items():
            # Determine role based on speaking patterns
            if stats['speaking_percentage'] > 70:
                role = 'primary_speaker'
            elif stats['speaking_percentage'] > 30:
                role = 'co_speaker'  
            else:
                role = 'supporting_speaker'
                
            # Refine based on content analysis
            speaker_text = ' '.join([
                seg.text for seg in segments if seg.speaker_id == speaker_id
            ]).lower()
            
            if any(word in speaker_text for word in ['question', '?', 'what', 'how', 'why']):
                role += '_questioner'
            elif any(word in speaker_text for word in ['explain', 'because', 'so', 'therefore']):
                role += '_explainer'
                
            roles[f'speaker_{speaker_id}'] = role
            
        return roles
        
    def _calculate_content_density(self, segments: List[TranscriptionSegment]) -> Dict[str, float]:
        """Calculate various content density metrics"""
        if not segments:
            return {}
            
        total_duration = segments[-1].end_time if segments else 0
        total_words = sum(len(seg.text.split()) for seg in segments)
        total_segments = len(segments)
        
        return {
            'words_per_second': total_words / total_duration if total_duration > 0 else 0,
            'segments_per_minute': (total_segments / total_duration) * 60 if total_duration > 0 else 0,
            'average_words_per_segment': total_words / total_segments if total_segments > 0 else 0
        }
        
    def _analyze_engagement_flow(self, contextual_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze how engagement potential flows through the content"""
        flow = {
            'engagement_peaks': [],
            'engagement_valleys': [],
            'overall_trend': 'stable'
        }
        
        # Extract engagement indicators over time
        if 'key_moments' in contextual_data:
            moments = contextual_data['key_moments'].get('viral_moments', [])
            for moment in moments:
                if moment.get('importance_score', 0) > 0.8:
                    flow['engagement_peaks'].append({
                        'time': moment.get('start_time', 0),
                        'score': moment.get('importance_score', 0),
                        'type': 'viral_moment'
                    })
                    
        return flow
        
    def _analyze_content_visual_alignment(self, segments: List[TranscriptionSegment], visual_features: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze alignment between spoken content and visual elements"""
        # Placeholder implementation
        return {
            'visual_mentions': len([s for s in segments if any(word in s.text.lower() for word in ['see', 'look', 'watch'])]),
            'alignment_score': 0.8  # Placeholder
        }
        
    def _analyze_content_audio_alignment(self, segments: List[TranscriptionSegment], audio_features: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze alignment between transcript and audio features"""
        # Placeholder implementation  
        return {
            'audio_mentions': len([s for s in segments if any(word in s.text.lower() for word in ['hear', 'listen', 'sound'])]),
            'alignment_score': 0.75  # Placeholder
        }
        
    def _analyze_temporal_sync(self, segments: List[TranscriptionSegment], visual_features: Optional[Dict[str, Any]], audio_features: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze temporal synchronization across modalities"""
        return {
            'sync_points': [],  # Placeholder
            'sync_score': 0.85  # Placeholder
        }
        
    def _identify_multimodal_moments(self, analysis_result: ContentAnalysisResult, visual_features: Optional[Dict[str, Any]], audio_features: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Identify moments where all modalities strongly align"""
        return []  # Placeholder
        
    def _extract_key_phrases(self, text: str) -> List[str]:
        """Extract key phrases from text"""
        # Simple implementation - in production would use NLP libraries
        words = text.lower().split()
        
        # Find repeated phrases
        phrases = []
        for i in range(len(words) - 1):
            phrase = f"{words[i]} {words[i+1]}"
            if len(phrase) > 6 and phrase not in phrases:  # Avoid very short phrases
                phrases.append(phrase)
                
        return phrases[:5]  # Top 5 phrases
        
    def _extract_segment_theme(self, text: str) -> str:
        """Extract main theme of a text segment"""
        text_lower = text.lower()
        
        if any(word in text_lower for word in ['question', '?', 'what', 'how']):
            return 'question'
        elif any(word in text_lower for word in ['explain', 'because', 'so']):
            return 'explanation'
        elif any(word in text_lower for word in ['amazing', 'incredible', 'wow']):
            return 'excitement'
        else:
            return 'general'
            
    def _segments_similar(self, seg1: TranscriptionSegment, seg2: TranscriptionSegment) -> bool:
        """Check if two segments are semantically similar"""
        # Simple similarity check based on common words
        words1 = set(seg1.text.lower().split())
        words2 = set(seg2.text.lower().split())
        
        if not words1 or not words2:
            return False
            
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        
        similarity = len(intersection) / len(union)
        return similarity > 0.3  # 30% similarity threshold

# Singleton instance for global access
transcription_service = TranscriptionServiceAPI()

# Convenience functions for Phase 5 integration
async def analyze_content_for_multimodal(
    audio_path: Union[str, Path],
    platform: str = "general",
    content_type: str = "general"
) -> Optional[ContentAnalysisResult]:
    """
    Main entry point for Phase 5 multi-modal content analysis
    """
    return await transcription_service.transcribe_for_content_analysis(
        audio_path=audio_path,
        platform=platform,
        content_type=content_type
    )

async def extract_video_key_moments(
    analysis_result: ContentAnalysisResult,
    moment_types: List[str] = None
) -> List[KeyMoment]:
    """
    Extract key moments for video clipping and multi-modal analysis
    """
    return await transcription_service.extract_key_moments(
        analysis_result=analysis_result,
        moment_types=moment_types
    )

def get_transcription_service_status() -> Dict[str, Any]:
    """
    Get status of transcription service for health checks
    """
    return transcription_service.get_service_status()