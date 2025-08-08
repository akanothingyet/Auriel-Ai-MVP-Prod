"""Comprehensive tests for the AI-Powered Clip Selection System."""

import unittest
import numpy as np
from datetime import datetime
import tempfile
import json
from unittest.mock import Mock, patch, MagicMock

from backend.agents.ai_ml.clip_selection import (
    IntelligentClipSelector,
    HookDetector,
    EmotionPeakDetector,
    StoryArcAnalyzer,
    ClipEngagementPredictor,
    CrossContentLearner,
    SuccessPatternMatcher,
    PlatformOptimizer,
    AudiencePreferenceModeler,
    TrendAlignmentScorer,
    ViralElementDetector,
    AdaptiveClipSelector,
    ABVariantGenerator,
    ConfidenceScorer,
    EnsemblePredictor
)
from backend.agents.ai_ml.clip_selection.hook_detector import Hook
from backend.agents.ai_ml.clip_selection.emotion_peak_detector import EmotionPeak
from backend.agents.ai_ml.clip_selection.story_arc_analyzer import StoryArc, StoryArcType


class TestHookDetector(unittest.TestCase):
    """Test hook detection functionality."""
    
    def setUp(self):
        self.config = {
            'input_dim': 768,
            'hidden_dim': 512,
            'hook_threshold': 0.7
        }
        self.detector = HookDetector(self.config)
        
    def test_hook_detection(self):
        """Test basic hook detection."""
        # Create mock video features
        video_features = {
            'visual_features': np.random.randn(100, 256),
            'audio_features': np.random.randn(100, 128),
            'temporal_features': np.random.randn(100, 128)
        }
        timestamps = np.linspace(0, 10, 100)
        
        # Detect hooks
        hooks = self.detector.detect_hooks(video_features, timestamps)
        
        # Verify hooks structure
        self.assertIsInstance(hooks, list)
        for hook in hooks:
            self.assertIsInstance(hook, Hook)
            self.assertGreater(hook.confidence, 0)
            self.assertLessEqual(hook.confidence, 1)
            self.assertIn(hook.hook_type, self.detector.HOOK_TYPES)
            
    def test_hook_impact_scoring(self):
        """Test hook impact score calculation."""
        # Create a mock hook
        hook = Hook(
            start_time=0.0,
            end_time=3.0,
            confidence=0.8,
            hook_type='visual_surprise',
            features={},
            impact_score=0.0,
            platform_scores={'tiktok': 0.9, 'youtube_shorts': 0.7}
        )
        
        # Calculate impact scores
        hooks = self.detector._calculate_impact_scores([hook])
        
        # Verify impact score
        self.assertGreater(hooks[0].impact_score, 0)
        self.assertLessEqual(hooks[0].impact_score, 1)


class TestEmotionPeakDetector(unittest.TestCase):
    """Test emotion peak detection functionality."""
    
    def setUp(self):
        self.config = {
            'emotion_dim': 128,
            'hidden_dim': 256,
            'peak_threshold': 0.6
        }
        self.detector = EmotionPeakDetector(self.config)
        
    def test_emotion_peak_detection(self):
        """Test emotion peak detection."""
        # Create mock video features with emotion data
        video_features = {
            'face_emotions': np.random.randn(100, 10),  # 10 emotion categories
            'faces': [[{'bbox': [0, 0, 100, 100]}] for _ in range(100)]
        }
        timestamps = np.linspace(0, 10, 100)
        
        # Detect emotion peaks
        peaks = self.detector.detect_emotion_peaks(video_features, timestamps)
        
        # Verify peaks structure
        self.assertIsInstance(peaks, list)
        for peak in peaks:
            self.assertIsInstance(peak, EmotionPeak)
            self.assertIn(peak.emotion_type, self.detector.EMOTION_CATEGORIES)
            self.assertGreater(peak.intensity, 0)
            self.assertLessEqual(peak.intensity, 1)
            
    def test_emotional_arc_analysis(self):
        """Test emotional arc analysis."""
        # Create mock peaks
        peaks = [
            EmotionPeak(
                timestamp=1.0, duration=1.0, emotion_type='joy',
                intensity=0.8, valence=0.9, arousal=0.7,
                trajectory='rising', engagement_score=0.8, viral_potential=0.7
            ),
            EmotionPeak(
                timestamp=5.0, duration=1.0, emotion_type='sadness',
                intensity=0.7, valence=-0.8, arousal=-0.5,
                trajectory='falling', engagement_score=0.6, viral_potential=0.5
            )
        ]
        
        # Analyze arc
        arc_analysis = self.detector.get_emotional_arc(peaks)
        
        # Verify arc analysis
        self.assertIn('arc_type', arc_analysis)
        self.assertIn('complexity', arc_analysis)
        self.assertIn('variation', arc_analysis)
        self.assertEqual(arc_analysis['num_peaks'], 0)  # No 'peak' trajectory in test data


