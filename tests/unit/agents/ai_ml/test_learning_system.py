"""
Unit Tests for Learning System
==============================

Tests for the AI/ML learning system components.
"""

import unittest
import torch
import numpy as np
from pathlib import Path
import tempfile
import shutil

from backend.agents.ai_ml.core.gpu_manager import GPUManager, GPUInfo
from backend.agents.ai_ml.core.base_model import BaseModel
from backend.agents.ai_ml.core.pipelines import TrainingConfig, TrainingPipeline, InferencePipeline
from backend.agents.ai_ml.config.model_config import ModelConfig, TrainingConfig as TrainConfig
from backend.agents.ai_ml.config.config_manager import ConfigManager
from backend.agents.ai_ml.features.visual_extractor import VisualFeatureExtractor
from backend.agents.ai_ml.features.audio_extractor import AudioFeatureExtractor
from backend.agents.ai_ml.features.feature_vector import FeatureVector, FeatureMetadata


class TestGPUManager(unittest.TestCase):
    """Test GPU Manager functionality."""
    
    def setUp(self):
        self.gpu_manager = GPUManager()
    
    def test_device_detection(self):
        """Test GPU device detection."""
        device = self.gpu_manager.get_device()
        self.assertIsInstance(device, torch.device)
        
        # Check device type
        self.assertIn(device.type, ['cuda', 'mps', 'cpu'])
    
    def test_gpu_info(self):
        """Test GPU information retrieval."""
        if self.gpu_manager.is_available and self.gpu_manager.device_count > 0:
            gpu_info = self.gpu_manager.get_gpu_info(0)
            self.assertIsInstance(gpu_info, GPUInfo)
            self.assertGreaterEqual(gpu_info.total_memory, 0)
    
    def test_memory_allocation(self):
        """Test memory allocation estimation."""
        # Create a dummy model
        model = torch.nn.Linear(100, 10)
        
        allocation_info = self.gpu_manager.allocate_memory(model, batch_size=32)
        
        self.assertIn('device', allocation_info)
        self.assertIn('param_memory', allocation_info)
        self.assertIn('total_memory', allocation_info)
        self.assertGreater(allocation_info['param_memory'], 0)


class TestModelConfig(unittest.TestCase):
    """Test model configuration system."""
    
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.config_manager = ConfigManager(Path(self.temp_dir))
    
    def tearDown(self):
        shutil.rmtree(self.temp_dir)
    
    def test_model_config_creation(self):
        """Test creating model configuration."""
        config = ModelConfig(
            name="TestModel",
            version="1.0.0",
            input_shape=(3, 224, 224),
            output_dim=100
        )
        
        self.assertEqual(config.name, "TestModel")
        self.assertEqual(config.version, "1.0.0")
        self.assertEqual(config.input_shape, (3, 224, 224))
    
    def test_config_save_load(self):
        """Test saving and loading configuration."""
        # Create config
        config = ModelConfig(
            name="TestModel",
            version="1.0.0",
            input_shape=(3, 224, 224),
            output_dim=100
        )
        
        # Save config
        save_path = self.config_manager.save_config(config, "test_model")
        self.assertTrue(save_path.exists())
        
        # Load config
        loaded_config = self.config_manager.load_config("test_model", ModelConfig)
        
        self.assertEqual(loaded_config.name, config.name)
        self.assertEqual(loaded_config.version, config.version)
        self.assertEqual(loaded_config.input_shape, config.input_shape)
    
    def test_config_validation(self):
        """Test configuration validation."""
        # Valid config
        valid_config = ModelConfig(
            name="ValidModel",
            input_shape=(3, 224, 224),
            output_dim=100,
            dropout_rate=0.5
        )
        self.assertTrue(self.config_manager.validate_config(valid_config))
        
        # Invalid config - should raise exception
        invalid_config = ModelConfig(
            name="",  # Empty name
            input_shape=(3, 224, 224),
            output_dim=100
        )
        with self.assertRaises(ValueError):
            self.config_manager.validate_config(invalid_config)


