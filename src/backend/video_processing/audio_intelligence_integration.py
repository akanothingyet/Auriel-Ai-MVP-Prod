"""
Audio Intelligence Integration Module

Integrates the Audio Intelligence System with the existing video processing pipeline
for seamless audio analysis during video processing workflows.
"""

import os
import sys
import logging
import numpy as np
import librosa
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
import json

# Add the source directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../'))

try:
    from agents.ai_ml.audio_intelligence.intelligent_audio_system import (
        IntelligentAudioSystem, AudioIntelligenceConfig, AudioAnalysisResult
    )
    from agents.ai_ml.audio_intelligence.security.secure_audio_intelligence import (
        SecureAudioIntelligence
    )
    AUDIO_INTELLIGENCE_AVAILABLE = True
except ImportError as e:
    logging.warning(f"Audio Intelligence components not available: {e}")
    AUDIO_INTELLIGENCE_AVAILABLE = False

logger = logging.getLogger(__name__)

class AudioIntelligenceIntegration:
    """Integration layer for Audio Intelligence System with video processing"""
    
    def __init__(self, enable_security: bool = True, cache_results: bool = True):
        self.enable_security = enable_security
        self.cache_results = cache_results
        
        if AUDIO_INTELLIGENCE_AVAILABLE:
            # Initialize audio intelligence system
            config = AudioIntelligenceConfig(
                parallel_processing=True,
                cache_results=cache_results,
                multi_platform_analysis=True
            )
            self.audio_system = IntelligentAudioSystem(config)
            
            # Initialize security system if enabled
            if enable_security:
                self.secure_system = SecureAudioIntelligence()
            else:
                self.secure_system = None
            
            self.available = True
            logger.info("Audio Intelligence Integration initialized successfully")
        else:
            self.audio_system = None
            self.secure_system = None
            self.available = False
            logger.warning("Audio Intelligence Integration disabled - components not available")
    
    def is_available(self) -> bool:
        """Check if audio intelligence is available"""
        return self.available
    
    def extract_audio_from_video(self, video_path: str, 
                                sample_rate: int = 22050) -> Tuple[np.ndarray, int]:
        """Extract audio from video file"""
        try:
            # Use librosa to extract audio from video
            audio_data, sr = librosa.load(video_path, sr=sample_rate)
            logger.info(f"Extracted audio from {video_path}: {len(audio_data)/sr:.2f}s at {sr}Hz")
            return audio_data, sr
        except Exception as e:
            logger.error(f"Error extracting audio from video {video_path}: {e}")
            raise
    
    def analyze_video_audio(self, video_path: str, 
                          platform: str = 'tiktok',
                          client_id: str = None) -> Optional[Dict[str, Any]]:
        """
        Analyze audio from a video file
        
        Args:
            video_path: Path to video file
            platform: Target platform for optimization
            client_id: Client identifier for security tracking
            
        Returns:
            Dictionary containing audio analysis results or None if unavailable
        """
        if not self.available:
            logger.warning("Audio intelligence not available")
            return None
        
        try:
            # Extract audio from video
            audio_data, sample_rate = self.extract_audio_from_video(video_path)
            
            # Generate analysis ID
            video_name = os.path.basename(video_path)
            audio_id = f"{video_name}_{platform}_{int(datetime.now().timestamp())}"
            
            # Security validation if enabled
            if self.secure_system and client_id:
                security_result = self.secure_system.secure_audio_analysis(
                    audio_data=audio_data,
                    sample_rate=sample_rate,
                    client_id=client_id
                )
                
                if not security_result.get('success', False):
                    logger.warning(f"Security validation failed for {video_path}")
                    return {
                        'success': False,
                        'error': 'Security validation failed',
                        'details': security_result.get('error', 'Unknown security error')
                    }
                
                # Use sanitized data
                audio_data = security_result['sanitized_data']
            
            # Perform audio intelligence analysis
            analysis_result = self.audio_system.analyze_audio(
                audio_data=audio_data,
                sample_rate=sample_rate,
                platform=platform,
                audio_id=audio_id
            )
            
            # Convert to JSON-serializable format
            return self._format_analysis_result(analysis_result)
            
        except Exception as e:
            logger.error(f"Error analyzing audio for video {video_path}: {e}")
            return {
                'success': False,
                'error': 'Audio analysis failed',
                'details': str(e)
            }
    
    def analyze_audio_segment(self, audio_data: np.ndarray, 
                            sample_rate: int,
                            platform: str = 'tiktok',
                            segment_id: str = None) -> Optional[Dict[str, Any]]:
        """
        Analyze a specific audio segment
        
        Args:
            audio_data: Audio data as numpy array
            sample_rate: Sample rate of audio
            platform: Target platform for optimization
            segment_id: Identifier for the audio segment
            
        Returns:
            Dictionary containing audio analysis results or None if unavailable
        """
        if not self.available:
            return None
        
        try:
            segment_id = segment_id or f"segment_{int(datetime.now().timestamp())}"
            
            # Perform audio intelligence analysis
            analysis_result = self.audio_system.analyze_audio(
                audio_data=audio_data,
                sample_rate=sample_rate,
                platform=platform,
                audio_id=segment_id
            )
            
            return self._format_analysis_result(analysis_result)
            
        except Exception as e:
            logger.error(f"Error analyzing audio segment {segment_id}: {e}")
            return {
                'success': False,
                'error': 'Audio segment analysis failed',
                'details': str(e)
            }
    
    def get_platform_optimization_suggestions(self, video_path: str, 
                                            target_platforms: List[str] = None) -> Dict[str, Any]:
        """
        Get optimization suggestions for multiple platforms
        
        Args:
            video_path: Path to video file
            target_platforms: List of platforms to analyze (default: all)
            
        Returns:
            Dictionary with optimization suggestions per platform
        """
        if not self.available:
            return {'error': 'Audio intelligence not available'}
        
        target_platforms = target_platforms or ['tiktok', 'youtube', 'instagram']
        results = {}
        
        try:
            # Extract audio once
            audio_data, sample_rate = self.extract_audio_from_video(video_path)
            
            # Analyze for each platform
            for platform in target_platforms:
                try:
                    analysis = self.analyze_audio_segment(
                        audio_data=audio_data,
                        sample_rate=sample_rate,
                        platform=platform,
                        segment_id=f"{os.path.basename(video_path)}_{platform}"
                    )
                    
                    if analysis and analysis.get('success', False):
                        results[platform] = {
                            'compatibility_score': analysis['analysis']['platform_compatibility'].get(platform, 0),
                            'suggestions': analysis['analysis']['enhancement_suggestions'],
                            'optimizations': analysis['analysis']['optimizations']
                        }
                    else:
                        results[platform] = {'error': 'Analysis failed'}
                        
                except Exception as e:
                    logger.error(f"Error analyzing for platform {platform}: {e}")
                    results[platform] = {'error': str(e)}
            
            return {
                'success': True,
                'platforms': results,
                'best_platform': self._determine_best_platform(results),
                'overall_recommendations': self._generate_overall_recommendations(results)
            }
            
        except Exception as e:
            logger.error(f"Error getting platform optimizations for {video_path}: {e}")
            return {
                'success': False,
                'error': 'Platform optimization analysis failed',
                'details': str(e)
            }
    
    def _format_analysis_result(self, analysis_result: 'AudioAnalysisResult') -> Dict[str, Any]:
        """Convert AudioAnalysisResult to JSON-serializable format"""
        try:
            return {
                'success': True,
                'analysis': {
                    'audio_id': analysis_result.audio_id,
                    'platform': analysis_result.platform,
                    'overall_score': float(analysis_result.overall_score),
                    'viral_potential': float(analysis_result.viral_potential),
                    'engagement_prediction': float(analysis_result.engagement_prediction),
                    'audio_quality_score': float(analysis_result.audio_quality_score),
                    'processing_time': float(analysis_result.processing_time),
                    'confidence_level': float(analysis_result.confidence_level),
                    'audio_duration': float(analysis_result.audio_duration),
                    'sample_rate': int(analysis_result.sample_rate),
                    'analyzed_at': analysis_result.analyzed_at.isoformat(),
                    'enhancement_suggestions': analysis_result.enhancement_suggestions,
                    'platform_compatibility': {
                        k: float(v) for k, v in analysis_result.platform_compatibility.items()
                    },
                    'music_trends': [
                        {
                            'pattern_type': pattern.pattern_type,
                            'confidence': float(pattern.confidence),
                            'virality_score': float(pattern.virality_score),
                            'trend_lifecycle': pattern.trend_lifecycle,
                            'platform_preferences': {
                                k: float(v) for k, v in pattern.platform_preferences.items()
                            }
                        } for pattern in analysis_result.music_trends
                    ],
                    'voice_patterns': [
                        {
                            'pattern_type': pattern.pattern_type,
                            'confidence': float(pattern.confidence),
                            'engagement_score': float(pattern.engagement_score),
                            'platform_performance': {
                                k: float(v) for k, v in pattern.platform_performance.items()
                            }
                        } for pattern in analysis_result.voice_patterns
                    ],
                    'sound_effects': [
                        {
                            'effect_type': pattern.effect_type,
                            'confidence': float(pattern.confidence),
                            'impact_score': float(pattern.impact_score),
                            'viral_potential': float(pattern.viral_potential),
                            'timing_effectiveness': float(pattern.timing_effectiveness)
                        } for pattern in analysis_result.sound_effects
                    ],
                    'silence_patterns': [
                        {
                            'silence_type': pattern.silence_type,
                            'start_time': float(pattern.start_time),
                            'end_time': float(pattern.end_time),
                            'duration': float(pattern.duration),
                            'impact_score': float(pattern.impact_score),
                            'timing_effectiveness': float(pattern.timing_effectiveness)
                        } for pattern in analysis_result.silence_patterns
                    ],
                    'optimizations': [
                        {
                            'optimization_type': opt.optimization_type,
                            'current_value': float(opt.current_value),
                            'recommended_value': float(opt.recommended_value),
                            'impact_prediction': float(opt.impact_prediction),
                            'confidence': float(opt.confidence),
                            'reasoning': opt.reasoning,
                            'implementation_priority': opt.implementation_priority
                        } for opt in analysis_result.optimizations
                    ]
                }
            }
        except Exception as e:
            logger.error(f"Error formatting analysis result: {e}")
            return {
                'success': False,
                'error': 'Failed to format analysis result',
                'details': str(e)
            }
    
    def _determine_best_platform(self, platform_results: Dict[str, Any]) -> str:
        """Determine the best platform based on compatibility scores"""
        best_platform = None
        best_score = 0
        
        for platform, data in platform_results.items():
            if 'error' not in data:
                score = data.get('compatibility_score', 0)
                if score > best_score:
                    best_score = score
                    best_platform = platform
        
        return best_platform or 'tiktok'  # Default to TikTok
    
    def _generate_overall_recommendations(self, platform_results: Dict[str, Any]) -> List[str]:
        """Generate overall recommendations based on all platform analyses"""
        recommendations = []
        all_suggestions = []
        
        # Collect all suggestions
        for platform, data in platform_results.items():
            if 'error' not in data and 'suggestions' in data:
                all_suggestions.extend(data['suggestions'])
        
        # Find common suggestions
        suggestion_counts = {}
        for suggestion in all_suggestions:
            suggestion_counts[suggestion] = suggestion_counts.get(suggestion, 0) + 1
        
        # Add most common suggestions as overall recommendations
        for suggestion, count in sorted(suggestion_counts.items(), key=lambda x: x[1], reverse=True):
            if count > 1:  # Appeared for multiple platforms
                recommendations.append(f"Multi-platform: {suggestion}")
        
        # Add general recommendations if none found
        if not recommendations:
            recommendations = [
                "Ensure high audio quality across all platforms",
                "Consider platform-specific optimization",
                "Monitor engagement metrics for feedback"
            ]
        
        return recommendations[:5]  # Limit to top 5
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get performance metrics from the audio intelligence system"""
        if not self.available:
            return {'error': 'Audio intelligence not available'}
        
        try:
            return self.audio_system.get_performance_summary()
        except Exception as e:
            logger.error(f"Error getting performance metrics: {e}")
            return {'error': str(e)}
    
    def shutdown(self) -> None:
        """Shutdown the audio intelligence integration"""
        if self.available and self.audio_system:
            try:
                self.audio_system.shutdown()
                logger.info("Audio Intelligence Integration shutdown complete")
            except Exception as e:
                logger.error(f"Error during shutdown: {e}")

# Global instance for easy access
audio_intelligence = AudioIntelligenceIntegration()

def get_audio_intelligence() -> AudioIntelligenceIntegration:
    """Get the global audio intelligence integration instance"""
    return audio_intelligence

def analyze_video_audio(video_path: str, platform: str = 'tiktok') -> Optional[Dict[str, Any]]:
    """Convenience function for video audio analysis"""
    return audio_intelligence.analyze_video_audio(video_path, platform)

def get_platform_suggestions(video_path: str, platforms: List[str] = None) -> Dict[str, Any]:
    """Convenience function for multi-platform optimization suggestions"""
    return audio_intelligence.get_platform_optimization_suggestions(video_path, platforms)