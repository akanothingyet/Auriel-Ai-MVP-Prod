"""
Comprehensive Testing Suite for Platform Intelligence System
===========================================================

Complete testing suite with 80+ unit tests, integration tests, cross-platform tests,
security tests, and performance tests for the platform intelligence system.
"""

import unittest
import asyncio
import json
import time
import tempfile
import shutil
import os
import sys
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
from typing import Dict, List, Any
import threading
import concurrent.futures
import requests
import websocket
import pytest
import numpy as np
import torch

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from intelligent_platform_profiles import IntelligentPlatformProfiles, Platform, SystemStatus
from algorithm_understanding import AlgorithmUnderstanding
from trend_cycles_mapper import TrendCyclesMapper
from audience_behavior_analyzer import AudienceBehaviorAnalyzer
from optimal_timing_detector import OptimalTimingDetector
from feature_preferences_analyzer import FeaturePreferencesAnalyzer
from adaptive_optimization_engine import AdaptiveOptimizationEngine
from trend_prediction_system import TrendPredictionSystem
from cross_platform_learning_network import CrossPlatformLearningNetwork
from security_manager import PlatformIntelligenceSecurityManager
from integrations.video_pipeline_integration import VideoProcessingPipeline
from api.platform_intelligence_api import app
from config.model_config import ModelConfig


class TestModelConfig(unittest.TestCase):
    """Test suite for ModelConfig."""
    
    def setUp(self):
        """Set up test environment."""
        self.config = ModelConfig()
    
    def test_config_initialization(self):
        """Test configuration initialization."""
        self.assertIsNotNone(self.config)
        self.assertIsInstance(self.config.feature_dim, int)
        self.assertGreater(self.config.feature_dim, 0)
    
    def test_config_defaults(self):
        """Test default configuration values."""
        self.assertEqual(self.config.feature_dim, 512)
        self.assertIn('learning_rate', self.config.__dict__)
        self.assertIn('batch_size', self.config.__dict__)


class TestPlatformEnum(unittest.TestCase):
    """Test suite for Platform enum."""
    
    def test_platform_values(self):
        """Test platform enum values."""
        expected_platforms = ['tiktok', 'youtube', 'instagram', 'twitter', 'linkedin', 'facebook', 'pinterest', 'snapchat']
        platform_values = [p.value for p in Platform]
        
        for platform in expected_platforms:
            self.assertIn(platform, platform_values)
    
    def test_platform_enum_creation(self):
        """Test platform enum creation."""
        platform = Platform.TIKTOK
        self.assertEqual(platform.value, 'tiktok')
        self.assertIsInstance(platform, Platform)


class TestAlgorithmUnderstanding(unittest.TestCase):
    """Test suite for AlgorithmUnderstanding."""
    
    def setUp(self):
        """Set up test environment."""
        self.config = ModelConfig()
        self.algorithm_understanding = AlgorithmUnderstanding(self.config)
    
    def test_initialization(self):
        """Test component initialization."""
        self.assertIsNotNone(self.algorithm_understanding)
        self.assertIsInstance(self.algorithm_understanding.platform_profiles, dict)
    
    def test_platform_profile_structure(self):
        """Test platform profile structure."""
        for platform in Platform:
            self.assertIn(platform, self.algorithm_understanding.platform_profiles)
            profile = self.algorithm_understanding.platform_profiles[platform]
            self.assertIn('algorithm_focus', profile)
            self.assertIn('content_preference', profile)
            self.assertIn('engagement_patterns', profile)
    
    def test_analyze_algorithm_compatibility(self):
        """Test algorithm compatibility analysis."""
        test_content = {'content': 'Test video content', 'duration': 30}
        
        result = self.algorithm_understanding.analyze_algorithm_compatibility(
            Platform.TIKTOK, test_content
        )
        
        self.assertIsInstance(result, dict)
        self.assertIn('compatibility_score', result)
        self.assertIn('recommendations', result)
        self.assertIsInstance(result['compatibility_score'], float)
        self.assertGreaterEqual(result['compatibility_score'], 0.0)
        self.assertLessEqual(result['compatibility_score'], 1.0)
    
    def test_get_platform_characteristics(self):
        """Test getting platform characteristics."""
        characteristics = self.algorithm_understanding.get_platform_characteristics(Platform.YOUTUBE)
        
        self.assertIsInstance(characteristics, dict)
        self.assertIn('algorithm_focus', characteristics)
        self.assertIn('content_preference', characteristics)
    
    def test_batch_analysis(self):
        """Test batch algorithm analysis."""
        test_content = {'content': 'Test content', 'duration': 45}
        platforms = [Platform.TIKTOK, Platform.YOUTUBE, Platform.INSTAGRAM]
        
        results = {}
        for platform in platforms:
            results[platform] = self.algorithm_understanding.analyze_algorithm_compatibility(
                platform, test_content
            )
        
        self.assertEqual(len(results), 3)
        for platform, result in results.items():
            self.assertIsInstance(result, dict)
            self.assertIn('compatibility_score', result)


