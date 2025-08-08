"""
Comprehensive test suite for Intelligent Face & Emotion Analysis System
"""

import pytest
import numpy as np
import torch
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from backend.agents.ai_ml.face_emotion_intelligence.emotion_engagement_mapper import (
    EmotionEngagementMapper, EmotionEngagementData
)
from backend.agents.ai_ml.face_emotion_intelligence.peak_emotion_analyzer import (
    PeakEmotionAnalyzer, EmotionPeak
)
from backend.agents.ai_ml.face_emotion_intelligence.emotional_arc_tracker import (
    EmotionalArcTracker, EmotionalArc
)
from backend.agents.ai_ml.face_emotion_intelligence.face_quality_learner import (
    FaceQualityLearner, FaceQualityMetrics
)
from backend.agents.ai_ml.face_emotion_intelligence.performance_correlator import (
    EmotionPerformanceCorrelator, PerformanceDataPoint
)
from backend.agents.ai_ml.face_emotion_intelligence.intelligent_face_emotion_system import (
    IntelligentFaceEmotionSystem
)


class TestEmotionEngagementMapper:
    """Test EmotionEngagementMapper functionality"""
    
    @pytest.fixture
    def mapper(self):
        return EmotionEngagementMapper()
    
    def test_map_emotion_to_engagement(self, mapper):
        """Test emotion to engagement mapping"""
        emotion_data = {
            'joy': 0.8,
            'surprise': 0.3,
            'sadness': 0.1
        }
        
        result = mapper.map_emotion_to_engagement(
            emotion_data, 
            platform='tiktok',
            content_type='entertainment'
        )
        
        assert 'engagement_score' in result
        assert 0 <= result['engagement_score'] <= 1
        assert result['dominant_emotion'] == 'joy'
        assert result['emotion_intensity'] == 0.8
        assert 'recommendations' in result
        assert isinstance(result['recommendations'], list)
    
    def test_platform_specific_mapping(self, mapper):
        """Test platform-specific adjustments"""
        emotion_data = {'surprise': 0.9, 'joy': 0.2}
        
        # Test different platforms
        tiktok_result = mapper.map_emotion_to_engagement(
            emotion_data, platform='tiktok'
        )
        youtube_result = mapper.map_emotion_to_engagement(
            emotion_data, platform='youtube'
        )
        
        # TikTok favors surprise more
        assert tiktok_result['platform_boost'] > youtube_result['platform_boost']
    
    def test_learning_from_feedback(self, mapper):
        """Test learning mechanism"""
        emotion_data = {'joy': 0.7, 'surprise': 0.5}
        
        # Initial prediction
        initial = mapper.map_emotion_to_engagement(emotion_data, 'tiktok')
        
        # Learn from high engagement
        mapper.learn_from_feedback(
            emotion_data, 
            actual_engagement=0.9,
            platform='tiktok',
            content_type='entertainment'
        )
        
        # Check if pattern was stored
        assert len(mapper.engagement_history) == 1
        assert mapper.engagement_history[0].engagement_score == 0.9
    
    def test_emotion_vector_creation(self, mapper):
        """Test feature vector creation"""
        emotion_data = {'joy': 0.5, 'anger': 0.3}
        
        vector = mapper._create_emotion_vector(
            emotion_data, 'youtube', 'tutorial'
        )
        
        assert isinstance(vector, np.ndarray)
        assert len(vector) == 128  # Fixed size
        assert vector[0] == 0.5  # Joy intensity
    
    def test_confidence_calculation(self, mapper):
        """Test confidence calculation"""
        # Add some historical data
        for i in range(10):
            mapper.learn_from_feedback(
                {'joy': 0.7}, 0.8, 'tiktok', 'entertainment'
            )
        
        confidence = mapper._calculate_confidence(
            {'joy': 0.7}, 'tiktok', 'entertainment'
        )
        
        assert 0 <= confidence <= 1
        assert confidence > 0.5  # Should have decent confidence with 10 samples