class TestStoryArcAnalyzer(unittest.TestCase):
    """Test story arc analysis functionality."""
    
    def setUp(self):
        self.config = {
            'story_input_dim': 512,
            'story_hidden_dim': 256,
            'story_num_heads': 8
        }
        self.analyzer = StoryArcAnalyzer(self.config)
        
    def test_story_arc_analysis(self):
        """Test story arc analysis."""
        # Create mock video features
        video_features = {
            'visual_features': np.random.randn(100, 256),
            'audio_features': np.random.randn(100, 128),
            'temporal_features': np.random.randn(100, 128),
            'emotion_features': np.random.randn(100, 64)
        }
        timestamps = np.linspace(0, 10, 100)
        
        # Analyze story arc
        story_arc = self.analyzer.analyze_story_arc(video_features, timestamps)
        
        # Verify story arc structure
        self.assertIsInstance(story_arc, StoryArc)
        self.assertIsInstance(story_arc.arc_type, StoryArcType)
        self.assertGreater(story_arc.narrative_coherence, 0)
        self.assertLessEqual(story_arc.narrative_coherence, 1)
        self.assertEqual(len(story_arc.tension_curve), 100)
        
    def test_story_segment_finding(self):
        """Test finding story segments for clips."""
        # Create mock story arc
        story_arc = StoryArc(
            arc_type=StoryArcType.HERO_JOURNEY,
            start_time=0.0,
            end_time=60.0,
            key_moments=[
                {'timestamp': 10.0, 'type': 'setup', 'importance': 0.7},
                {'timestamp': 30.0, 'type': 'climax', 'importance': 0.9},
                {'timestamp': 50.0, 'type': 'resolution', 'importance': 0.8}
            ],
            tension_curve=np.sin(np.linspace(0, 2*np.pi, 1800)) * 0.5 + 0.5,
            resolution_score=0.8,
            engagement_prediction=0.75,
            narrative_coherence=0.85,
            emotional_journey={'intensity_range': 0.7}
        )
        
        # Find segments
        segments = self.analyzer.find_story_segments(story_arc, desired_duration=30.0)
        
        # Verify segments
        self.assertIsInstance(segments, list)
        for start, end in segments:
            self.assertLess(start, end)
            self.assertLessEqual(end - start, 30.0)


class TestClipEngagementPredictor(unittest.TestCase):
    """Test engagement prediction functionality."""
    
    def setUp(self):
        self.config = {
            'visual_dim': 512,
            'audio_dim': 128,
            'text_dim': 384,
            'engagement_hidden_dim': 512
        }
        self.predictor = ClipEngagementPredictor(self.config)
        
    def test_engagement_prediction(self):
        """Test engagement metric prediction."""
        # Create mock clip features
        clip_features = {
            'visual_features': np.random.randn(30, 512),
            'audio_features': np.random.randn(30, 128),
            'text_features': np.random.randn(30, 384)
        }
        duration = 15.0
        
        # Predict engagement
        metrics = self.predictor.predict_engagement(clip_features, duration)
        
        # Verify metrics
        self.assertGreater(metrics.view_probability, 0)
        self.assertLessEqual(metrics.view_probability, 1)
        self.assertGreater(metrics.viral_score, 0)
        self.assertLessEqual(metrics.viral_score, 1)
        self.assertIsInstance(metrics.platform_scores, dict)
        self.assertIn('tiktok', metrics.platform_scores)
        
    def test_optimization_suggestions(self):
        """Test optimization suggestions generation."""
        # Create mock metrics
        from backend.agents.ai_ml.clip_selection.engagement_predictor import ClipEngagementMetrics
        
        metrics = ClipEngagementMetrics(
            view_probability=0.5,
            completion_rate=0.4,
            like_rate=0.03,
            share_rate=0.005,
            comment_rate=0.002,
            save_rate=0.01,
            replay_probability=0.3,
            viral_score=0.4,
            platform_scores={'tiktok': 0.5},
            audience_fit={'gen_z': 0.8},
            optimal_duration=15.0,
            confidence_scores={}
        )
        
        # Get suggestions
        suggestions = self.predictor.get_optimization_suggestions(metrics, 'tiktok')
        
        # Verify suggestions
        self.assertIsInstance(suggestions, list)
        self.assertGreater(len(suggestions), 0)