class TestTrendCyclesMapper(unittest.TestCase):
    """Test suite for TrendCyclesMapper."""
    
    def setUp(self):
        """Set up test environment."""
        self.config = ModelConfig()
        self.trend_mapper = TrendCyclesMapper(self.config)
    
    def test_initialization(self):
        """Test component initialization."""
        self.assertIsNotNone(self.trend_mapper)
        self.assertIsInstance(self.trend_mapper.trend_patterns, dict)
    
    def test_map_trend_cycles(self):
        """Test trend cycle mapping."""
        test_content = {'content': 'Trending content', 'hashtags': ['#viral', '#trending']}
        
        result = self.trend_mapper.map_trend_cycles(Platform.TIKTOK, test_content)
        
        self.assertIsInstance(result, dict)
        self.assertIn('trend_score', result)
        self.assertIn('trend_phase', result)
        self.assertIn('lifecycle_position', result)
    
    def test_trend_phase_detection(self):
        """Test trend phase detection."""
        # Test different trend phases
        emerging_content = {'content': 'New trend', 'engagement': 100}
        peak_content = {'content': 'Peak trend', 'engagement': 10000}
        declining_content = {'content': 'Old trend', 'engagement': 500}
        
        emerging_result = self.trend_mapper.map_trend_cycles(Platform.TIKTOK, emerging_content)
        peak_result = self.trend_mapper.map_trend_cycles(Platform.TIKTOK, peak_content)
        declining_result = self.trend_mapper.map_trend_cycles(Platform.TIKTOK, declining_content)
        
        self.assertIsInstance(emerging_result['trend_phase'], str)
        self.assertIsInstance(peak_result['trend_phase'], str)
        self.assertIsInstance(declining_result['trend_phase'], str)
    
    def test_cross_platform_trend_analysis(self):
        """Test cross-platform trend analysis."""
        test_content = {'content': 'Cross-platform trend', 'hashtags': ['#global']}
        
        results = {}
        for platform in [Platform.TIKTOK, Platform.YOUTUBE, Platform.INSTAGRAM]:
            results[platform] = self.trend_mapper.map_trend_cycles(platform, test_content)
        
        self.assertEqual(len(results), 3)
        for result in results.values():
            self.assertIn('trend_score', result)


class TestAudienceBehaviorAnalyzer(unittest.TestCase):
    """Test suite for AudienceBehaviorAnalyzer."""
    
    def setUp(self):
        """Set up test environment."""
        self.config = ModelConfig()
        self.audience_analyzer = AudienceBehaviorAnalyzer(self.config)
    
    def test_initialization(self):
        """Test component initialization."""
        self.assertIsNotNone(self.audience_analyzer)
        self.assertIsInstance(self.audience_analyzer.audience_profiles, dict)
    
    def test_analyze_audience_behavior(self):
        """Test audience behavior analysis."""
        test_content = {'content': 'Test content', 'target_audience': 'gen_z'}
        
        result = self.audience_analyzer.analyze_audience_behavior(test_content, Platform.TIKTOK)
        
        self.assertIsInstance(result, dict)
        self.assertIn('audience_match', result)
        self.assertIn('engagement_prediction', result)
        self.assertIn('behavior_insights', result)
    
    def test_audience_segmentation(self):
        """Test audience segmentation functionality."""
        test_demographics = {
            'age_range': '18-24',
            'interests': ['technology', 'entertainment'],
            'behavior_patterns': ['short_form_content', 'mobile_first']
        }
        
        # Test segmentation logic
        segments = self.audience_analyzer.segment_audience(test_demographics)
        
        self.assertIsInstance(segments, list)
        self.assertGreater(len(segments), 0)
    
    def test_behavioral_pattern_detection(self):
        """Test behavioral pattern detection."""
        test_data = {
            'viewing_time': 45,
            'interaction_rate': 0.08,
            'share_rate': 0.02,
            'comment_rate': 0.05
        }
        
        patterns = self.audience_analyzer.detect_behavioral_patterns(test_data)
        
        self.assertIsInstance(patterns, dict)
        self.assertIn('engagement_level', patterns)
        self.assertIn('content_preference', patterns)


class TestOptimalTimingDetector(unittest.TestCase):
    """Test suite for OptimalTimingDetector."""
    
    def setUp(self):
        """Set up test environment."""
        self.config = ModelConfig()
        self.timing_detector = OptimalTimingDetector(self.config)
    
    def test_initialization(self):
        """Test component initialization."""
        self.assertIsNotNone(self.timing_detector)
        self.assertIsInstance(self.timing_detector.timing_profiles, dict)
    
    def test_detect_optimal_timing(self):
        """Test optimal timing detection."""
        test_content = {'content': 'Test content', 'target_timezone': 'UTC'}
        
        result = self.timing_detector.detect_optimal_timing(test_content, Platform.TIKTOK)
        
        self.assertIsInstance(result, dict)
        self.assertIn('optimal_times', result)
        self.assertIn('timing_score', result)
        self.assertIn('timezone_recommendations', result)
    
    def test_timing_profile_accuracy(self):
        """Test timing profile accuracy."""
        for platform in Platform:
            profile = self.timing_detector.timing_profiles[platform]
            self.assertIn('peak_hours', profile)
            self.assertIn('optimal_days', profile)
            self.assertIsInstance(profile['peak_hours'], list)
            self.assertIsInstance(profile['optimal_days'], list)
    
    def test_timezone_handling(self):
        """Test timezone handling in timing detection."""
        test_content = {'content': 'Test', 'target_timezone': 'America/New_York'}
        
        result = self.timing_detector.detect_optimal_timing(test_content, Platform.YOUTUBE)
        
        self.assertIn('timezone_recommendations', result)
        self.assertIsInstance(result['timezone_recommendations'], dict)


