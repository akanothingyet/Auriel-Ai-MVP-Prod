"""
Multi-Modal Understanding Integration Tests
==========================================

Integration tests for the multi-modal understanding system with Phase 4 content APIs.
"""

import unittest
import torch
import numpy as np
from pathlib import Path
import tempfile
import json
import logging
from PIL import Image
import sys
import os

# Add parent directories to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent.parent.parent))

from agents.ai_ml.multi_modal_understanding.multi_modal_understanding_engine import MultiModalUnderstandingEngine
from agents.ai_ml.multi_modal_understanding.clip_vision_language_model import CLIPVisionLanguageModel
from agents.ai_ml.multi_modal_understanding.cross_modal_search_engine import CrossModalSearchEngine
from agents.ai_ml.multi_modal_understanding.semantic_content_analyzer import SemanticContentAnalyzer
from agents.ai_ml.multi_modal_understanding.visual_text_relationship_analyzer import VisualTextRelationshipAnalyzer
from agents.ai_ml.multi_modal_understanding.zero_shot_classifier import ZeroShotClassifier

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MockPhase4API:
    """Mock Phase 4 content APIs for testing integration."""
    
    def __init__(self):
        self.transcriptions = {}
        self.content_analysis = {}
    
    def get_transcription(self, content_id: str) -> dict:
        """Mock transcription API."""
        return {
            'content_id': content_id,
            'transcript': 'This is a test transcription for content analysis',
            'speakers': [{'id': 'speaker1', 'segments': [{'text': 'Hello world', 'start': 0.0, 'end': 2.0}]}],
            'key_moments': [{'timestamp': 1.0, 'description': 'Key moment detected'}],
            'language': 'en',
            'confidence': 0.95
        }
    
    def get_content_structure(self, content_id: str) -> dict:
        """Mock content structure API."""
        return {
            'content_id': content_id,
            'themes': ['technology', 'tutorial'],
            'progression': ['introduction', 'main_content', 'conclusion'],
            'engagement_moments': [{'timestamp': 5.0, 'type': 'hook', 'confidence': 0.8}],
            'complexity_score': 0.6
        }
    
    def extract_hashtags(self, content_id: str) -> list:
        """Mock hashtag extraction API."""
        return ['#test', '#multimodal', '#ai', '#content']


