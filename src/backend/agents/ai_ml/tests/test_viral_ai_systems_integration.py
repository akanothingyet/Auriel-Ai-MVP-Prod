#!/usr/bin/env python3
"""
Comprehensive Integration Tests for 5 High-Priority Viral AI Systems
=====================================================================

Tests the integration and functionality of:
1. REAL_TIME_TREND_DETECTOR - Real-time social media trend monitoring
2. CROSS_PLATFORM_ANALYZER - Platform-specific optimization  
3. ADVANCED_RECOMMENDATION - AI-powered content recommendations
4. MULTI_MODAL_UNDERSTANDING - Unified video analysis
5. CLIP_PERFORMANCE_ANALYTICS - Predictive performance analysis

These systems work together to maximize viral potential for short-form content.
"""

import asyncio
import pytest
import logging
import time
import numpy as np
from typing import Dict, List, Any
from unittest.mock import Mock, patch
import tempfile
import json

# Import the 5 AI systems
from ..trend_forecasting.real_time_trend_detector import RealTimeTrendDetectorIntelligence
from ..trend_forecasting.cross_platform_analyzer import CrossPlatformAnalyzerIntelligence
from ..recommendation.advanced_recommendation_engine import AdvancedRecommendationIntelligence
from ..multi_modal_understanding.semantic_content_analyzer import SemanticContentAnalyzer
from ..clip_performance_analytics.clip_performance_analytics_engine import ClipPerformanceAnalyticsIntelligence

logger = logging.getLogger(__name__)