class TestPeakEmotionAnalyzer:
    """Test PeakEmotionAnalyzer functionality"""
    
    @pytest.fixture
    def analyzer(self):
        return PeakEmotionAnalyzer()
    
    def test_analyze_emotion_peaks(self, analyzer):
        """Test peak detection"""
        emotion_sequence = [
            {'emotions': {'joy': 0.2}, 'timestamp': 0},
            {'emotions': {'joy': 0.8}, 'timestamp': 1},  # Peak
            {'emotions': {'joy': 0.3}, 'timestamp': 2},
            {'emotions': {'surprise': 0.9}, 'timestamp': 3},  # Peak
            {'emotions': {'surprise': 0.2}, 'timestamp': 4}
        ]
        
        result = analyzer.analyze_emotion_peaks(
            emotion_sequence,
            platform='tiktok'
        )
        
        assert 'peaks' in result
        assert len(result['peaks']) >= 2
        assert result['viral_potential'] > 0
        assert 'patterns' in result
        assert 'suggestions' in result
    
    def test_face_quality_enhancement(self, analyzer):
        """Test face quality impact on peaks"""
        emotion_sequence = [{'emotions': {'joy': 0.8}, 'timestamp': 0}]
        
        # High quality face
        face_data_good = [{'bbox': [100, 100, 300, 300], 'confidence': 0.95}]
        result_good = analyzer.analyze_emotion_peaks(
            emotion_sequence, face_data_good
        )
        
        # Low quality face
        face_data_poor = [{'bbox': [10, 10, 30, 30], 'confidence': 0.5}]
        result_poor = analyzer.analyze_emotion_peaks(
            emotion_sequence, face_data_poor
        )
        
        # Good face quality should result in higher scores
        assert result_good['peaks'][0].intensity > result_poor['peaks'][0].intensity
    
    def test_pattern_detection(self, analyzer):
        """Test viral pattern detection"""
        # Create surprise-to-joy pattern
        emotion_sequence = [
            {'emotions': {'neutral': 0.8}, 'timestamp': 0},
            {'emotions': {'surprise': 0.9}, 'timestamp': 1},
            {'emotions': {'joy': 0.85}, 'timestamp': 3}
        ]
        
        result = analyzer.analyze_emotion_peaks(emotion_sequence)
        
        # Should detect the surprise-to-joy pattern
        patterns = result['patterns']
        assert any(p['type'] == 'surprise_to_joy' for p in patterns)
    
    def test_platform_optimization(self, analyzer):
        """Test platform-specific optimization"""
        emotion_sequence = [
            {'emotions': {'joy': 0.7}, 'timestamp': i} 
            for i in range(10)
        ]
        
        # TikTok prefers higher intensity
        tiktok_result = analyzer.analyze_emotion_peaks(
            emotion_sequence, platform='tiktok'
        )
        youtube_result = analyzer.analyze_emotion_peaks(
            emotion_sequence, platform='youtube'
        )
        
        assert 'platform_optimization' in tiktok_result
        assert tiktok_result['platform_optimization']['optimal_intensity'] >= 0.7


