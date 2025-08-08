"""
Unit tests for Accessibility Intelligence Engine
===============================================
"""

import pytest
import numpy as np
import cv2
import asyncio
from unittest.mock import Mock, patch, MagicMock
from typing import List, Dict, Any

from backend.agents.ai_ml.accessibility.accessibility_intelligence_engine import (
    AccessibilityIntelligenceEngine,
    AccessibilityStandard,
    AccessibilityCategory,
    SeverityLevel,
    AccessibilityFeature,
    AccessibilityIssue,
    CaptionAnalysis,
    AudioAnalysis,
    VisualAnalysis,
    CognitiveAnalysis,
    AccessibilityReport,
    CaptionAnalyzer,
    AudioAnalyzer,
    VisualAnalyzer,
    CognitiveAnalyzer,
    create_accessibility_intelligence_engine,
    analyze_accessibility_batch
)


class TestAccessibilityIntelligenceEngine:
    """Test cases for Accessibility Intelligence Engine."""
    
    @pytest.fixture
    def engine(self):
        """Create an accessibility intelligence engine for testing."""
        return AccessibilityIntelligenceEngine()
    
    def test_engine_initialization(self, engine):
        """Test engine initialization."""
        assert engine is not None
        assert engine.caption_analyzer is not None
        assert engine.audio_analyzer is not None
        assert engine.visual_analyzer is not None
        assert engine.cognitive_analyzer is not None
        assert engine.target_standard == AccessibilityStandard.WCAG_2_1_AA
    
    def test_factory_function(self):
        """Test factory function."""
        config = {'target_standard': AccessibilityStandard.WCAG_2_1_AAA}
        engine = create_accessibility_intelligence_engine(config)
        assert engine is not None
        assert engine.config == config
    
    @pytest.mark.asyncio
    async def test_analyze_accessibility_mock(self, engine):
        """Test accessibility analysis with mocked components."""
        video_path = "/path/to/test_video.mp4"
        caption_text = "This is a sample caption for the video."
        
        # Mock individual analyzers
        with patch.object(engine.caption_analyzer, 'analyze_captions') as mock_captions:
            with patch.object(engine.audio_analyzer, 'analyze_audio') as mock_audio:
                with patch.object(engine.visual_analyzer, 'analyze_visual') as mock_visual:
                    with patch.object(engine.cognitive_analyzer, 'analyze_cognitive') as mock_cognitive:
                        
                        # Mock return values
                        mock_captions.return_value = CaptionAnalysis(
                            has_captions=True,
                            caption_accuracy=0.9,
                            reading_level="middle_school",
                            text_size_adequate=True,
                            contrast_adequate=True,
                            timing_adequate=True,
                            language_detected="en"
                        )
                        
                        mock_audio.return_value = AudioAnalysis(
                            has_audio_description=False,
                            volume_levels_adequate=True,
                            speech_clarity_score=0.8,
                            background_noise_level=0.2,
                            speech_rate_wpm=150.0,
                            has_multiple_speakers=False
                        )
                        
                        mock_visual.return_value = VisualAnalysis(
                            contrast_ratio=4.8,
                            text_size_analysis={},
                            color_accessibility={},
                            motion_analysis={},
                            seizure_risk_assessment={'risk_level': 0.1},
                            visual_clutter_score=0.3
                        )
                        
                        mock_cognitive.return_value = CognitiveAnalysis(
                            content_complexity_score=0.5,
                            information_density=0.4,
                            pacing_analysis={},
                            attention_demand_score=0.6,
                            memory_load_score=0.5
                        )
                        
                        result = await engine.analyze_accessibility(video_path, caption_text)
        
        assert isinstance(result, AccessibilityReport)
        assert 0.0 <= result.overall_score <= 100.0
        assert isinstance(result.compliance_level, AccessibilityStandard)
        assert isinstance(result.caption_analysis, CaptionAnalysis)
        assert isinstance(result.audio_analysis, AudioAnalysis)
        assert isinstance(result.visual_analysis, VisualAnalysis)
        assert isinstance(result.cognitive_analysis, CognitiveAnalysis)
        assert isinstance(result.all_issues, list)
        assert isinstance(result.recommendations, list)
        assert isinstance(result.auto_fixes_available, list)
    
    def test_accessibility_issue_creation(self):
        """Test accessibility issue data structure."""
        issue = AccessibilityIssue(
            category=AccessibilityCategory.VISUAL,
            severity=SeverityLevel.HIGH,
            issue_type="low_contrast",
            description="Text contrast is below WCAG AA standards",
            timestamp=5.5,
            location=(100, 100, 200, 200),
            affected_standard=[AccessibilityStandard.WCAG_2_1_AA],
            recommendation="Increase contrast ratio to at least 4.5:1",
            auto_fixable=True
        )
        
        assert issue.category == AccessibilityCategory.VISUAL
        assert issue.severity == SeverityLevel.HIGH
        assert issue.issue_type == "low_contrast"
        assert len(issue.description) > 0
        assert issue.timestamp == 5.5
        assert issue.location == (100, 100, 200, 200)
        assert AccessibilityStandard.WCAG_2_1_AA in issue.affected_standard
        assert len(issue.recommendation) > 0
        assert issue.auto_fixable == True
    
    def test_caption_analysis_creation(self):
        """Test caption analysis data structure."""
        analysis = CaptionAnalysis(
            has_captions=True,
            caption_accuracy=0.95,
            reading_level="high_school",
            text_size_adequate=True,
            contrast_adequate=True,
            timing_adequate=True,
            language_detected="en",
            issues=[]
        )
        
        assert analysis.has_captions == True
        assert analysis.caption_accuracy == 0.95
        assert analysis.reading_level == "high_school"
        assert analysis.text_size_adequate == True
        assert analysis.contrast_adequate == True
        assert analysis.timing_adequate == True
        assert analysis.language_detected == "en"
        assert isinstance(analysis.issues, list)
    
    def test_audio_analysis_creation(self):
        """Test audio analysis data structure."""
        analysis = AudioAnalysis(
            has_audio_description=True,
            volume_levels_adequate=True,
            speech_clarity_score=0.85,
            background_noise_level=0.15,
            speech_rate_wpm=160.0,
            has_multiple_speakers=True,
            issues=[]
        )
        
        assert analysis.has_audio_description == True
        assert analysis.volume_levels_adequate == True
        assert analysis.speech_clarity_score == 0.85
        assert analysis.background_noise_level == 0.15
        assert analysis.speech_rate_wpm == 160.0
        assert analysis.has_multiple_speakers == True
        assert isinstance(analysis.issues, list)