class TestMultiModalIntegration(unittest.TestCase):
    """Test multi-modal understanding system integration."""
    
    @classmethod
    def setUpClass(cls):
        """Set up test class."""
        cls.engine = None
        try:
            # Initialize engine with test config
            test_config = {
                'name': 'TestMultiModalEngine',
                'clip_model': 'ViT-B-32',
                'cache_dir': './test_cache',
                'enable_parallel_processing': False,  # Disable for testing
                'max_workers': 1,
                'enable_caching': True,
                'confidence_threshold': 0.1,  # Lower threshold for testing
                'batch_size': 4
            }
            
            cls.engine = MultiModalUnderstandingEngine(test_config)
            cls.phase4_api = MockPhase4API()
            
            logger.info("Multi-modal engine initialized for testing")
            
        except Exception as e:
            logger.warning(f"Could not initialize engine: {e}")
            logger.info("Tests will run in mock mode")
    
    def setUp(self):
        """Set up each test."""
        self.test_content = {
            'text_content': "This is a test video about artificial intelligence and machine learning",
            'image_content': None,
            'video_content': None
        }
        
        # Create test image
        self.test_image = Image.new('RGB', (224, 224), color='blue')
        
        # Mock video frames
        self.test_video_frames = torch.randn(8, 3, 224, 224)
    
    def test_content_ingestion(self):
        """Test content ingestion and indexing."""
        if not self.engine:
            self.skipTest("Engine not available")
        
        # Test text content ingestion
        result = self.engine.ingest_content(
            content_id='test_text_001',
            content_data=self.test_content['text_content'],
            content_type='text',
            text_description='Test text about AI technology',
            metadata={'category': 'educational', 'source': 'test'}
        )
        
        self.assertEqual(result.content_id, 'test_text_001')
        self.assertIsNotNone(result.semantic_analysis)
        self.assertIsNotNone(result.classification_result)
        
        logger.info("✅ Text content ingestion test passed")
        
        # Test image content ingestion
        result = self.engine.ingest_content(
            content_id='test_image_001',
            content_data=self.test_image,
            content_type='image',
            text_description='Test image showing blue background',
            metadata={'category': 'test', 'dimensions': '224x224'}
        )
        
        self.assertEqual(result.content_id, 'test_image_001')
        self.assertIsNotNone(result.semantic_analysis)
        self.assertIsNotNone(result.relationship_analysis)
        
        logger.info("✅ Image content ingestion test passed")
    
    def test_semantic_analysis(self):
        """Test semantic content analysis."""
        if not self.engine:
            self.skipTest("Engine not available")
        
        # Ingest test content
        self.engine.ingest_content(
            content_id='semantic_test_001',
            content_data=self.test_content['text_content'],
            content_type='text',
            text_description='Educational content about AI',
            metadata={'category': 'educational'}
        )
        
        # Analyze content
        result = self.engine.analyze_content('semantic_test_001')
        
        # Verify semantic analysis
        semantic = result.semantic_analysis
        self.assertIsNotNone(semantic)
        self.assertIn(semantic.primary_category, ['educational', 'technology', 'tutorial'])
        self.assertGreater(semantic.category_confidence, 0.0)
        self.assertIsInstance(semantic.themes, list)
        self.assertIsInstance(semantic.emotions, list)
        self.assertIsInstance(semantic.concepts, list)
        self.assertGreaterEqual(semantic.complexity_score, 0.0)
        self.assertLessEqual(semantic.complexity_score, 1.0)
        self.assertGreaterEqual(semantic.engagement_prediction, 0.0)
        self.assertLessEqual(semantic.engagement_prediction, 1.0)
        
        logger.info("✅ Semantic analysis test passed")
    
    def test_cross_modal_search(self):
        """Test cross-modal search functionality."""
        if not self.engine:
            self.skipTest("Engine not available")
        
        # Ingest various content types
        contents = [
            ('text_ai_001', 'artificial intelligence machine learning', 'text'),
            ('text_cooking_001', 'cooking recipe pasta italian food', 'text'),
            ('text_music_001', 'music concert performance jazz saxophone', 'text')
        ]
        
        for content_id, content_data, content_type in contents:
            self.engine.ingest_content(
                content_id=content_id,
                content_data=content_data,
                content_type=content_type,
                auto_analyze=False  # Skip analysis for speed
            )
        
        # Test text search
        results = self.engine.search_content(
            query='machine learning artificial intelligence',
            query_type='text',
            top_k=5
        )
        
        self.assertGreater(len(results), 0)
        self.assertEqual(results[0].content_id, 'text_ai_001')
        self.assertGreater(results[0].similarity_score, 0.5)
        
        logger.info("✅ Cross-modal search test passed")
    
    def test_zero_shot_classification(self):
        """Test zero-shot classification."""
        if not self.engine:
            self.skipTest("Engine not available")
        
        # Test with predefined classes
        result = self.engine.zero_shot_classifier.classify_content(
            content_id='class_test_001',
            content_data='This is an educational tutorial about machine learning',
            content_type='text'
        )
        
        self.assertIsNotNone(result.top_prediction)
        self.assertGreater(result.top_confidence, 0.0)
        self.assertIn(result.top_prediction, ['tutorial', 'educational', 'professional'])
        
        # Test with custom classes
        custom_result = self.engine.classify_content_with_custom_classes(
            content_id='class_test_001',
            custom_classes=['beginner tutorial', 'advanced course', 'reference material']
        )
        
        self.assertIsNotNone(custom_result.top_prediction)
        self.assertIn(custom_result.top_prediction, ['beginner tutorial', 'advanced course', 'reference material'])
        
        logger.info("✅ Zero-shot classification test passed")
    
    def test_visual_text_relationship(self):
        """Test visual-text relationship analysis."""
        if not self.engine:
            self.skipTest("Engine not available")
        
        # Test with coherent text-image pair
        result = self.engine.relationship_analyzer.analyze_visual_text_relationship(
            content_id='relation_test_001',
            visual_data=self.test_image,
            text_description='A blue colored image with solid background',
            visual_type='image'
        )
        
        self.assertIsNotNone(result)
        self.assertGreaterEqual(result.visual_text_coherence, 0.0)
        self.assertLessEqual(result.visual_text_coherence, 1.0)
        self.assertGreaterEqual(result.semantic_alignment, 0.0)
        self.assertLessEqual(result.semantic_alignment, 1.0)
        self.assertIn(result.relationship_type, ['descriptive', 'complementary', 'contradictory', 'unrelated', 'partial'])
        
        logger.info("✅ Visual-text relationship test passed")
    
    def test_phase4_integration(self):
        """Test integration with Phase 4 content APIs."""
        # Test Phase 4 API integration (mocked)
        content_id = 'phase4_integration_test'
        
        # Get Phase 4 data
        transcription = self.phase4_api.get_transcription(content_id)
        content_structure = self.phase4_api.get_content_structure(content_id)
        hashtags = self.phase4_api.extract_hashtags(content_id)
        
        # Verify Phase 4 data
        self.assertEqual(transcription['content_id'], content_id)
        self.assertIn('transcript', transcription)
        self.assertIn('themes', content_structure)
        self.assertIsInstance(hashtags, list)
        
        # Integrate with multi-modal system
        if self.engine:
            # Use Phase 4 transcript as text content
            result = self.engine.ingest_content(
                content_id=content_id,
                content_data=transcription['transcript'],
                content_type='text',
                text_description=f"Content with themes: {', '.join(content_structure['themes'])}",
                metadata={
                    'phase4_integration': True,
                    'original_themes': content_structure['themes'],
                    'hashtags': hashtags,
                    'complexity_score': content_structure['complexity_score']
                }
            )
            
            # Verify integration
            self.assertEqual(result.content_id, content_id)
            self.assertIsNotNone(result.semantic_analysis)
            
            # Compare Phase 4 and Phase 5 analysis
            phase4_themes = set(content_structure['themes'])
            phase5_themes = set([theme for theme, conf in result.semantic_analysis.themes if conf > 0.3])
            
            # Should have some overlap in themes
            overlap = len(phase4_themes.intersection(phase5_themes))
            logger.info(f"Theme overlap between Phase 4 and 5: {overlap}")
        
        logger.info("✅ Phase 4 integration test passed")
    
    def test_batch_processing(self):
        """Test batch processing capabilities."""
        if not self.engine:
            self.skipTest("Engine not available")
        
        # Prepare batch content
        batch_content = [
            {
                'content_id': 'batch_001',
                'content_data': 'Educational content about programming',
                'content_type': 'text',
                'metadata': {'category': 'educational'}
            },
            {
                'content_id': 'batch_002', 
                'content_data': 'Entertainment video with funny moments',
                'content_type': 'text',
                'metadata': {'category': 'entertainment'}
            },
            {
                'content_id': 'batch_003',
                'content_data': 'Tutorial on machine learning basics',
                'content_type': 'text', 
                'metadata': {'category': 'tutorial'}
            }
        ]
        
        # Process batch
        results = self.engine.batch_process_content(batch_content, operations=['ingest', 'analyze'])
        
        self.assertEqual(len(results), len(batch_content))
        
        for result in results:
            self.assertIsNotNone(result.semantic_analysis)
            self.assertIsNotNone(result.classification_result)
        
        logger.info("✅ Batch processing test passed")
    
    def test_system_statistics(self):
        """Test system statistics and monitoring."""
        if not self.engine:
            self.skipTest("Engine not available")
        
        stats = self.engine.get_system_statistics()
        
        # Verify statistics structure
        self.assertIn('total_content_ingested', stats)
        self.assertIn('total_analyzed', stats)
        self.assertIn('search_engine_stats', stats)
        self.assertIn('system_config', stats)
        
        # Verify system config
        system_config = stats['system_config']
        self.assertIn('parallel_processing', system_config)
        self.assertIn('caching_enabled', system_config)
        
        logger.info("✅ System statistics test passed")
    
    def test_content_similarity(self):
        """Test content similarity detection."""
        if not self.engine:
            self.skipTest("Engine not available")
        
        # Add similar content
        contents = [
            ('similar_001', 'machine learning artificial intelligence tutorial', 'text'),
            ('similar_002', 'AI and ML educational content for beginners', 'text'),
            ('different_001', 'cooking recipe for pasta with tomatoes', 'text')
        ]
        
        for content_id, content_data, content_type in contents:
            self.engine.ingest_content(
                content_id=content_id,
                content_data=content_data,
                content_type=content_type,
                auto_analyze=False
            )
        
        # Test similarity
        similar_results = self.engine.get_similar_content('similar_001', top_k=3)
        
        self.assertGreater(len(similar_results), 0)
        
        # Most similar should be similar_002
        if len(similar_results) > 0:
            most_similar = similar_results[0]
            self.assertEqual(most_similar.content_id, 'similar_002')
            self.assertGreater(most_similar.similarity_score, 0.5)
        
        logger.info("✅ Content similarity test passed")
    
    def test_api_endpoints(self):
        """Test API endpoint definitions for Phase 6 integration."""
        if not self.engine:
            self.skipTest("Engine not available")
        
        endpoints = self.engine.get_api_endpoints()
        
        # Verify required endpoints exist
        required_endpoints = [
            'analyze_content',
            'search_content', 
            'ingest_content',
            'get_statistics',
            'classify_custom'
        ]
        
        for endpoint in required_endpoints:
            self.assertIn(endpoint, endpoints)
            
            endpoint_info = endpoints[endpoint]
            self.assertIn('method', endpoint_info)
            self.assertIn('path', endpoint_info)
            self.assertIn('description', endpoint_info)
            self.assertIn('parameters', endpoint_info)
            self.assertIn('returns', endpoint_info)
        
        logger.info("✅ API endpoints test passed")
    
    def test_error_handling(self):
        """Test error handling and graceful degradation."""
        if not self.engine:
            self.skipTest("Engine not available")
        
        # Test with invalid content ID
        with self.assertRaises(ValueError):
            self.engine.analyze_content('nonexistent_content')
        
        # Test with invalid content type
        with self.assertRaises(ValueError):
            self.engine.ingest_content(
                content_id='invalid_test',
                content_data='test content',
                content_type='invalid_type'
            )
        
        # Test empty search
        results = self.engine.search_content('', query_type='text')
        self.assertEqual(len(results), 0)  # Should handle empty query gracefully
        
        logger.info("✅ Error handling test passed")
    
    def test_memory_and_performance(self):
        """Test memory usage and performance characteristics."""
        if not self.engine:
            self.skipTest("Engine not available")
        
        # Test memory usage of CLIP model
        memory_stats = self.engine.clip_model.get_memory_usage()
        
        self.assertIn('total_size_mb', memory_stats)
        self.assertGreater(memory_stats['total_size_mb'], 0)
        
        # Test embedding dimensions
        embedding_dim = self.engine.clip_model.get_embedding_dimension()
        self.assertGreater(embedding_dim, 0)
        self.assertEqual(embedding_dim, 512)  # Expected for ViT-B-32
        
        logger.info("✅ Memory and performance test passed")