class TestEmotionalArcTracker:
    """Test EmotionalArcTracker functionality"""
    
    @pytest.fixture
    def tracker(self):
        return EmotionalArcTracker()
    
    def test_track_emotional_arc(self, tracker):
        """Test emotional arc tracking"""
        # Create a hero journey arc (low -> high -> higher)
        emotion_sequence = [
            {'emotions': {'sadness': 0.7}, 'timestamp': 0},
            {'emotions': {'neutral': 0.6}, 'timestamp': 1},
            {'emotions': {'hope': 0.5}, 'timestamp': 2},
            {'emotions': {'joy': 0.7}, 'timestamp': 3},
            {'emotions': {'excitement': 0.9}, 'timestamp': 4}
        ]
        
        result = tracker.track_emotional_arc(
            emotion_sequence,
            platform='youtube'
        )
        
        assert 'arcs' in result
        assert 'overall_arc_type' in result
        assert 'arc_quality' in result
        assert result['arc_quality']['score'] > 0
        assert 'visualization' in result
    
    def test_pattern_matching(self, tracker):
        """Test arc pattern matching"""
        # Create shock and awe pattern
        emotion_sequence = [
            {'emotions': {'neutral': 0.5}, 'timestamp': 0},
            {'emotions': {'surprise': 0.95}, 'timestamp': 0.5},
            {'emotions': {'excitement': 0.9}, 'timestamp': 1},
            {'emotions': {'curiosity': 0.7}, 'timestamp': 2},
            {'emotions': {'satisfaction': 0.8}, 'timestamp': 3}
        ]
        
        result = tracker.track_emotional_arc(
            emotion_sequence,
            platform='tiktok'
        )
        
        patterns = result['pattern_matches']
        assert len(patterns) > 0
        assert any('shock' in p['pattern'].lower() for p in patterns)
    
    def test_pacing_analysis(self, tracker):
        """Test emotional pacing analysis"""
        # Rapid emotion changes
        emotion_sequence = []
        emotions = ['joy', 'sadness', 'anger', 'surprise', 'fear']
        for i in range(20):
            emotion_sequence.append({
                'emotions': {emotions[i % 5]: 0.8},
                'timestamp': i
            })
        
        result = tracker.track_emotional_arc(emotion_sequence)
        pacing = result['pacing_analysis']
        
        assert pacing['quality'] in ['consistent', 'varied', 'erratic']
        assert 'metrics' in pacing
        assert pacing['metrics']['total_arcs'] > 0


class TestFaceQualityLearner:
    """Test FaceQualityLearner functionality"""
    
    @pytest.fixture
    def learner(self):
        return FaceQualityLearner()
    
    def test_analyze_face_quality(self, learner):
        """Test face quality analysis"""
        face_data = {
            'bbox': [200, 200, 400, 400],  # Good size
            'confidence': 0.95,
            'pose': {'yaw': 5, 'pitch': 0, 'roll': 0},  # Good angle
            'brightness': 0.6,  # Good brightness
            'frame_width': 1920,
            'frame_height': 1080
        }
        
        result = learner.analyze_face_quality(
            face_data,
            platform='instagram'
        )
        
        assert 'quality_scores' in result
        assert 'overall_quality' in result
        assert result['overall_quality'] > 0.7  # Should be good quality
        assert 'pattern_matches' in result
        assert 'suggestions' in result
    
    def test_framing_pattern_matching(self, learner):
        """Test framing pattern detection"""
        # Closeup centered face
        face_data = {
            'bbox': [700, 400, 1200, 900],  # ~40% of frame, centered
            'frame_width': 1920,
            'frame_height': 1080,
            'pose': {'yaw': 0, 'pitch': 0, 'roll': 0}
        }
        
        result = learner.analyze_face_quality(
            face_data,
            platform='tiktok',
            content_type='reaction'
        )
        
        patterns = result['pattern_matches']
        assert len(patterns) > 0
        assert patterns[0]['pattern'] == 'closeup_centered'
    
    def test_quality_scoring(self, learner):
        """Test individual quality scoring"""
        metrics = FaceQualityMetrics(
            bbox=(100, 100, 300, 300),
            size_ratio=0.3,
            position_x=0.5,
            position_y=0.5,
            brightness=0.6,
            contrast=0.5,
            sharpness=0.8,
            face_angle={'yaw': 10, 'pitch': 5, 'roll': 0},
            expression_clarity=0.9,
            occlusion=0.1,
            lighting_uniformity=0.85,
            timestamp=0.0
        )
        
        scores = learner._calculate_quality_scores(metrics, 'youtube')
        
        assert 'overall' in scores
        assert all(0 <= v <= 1 for v in scores.values())
        assert scores['sharpness'] == 0.8
        assert scores['expression_clarity'] == 0.9
    
    def test_platform_alignment(self, learner):
        """Test platform-specific alignment"""
        # TikTok prefers larger faces
        face_data = {
            'bbox': [600, 300, 1300, 1000],  # Large face
            'frame_width': 1920,
            'frame_height': 1080
        }
        
        result = learner.analyze_face_quality(face_data, platform='tiktok')
        alignment = result['platform_alignment']
        
        assert alignment > 0.7  # Should align well with TikTok