class TestIntelligentClipSelector(unittest.TestCase):
    """Test the main intelligent clip selector."""
    
    def setUp(self):
        self.config = {
            'min_clip_duration': 5.0,
            'max_clip_duration': 60.0,
            'default_clip_duration': 30.0,
            'max_clips_per_video': 10
        }
        self.selector = IntelligentClipSelector(self.config)
        
    @patch('src.agents.ai_ml.clip_selection.clip_selector.HookDetector.detect_hooks')
    @patch('src.agents.ai_ml.clip_selection.clip_selector.EmotionPeakDetector.detect_emotion_peaks')
    @patch('src.agents.ai_ml.clip_selection.clip_selector.StoryArcAnalyzer.analyze_story_arc')
    @patch('src.agents.ai_ml.clip_selection.clip_selector.SuccessPatternMatcher.match_patterns')
    def test_clip_selection(self, mock_patterns, mock_story, mock_emotions, mock_hooks):
        """Test full clip selection process."""
        # Setup mocks
        mock_hooks.return_value = [
            Hook(
                start_time=5.0, end_time=8.0, confidence=0.8,
                hook_type='visual_surprise', features={},
                impact_score=0.85, platform_scores={'tiktok': 0.9}
            )
        ]
        
        mock_emotions.return_value = [
            EmotionPeak(
                timestamp=15.0, duration=2.0, emotion_type='joy',
                intensity=0.9, valence=0.9, arousal=0.8,
                trajectory='peak', engagement_score=0.85, viral_potential=0.8
            )
        ]
        
        mock_story.return_value = StoryArc(
            arc_type=StoryArcType.RAGS_TO_RICHES,
            start_time=0.0, end_time=60.0,
            key_moments=[], tension_curve=np.ones(1800) * 0.5,
            resolution_score=0.8, engagement_prediction=0.75,
            narrative_coherence=0.85, emotional_journey={}
        )
        
        mock_patterns.return_value = []
        
        # Create mock video features
        video_features = {
            'visual_features': np.random.randn(1800, 256),
            'audio_features': np.random.randn(1800, 128),
            'temporal_features': np.random.randn(1800, 128)
        }
        timestamps = np.linspace(0, 60, 1800)
        
        # Select clips
        result = self.selector.select_clips(
            video_path='/fake/path.mp4',
            video_features=video_features,
            timestamps=timestamps,
            target_platform='tiktok',
            target_duration=15.0
        )
        
        # Verify result
        self.assertGreater(len(result.selected_clips), 0)
        self.assertGreater(result.confidence_score, 0)
        self.assertIsInstance(result.analysis_summary, dict)
        
        # Verify selected clips
        for clip in result.selected_clips:
            self.assertGreater(clip.overall_score, 0)
            self.assertGreater(clip.confidence, 0)
            self.assertGreaterEqual(clip.duration, self.config['min_clip_duration'])
            self.assertLessEqual(clip.duration, self.config['max_clip_duration'])


class TestPlatformOptimizer(unittest.TestCase):
    """Test platform-specific optimization."""
    
    def setUp(self):
        self.optimizer = PlatformOptimizer()
        
    def test_platform_optimization(self):
        """Test platform-specific clip optimization."""
        # Create mock clip data
        clip_data = {
            'duration': 45.0,
            'has_text_overlays': False,
            'effects_count': 1,
            'has_faces': True,
            'uses_trending_audio': False
        }
        
        # Optimize for TikTok
        optimizations = self.optimizer.optimize_clip(clip_data, 'tiktok')
        
        # Verify optimizations
        self.assertEqual(optimizations['platform'], 'tiktok')
        self.assertIn('duration_adjustment', optimizations)
        self.assertIn('visual_adjustments', optimizations)
        self.assertIn('audio_adjustments', optimizations)
        
        # Check specific recommendations
        visual_adjustments = optimizations['visual_adjustments']
        self.assertTrue(any(adj['type'] == 'add_text_overlays' for adj in visual_adjustments))
        
    def test_export_settings(self):
        """Test export settings generation."""
        profile = self.optimizer.platform_profiles['tiktok']
        settings = self.optimizer._get_export_settings(profile)
        
        # Verify settings
        self.assertEqual(settings['resolution'], '1080x1920')
        self.assertEqual(settings['fps'], 30)
        self.assertEqual(settings['format'], 'mp4')