class TestCaptionAnalyzer:
    """Test cases for Caption Analyzer."""
    
    @pytest.fixture
    def analyzer(self):
        """Create caption analyzer."""
        return CaptionAnalyzer()
    
    def test_analyzer_initialization(self, analyzer):
        """Test analyzer initialization."""
        assert analyzer.reading_level_thresholds is not None
        assert 'elementary' in analyzer.reading_level_thresholds
        assert 'college' in analyzer.reading_level_thresholds
    
    @pytest.mark.asyncio
    async def test_analyze_captions_with_text(self, analyzer):
        """Test caption analysis with provided text."""
        video_path = "/path/to/video.mp4"
        caption_text = "This is a simple caption for testing purposes. It should be easy to read."
        
        result = await analyzer.analyze_captions(video_path, caption_text)
        
        assert isinstance(result, CaptionAnalysis)
        assert result.has_captions == True
        assert result.caption_accuracy > 0.0
        assert result.reading_level in analyzer.reading_level_thresholds.keys()
        assert result.language_detected == "en"
    
    @pytest.mark.asyncio
    async def test_analyze_captions_without_text(self, analyzer):
        """Test caption analysis without provided text."""
        video_path = "/path/to/video.mp4"
        
        with patch.object(analyzer, '_extract_captions_from_video', return_value=""):
            result = await analyzer.analyze_captions(video_path, None)
        
        assert isinstance(result, CaptionAnalysis)
        assert result.has_captions == False
        assert len(result.issues) > 0
        assert any(issue.issue_type == "missing_captions" for issue in result.issues)
    
    def test_reading_level_calculation(self, analyzer):
        """Test reading level calculation."""
        # Simple text
        simple_text = "This is easy to read. Short words. Simple ideas."
        level = analyzer._calculate_reading_level(simple_text)
        assert level in analyzer.reading_level_thresholds.keys()
        
        # Complex text
        complex_text = ("The implementation of sophisticated algorithms requires "
                       "comprehensive understanding of computational complexities "
                       "and mathematical foundations underlying the theoretical framework.")
        level = analyzer._calculate_reading_level(complex_text)
        assert level in analyzer.reading_level_thresholds.keys()
    
    def test_syllable_counting(self, analyzer):
        """Test syllable counting."""
        assert analyzer._count_syllables("cat") == 1
        assert analyzer._count_syllables("happy") == 2
        assert analyzer._count_syllables("computer") == 3
        assert analyzer._count_syllables("") == 0
    
    def test_language_detection(self, analyzer):
        """Test basic language detection."""
        english_text = "This is a test in English with common words like the and and."
        result = analyzer._detect_language(english_text)
        assert result == "en"
        
        empty_text = ""
        result = analyzer._detect_language(empty_text)
        assert result == "unknown"
    
    @pytest.mark.asyncio
    async def test_caption_accuracy_assessment(self, analyzer):
        """Test caption accuracy assessment."""
        # Good captions
        good_captions = "Hello everyone, welcome to this tutorial."
        accuracy = await analyzer._assess_caption_accuracy(good_captions)
        assert 0.0 <= accuracy <= 1.0
        
        # Poor captions with unclear markers
        poor_captions = "Hello [inaudible] welcome [unclear] tutorial."
        accuracy = await analyzer._assess_caption_accuracy(poor_captions)
        assert accuracy < 1.0
        
        # Empty captions
        empty_captions = ""
        accuracy = await analyzer._assess_caption_accuracy(empty_captions)
        assert accuracy == 0.0