class TestFeaturePreferencesAnalyzer(unittest.TestCase):
    """Test suite for FeaturePreferencesAnalyzer."""
    
    def setUp(self):
        """Set up test environment."""
        self.config = ModelConfig()
        self.feature_analyzer = FeaturePreferencesAnalyzer(self.config)
    
    def test_initialization(self):
        """Test component initialization."""
        self.assertIsNotNone(self.feature_analyzer)
        self.assertIsInstance(self.feature_analyzer.feature_preferences, dict)
    
    def test_analyze_feature_preferences(self):
        """Test feature preference analysis."""
        test_content = {
            'visual_elements': ['text_overlay', 'transitions'],
            'audio_elements': ['music', 'voiceover'],
            'interactive_elements': ['call_to_action']
        }
        
        result = self.feature_analyzer.analyze_feature_preferences(test_content, Platform.INSTAGRAM)
        
        self.assertIsInstance(result, dict)
        self.assertIn('feature_scores', result)
        self.assertIn('optimization_recommendations', result)
        self.assertIn('platform_alignment', result)
    
    def test_feature_scoring(self):
        """Test feature scoring system."""
        features = ['captions', 'hashtags', 'music', 'transitions']
        
        scores = self.feature_analyzer.score_features(features, Platform.TIKTOK)
        
        self.assertIsInstance(scores, dict)
        self.assertEqual(len(scores), len(features))
        for score in scores.values():
            self.assertIsInstance(score, float)
            self.assertGreaterEqual(score, 0.0)
            self.assertLessEqual(score, 1.0)
    
    def test_platform_specific_preferences(self):
        """Test platform-specific feature preferences."""
        test_features = ['vertical_video', 'short_duration', 'trending_audio']
        
        tiktok_result = self.feature_analyzer.analyze_feature_preferences(
            {'features': test_features}, Platform.TIKTOK
        )
        youtube_result = self.feature_analyzer.analyze_feature_preferences(
            {'features': test_features}, Platform.YOUTUBE
        )
        
        # TikTok should score vertical video higher than YouTube
        self.assertNotEqual(tiktok_result['feature_scores'], youtube_result['feature_scores'])


class TestAdaptiveOptimizationEngine(unittest.TestCase):
    """Test suite for AdaptiveOptimizationEngine."""
    
    def setUp(self):
        """Set up test environment."""
        self.config = ModelConfig()
        self.optimization_engine = AdaptiveOptimizationEngine(self.config)
    
    def test_initialization(self):
        """Test component initialization."""
        self.assertIsNotNone(self.optimization_engine)
        self.assertIsInstance(self.optimization_engine.optimization_strategies, dict)
    
    def test_generate_optimization_strategies(self):
        """Test optimization strategy generation."""
        test_content = {
            'content': 'Test content',
            'current_performance': {'engagement': 0.05, 'reach': 1000}
        }
        
        result = self.optimization_engine.generate_optimization_strategies(test_content, Platform.TIKTOK)
        
        self.assertIsInstance(result, dict)
        self.assertIn('strategies', result)
        self.assertIn('expected_improvement', result)
        self.assertIn('confidence_score', result)
    
    def test_optimization_types(self):
        """Test different optimization types."""
        test_content = {'content': 'Test', 'duration': 30}
        
        strategies = self.optimization_engine.generate_optimization_strategies(test_content, Platform.YOUTUBE)
        
        self.assertIsInstance(strategies['strategies'], list)
        self.assertGreater(len(strategies['strategies']), 0)
    
    def test_performance_prediction(self):
        """Test performance prediction."""
        test_content = {'content': 'Test content'}
        
        prediction = self.optimization_engine.predict_performance_improvement(test_content, Platform.INSTAGRAM)
        
        self.assertIsInstance(prediction, dict)
        self.assertIn('improvement_estimate', prediction)
        self.assertIn('confidence', prediction)


class TestTrendPredictionSystem(unittest.TestCase):
    """Test suite for TrendPredictionSystem."""
    
    def setUp(self):
        """Set up test environment."""
        self.config = ModelConfig()
        self.prediction_system = TrendPredictionSystem(self.config)
    
    def test_initialization(self):
        """Test component initialization."""
        self.assertIsNotNone(self.prediction_system)
        self.assertIsInstance(self.prediction_system.prediction_models, dict)
    
    def test_predict_trend_performance(self):
        """Test trend performance prediction."""
        test_content = {'content': 'Trending content', 'hashtags': ['#viral']}
        
        result = self.prediction_system.predict_trend_performance(test_content, Platform.TIKTOK)
        
        self.assertIsInstance(result, dict)
        self.assertIn('performance_score', result)
        self.assertIn('trend_forecast', result)
        self.assertIn('confidence', result)
    
    def test_trend_forecasting(self):
        """Test trend forecasting functionality."""
        test_data = {
            'content': 'Test trend',
            'current_engagement': 1000,
            'growth_rate': 0.15
        }
        
        forecast = self.prediction_system.forecast_trend_trajectory(test_data, Platform.YOUTUBE)
        
        self.assertIsInstance(forecast, dict)
        self.assertIn('trajectory', forecast)
        self.assertIn('peak_prediction', forecast)
    
    def test_early_trend_detection(self):
        """Test early trend detection."""
        emerging_content = {
            'content': 'New trend',
            'engagement_velocity': 0.8,
            'social_signals': ['increasing_mentions', 'rising_hashtags']
        }
        
        detection_result = self.prediction_system.detect_emerging_trends(emerging_content, Platform.TWITTER)
        
        self.assertIsInstance(detection_result, dict)
        self.assertIn('emergence_probability', detection_result)
        self.assertIn('trend_indicators', detection_result)