class TestFeatureExtractors(unittest.TestCase):
    """Test feature extraction components."""
    
    def setUp(self):
        self.device = torch.device('cpu')  # Use CPU for tests
    
    def test_visual_feature_extractor(self):
        """Test visual feature extraction."""
        # Create a simplified config for testing
        config = ModelConfig(
            name="TestVisualExtractor",
            input_shape=(3, 224, 224),
            pretrained_model="resnet50",
            use_pretrained=False,  # Don't download weights for tests
            feature_dim=256
        )
        
        extractor = VisualFeatureExtractor(config)
        extractor.eval()
        
        # Test with dummy input
        dummy_input = torch.randn(2, 3, 224, 224)
        features = extractor.extract_features(dummy_input)
        
        self.assertEqual(features.shape[0], 2)  # Batch size
        self.assertEqual(features.shape[1], extractor.feature_dim)
    
    def test_audio_feature_extractor(self):
        """Test audio feature extraction."""
        config = ModelConfig(
            name="TestAudioExtractor",
            input_shape=(1, 16000),  # 1 second at 16kHz
            feature_dim=128,
            custom_params={
                'sample_rate': 16000,
                'n_mels': 64,
                'n_mfcc': 13
            }
        )
        
        extractor = AudioFeatureExtractor(config)
        extractor.eval()
        
        # Test with dummy audio
        dummy_audio = torch.randn(2, 16000)  # 2 samples, 1 second each
        features = extractor.extract_features(dummy_audio)
        
        self.assertEqual(features.shape[0], 2)
        self.assertEqual(features.shape[1], extractor.feature_dim)
    
    def test_feature_vector(self):
        """Test FeatureVector functionality."""
        # Create feature vector
        features = np.random.randn(512)
        metadata = FeatureMetadata(
            extractor_name="TestExtractor",
            extractor_version="1.0",
            feature_type="test"
        )
        
        feature_vector = FeatureVector(features, metadata)
        
        self.assertEqual(feature_vector.dimension, 512)
        self.assertEqual(feature_vector.metadata.extractor_name, "TestExtractor")
        
        # Test normalization
        normalized = feature_vector.normalize('l2')
        norm = np.linalg.norm(normalized.features)
        self.assertAlmostEqual(norm, 1.0, places=5)
        
        # Test save/load
        with tempfile.NamedTemporaryFile(suffix='.npz') as tmp:
            feature_vector.save(Path(tmp.name))
            loaded = FeatureVector.load(Path(tmp.name))
            
            np.testing.assert_array_almost_equal(
                feature_vector.features,
                loaded.features
            )


class TestTrainingPipeline(unittest.TestCase):
    """Test training pipeline functionality."""
    
    def setUp(self):
        # Create a simple test model
        class TestModel(BaseModel):
            def __init__(self, config):
                super().__init__(config)
                self.linear = torch.nn.Linear(10, 1)
            
            def forward(self, inputs):
                return self.linear(inputs)
            
            def train_step(self, batch):
                inputs = batch['inputs']
                targets = batch['targets']
                outputs = self.forward(inputs)
                loss = torch.nn.functional.mse_loss(outputs, targets)
                return {'loss': loss}
            
            def validation_step(self, batch):
                return self.train_step(batch)
        
        config = ModelConfig(name="TestModel", input_shape=(10,), output_dim=1)
        self.model = TestModel(config)
        
        self.train_config = TrainingConfig(
            epochs=2,
            batch_size=4,
            early_stopping_patience=1
        )
    
    def test_training_pipeline_creation(self):
        """Test creating training pipeline."""
        pipeline = TrainingPipeline(self.model, self.train_config)
        
        self.assertEqual(pipeline.config.epochs, 2)
        self.assertIsNotNone(pipeline.optimizers)
        self.assertIsNotNone(pipeline.schedulers)
    
    def test_inference_pipeline(self):
        """Test inference pipeline."""
        pipeline = InferencePipeline(self.model)
        
        # Test single prediction
        dummy_input = torch.randn(10)
        prediction = pipeline.predict_single(dummy_input, preprocess=False, postprocess=False)
        
        self.assertEqual(prediction.shape, (1, 1))  # Batch size 1, output dim 1


class TestLearningSystemIntegration(unittest.TestCase):
    """Integration tests for learning system."""
    
    def test_end_to_end_visual_feature_extraction(self):
        """Test end-to-end visual feature extraction."""
        # Create extractor
        extractor = VisualFeatureExtractor()
        
        # Create dummy image
        dummy_image = np.random.randint(0, 255, (224, 224, 3), dtype=np.uint8)
        
        # Extract features
        feature_vectors = extractor.extract_from_batch([dummy_image])
        
        self.assertEqual(len(feature_vectors), 1)
        self.assertIsInstance(feature_vectors[0], FeatureVector)
        self.assertEqual(feature_vectors[0].metadata.feature_type, 'visual')
    
    def test_config_manager_lifecycle(self):
        """Test complete configuration lifecycle."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_manager = ConfigManager(Path(temp_dir))
            
            # Create and save multiple configs
            for i in range(3):
                config = ModelConfig(
                    name=f"Model_{i}",
                    version=f"1.{i}.0"
                )
                config_manager.save_config(config, f"model_{i}")
            
            # List configs
            configs = config_manager.list_configs()
            self.assertGreaterEqual(len(configs), 3)
            
            # Load specific version
            loaded = config_manager.load_config("model_0", ModelConfig, "latest")
            self.assertEqual(loaded.name, "Model_0")


if __name__ == '__main__':
    unittest.main()