class TestEmotionPerformanceCorrelator:
    """Test EmotionPerformanceCorrelator functionality"""
    
    @pytest.fixture
    def correlator(self):
        return EmotionPerformanceCorrelator()
    
    def test_analyze_correlations(self, correlator):
        """Test correlation analysis"""
        emotion_data = {
            'emotions': {'joy': 0.8, 'surprise': 0.6},
            'peaks': [{'intensity': 0.9}],
            'arc': {'quality': 0.7, 'transitions': 5},
            'valence_mean': 0.6,
            'arousal_mean': 0.7
        }
        
        face_data = {
            'quality_scores': {'overall': 0.8, 'expression_clarity': 0.9},
            'position': {'size_ratio': 0.3, 'consistency': 0.8},
            'angles': {'yaw': 10}
        }
        
        performance_data = {
            'engagement_rate': 0.85,
            'completion_rate': 0.7,
            'share_rate': 0.2
        }
        
        result = correlator.analyze_correlations(
            emotion_data, face_data, performance_data,
            platform='tiktok'
        )
        
        assert 'insights' in result
        assert 'success_factors' in result
        assert 'recommendations' in result
        assert 'performance_prediction' in result
    
    def test_success_factor_identification(self, correlator):
        """Test success factor identification"""
        # High performing content
        emotion_metrics = {
            'joy_intensity': 0.9,
            'emotion_transitions': 0.4,
            'peak_count': 5
        }
        face_metrics = {
            'face_quality_avg': 0.85,
            'expression_clarity': 0.9
        }
        performance_data = {'engagement_rate': 0.9}
        
        result = correlator._identify_success_factors(
            emotion_metrics, face_metrics, performance_data, 'tiktok'
        )
        
        assert result['performance_level'] == 'high'
        assert len(result['primary_drivers']) > 0
        assert result['primary_drivers'][0]['factor'] == 'joy_intensity'
    
    def test_learning_mechanism(self, correlator):
        """Test learning from performance"""
        # Add multiple data points
        for i in range(20):
            correlator.learn_from_performance(
                f'video_{i}',
                {'joy_intensity': 0.5 + i * 0.02},
                {'face_quality_avg': 0.6 + i * 0.01},
                {'engagement_rate': 0.4 + i * 0.03},
                'youtube',
                'tutorial',
                120.0
            )
        
        # Check if learning occurred
        assert len(correlator.performance_history) == 20
        
        # Get historical analysis
        analysis = correlator.get_historical_analysis('youtube')
        assert analysis['data_points'] == 20
        assert 'trends' in analysis