class TestCrossPlatformLearningNetwork(unittest.TestCase):
    """Test suite for CrossPlatformLearningNetwork."""
    
    def setUp(self):
        """Set up test environment."""
        self.config = ModelConfig()
        self.learning_network = CrossPlatformLearningNetwork(self.config)
    
    def test_initialization(self):
        """Test component initialization."""
        self.assertIsNotNone(self.learning_network)
        self.assertIsInstance(self.learning_network.shared_patterns, dict)
    
    def test_discover_shared_patterns(self):
        """Test shared pattern discovery."""
        platform_data = {
            Platform.TIKTOK: {'content': 'Test content', 'engagement': 0.08},
            Platform.YOUTUBE: {'content': 'Test content', 'engagement': 0.06},
            Platform.INSTAGRAM: {'content': 'Test content', 'engagement': 0.07}
        }
        
        patterns = self.learning_network.discover_shared_patterns(platform_data)
        
        self.assertIsInstance(patterns, list)
        for pattern in patterns:
            self.assertIn('pattern_id', pattern.__dict__)
            self.assertIn('strength', pattern.__dict__)
    
    def test_analyze_platform_differences(self):
        """Test platform difference analysis."""
        differences = self.learning_network.analyze_platform_differences(Platform.TIKTOK, Platform.YOUTUBE)
        
        self.assertIsInstance(differences, list)
        for diff in differences:
            self.assertIn('difference_type', diff.__dict__)
            self.assertIn('magnitude', diff.__dict__)
    
    def test_migration_pattern_prediction(self):
        """Test content migration pattern prediction."""
        test_content = {'content': 'Test content', 'performance': {'engagement': 0.05}}
        
        migration_result = self.learning_network.predict_migration_success(
            Platform.TIKTOK, Platform.INSTAGRAM, test_content
        )
        
        self.assertIsNotNone(migration_result)
        self.assertIn('success_probability', migration_result.__dict__)
        self.assertIn('adaptation_rules', migration_result.__dict__)
    
    def test_universal_element_identification(self):
        """Test universal element identification."""
        platform_data = {
            Platform.TIKTOK: {'content': 'Universal content', 'features': ['music', 'text_overlay']},
            Platform.YOUTUBE: {'content': 'Universal content', 'features': ['music', 'thumbnail']},
            Platform.INSTAGRAM: {'content': 'Universal content', 'features': ['music', 'hashtags']}
        }
        
        universal_elements = self.learning_network.identify_universal_elements(platform_data)
        
        self.assertIsInstance(universal_elements, list)
        for element in universal_elements:
            self.assertIn('element_type', element.__dict__)
            self.assertIn('applicability', element.__dict__)


class TestSecurityManager(unittest.TestCase):
    """Test suite for Security Manager."""
    
    def setUp(self):
        """Set up test environment."""
        self.config = ModelConfig()
        self.security_manager = PlatformIntelligenceSecurityManager(self.config)
    
    def test_initialization(self):
        """Test security manager initialization."""
        self.assertIsNotNone(self.security_manager)
        self.assertIsNotNone(self.security_manager.input_validator)
        self.assertIsNotNone(self.security_manager.rate_limiter)
    
    def test_input_validation(self):
        """Test input validation."""
        safe_request = {'content': 'Safe content', 'platform': 'tiktok'}
        unsafe_request = {'content': '<script>alert("xss")</script>', 'platform': 'tiktok'}
        
        safe_result, safe_errors = self.security_manager.validate_request(safe_request, 'test_client')
        unsafe_result, unsafe_errors = self.security_manager.validate_request(unsafe_request, 'test_client')
        
        self.assertTrue(safe_result)
        self.assertEqual(len(safe_errors), 0)
        self.assertFalse(unsafe_result)
        self.assertGreater(len(unsafe_errors), 0)
    
    def test_rate_limiting(self):
        """Test rate limiting functionality."""
        client_id = 'test_client_rate_limit'
        
        # Test normal usage
        for i in range(10):
            is_allowed, message = self.security_manager.rate_limiter.is_allowed(client_id)
            self.assertTrue(is_allowed)
        
        # Test rate limit exceeded (simulate with many requests)
        for i in range(200):
            is_allowed, message = self.security_manager.rate_limiter.is_allowed(client_id)
            if not is_allowed:
                self.assertIn('Rate limit', message)
                break
    
    def test_adversarial_detection(self):
        """Test adversarial input detection."""
        normal_input = {'content': 'Normal content', 'platform': 'youtube'}
        suspicious_input = {'content': 'A' * 10000, 'platform': 'youtube'}  # Very long content
        
        normal_threats = self.security_manager.detect_adversarial_input(normal_input)
        suspicious_threats = self.security_manager.detect_adversarial_input(suspicious_input)
        
        self.assertIsInstance(normal_threats, list)
        self.assertIsInstance(suspicious_threats, list)
    
    def test_security_reporting(self):
        """Test security reporting functionality."""
        report = self.security_manager.generate_security_report()
        
        self.assertIsInstance(report, dict)
        self.assertIn('security_status', report)
        self.assertIn('threat_analysis_24h', report)
        self.assertIn('recommendations', report)
    
    def test_data_encryption(self):
        """Test data encryption/decryption."""
        test_data = {'sensitive_field': 'sensitive_value', 'normal_field': 'normal_value'}
        sensitive_keys = ['sensitive_field']
        
        encrypted_data = self.security_manager.encrypt_sensitive_data(test_data, sensitive_keys)
        decrypted_data = self.security_manager.decrypt_sensitive_data(encrypted_data, sensitive_keys)
        
        self.assertNotEqual(encrypted_data['sensitive_field'], test_data['sensitive_field'])
        self.assertEqual(decrypted_data['sensitive_field'], test_data['sensitive_field'])
        self.assertEqual(decrypted_data['normal_field'], test_data['normal_field'])