class TestCrossContentLearner(unittest.TestCase):
    """Test cross-content learning functionality."""
    
    def setUp(self):
        self.config = {
            'content_input_dim': 1024,
            'embedding_dim': 256
        }
        self.learner = CrossContentLearner(self.config)
        
    def test_content_learning(self):
        """Test learning from content."""
        # Create mock content features
        content_features = {
            'visual_features': np.random.randn(100, 256),
            'audio_features': np.random.randn(100, 128),
            'pattern_features': np.array([5]),
            'engagement_features': np.array([0.8, 0.7, 0.05])
        }
        
        performance_metrics = {
            'viral_score': 0.8,
            'engagement_rate': 0.07,
            'completion_rate': 0.65,
            'platform': 'tiktok'
        }
        
        # Learn from content
        result = self.learner.learn_from_content(content_features, performance_metrics)
        
        # Verify learning results
        self.assertIn('content_type', result)
        self.assertIn('cluster_id', result)
        self.assertIn('success_probability', result)
        self.assertGreater(result['success_probability'], 0)
        
    def test_content_recommendations(self):
        """Test content recommendations generation."""
        # Create mock content features
        content_features = {
            'visual_features': np.random.randn(100, 256),
            'audio_features': np.random.randn(100, 128)
        }
        
        # Get recommendations
        recommendations = self.learner.get_content_recommendations(content_features)
        
        # Verify recommendations
        self.assertIn('content_type', recommendations)
        self.assertIn('optimization_suggestions', recommendations)
        self.assertIsInstance(recommendations['optimization_suggestions'], list)


class TestEndToEndIntegration(unittest.TestCase):
    """Test end-to-end integration of the clip selection system."""
    
    def setUp(self):
        self.selector = IntelligentClipSelector()
        
    def test_export_selection_data(self):
        """Test exporting selection results."""
        # Create mock selection result
        from backend.agents.ai_ml.clip_selection.clip_selector import ClipCandidate, ClipSelectionResult
        from backend.agents.ai_ml.clip_selection.engagement_predictor import ClipEngagementMetrics
        
        mock_metrics = ClipEngagementMetrics(
            view_probability=0.8,
            completion_rate=0.7,
            like_rate=0.08,
            share_rate=0.02,
            comment_rate=0.01,
            save_rate=0.015,
            replay_probability=0.5,
            viral_score=0.75,
            platform_scores={'tiktok': 0.8},
            audience_fit={'gen_z': 0.85},
            optimal_duration=15.0,
            confidence_scores={'viral_score': 0.9}
        )
        
        mock_clip = ClipCandidate(
            start_time=10.0,
            end_time=25.0,
            duration=15.0,
            hooks=[],
            emotion_peaks=[],
            story_arc_segment=None,
            pattern_matches=[],
            engagement_metrics=mock_metrics,
            overall_score=0.82,
            confidence=0.85,
            optimization_suggestions=['Add trending audio'],
            metadata={'generation_strategy': 'hook_based'}
        )
        
        result = ClipSelectionResult(
            selected_clips=[mock_clip],
            analysis_summary={'clips_selected': 1},
            cross_content_insights={},
            processing_time=5.2,
            confidence_score=0.85
        )
        
        # Export to temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            temp_path = f.name
            
        self.selector.export_selection_data(result, temp_path)
        
        # Verify exported data
        with open(temp_path, 'r') as f:
            exported = json.load(f)
            
        self.assertEqual(exported['confidence_score'], 0.85)
        self.assertEqual(len(exported['selected_clips']), 1)
        self.assertEqual(exported['selected_clips'][0]['start_time'], 10.0)
        self.assertEqual(exported['selected_clips'][0]['end_time'], 25.0)


if __name__ == '__main__':
    unittest.main()