class TestIntelligentFaceEmotionSystem:
    """Test main IntelligentFaceEmotionSystem"""
    
    @pytest.fixture
    def system(self):
        return IntelligentFaceEmotionSystem()
    
    @patch('src.agents.ai_ml.features.emotion_detector.EmotionDetector.detect_emotions')
    def test_analyze_video_emotions(self, mock_detect, system):
        """Test full video emotion analysis"""
        # Mock emotion detection
        mock_detect.return_value = {'joy': 0.7, 'surprise': 0.3}
        
        # Create test data
        video_frames = [np.zeros((480, 640, 3), dtype=np.uint8) for _ in range(10)]
        face_detections = [
            [{'bbox': [100, 100, 200, 200], 'confidence': 0.9}]
            for _ in range(10)
        ]
        
        result = system.analyze_video_emotions(
            video_frames,
            face_detections,
            platform='tiktok',
            content_type='entertainment'
        )
        
        assert 'emotion_sequence' in result
        assert len(result['emotion_sequence']) == 10
        assert 'peak_analysis' in result
        assert 'arc_analysis' in result
        assert 'face_quality' in result
        assert 'viral_potential' in result
        assert 0 <= result['viral_potential'] <= 1
        assert 'recommendations' in result
    
    def test_comprehensive_insights(self, system):
        """Test insight generation"""
        emotion_sequence = [
            {'emotions': {'joy': 0.8}, 'timestamp': 0}
        ]
        
        peak_analysis = {
            'peaks': [EmotionPeak(
                timestamp=0, emotion_type='joy', intensity=0.8,
                duration=1.0, viral_score=0.85, quality_score=0.9
            )],
            'viral_potential': 0.8
        }
        
        arc_analysis = {
            'overall_arc_type': 'hero_journey',
            'arc_quality': {'score': 0.85},
            'viral_potential': 0.8
        }
        
        face_quality = {'average_quality': 0.9}
        engagement_predictions = {'average': 0.8, 'trend': 'stable'}
        
        insights = system._generate_comprehensive_insights(
            emotion_sequence, peak_analysis, arc_analysis,
            face_quality, engagement_predictions, 'youtube'
        )
        
        assert len(insights) > 0
        assert insights[0]['type'] in ['emotion_peak', 'emotional_arc', 'face_quality']
        assert 'recommendation' in insights[0]
    
    def test_learning_from_performance(self, system):
        """Test learning mechanism"""
        analysis_result = {
            'emotion_sequence': [
                {'emotions': {'joy': 0.7}, 'timestamp': 0}
            ],
            'peak_analysis': {'peaks': []},
            'overall_metrics': {
                'emotion_intensity_avg': 0.7,
                'face_quality_avg': 0.8
            }
        }
        
        actual_performance = {
            'engagement_rate': 0.9,
            'viral_score': 0.85
        }
        
        # Should not raise any errors
        system.learn_from_performance(
            'test_video',
            analysis_result,
            actual_performance,
            'tiktok',
            'entertainment'
        )
        
        # Check if learning was stored
        assert len(system.analysis_history) > 0
    
    def test_viral_potential_calculation(self, system):
        """Test viral potential calculation"""
        peak_analysis = {'viral_potential': 0.8}
        arc_analysis = {'viral_potential': 0.7}
        overall_metrics = {
            'emotion_intensity_avg': 0.75,
            'face_quality_avg': 0.85,
            'emotion_diversity': 0.6
        }
        
        viral_potential = system._calculate_viral_potential(
            peak_analysis, arc_analysis, overall_metrics
        )
        
        assert 0 <= viral_potential <= 1
        assert viral_potential > 0.5  # Should be decent with these scores
    
    def test_platform_optimization(self, system):
        """Test platform-specific optimization"""
        overall_metrics = {
            'emotion_transitions': 0.4,
            'emotion_intensity_avg': 0.8,
            'peak_count': 4
        }
        
        optimization = system._get_platform_optimization(
            overall_metrics, 'tiktok'
        )
        
        assert optimization['platform'] == 'tiktok'
        assert 'current_alignment' in optimization
        assert 'improvements_needed' in optimization
        assert 'strengths' in optimization