class TestAudioAnalyzer:
    """Test cases for Audio Analyzer."""
    
    @pytest.fixture
    def analyzer(self):
        """Create audio analyzer."""
        return AudioAnalyzer()
    
    def test_analyzer_initialization(self, analyzer):
        """Test analyzer initialization."""
        assert analyzer.optimal_speech_rate == (150, 200)
        assert analyzer.max_volume_variation == 20
    
    @pytest.mark.asyncio
    async def test_analyze_audio_mock(self, analyzer):
        """Test audio analysis with mocked audio data."""
        video_path = "/path/to/video.mp4"
        
        # Mock audio data
        sample_rate = 44100
        duration = 5.0  # 5 seconds
        audio_data = np.random.randn(int(sample_rate * duration)).astype(np.float32)
        
        with patch.object(analyzer, '_extract_audio', return_value=(audio_data, sample_rate)):
            result = await analyzer.analyze_audio(video_path)
        
        assert isinstance(result, AudioAnalysis)
        assert result.speech_clarity_score >= 0.0
        assert result.background_noise_level >= 0.0
        assert result.speech_rate_wpm >= 0.0
        assert isinstance(result.volume_levels_adequate, bool)
        assert isinstance(result.has_multiple_speakers, bool)
    
    @pytest.mark.asyncio
    async def test_analyze_audio_no_audio(self, analyzer):
        """Test audio analysis with no audio."""
        video_path = "/path/to/video.mp4"
        
        with patch.object(analyzer, '_extract_audio', return_value=(None, 0)):
            result = await analyzer.analyze_audio(video_path)
        
        assert isinstance(result, AudioAnalysis)
        assert result.speech_clarity_score == 0.0
        assert len(result.issues) > 0
        assert any(issue.issue_type == "no_audio" for issue in result.issues)
    
    def test_volume_levels_analysis(self, analyzer):
        """Test volume levels analysis."""
        # Consistent volume
        consistent_audio = np.random.randn(44100) * 0.5  # Same amplitude
        result = analyzer._analyze_volume_levels(consistent_audio)
        assert isinstance(result, bool)
        
        # Varying volume
        varying_audio = np.concatenate([
            np.random.randn(22050) * 0.1,  # Quiet
            np.random.randn(22050) * 0.9   # Loud
        ])
        result = analyzer._analyze_volume_levels(varying_audio)
        assert isinstance(result, bool)
        
        # Empty audio
        empty_audio = np.array([])
        result = analyzer._analyze_volume_levels(empty_audio)
        assert result == False
    
    def test_speech_clarity_analysis(self, analyzer):
        """Test speech clarity analysis."""
        sample_rate = 44100
        audio_data = np.random.randn(44100).astype(np.float32)  # 1 second of noise
        
        clarity = analyzer._analyze_speech_clarity(audio_data, sample_rate) 
        assert 0.0 <= clarity <= 1.0
        
        # Empty audio
        empty_audio = np.array([])
        clarity = analyzer._analyze_speech_clarity(empty_audio, sample_rate)
        assert clarity == 0.0
    
    def test_background_noise_analysis(self, analyzer):
        """Test background noise analysis."""
        sample_rate = 44100
        
        # Low noise audio
        low_noise = np.random.randn(44100) * 0.1
        noise_level = analyzer._analyze_background_noise(low_noise, sample_rate)
        assert 0.0 <= noise_level <= 1.0
        
        # High noise audio
        high_noise = np.random.randn(44100) * 0.8
        noise_level = analyzer._analyze_background_noise(high_noise, sample_rate)
        assert 0.0 <= noise_level <= 1.0
    
    def test_speech_rate_estimation(self, analyzer):
        """Test speech rate estimation."""
        sample_rate = 44100
        
        # Simulate speech-like audio with pauses
        speech_audio = np.concatenate([
            np.random.randn(22050) * 0.5,  # Speech
            np.zeros(11025),               # Silence
            np.random.randn(11025) * 0.5   # More speech
        ])
        
        rate = analyzer._estimate_speech_rate(speech_audio, sample_rate)
        assert rate >= 0.0
        
        # Empty audio
        empty_audio = np.array([])
        rate = analyzer._estimate_speech_rate(empty_audio, sample_rate)
        assert rate == 0.0
    
    def test_multiple_speakers_detection(self, analyzer):
        """Test multiple speakers detection."""
        sample_rate = 44100
        audio_data = np.random.randn(44100).astype(np.float32)
        
        has_multiple = analyzer._detect_multiple_speakers(audio_data, sample_rate)
        assert isinstance(has_multiple, bool)
        
        # Empty audio
        empty_audio = np.array([])
        has_multiple = analyzer._detect_multiple_speakers(empty_audio, sample_rate)
        assert has_multiple == False