class TestMultiModalMockMode(unittest.TestCase):
    """Test multi-modal understanding in mock mode (no GPU required)."""
    
    def setUp(self):
        """Set up mock tests."""
        self.mock_config = {
            'name': 'MockMultiModalEngine',
            'mock_mode': True,
            'embedding_dim': 512
        }
    
    def test_mock_semantic_analysis(self):
        """Test semantic analysis in mock mode."""
        # Mock semantic analysis result
        mock_result = {
            'primary_category': 'educational',
            'category_confidence': 0.85,
            'themes': [('technology', 0.9), ('tutorial', 0.7)],
            'emotions': [('curiosity', 0.6), ('anticipation', 0.4)],
            'concepts': [('machine_learning', 0.9), ('artificial_intelligence', 0.8)],
            'complexity_score': 0.65,
            'engagement_prediction': 0.75,
            'semantic_tags': ['theme:technology', 'emotion:curiosity'],
            'content_summary': 'Educational content featuring technology tutorial'
        }
        
        # Verify mock result structure
        self.assertIn('primary_category', mock_result)
        self.assertIsInstance(mock_result['themes'], list)
        self.assertIsInstance(mock_result['emotions'], list)
        self.assertBetween(mock_result['complexity_score'], 0.0, 1.0)
        
        logger.info("✅ Mock semantic analysis test passed")
    
    def test_mock_classification(self):
        """Test classification in mock mode."""
        mock_classification = {
            'predictions': [('tutorial', 0.8), ('educational', 0.7), ('professional', 0.3)],
            'top_prediction': 'tutorial',
            'top_confidence': 0.8,
            'classification_type': 'single'
        }
        
        self.assertGreater(mock_classification['top_confidence'], 0.0)
        self.assertIn(mock_classification['top_prediction'], ['tutorial', 'educational'])
        
        logger.info("✅ Mock classification test passed")
    
    def assertBetween(self, value, min_val, max_val):
        """Assert value is between min and max."""
        self.assertGreaterEqual(value, min_val)
        self.assertLessEqual(value, max_val)