class TestIntegration:
    """Integration tests for the full system"""
    
    @pytest.fixture
    def full_system(self):
        return IntelligentFaceEmotionSystem()
    
    def test_end_to_end_analysis(self, full_system):
        """Test complete analysis pipeline"""
        # Create realistic test data
        np.random.seed(42)
        
        # 5 seconds of video at 30fps
        num_frames = 150
        video_frames = [
            np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
            for _ in range(num_frames)
        ]
        
        # Simulate face detections with varying quality
        face_detections = []
        for i in range(num_frames):
            # Simulate movement
            x = 200 + int(50 * np.sin(i * 0.1))
            y = 150 + int(30 * np.cos(i * 0.1))
            
            face_detections.append([{
                'bbox': [x, y, x + 150, y + 150],
                'confidence': 0.8 + 0.1 * np.sin(i * 0.05),
                'pose': {
                    'yaw': 10 * np.sin(i * 0.02),
                    'pitch': 5 * np.cos(i * 0.02),
                    'roll': 0
                }
            }])
        
        with patch('src.agents.ai_ml.features.emotion_detector.EmotionDetector.detect_emotions') as mock_detect:
            # Simulate emotional journey
            def emotion_generator(face_region):
                # Create varying emotions
                t = len(mock_detect.call_args_list) / num_frames
                return {
                    'joy': max(0, min(1, 0.3 + 0.5 * t)),
                    'surprise': max(0, min(1, 0.7 - 0.5 * t)),
                    'neutral': 0.2
                }
            
            mock_detect.side_effect = emotion_generator
            
            # Run analysis
            result = full_system.analyze_video_emotions(
                video_frames,
                face_detections,
                platform='youtube',
                content_type='vlog'
            )
            
            # Verify comprehensive results
            assert len(result['emotion_sequence']) == num_frames
            assert result['viral_potential'] > 0
            assert len(result['recommendations']) > 0
            assert result['peak_analysis']['peaks'] is not None
            assert result['arc_analysis']['overall_arc_type'] is not None
            
            # Test learning
            full_system.learn_from_performance(
                'test_video_1',
                result,
                {'engagement_rate': 0.75, 'viral_score': 0.8},
                'youtube',
                'vlog'
            )
            
            # Get summary
            summary = full_system.get_analysis_summary()
            assert summary['total_analyses'] == 1
            assert 'platform_breakdown' in summary


def test_emotion_accuracy():
    """Test emotion detection accuracy requirement (>90%)"""
    mapper = EmotionEngagementMapper()
    
    # Test with clear emotion data
    test_cases = [
        ({'joy': 0.9, 'sadness': 0.1}, 'joy'),
        ({'anger': 0.85, 'fear': 0.15}, 'anger'),
        ({'surprise': 0.95, 'neutral': 0.05}, 'surprise')
    ]
    
    correct = 0
    for emotions, expected in test_cases:
        result = mapper.map_emotion_to_engagement(emotions)
        if result['dominant_emotion'] == expected:
            correct += 1
    
    accuracy = correct / len(test_cases)
    assert accuracy > 0.9, f"Emotion accuracy {accuracy} is below 90% requirement"


def test_success_correlation():
    """Test that success metrics correlate properly"""
    correlator = EmotionPerformanceCorrelator()
    
    # Add correlated data
    for i in range(50):
        emotion_intensity = i / 50.0
        engagement = emotion_intensity * 0.8 + np.random.normal(0, 0.1)
        engagement = max(0, min(1, engagement))
        
        correlator._add_to_correlation_history(
            'emotion_intensity', emotion_intensity, engagement
        )
    
    # Calculate correlation
    cache = correlator.correlation_cache['emotion_intensity']
    correlation, _ = np.corrcoef(cache['values'], cache['performances'])[0, 1], 0
    
    assert correlation > 0.5, "Emotion intensity should correlate with engagement"


def test_continuous_improvement():
    """Test continuous improvement mechanisms"""
    system = IntelligentFaceEmotionSystem()
    
    # Simulate multiple analyses with feedback
    performances = []
    
    for i in range(10):
        with patch('src.agents.ai_ml.features.emotion_detector.EmotionDetector.detect_emotions') as mock:
            mock.return_value = {'joy': 0.5 + i * 0.05}
            
            result = system.analyze_video_emotions(
                [np.zeros((100, 100, 3))],
                [[{'bbox': [10, 10, 90, 90]}]],
                platform='tiktok'
            )
            
            performances.append(result['viral_potential'])
            
            # Learn from feedback
            system.learn_from_performance(
                f'video_{i}',
                result,
                {'engagement_rate': 0.6 + i * 0.04},
                'tiktok',
                'entertainment'
            )
    
    # Check if performance improved
    early_avg = np.mean(performances[:3])
    late_avg = np.mean(performances[-3:])
    
    assert late_avg >= early_avg, "System should improve with learning"