class TestVisualAnalyzer:
    """Test cases for Visual Analyzer."""
    
    @pytest.fixture
    def analyzer(self):
        """Create visual analyzer."""
        return VisualAnalyzer()
    
    @pytest.fixture
    def sample_frames(self):
        """Create sample video frames."""
        frames = []
        for i in range(3):
            frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
            frames.append(frame)
        return frames
    
    def test_analyzer_initialization(self, analyzer):
        """Test analyzer initialization."""
        assert analyzer.min_contrast_ratio == 4.5
        assert analyzer.seizure_flash_threshold == 3
    
    @pytest.mark.asyncio
    async def test_analyze_visual_mock(self, analyzer):
        """Test visual analysis with mocked video."""
        video_path = "/path/to/video.mp4"
        
        with patch.object(analyzer, '_sample_video_frames') as mock_sample:
            # Mock sample frames
            sample_frames = [np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8) for _ in range(5)]
            mock_sample.return_value = sample_frames
            
            with patch.object(analyzer, '_analyze_motion') as mock_motion:
                mock_motion.return_value = {'seizure_risk': 0.1}
                
                result = await analyzer.analyze_visual(video_path)
        
        assert isinstance(result, VisualAnalysis)
        assert result.contrast_ratio >= 0.0
        assert isinstance(result.text_size_analysis, dict)
        assert isinstance(result.color_accessibility, dict)
        assert isinstance(result.motion_analysis, dict)
        assert isinstance(result.seizure_risk_assessment, dict)
        assert 0.0 <= result.visual_clutter_score <= 1.0
    
    @pytest.mark.asyncio
    async def test_analyze_visual_no_frames(self, analyzer):
        """Test visual analysis with no frames."""
        video_path = "/path/to/video.mp4"
        
        with patch.object(analyzer, '_sample_video_frames', return_value=[]):
            result = await analyzer.analyze_visual(video_path)
        
        assert isinstance(result, VisualAnalysis)
        assert len(result.issues) > 0
        assert any(issue.issue_type == "no_visual_content" for issue in result.issues)
    
    def test_contrast_ratio_analysis(self, analyzer, sample_frames):
        """Test contrast ratio analysis."""
        result = analyzer._analyze_contrast_ratios(sample_frames)
        
        assert isinstance(result, dict)
        assert 'average_contrast' in result
        assert 'min_contrast' in result
        assert 'max_contrast' in result
        assert result['average_contrast'] >= 0.0
    
    @pytest.mark.asyncio
    async def test_text_size_analysis(self, analyzer, sample_frames):
        """Test text size analysis."""
        with patch('pytesseract.image_to_data') as mock_ocr:
            mock_ocr.return_value = {
                'conf': [85, 90, 75],
                'height': [25, 15, 30],  # One small text (15)
                'width': [100, 80, 120]
            }
            
            result = await analyzer._analyze_text_size(sample_frames)
        
        assert isinstance(result, dict)
        assert 'small_text_detected' in result
        assert 'text_regions' in result
        assert isinstance(result['small_text_detected'], bool)
    
    def test_color_accessibility_analysis(self, analyzer, sample_frames):
        """Test color accessibility analysis."""
        result = analyzer._analyze_color_accessibility(sample_frames)
        
        assert isinstance(result, dict)
        assert 'colorblind_safe' in result
        assert isinstance(result['colorblind_safe'], bool)
    
    @pytest.mark.asyncio
    async def test_motion_analysis(self, analyzer):
        """Test motion and seizure risk analysis."""
        video_path = "/path/to/video.mp4"
        
        with patch('cv2.VideoCapture') as mock_cap:
            mock_cap_instance = Mock()
            mock_cap.return_value = mock_cap_instance
            mock_cap_instance.get.side_effect = lambda prop: {
                cv2.CAP_PROP_FPS: 30.0
            }.get(prop, 0)
            
            # Mock frame reading
            sample_frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
            mock_cap_instance.read.side_effect = [(True, sample_frame)] * 100 + [(False, None)]
            
            result = await analyzer._analyze_motion(video_path)
        
        assert isinstance(result, dict)
        assert 'seizure_risk' in result
        assert 0.0 <= result['seizure_risk'] <= 1.0
    
    def test_visual_clutter_analysis(self, analyzer, sample_frames):
        """Test visual clutter analysis."""
        clutter_score = analyzer._analyze_visual_clutter(sample_frames)
        
        assert 0.0 <= clutter_score <= 1.0