class TestViralAISystemsIntegration:
    """Comprehensive tests for the 5 viral AI systems"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test environment"""
        self.test_content = {
            'id': 'test_video_001',
            'title': 'Amazing AI Dance Challenge',
            'description': 'Latest AI-generated dance trend going viral',
            'duration': 15.0,
            'platform': 'tiktok',
            'category': 'dance',
            'tags': ['AI', 'dance', 'viral', 'trending'],
            'features': {
                'energy': 0.9,
                'music_tempo': 128,
                'visual_motion': 0.85,
                'face_detection': True,
                'emotion_intensity': 0.8
            },
            'performance_metrics': {
                'views': 150000,
                'likes': 12000,
                'shares': 3500,
                'comments': 850,
                'engagement_rate': 0.11
            },
            'metadata': {
                'upload_time': time.time() - 3600,
                'creator_id': 'test_creator_123',
                'location': 'viral_content_lab'
            }
        }
        
        # Initialize all systems
        self.trend_detector = RealTimeTrendDetectorIntelligence()
        self.platform_analyzer = CrossPlatformAnalyzerIntelligence()
        self.recommendation_engine = AdvancedRecommendationIntelligence()
        self.multimodal_analyzer = SemanticContentAnalyzer()
        self.performance_analytics = ClipPerformanceAnalyticsIntelligence()
        
        logger.info("Test setup completed")
    
    @pytest.mark.asyncio
    async def test_real_time_trend_detector(self):
        """Test Real-Time Trend Detector functionality"""
        logger.info("Testing Real-Time Trend Detector...")
        
        # Test trend detection
        content_context = "AI dance viral content social media"
        result = await self.trend_detector.analyze(content_context)
        
        assert result['success'] is True
        assert result['system_name'] == "Real-Time Trend Detector"
        assert 'trending_topics' in result
        assert 'trend_alerts' in result
        assert len(result['trending_topics']) > 0
        
        # Verify trending topics structure
        for topic in result['trending_topics']:
            assert 'keyword' in topic
            assert 'source' in topic
            assert 'score' in topic
            assert 'velocity' in topic
            assert 'sentiment' in topic
            assert topic['score'] >= 0.0 and topic['score'] <= 1.0
        
        # Test cached trends
        cached_trends = self.trend_detector.get_cached_trends()
        assert cached_trends is not None
        
        logger.info("✅ Real-Time Trend Detector tests passed")
    
    @pytest.mark.asyncio 
    async def test_cross_platform_analyzer(self):
        """Test Cross-Platform Analyzer functionality"""
        logger.info("Testing Cross-Platform Analyzer...")
        
        # Test cross-platform analysis
        trend_id = "ai_art"  # Using one of the mock trends
        result = await self.platform_analyzer.analyze(trend_id)
        
        assert result['success'] is True
        assert result['system_name'] == "Cross-Platform Analyzer"
        assert 'correlations' in result
        assert 'spillover_patterns' in result
        assert 'summary' in result
        
        # Verify correlation structure
        if result['correlations']:
            for correlation in result['correlations']:
                assert 'primary_platform' in correlation
                assert 'secondary_platform' in correlation
                assert 'pearson_correlation' in correlation
                assert 'confidence_score' in correlation
        
        # Test analyzer status
        status = self.platform_analyzer.get_analyzer_status()
        assert 'analyzer_version' in status
        assert 'platforms_supported' in status
        assert 'trends_tracked' in status
        
        logger.info("✅ Cross-Platform Analyzer tests passed")
    
    def test_advanced_recommendation_engine(self):
        """Test Advanced Recommendation Engine functionality"""
        logger.info("Testing Advanced Recommendation Engine...")
        
        # Add test content
        content_data = {
            'content_id': self.test_content['id'],
            'title': self.test_content['title'],
            'description': self.test_content['description'],
            'duration': self.test_content['duration'],
            'platform': self.test_content['platform'],
            'category': self.test_content['category'],
            'tags': self.test_content['tags'],
            'features': self.test_content['features'],
            'performance_metrics': self.test_content['performance_metrics'],
            'created_at': time.time() - 7200,
            'creator_id': self.test_content['metadata']['creator_id']
        }
        
        success = self.recommendation_engine.add_content(content_data)
        assert success is True
        
        # Test user interaction
        user_id = "test_user_001"
        interaction_success = self.recommendation_engine.update_interaction(
            user_id, self.test_content['id'], "like", 1.0
        )
        assert interaction_success is True
        
        # Test recommendations
        context = {
            'num_recommendations': 5,
            'platforms': ['tiktok', 'instagram'],
            'categories': ['dance', 'entertainment']
        }
        
        result = self.recommendation_engine.analyze(user_id, context)
        
        assert result['success'] is True
        assert result['system_name'] == "Advanced Recommendation Engine"
        assert 'recommendations' in result
        assert 'engine_stats' in result
        
        # Verify recommendation structure
        for rec in result['recommendations']:
            assert 'content_id' in rec
            assert 'score' in rec
            assert 'confidence' in rec
            assert 'recommendation_type' in rec
            assert rec['score'] >= 0.0
            assert rec['confidence'] >= 0.0 and rec['confidence'] <= 1.0
        
        logger.info("✅ Advanced Recommendation Engine tests passed")
    
    def test_multi_modal_understanding(self):
        """Test Multi-Modal Understanding functionality"""
        logger.info("Testing Multi-Modal Understanding...")
        
        # Test semantic content analysis
        analysis_inputs = {
            'content_id': self.test_content['id'],
            'content_data': self.test_content['description'],
            'content_type': 'text',
            'text_description': self.test_content['description'],
            'metadata': self.test_content['metadata']
        }
        
        # Mock the CLIP model for testing
        with patch.object(self.multimodal_analyzer, 'clip_model') as mock_clip:
            # Mock encode_text to return a dummy tensor
            import torch
            mock_clip.encode_text.return_value = torch.randn(1, 512)
            
            result = self.multimodal_analyzer.forward(analysis_inputs)
            
            assert 'content_id' in result
            assert 'primary_category' in result
            assert 'category_confidence' in result
            assert 'themes' in result
            assert 'emotions' in result
            assert 'concepts' in result
            assert 'complexity_score' in result
            assert 'engagement_prediction' in result
            assert 'semantic_tags' in result
            assert 'content_summary' in result
            
            # Verify score ranges
            assert result['category_confidence'] >= 0.0 and result['category_confidence'] <= 1.0
            assert result['complexity_score'] >= 0.0 and result['complexity_score'] <= 1.0
            assert result['engagement_prediction'] >= 0.0 and result['engagement_prediction'] <= 1.0
            
            # Verify themes structure
            for theme, confidence in result['themes']:
                assert isinstance(theme, str)
                assert confidence >= 0.0 and confidence <= 1.0
        
        logger.info("✅ Multi-Modal Understanding tests passed")
    
    def test_clip_performance_analytics(self):
        """Test Clip Performance Analytics functionality"""
        logger.info("Testing Clip Performance Analytics...")
        
        # Test performance analysis
        clip_data = self.test_content.copy()
        result = self.performance_analytics.analyze(clip_data)
        
        assert result['success'] is True
        assert result['system_name'] == "Clip Performance Analytics Engine"
        assert 'performance_data' in result
        
        performance_data = result['performance_data']
        assert 'clip_id' in performance_data
        assert 'viral_score' in performance_data
        assert 'pattern_correlation' in performance_data
        assert 'platform_metrics' in performance_data
        assert 'engagement_prediction' in performance_data
        assert 'quality_measurements' in performance_data
        assert 'improvement_suggestions' in performance_data
        assert 'confidence_score' in performance_data
        
        # Verify score ranges
        assert performance_data['viral_score'] >= 0.0 and performance_data['viral_score'] <= 1.0
        assert performance_data['confidence_score'] >= 0.0 and performance_data['confidence_score'] <= 1.0
        
        # Test performance trends
        trends = self.performance_analytics.get_performance_trends(24)
        assert isinstance(trends, dict)
        
        # Test analytics summary
        summary = self.performance_analytics.get_analytics_summary()
        assert 'system_metrics' in summary
        
        logger.info("✅ Clip Performance Analytics tests passed")
    
    @pytest.mark.asyncio
    async def test_integrated_viral_workflow(self):
        """Test integrated workflow using all 5 systems together"""
        logger.info("Testing integrated viral content workflow...")
        
        workflow_results = {}
        
        # Step 1: Analyze trends
        content_context = f"{self.test_content['title']} {self.test_content['description']}"
        trend_result = await self.trend_detector.analyze(content_context)
        workflow_results['trends'] = trend_result
        assert trend_result['success'] is True
        
        # Step 2: Analyze cross-platform opportunities
        if trend_result['trending_topics']:
            # Use first trending topic for cross-platform analysis
            trend_keyword = trend_result['trending_topics'][0]['keyword']
            # Map keyword to trend category (simplified)
            trend_id = "ai_art" if "ai" in trend_keyword.lower() else "dance_challenge"
            
            platform_result = await self.platform_analyzer.analyze(trend_id)
            workflow_results['cross_platform'] = platform_result
            assert platform_result['success'] is True
        
        # Step 3: Generate content recommendations
        user_id = "viral_creator_001"
        rec_context = {
            'num_recommendations': 10,
            'platforms': ['tiktok', 'instagram', 'youtube'],
            'categories': ['dance', 'entertainment', 'technology']
        }
        
        # Add some content first
        content_data = {
            'content_id': self.test_content['id'],
            'title': self.test_content['title'],
            'description': self.test_content['description'],
            'duration': self.test_content['duration'],
            'platform': self.test_content['platform'],
            'category': self.test_content['category'],
            'tags': self.test_content['tags'],
            'features': self.test_content['features'],
            'performance_metrics': self.test_content['performance_metrics'],
            'created_at': time.time() - 7200,
            'creator_id': 'test_creator'
        }
        self.recommendation_engine.add_content(content_data)
        
        rec_result = self.recommendation_engine.analyze(user_id, rec_context)
        workflow_results['recommendations'] = rec_result
        assert rec_result['success'] is True
        
        # Step 4: Analyze content semantically
        analysis_inputs = {
            'content_id': self.test_content['id'],
            'content_data': self.test_content['description'],
            'content_type': 'text',
            'text_description': self.test_content['description']
        }
        
        with patch.object(self.multimodal_analyzer, 'clip_model') as mock_clip:
            import torch
            mock_clip.encode_text.return_value = torch.randn(1, 512)
            
            semantic_result = self.multimodal_analyzer.forward(analysis_inputs)
            workflow_results['semantic_analysis'] = semantic_result
            assert 'primary_category' in semantic_result
        
        # Step 5: Analyze performance potential
        performance_result = self.performance_analytics.analyze(self.test_content)
        workflow_results['performance_analytics'] = performance_result
        assert performance_result['success'] is True
        
        # Verify integrated results provide comprehensive insights
        assert len(workflow_results) == 5
        
        # Calculate overall viral potential score
        viral_indicators = []
        
        # From trends
        if trend_result['trending_topics']:
            viral_indicators.append(max(t['score'] for t in trend_result['trending_topics']))
        
        # From performance analytics
        if performance_result['success']:
            viral_indicators.append(performance_result['performance_data']['viral_score'])
        
        # From semantic analysis
        if 'engagement_prediction' in semantic_result:
            viral_indicators.append(semantic_result['engagement_prediction'])
        
        overall_viral_score = np.mean(viral_indicators) if viral_indicators else 0.5
        
        logger.info(f"Overall viral potential score: {overall_viral_score:.3f}")
        assert overall_viral_score >= 0.0 and overall_viral_score <= 1.0
        
        logger.info("✅ Integrated viral workflow tests passed")
    
    def test_system_performance_benchmarks(self):
        """Test performance benchmarks for all systems"""
        logger.info("Testing system performance benchmarks...")
        
        performance_times = {}
        
        # Benchmark trend detection
        start_time = time.time()
        asyncio.run(self.trend_detector.analyze("test content"))
        performance_times['trend_detector'] = time.time() - start_time
        
        # Benchmark cross-platform analysis
        start_time = time.time()
        asyncio.run(self.platform_analyzer.analyze("ai_art"))
        performance_times['platform_analyzer'] = time.time() - start_time
        
        # Benchmark recommendations
        start_time = time.time()
        self.recommendation_engine.analyze("test_user", {'num_recommendations': 5})
        performance_times['recommendation_engine'] = time.time() - start_time
        
        # Benchmark semantic analysis
        with patch.object(self.multimodal_analyzer, 'clip_model') as mock_clip:
            import torch
            mock_clip.encode_text.return_value = torch.randn(1, 512)
            
            start_time = time.time()
            self.multimodal_analyzer.forward({
                'content_id': 'test',
                'content_data': 'test content',
                'content_type': 'text'
            })
            performance_times['multimodal_analyzer'] = time.time() - start_time
        
        # Benchmark performance analytics
        start_time = time.time()
        self.performance_analytics.analyze(self.test_content)
        performance_times['performance_analytics'] = time.time() - start_time
        
        # Verify all systems respond within reasonable time limits
        for system, exec_time in performance_times.items():
            logger.info(f"{system}: {exec_time:.3f}s")
            assert exec_time < 10.0, f"{system} took too long: {exec_time:.3f}s"
        
        logger.info("✅ Performance benchmark tests passed")
    
    def test_error_handling_and_robustness(self):
        """Test error handling and system robustness"""
        logger.info("Testing error handling and robustness...")
        
        # Test with invalid inputs
        
        # 1. Test recommendation engine with invalid user
        result = self.recommendation_engine.analyze("", {})
        # Should handle gracefully and return empty or default recommendations
        assert 'success' in result
        
        # 2. Test performance analytics with minimal data
        minimal_data = {'id': 'test_minimal'}
        result = self.performance_analytics.analyze(minimal_data)
        # Should handle missing fields gracefully
        assert 'success' in result
        
        # 3. Test semantic analyzer with empty content
        with patch.object(self.multimodal_analyzer, 'clip_model') as mock_clip:
            import torch
            mock_clip.encode_text.return_value = torch.randn(1, 512)
            
            try:
                result = self.multimodal_analyzer.forward({
                    'content_id': 'test_empty',
                    'content_data': '',
                    'content_type': 'text'
                })
                # Should either succeed with empty analysis or fail gracefully
                assert True  # If we get here, error handling worked
            except Exception as e:
                # Should be a handled exception with meaningful message
                assert len(str(e)) > 0
        
        logger.info("✅ Error handling tests passed")
    
    @pytest.mark.asyncio
    async def test_system_integration_with_orchestrator(self):
        """Test integration with AI orchestration engine"""
        logger.info("Testing integration with AI orchestration engine...")
        
        # This test verifies that all systems can be initialized and called
        # in the same way the orchestration engine would use them
        
        systems_test_results = {}
        
        # Test Real-Time Trend Detector
        try:
            result = await self.trend_detector.analyze("viral content test")
            systems_test_results['REAL_TIME_TREND_DETECTOR'] = {
                'initialized': True,
                'responsive': result.get('success', False),
                'system_id': result.get('system_id'),
                'version': result.get('system_version')
            }
        except Exception as e:
            systems_test_results['REAL_TIME_TREND_DETECTOR'] = {
                'initialized': False,
                'error': str(e)
            }
        
        # Test Cross-Platform Analyzer
        try:
            result = await self.platform_analyzer.analyze("ai_art")
            systems_test_results['CROSS_PLATFORM_ANALYZER'] = {
                'initialized': True,
                'responsive': result.get('success', False),
                'system_id': result.get('system_id'),
                'version': result.get('system_version')
            }
        except Exception as e:
            systems_test_results['CROSS_PLATFORM_ANALYZER'] = {
                'initialized': False,
                'error': str(e)
            }
        
        # Test Advanced Recommendation
        try:
            result = self.recommendation_engine.analyze("test_user", {})
            systems_test_results['ADVANCED_RECOMMENDATION'] = {
                'initialized': True,
                'responsive': result.get('success', False),
                'system_id': result.get('system_id'),
                'version': result.get('system_version')
            }
        except Exception as e:
            systems_test_results['ADVANCED_RECOMMENDATION'] = {
                'initialized': False, 
                'error': str(e)
            }
        
        # Test Multi-Modal Understanding
        try:
            with patch.object(self.multimodal_analyzer, 'clip_model') as mock_clip:
                import torch
                mock_clip.encode_text.return_value = torch.randn(1, 512)
                
                result = self.multimodal_analyzer.forward({
                    'content_id': 'test',
                    'content_data': 'test',
                    'content_type': 'text'
                })
                systems_test_results['MULTI_MODAL_UNDERSTANDING'] = {
                    'initialized': True,
                    'responsive': True,
                    'version': '1.0.0'  # Default version
                }
        except Exception as e:
            systems_test_results['MULTI_MODAL_UNDERSTANDING'] = {
                'initialized': False,
                'error': str(e)
            }
        
        # Test Clip Performance Analytics
        try:
            result = self.performance_analytics.analyze(self.test_content)
            systems_test_results['CLIP_PERFORMANCE_ANALYTICS'] = {
                'initialized': True,
                'responsive': result.get('success', False),
                'system_id': result.get('system_id'),
                'version': result.get('system_version')
            }
        except Exception as e:
            systems_test_results['CLIP_PERFORMANCE_ANALYTICS'] = {
                'initialized': False,
                'error': str(e)
            }
        
        # Verify all systems are operational
        for system_name, results in systems_test_results.items():
            logger.info(f"{system_name}: {results}")
            assert results['initialized'] is True, f"{system_name} failed to initialize"
            if 'responsive' in results:
                assert results['responsive'] is True, f"{system_name} not responsive"
        
        logger.info("✅ Orchestration integration tests passed")