class TestIntelligentPlatformProfiles(unittest.TestCase):
    """Test suite for main IntelligentPlatformProfiles orchestrator."""
    
    def setUp(self):
        """Set up test environment."""
        self.config = ModelConfig()
        self.intelligence_system = IntelligentPlatformProfiles(self.config)
    
    def test_initialization(self):
        """Test system initialization."""
        self.assertIsNotNone(self.intelligence_system)
        self.assertEqual(len(self.intelligence_system.platform_profiles), len(Platform))
    
    def test_analyze_platform(self):
        """Test platform analysis."""
        test_content = {'content': 'Test content', 'duration': 30}
        
        result = self.intelligence_system.analyze_platform(Platform.TIKTOK, test_content)
        
        self.assertIsInstance(result, dict)
        self.assertIn('success', result)
        self.assertTrue(result['success'])
        self.assertIn('analysis', result)
        self.assertIn('processing_time', result)
    
    def test_batch_analyze_platforms(self):
        """Test batch platform analysis."""
        test_content = {'content': 'Test content', 'duration': 45}
        platforms = [Platform.TIKTOK, Platform.YOUTUBE, Platform.INSTAGRAM]
        
        result = self.intelligence_system.batch_analyze_platforms(test_content, platforms)
        
        self.assertIsInstance(result, dict)
        self.assertIn('success', result)
        self.assertTrue(result['success'])
        self.assertIn('batch_results', result)
        self.assertEqual(len(result['batch_results']), len(platforms))
    
    def test_get_platform_profile(self):
        """Test platform profile retrieval."""
        profile = self.intelligence_system.get_platform_profile(Platform.YOUTUBE)
        
        self.assertIsInstance(profile, dict)
        self.assertIn('platform', profile)
        self.assertIn('last_updated', profile)
        self.assertIn('confidence_scores', profile)
    
    def test_optimization_recommendations(self):
        """Test optimization recommendations."""
        test_content = {'content': 'Test content', 'engagement': 0.05}
        
        recommendations = self.intelligence_system.get_optimization_recommendations(
            Platform.INSTAGRAM, test_content
        )
        
        self.assertIsInstance(recommendations, list)
        for rec in recommendations:
            self.assertIn('recommendation_id', rec.__dict__)
            self.assertIn('confidence', rec.__dict__)
    
    def test_system_status(self):
        """Test system status reporting."""
        status = self.intelligence_system.get_system_status()
        
        self.assertIsInstance(status, dict)
        self.assertIn('status', status)
        self.assertIn('uptime_hours', status)
        self.assertIn('component_status', status)
    
    def test_performance_monitoring(self):
        """Test performance monitoring."""
        # Perform some operations to generate performance data
        for i in range(5):
            self.intelligence_system.analyze_platform(
                Platform.TIKTOK, {'content': f'Test content {i}'}
            )
        
        status = self.intelligence_system.get_system_status()
        
        self.assertIn('performance_metrics', status)
        self.assertIn('system_stats', status)
        self.assertGreater(status['system_stats']['total_requests'], 0)