class TestCognitiveAnalyzer:
    """Test cases for Cognitive Analyzer."""
    
    @pytest.fixture
    def analyzer(self):
        """Create cognitive analyzer."""
        return CognitiveAnalyzer()
    
    @pytest.mark.asyncio
    async def test_analyze_cognitive_mock(self, analyzer):
        """Test cognitive analysis with mocked video."""
        video_path = "/path/to/video.mp4"
        caption_text = "This is a sample caption for cognitive analysis testing."
        
        with patch.object(analyzer, '_analyze_information_density', return_value=0.5):
            with patch.object(analyzer, '_analyze_pacing', return_value={'too_fast': False}):
                result = await analyzer.analyze_cognitive(video_path, caption_text)
        
        assert isinstance(result, CognitiveAnalysis)
        assert 0.0 <= result.content_complexity_score <= 1.0
        assert 0.0 <= result.information_density <= 1.0
        assert isinstance(result.pacing_analysis, dict)
        assert 0.0 <= result.attention_demand_score <= 1.0
        assert 0.0 <= result.memory_load_score <= 1.0
    
    @pytest.mark.asyncio
    async def test_content_complexity_analysis(self, analyzer):
        """Test content complexity analysis."""
        # Simple text
        simple_text = "This is easy. Short words. Simple ideas."
        complexity = await analyzer._analyze_content_complexity(simple_text)
        assert 0.0 <= complexity <= 1.0
        
        # Complex text
        complex_text = ("The sophisticated implementation of computational algorithms "
                       "requires comprehensive understanding of mathematical frameworks "
                       "and theoretical foundations underlying the technological infrastructure.")
        complexity = await analyzer._analyze_content_complexity(complex_text)
        assert 0.0 <= complexity <= 1.0
        
        # Empty text
        empty_text = ""
        complexity = await analyzer._analyze_content_complexity(empty_text)
        assert complexity == 0.0
    
    @pytest.mark.asyncio
    async def test_information_density_analysis(self, analyzer):
        """Test information density analysis."""
        video_path = "/path/to/video.mp4"
        
        with patch('cv2.VideoCapture') as mock_cap:
            mock_cap_instance = Mock()
            mock_cap.return_value = mock_cap_instance
            mock_cap_instance.get.side_effect = lambda prop: {
                cv2.CAP_PROP_FRAME_COUNT: 150
            }.get(prop, 0)
            
            # Mock frame reading
            sample_frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
            mock_cap_instance.read.side_effect = [(True, sample_frame)] * 5 + [(False, None)]
            mock_cap_instance.set.return_value = True
            
            density = await analyzer._analyze_information_density(video_path)
        
        assert 0.0 <= density <= 1.0
    
    @pytest.mark.asyncio
    async def test_pacing_analysis(self, analyzer):
        """Test pacing analysis."""
        video_path = "/path/to/video.mp4"
        
        with patch('cv2.VideoCapture') as mock_cap:
            mock_cap_instance = Mock()
            mock_cap.return_value = mock_cap_instance
            mock_cap_instance.get.side_effect = lambda prop: {
                cv2.CAP_PROP_FPS: 30.0,
                cv2.CAP_PROP_FRAME_COUNT: 300
            }.get(prop, 0)
            
            # Mock frame reading
            sample_frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
            mock_cap_instance.read.side_effect = [(True, sample_frame)] * 60 + [(False, None)]
            mock_cap_instance.set.return_value = True
            
            pacing = await analyzer._analyze_pacing(video_path)
        
        assert isinstance(pacing, dict)
        assert 'too_fast' in pacing
        assert 'scene_changes_per_minute' in pacing
        assert isinstance(pacing['too_fast'], bool)
        assert pacing['scene_changes_per_minute'] >= 0
    
    def test_attention_demand_calculation(self, analyzer):
        """Test attention demand calculation."""
        complexity = 0.7
        info_density = 0.6
        pacing = {'too_fast': True, 'scene_changes_per_minute': 15}
        
        attention_score = analyzer._calculate_attention_demand(complexity, info_density, pacing)
        
        assert 0.0 <= attention_score <= 1.0
    
    def test_memory_load_calculation(self, analyzer):
        """Test memory load calculation."""
        complexity = 0.8
        pacing = {'scene_changes_per_minute': 20}
        
        memory_score = analyzer._calculate_memory_load(complexity, pacing)
        
        assert 0.0 <= memory_score <= 1.0