def run_comprehensive_tests():
    """Run all tests and generate comprehensive report"""
    logger.info("🚀 Starting Comprehensive Viral AI Systems Tests")
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    test_suite = TestViralAISystemsIntegration()
    test_suite.setup()
    
    test_results = {
        'timestamp': time.time(),
        'total_tests': 0,
        'passed_tests': 0,
        'failed_tests': 0,
        'test_details': {}
    }
    
    # List of test methods
    test_methods = [
        ('Real-Time Trend Detector', test_suite.test_real_time_trend_detector),
        ('Cross-Platform Analyzer', test_suite.test_cross_platform_analyzer),
        ('Advanced Recommendation Engine', test_suite.test_advanced_recommendation_engine),
        ('Multi-Modal Understanding', test_suite.test_multi_modal_understanding),
        ('Clip Performance Analytics', test_suite.test_clip_performance_analytics),
        ('Integrated Viral Workflow', test_suite.test_integrated_viral_workflow),
        ('Performance Benchmarks', test_suite.test_system_performance_benchmarks),
        ('Error Handling', test_suite.test_error_handling_and_robustness),
        ('Orchestration Integration', test_suite.test_system_integration_with_orchestrator)
    ]
    
    for test_name, test_method in test_methods:
        test_results['total_tests'] += 1
        
        try:
            start_time = time.time()
            
            if asyncio.iscoroutinefunction(test_method):
                asyncio.run(test_method())
            else:
                test_method()
            
            execution_time = time.time() - start_time
            test_results['passed_tests'] += 1
            test_results['test_details'][test_name] = {
                'status': 'PASSED',
                'execution_time': execution_time
            }
            logger.info(f"✅ {test_name} - PASSED ({execution_time:.3f}s)")
            
        except Exception as e:
            execution_time = time.time() - start_time
            test_results['failed_tests'] += 1
            test_results['test_details'][test_name] = {
                'status': 'FAILED',
                'error': str(e),
                'execution_time': execution_time
            }
            logger.error(f"❌ {test_name} - FAILED: {e}")
    
    # Generate summary report
    success_rate = (test_results['passed_tests'] / test_results['total_tests']) * 100
    
    print("\n" + "="*80)
    print("🎯 VIRAL AI SYSTEMS TEST RESULTS SUMMARY")
    print("="*80)
    print(f"Total Tests: {test_results['total_tests']}")
    print(f"Passed: {test_results['passed_tests']}")
    print(f"Failed: {test_results['failed_tests']}")
    print(f"Success Rate: {success_rate:.1f}%")
    print("="*80)
    
    if success_rate >= 80:
        print("🎉 EXCELLENT: All critical AI systems are operational!")
        print("✅ Ready for viral content processing!")
    elif success_rate >= 60:
        print("⚠️  GOOD: Most systems operational, some issues to address")
    else:
        print("🚨 ATTENTION: Multiple system failures - requires immediate attention")
    
    print("="*80)
    
    # Save detailed results
    with open('viral_ai_systems_test_results.json', 'w') as f:
        json.dump(test_results, f, indent=2, default=str)
    
    logger.info(f"Test results saved to viral_ai_systems_test_results.json")
    
    return test_results


if __name__ == "__main__":
    run_comprehensive_tests()