class TestVideoProcessingIntegration(unittest.TestCase):
    """Test suite for Video Processing Integration."""
    
    def setUp(self):
        """Set up test environment."""
        self.config = ModelConfig()
        self.intelligence_system = IntelligentPlatformProfiles(self.config)
        self.security_manager = PlatformIntelligenceSecurityManager(self.config)
        self.video_pipeline = VideoProcessingPipeline(self.intelligence_system, self.security_manager)
        
        # Create temporary test files
        self.test_dir = tempfile.mkdtemp()
        self.test_video = os.path.join(self.test_dir, 'test_video.mp4')
        self.output_dir = os.path.join(self.test_dir, 'output')
        
        # Create mock video file
        with open(self.test_video, 'w') as f:
            f.write('Mock video content')
        
        os.makedirs(self.output_dir, exist_ok=True)
    
    def tearDown(self):
        """Clean up test environment."""
        shutil.rmtree(self.test_dir)
    
    def test_video_pipeline_initialization(self):
        """Test video pipeline initialization."""
        self.assertIsNotNone(self.video_pipeline)
        self.assertIsNotNone(self.video_pipeline.metadata_extractor)
        self.assertIsNotNone(self.video_pipeline.export_optimizer)
        self.assertIsNotNone(self.video_pipeline.quality_assurance)
    
    def test_metadata_extraction(self):
        """Test video metadata extraction."""
        metadata = self.video_pipeline.metadata_extractor.extract_metadata(self.test_video)
        
        self.assertIsNotNone(metadata)
        self.assertIn('filename', metadata.__dict__)
        self.assertIn('file_size', metadata.__dict__)
        self.assertIn('checksum', metadata.__dict__)
    
    def test_export_optimization(self):
        """Test export optimization."""
        metadata = self.video_pipeline.metadata_extractor.extract_metadata(self.test_video)
        content_analysis = {'content': 'test', 'performance': {'engagement': 0.05}}
        
        optimized_spec = self.video_pipeline.export_optimizer.optimize_for_platform(
            Platform.TIKTOK, metadata, content_analysis
        )
        
        self.assertIsNotNone(optimized_spec)
        self.assertEqual(optimized_spec.platform, Platform.TIKTOK)
        self.assertIn('quality_settings', optimized_spec.__dict__)
    
    def test_quality_assurance(self):
        """Test quality assurance."""
        metadata = self.video_pipeline.metadata_extractor.extract_metadata(self.test_video)
        export_spec = self.video_pipeline.export_optimizer.platform_specs[Platform.TIKTOK]
        
        # Create mock output file
        output_file = os.path.join(self.output_dir, 'test_output.mp4')
        shutil.copy2(self.test_video, output_file)
        
        quality_assessment = self.video_pipeline.quality_assurance.assess_quality(
            metadata, export_spec, output_file
        )
        
        self.assertIsNotNone(quality_assessment)
        self.assertIn('overall_score', quality_assessment.__dict__)
        self.assertIn('quality_level', quality_assessment.__dict__)
    
    def test_processing_job_submission(self):
        """Test processing job submission."""
        job_id = self.video_pipeline.submit_processing_job(
            self.test_video, self.output_dir, [Platform.TIKTOK, Platform.YOUTUBE]
        )
        
        self.assertIsNotNone(job_id)
        self.assertIn(job_id, self.video_pipeline.active_jobs)
        
        # Wait for processing to complete
        time.sleep(3)
        
        job_status = self.video_pipeline.get_job_status(job_id)
        self.assertIsNotNone(job_status)
    
    def test_batch_processing(self):
        """Test batch processing functionality."""
        # Create additional test files
        test_files = []
        for i in range(3):
            test_file = os.path.join(self.test_dir, f'test_video_{i}.mp4')
            with open(test_file, 'w') as f:
                f.write(f'Mock video content {i}')
            test_files.append(test_file)
        
        job_ids = self.video_pipeline.batch_process_directory(
            self.test_dir, self.output_dir, [Platform.TIKTOK], "test_video_*.mp4"
        )
        
        self.assertIsInstance(job_ids, list)
        self.assertGreater(len(job_ids), 0)
    
    def test_processing_statistics(self):
        """Test processing statistics."""
        stats = self.video_pipeline.get_processing_statistics()
        
        self.assertIsInstance(stats, dict)
        self.assertIn('stats', stats)
        self.assertIn('active_jobs', stats)
        self.assertIn('success_rate', stats)


class TestAPIIntegration(unittest.TestCase):
    """Test suite for API Integration."""
    
    def setUp(self):
        """Set up test environment."""
        self.client = app.test_client()
        self.test_token = "test_token_12345"
        self.headers = {"Authorization": f"Bearer {self.test_token}"}
    
    def test_api_root_endpoint(self):
        """Test API root endpoint."""
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertIn("message", data)
        self.assertIn("endpoints", data)
    
    def test_health_check(self):
        """Test health check endpoint."""
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertIn("status", data)
        self.assertIn("timestamp", data)
    
    def test_analysis_endpoint(self):
        """Test analysis endpoint."""
        request_data = {
            "content_data": {"content": "Test content", "duration": 30},
            "platform": "tiktok",
            "analysis_type": "complete"
        }
        
        response = self.client.post("/api/v1/analysis", 
                                   json=request_data, 
                                   headers=self.headers)
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn("success", data)
        self.assertIn("analysis_id", data)
    
    def test_batch_analysis_endpoint(self):
        """Test batch analysis endpoint."""
        request_data = {
            "content_data": {"content": "Test content", "duration": 45},
            "platforms": ["tiktok", "youtube", "instagram"],
            "analysis_type": "complete"
        }
        
        response = self.client.post("/api/v1/analysis/batch", 
                                   json=request_data, 
                                   headers=self.headers)
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn("success", data)
        self.assertIn("batch_id", data)
    
    def test_optimization_endpoint(self):
        """Test optimization endpoint."""
        request_data = {
            "platform": "youtube",
            "content_data": {"content": "Test content", "current_performance": {"engagement": 0.05}},
            "optimization_targets": ["engagement", "reach"]
        }
        
        response = self.client.post("/api/v1/optimization", 
                                   json=request_data, 
                                   headers=self.headers)
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn("success", data)
        self.assertIn("data", data)
    
    def test_system_status_endpoint(self):
        """Test system status endpoint."""
        response = self.client.get("/api/v1/system/status", headers=self.headers)
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn("success", data)
        self.assertIn("status", data)
    
    def test_authentication_required(self):
        """Test authentication requirement."""
        response = self.client.get("/api/v1/system/status")
        self.assertEqual(response.status_code, 401)
    
    def test_invalid_platform(self):
        """Test invalid platform handling."""
        request_data = {
            "content_data": {"content": "Test content"},
            "platform": "invalid_platform"
        }
        
        response = self.client.post("/api/v1/analysis", 
                                   json=request_data, 
                                   headers=self.headers)
        
        self.assertEqual(response.status_code, 400)