class TestAccessibilityIntegration:
    """Integration tests for accessibility intelligence."""
    
    @pytest.fixture
    def engine(self):
        """Create engine for integration tests."""
        return AccessibilityIntelligenceEngine()
    
    def test_overall_score_calculation(self, engine):
        """Test overall accessibility score calculation."""
        caption_analysis = CaptionAnalysis(
            has_captions=True,
            caption_accuracy=0.9,
            reading_level="middle_school",
            text_size_adequate=True,
            contrast_adequate=True,
            timing_adequate=True,
            language_detected="en"
        )
        
        audio_analysis = AudioAnalysis(
            has_audio_description=False,
            volume_levels_adequate=True,
            speech_clarity_score=0.8,
            background_noise_level=0.2,
            speech_rate_wpm=160.0,
            has_multiple_speakers=False
        )
        
        visual_analysis = VisualAnalysis(
            contrast_ratio=5.0,
            text_size_analysis={},
            color_accessibility={},
            motion_analysis={},
            seizure_risk_assessment={'risk_level': 0.1},
            visual_clutter_score=0.3
        )
        
        cognitive_analysis = CognitiveAnalysis(
            content_complexity_score=0.5,
            information_density=0.4,
            pacing_analysis={},
            attention_demand_score=0.6,
            memory_load_score=0.5
        )
        
        score = engine._calculate_overall_score(
            caption_analysis, audio_analysis, visual_analysis, cognitive_analysis
        )
        
        assert 0.0 <= score <= 100.0
    
    def test_compliance_level_determination(self, engine):
        """Test compliance level determination."""
        # No critical issues
        issues = [
            AccessibilityIssue(
                category=AccessibilityCategory.VISUAL,
                severity=SeverityLevel.MEDIUM,
                issue_type="minor_contrast",
                description="Minor contrast issue",
                affected_standard=[AccessibilityStandard.WCAG_2_1_AAA]
            )
        ]
        
        compliance = engine._determine_compliance_level(issues, 85.0)
        assert isinstance(compliance, AccessibilityStandard)
        
        # Critical issues
        critical_issues = [
            AccessibilityIssue(
                category=AccessibilityCategory.AUDITORY,
                severity=SeverityLevel.CRITICAL,
                issue_type="missing_captions",
                description="No captions provided",
                affected_standard=[AccessibilityStandard.WCAG_2_1_A]
            )
        ]
        
        compliance = engine._determine_compliance_level(critical_issues, 60.0)
        assert isinstance(compliance, AccessibilityStandard)
    
    def test_recommendations_generation(self, engine):
        """Test recommendations generation."""
        issues = [
            AccessibilityIssue(
                category=AccessibilityCategory.VISUAL,
                severity=SeverityLevel.CRITICAL,
                issue_type="low_contrast",
                description="Low contrast ratio",
                affected_standard=[AccessibilityStandard.WCAG_2_1_AA],
                recommendation="Increase contrast ratio to at least 4.5:1"
            ),
            AccessibilityIssue(
                category=AccessibilityCategory.AUDITORY,
                severity=SeverityLevel.HIGH,
                issue_type="poor_audio_quality",
                description="Audio quality is poor",
                affected_standard=[AccessibilityStandard.WCAG_2_1_AA],
                recommendation="Improve audio clarity and reduce background noise"
            )
        ]
        
        recommendations = engine._generate_recommendations(issues, AccessibilityStandard.WCAG_2_1_AA)
        
        assert isinstance(recommendations, list)
        assert len(recommendations) > 0
        
        # Should prioritize critical issues
        critical_recs = [rec for rec in recommendations if "CRITICAL" in rec]
        assert len(critical_recs) > 0
    
    @pytest.mark.asyncio
    async def test_accessibility_fixes_generation(self, engine):
        """Test automated accessibility fixes generation."""
        video_path = "/path/to/video.mp4"
        issues = [
            AccessibilityIssue(
                category=AccessibilityCategory.AUDITORY,
                severity=SeverityLevel.CRITICAL,
                issue_type="missing_captions",
                description="Missing captions",
                auto_fixable=True
            ),
            AccessibilityIssue(
                category=AccessibilityCategory.VISUAL,
                severity=SeverityLevel.HIGH,
                issue_type="low_contrast",
                description="Low contrast",
                auto_fixable=True
            )
        ]
        
        fixes = await engine.generate_accessibility_fixes(video_path, issues)
        
        assert isinstance(fixes, dict)
        assert 'auto_generated_captions' in fixes
        assert 'contrast_enhanced_version' in fixes
    
    @pytest.mark.asyncio
    async def test_batch_accessibility_analysis(self):
        """Test batch accessibility analysis."""
        video_paths = ["/path/to/video1.mp4", "/path/to/video2.mp4"]
        target_standard = AccessibilityStandard.WCAG_2_1_AA
        
        with patch('backend.agents.ai_ml.accessibility.accessibility_intelligence_engine.AccessibilityIntelligenceEngine.analyze_accessibility') as mock_analyze:
            # Mock successful analysis
            mock_result = AccessibilityReport(
                overall_score=75.0,
                compliance_level=AccessibilityStandard.WCAG_2_1_AA,
                caption_analysis=CaptionAnalysis(
                    has_captions=True,
                    caption_accuracy=0.9,
                    reading_level="middle_school",
                    text_size_adequate=True,
                    contrast_adequate=True,
                    timing_adequate=True,
                    language_detected="en"
                ),
                audio_analysis=AudioAnalysis(
                    has_audio_description=False,
                    volume_levels_adequate=True,
                    speech_clarity_score=0.8,
                    background_noise_level=0.2,
                    speech_rate_wpm=160.0,
                    has_multiple_speakers=False
                ),
                visual_analysis=VisualAnalysis(
                    contrast_ratio=5.0,
                    text_size_analysis={},
                    color_accessibility={},
                    motion_analysis={},
                    seizure_risk_assessment={'risk_level': 0.1},
                    visual_clutter_score=0.3
                ),
                cognitive_analysis=CognitiveAnalysis(
                    content_complexity_score=0.5,
                    information_density=0.4,
                    pacing_analysis={},
                    attention_demand_score=0.6,
                    memory_load_score=0.5
                ),
                all_issues=[],
                recommendations=[],
                auto_fixes_available=[]
            )
            mock_analyze.return_value = mock_result
            
            results = await analyze_accessibility_batch(video_paths, target_standard)
            
            assert len(results) == 2
            assert all(isinstance(result, AccessibilityReport) for result in results)
    
    def test_enum_values(self):
        """Test enum value integrity."""
        # Test AccessibilityStandard enum
        assert AccessibilityStandard.WCAG_2_1_AA.value == "wcag_2.1_aa"
        assert AccessibilityStandard.ADA.value == "ada"
        
        # Test AccessibilityCategory enum
        assert AccessibilityCategory.VISUAL.value == "visual"
        assert AccessibilityCategory.AUDITORY.value == "auditory"
        
        # Test SeverityLevel enum
        assert SeverityLevel.CRITICAL.value == "critical"
        assert SeverityLevel.HIGH.value == "high"
        
        # Test AccessibilityFeature enum
        assert AccessibilityFeature.CAPTIONS.value == "captions"
        assert AccessibilityFeature.HIGH_CONTRAST.value == "high_contrast"
    
    def test_error_handling(self, engine):
        """Test error handling in accessibility analysis."""
        # Test with invalid video path
        with pytest.raises(Exception):
            asyncio.run(engine.analyze_accessibility("nonexistent_video.mp4"))
    
    def test_configuration_override(self):
        """Test configuration override."""
        config = {
            'target_standard': AccessibilityStandard.WCAG_2_1_AAA
        }
        
        engine = AccessibilityIntelligenceEngine(config)
        # Note: target_standard is set in analyze_accessibility, not __init__
        assert engine.config == config


if __name__ == "__main__":
    pytest.main([__file__])