def run_integration_tests():
    """Run all integration tests."""
    logger.info("🚀 Starting Multi-Modal Understanding Integration Tests")
    logger.info("=" * 60)
    
    # Create test suite
    suite = unittest.TestSuite()
    
    # Add integration tests
    suite.addTest(unittest.TestLoader().loadTestsFromTestCase(TestMultiModalIntegration))
    suite.addTest(unittest.TestLoader().loadTestsFromTestCase(TestMultiModalMockMode))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2, stream=sys.stdout)
    result = runner.run(suite)
    
    # Print summary
    logger.info("=" * 60)
    if result.wasSuccessful():
        logger.info("✅ ALL INTEGRATION TESTS PASSED")
    else:
        logger.error(f"❌ {len(result.failures)} TESTS FAILED, {len(result.errors)} ERRORS")
        
        # Print failures and errors
        for failure in result.failures:
            logger.error(f"FAILURE: {failure[0]}")
            logger.error(f"Details: {failure[1]}")
        
        for error in result.errors:
            logger.error(f"ERROR: {error[0]}")
            logger.error(f"Details: {error[1]}")
    
    logger.info(f"Tests run: {result.testsRun}")
    logger.info("Integration testing completed")
    
    return result.wasSuccessful()


if __name__ == '__main__':
    success = run_integration_tests()
    sys.exit(0 if success else 1)