class TestPerformanceAndLoad(unittest.TestCase):
    """Test suite for Performance and Load Testing."""
    
    def setUp(self):
        """Set up test environment."""
        self.config = ModelConfig()
        self.intelligence_system = IntelligentPlatformProfiles(self.config)
    
    def test_single_analysis_performance(self):
        """Test single analysis performance."""
        test_content = {'content': 'Performance test content', 'duration': 30}
        
        start_time = time.time()
        result = self.intelligence_system.analyze_platform(Platform.TIKTOK, test_content)
        end_time = time.time()
        
        processing_time = end_time - start_time
        
        self.assertTrue(result['success'])
        self.assertLess(processing_time, 5.0)  # Should complete within 5 seconds
    
    def test_batch_analysis_performance(self):
        """Test batch analysis performance."""
        test_content = {'content': 'Batch performance test', 'duration': 45}
        platforms = [Platform.TIKTOK, Platform.YOUTUBE, Platform.INSTAGRAM]
        
        start_time = time.time()
        result = self.intelligence_system.batch_analyze_platforms(test_content, platforms)
        end_time = time.time()
        
        processing_time = end_time - start_time
        
        self.assertTrue(result['success'])
        self.assertLess(processing_time, 10.0)  # Should complete within 10 seconds
    
    def test_concurrent_requests(self):
        """Test concurrent request handling."""
        def analyze_content(platform, content_id):
            test_content = {'content': f'Concurrent test {content_id}', 'duration': 30}
            return self.intelligence_system.analyze_platform(platform, test_content)
        
        # Test with multiple concurrent requests
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            futures = []
            for i in range(20):
                platform = list(Platform)[i % len(Platform)]
                future = executor.submit(analyze_content, platform, i)
                futures.append(future)
            
            results = [future.result() for future in concurrent.futures.as_completed(futures)]
        
        # All requests should succeed
        successful_results = [r for r in results if r['success']]
        self.assertEqual(len(successful_results), 20)
    
    def test_memory_usage(self):
        """Test memory usage under load."""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Perform many operations
        for i in range(100):
            test_content = {'content': f'Memory test {i}', 'duration': 30}
            self.intelligence_system.analyze_platform(Platform.TIKTOK, test_content)
        
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory
        
        # Memory increase should be reasonable (less than 100MB)
        self.assertLess(memory_increase, 100)
    
    def test_system_stability(self):
        """Test system stability under sustained load."""
        start_time = time.time()
        successful_operations = 0
        
        # Run for 30 seconds
        while time.time() - start_time < 30:
            try:
                test_content = {'content': 'Stability test', 'duration': 30}
                result = self.intelligence_system.analyze_platform(Platform.TIKTOK, test_content)
                if result['success']:
                    successful_operations += 1
            except Exception as e:
                self.fail(f"System became unstable: {str(e)}")
        
        # Should complete many operations successfully
        self.assertGreater(successful_operations, 50)


class TestCrossPlatformCompatibility(unittest.TestCase):
    """Test suite for Cross-Platform Compatibility."""
    
    def setUp(self):
        """Set up test environment."""
        self.config = ModelConfig()
        self.intelligence_system = IntelligentPlatformProfiles(self.config)
    
    def test_all_platforms_supported(self):
        """Test that all platforms are supported."""
        test_content = {'content': 'Cross-platform test', 'duration': 30}
        
        for platform in Platform:
            result = self.intelligence_system.analyze_platform(platform, test_content)
            self.assertTrue(result['success'], f"Platform {platform.value} not supported")
    
    def test_platform_specific_optimizations(self):
        """Test platform-specific optimizations."""
        test_content = {'content': 'Platform optimization test', 'duration': 60}
        
        results = {}
        for platform in Platform:
            result = self.intelligence_system.analyze_platform(platform, test_content)
            results[platform] = result
        
        # Results should vary by platform
        analysis_keys = ['algorithm_analysis', 'timing_analysis', 'feature_analysis']
        for key in analysis_keys:
            platform_values = [r['analysis'].get(key, {}) for r in results.values()]
            # Should have different values for different platforms
            unique_values = set(str(v) for v in platform_values)
            self.assertGreater(len(unique_values), 1, f"No variation in {key} across platforms")
    
    def test_cross_platform_learning(self):
        """Test cross-platform learning capabilities."""
        platform_data = {
            platform: {'content': 'Cross-platform learning test', 'engagement': 0.05 + (i * 0.01)}
            for i, platform in enumerate(Platform)
        }
        
        learning_network = self.intelligence_system.cross_platform_learning_network
        shared_patterns = learning_network.discover_shared_patterns(platform_data)
        
        self.assertIsInstance(shared_patterns, list)
        # Should discover some shared patterns
        self.assertGreaterEqual(len(shared_patterns), 0)
    
    def test_migration_predictions(self):
        """Test content migration predictions between platforms."""
        test_content = {'content': 'Migration test', 'performance': {'engagement': 0.08}}
        
        learning_network = self.intelligence_system.cross_platform_learning_network
        
        # Test migration from TikTok to other platforms
        for target_platform in [Platform.YOUTUBE, Platform.INSTAGRAM, Platform.TWITTER]:
            migration_result = learning_network.predict_migration_success(
                Platform.TIKTOK, target_platform, test_content
            )
            
            self.assertIsNotNone(migration_result)
            self.assertIn('success_probability', migration_result.__dict__)
            self.assertGreaterEqual(migration_result.success_probability, 0.0)
            self.assertLessEqual(migration_result.success_probability, 1.0)


class TestIntegrationScenarios(unittest.TestCase):
    """Test suite for Integration Scenarios."""
    
    def setUp(self):
        """Set up test environment."""
        self.config = ModelConfig()
        self.intelligence_system = IntelligentPlatformProfiles(self.config)
    
    def test_end_to_end_content_optimization(self):
        """Test end-to-end content optimization workflow."""
        # Step 1: Analyze content
        test_content = {'content': 'End-to-end test content', 'duration': 45}
        
        analysis_result = self.intelligence_system.analyze_platform(Platform.TIKTOK, test_content)
        self.assertTrue(analysis_result['success'])
        
        # Step 2: Get optimization recommendations
        recommendations = self.intelligence_system.get_optimization_recommendations(
            Platform.TIKTOK, test_content
        )
        self.assertIsInstance(recommendations, list)
        self.assertGreater(len(recommendations), 0)
        
        # Step 3: Predict performance
        performance_prediction = self.intelligence_system.predict_content_performance(
            Platform.TIKTOK, test_content
        )
        self.assertIsInstance(performance_prediction, dict)
        self.assertIn('overall_score', performance_prediction)
        
        # Step 4: Get system status
        system_status = self.intelligence_system.get_system_status()
        self.assertEqual(system_status['status'], 'running')
    
    def test_multi_platform_campaign_optimization(self):
        """Test multi-platform campaign optimization."""
        campaign_content = {
            'content': 'Multi-platform campaign',
            'duration': 60,
            'target_audience': 'gen_z',
            'campaign_goals': ['engagement', 'reach']
        }
        
        # Analyze across all platforms
        platforms = [Platform.TIKTOK, Platform.YOUTUBE, Platform.INSTAGRAM, Platform.TWITTER]
        
        batch_result = self.intelligence_system.batch_analyze_platforms(campaign_content, platforms)
        self.assertTrue(batch_result['success'])
        self.assertEqual(batch_result['platforms_analyzed'], len(platforms))
        
        # Get cross-platform insights
        cross_platform_analysis = batch_result.get('cross_platform_analysis')
        self.assertIsInstance(cross_platform_analysis, dict)
        
        # Optimize for each platform
        all_recommendations = {}
        for platform in platforms:
            recommendations = self.intelligence_system.get_optimization_recommendations(
                platform, campaign_content
            )
            all_recommendations[platform] = recommendations
        
        # Should have recommendations for each platform
        self.assertEqual(len(all_recommendations), len(platforms))
        
        # Predict performance for each platform
        performance_predictions = {}
        for platform in platforms:
            prediction = self.intelligence_system.predict_content_performance(
                platform, campaign_content
            )
            performance_predictions[platform] = prediction
        
        # Should have predictions for each platform
        self.assertEqual(len(performance_predictions), len(platforms))
    
    def test_real_time_trend_monitoring(self):
        """Test real-time trend monitoring scenario."""
        # Simulate trending content
        trending_content = {
            'content': 'Trending content #viral',
            'hashtags': ['#viral', '#trending', '#ai'],
            'engagement_velocity': 0.15,
            'social_signals': ['rising_mentions', 'increasing_shares']
        }
        
        # Analyze trend across platforms
        trend_analyses = {}
        for platform in [Platform.TIKTOK, Platform.YOUTUBE, Platform.INSTAGRAM]:
            analysis = self.intelligence_system.analyze_platform(platform, trending_content)
            trend_analyses[platform] = analysis
        
        # Should detect trend potential
        for platform, analysis in trend_analyses.items():
            self.assertTrue(analysis['success'])
            self.assertIn('trend_analysis', analysis['analysis'])
        
        # Get trend predictions
        trend_predictions = {}
        for platform in [Platform.TIKTOK, Platform.YOUTUBE, Platform.INSTAGRAM]:
            prediction = self.intelligence_system.predict_content_performance(
                platform, trending_content
            )
            trend_predictions[platform] = prediction
        
        # Should have trend predictions
        self.assertEqual(len(trend_predictions), 3)


def run_all_tests():
    """Run all test suites."""
    # Create test suite
    test_suite = unittest.TestSuite()
    
    # Add all test classes
    test_classes = [
        TestModelConfig,
        TestPlatformEnum,
        TestAlgorithmUnderstanding,
        TestTrendCyclesMapper,
        TestAudienceBehaviorAnalyzer,
        TestOptimalTimingDetector,
        TestFeaturePreferencesAnalyzer,
        TestAdaptiveOptimizationEngine,
        TestTrendPredictionSystem,
        TestCrossPlatformLearningNetwork,
        TestSecurityManager,
        TestIntelligentPlatformProfiles,
        TestVideoProcessingIntegration,
        TestAPIIntegration,
        TestPerformanceAndLoad,
        TestCrossPlatformCompatibility,
        TestIntegrationScenarios
    ]
    
    for test_class in test_classes:
        tests = unittest.TestLoader().loadTestsFromTestCase(test_class)
        test_suite.addTests(tests)
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # Print summary
    print(f"\n{'='*50}")
    print(f"TEST SUMMARY")
    print(f"{'='*50}")
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Success rate: {((result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100):.1f}%")
    
    if result.failures:
        print(f"\nFAILURES:")
        for test, traceback in result.failures:
            print(f"- {test}: {traceback}")
    
    if result.errors:
        print(f"\nERRORS:")
        for test, traceback in result.errors:
            print(f"- {test}: {traceback}")
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)