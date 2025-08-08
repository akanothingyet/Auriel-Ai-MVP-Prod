"""
Comprehensive tests for video processing components
"""

import unittest
import tempfile
import shutil
from pathlib import Path
import numpy as np
import cv2
import json
from unittest.mock import Mock, patch, MagicMock

from backend.video_processing.input.handler import VideoInputHandler, VideoMetadata
from backend.video_processing.core.processor import VideoProcessor, ProcessingOptions, VideoFormat
from backend.video_processing.ai.analyzer import VideoAnalyzer, Face, Object, AnalysisResult
from backend.video_processing.audio.processor import AudioProcessor, AudioMetadata
from backend.video_processing.transcription.engine import TranscriptionEngine, TranscriptionSegment
from backend.video_processing.optimization.manager import OptimizationManager, TaskProgress, MemoryManager, CacheManager


class TestVideoInputHandler(unittest.TestCase):
    """Test video input handling"""
    
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.handler = VideoInputHandler(self.temp_dir)
        
    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)
        
    def test_supported_formats(self):
        """Test format support detection"""
        self.assertTrue(self.handler.is_supported_format("video.mp4"))
        self.assertTrue(self.handler.is_supported_format("video.MOV"))
        self.assertFalse(self.handler.is_supported_format("video.txt"))
        
    def test_video_validation(self):
        """Test video file validation"""
        # Create a dummy video file
        video_path = Path(self.temp_dir) / "test.mp4"
        video_path.touch()
        
        # Test validation
        result = self.handler.validate_video(video_path)
        self.assertFalse(result['valid'])  # Empty file should fail
        self.assertIn("File is empty", result['errors'])
        
    def test_metadata_extraction_mock(self):
        """Test metadata extraction with mocked ffprobe"""
        video_path = Path(self.temp_dir) / "test.mp4"
        video_path.write_text("dummy content")
        
        mock_output = {
            "streams": [{
                "codec_type": "video",
                "width": 1920,
                "height": 1080,
                "r_frame_rate": "30/1",
                "codec_name": "h264"
            }],
            "format": {
                "size": "1000000",
                "duration": "60.0",
                "bit_rate": "8000000",
                "format_name": "mp4"
            }
        }
        
        with patch('subprocess.run') as mock_run:
            mock_run.return_value.returncode = 0
            mock_run.return_value.stdout = json.dumps(mock_output)
            
            metadata = self.handler.extract_metadata(video_path)
            
            self.assertIsNotNone(metadata)
            self.assertEqual(metadata.resolution, (1920, 1080))
            self.assertEqual(metadata.fps, 30.0)
            self.assertEqual(metadata.duration, 60.0)
            
    def test_batch_processing(self):
        """Test batch directory processing"""
        # Create test video files
        for i in range(3):
            (Path(self.temp_dir) / f"video{i}.mp4").touch()
            
        with patch.object(self.handler, 'validate_video', return_value={'valid': True}):
            with patch.object(self.handler, 'extract_metadata', return_value=Mock()):
                results = self.handler.batch_process_directory(self.temp_dir)
                self.assertEqual(len(results), 3)


class TestVideoProcessor(unittest.TestCase):
    """Test core video processing"""
    
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.processor = VideoProcessor(self.temp_dir)
        
    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)
        
    def test_frame_extraction(self):
        """Test frame extraction from video"""
        # Create a simple test video
        video_path = self._create_test_video()
        
        frames = list(self.processor.extract_frames(video_path))
        self.assertGreater(len(frames), 0)
        self.assertIsInstance(frames[0], np.ndarray)
        
    def test_video_scaling(self):
        """Test video scaling functionality"""
        video_path = self._create_test_video()
        output_path = Path(self.temp_dir) / "scaled.mp4"
        
        with patch('subprocess.run') as mock_run:
            mock_run.return_value.returncode = 0
            
            success = self.processor.scale_video(
                video_path, output_path, (640, 480)
            )
            
            self.assertTrue(success)
            mock_run.assert_called_once()
            
    def test_format_conversion(self):
        """Test video format conversion"""
        video_path = self._create_test_video()
        output_path = Path(self.temp_dir) / "converted.webm"
        
        with patch('subprocess.run') as mock_run:
            mock_run.return_value.returncode = 0
            
            success = self.processor.convert_format(
                video_path, output_path, VideoFormat.WEBM
            )
            
            self.assertTrue(success)
            
    def _create_test_video(self):
        """Create a simple test video"""
        video_path = Path(self.temp_dir) / "test_video.mp4"
        
        # Create a simple video with OpenCV
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(str(video_path), fourcc, 1.0, (100, 100))
        
        # Write a few frames
        for i in range(5):
            frame = np.zeros((100, 100, 3), dtype=np.uint8)
            frame[:, :] = (i * 50, i * 50, i * 50)
            out.write(frame)
            
        out.release()
        return video_path


class TestVideoAnalyzer(unittest.TestCase):
    """Test AI video analysis"""
    
    def setUp(self):
        self.analyzer = VideoAnalyzer()
        
    def test_face_detection(self):
        """Test face detection functionality"""
        # Create a test frame
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        
        # Mock face detector
        with patch.object(self.analyzer, 'face_detector') as mock_detector:
            mock_detector.detectMultiScale.return_value = np.array([
                [100, 100, 50, 50],
                [300, 200, 60, 60]
            ])
            self.analyzer.use_dnn_face = False
            
            faces = self.analyzer.detect_faces(frame)
            
            self.assertEqual(len(faces), 2)
            self.assertIsInstance(faces[0], Face)
            self.assertEqual(faces[0].bbox, (100, 100, 50, 50))
            
    def test_object_detection(self):
        """Test object detection functionality"""
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        
        # Mock object detector
        with patch.object(self.analyzer, 'object_detector') as mock_detector:
            mock_detections = np.array([
                [[0, 0, 0, 0.8, 15, 0.1, 0.1, 0.5, 0.5]]  # person detection
            ])
            mock_detector.forward.return_value = mock_detections
            
            objects = self.analyzer.detect_objects(frame)
            
            self.assertGreater(len(objects), 0)
            self.assertEqual(objects[0].label, "person")
            
    def test_content_categorization(self):
        """Test content categorization"""
        result = AnalysisResult(
            frame_number=0,
            timestamp=0.0,
            faces=[Face((0, 0, 50, 50), 0.9)],
            objects=[]
        )
        
        category = self.analyzer.categorize_content(result)
        self.assertEqual(category, "People")


class TestAudioProcessor(unittest.TestCase):
    """Test audio processing"""
    
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.processor = AudioProcessor(self.temp_dir)
        
    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)
        
    def test_audio_extraction(self):
        """Test audio extraction from video"""
        video_path = Path(self.temp_dir) / "test.mp4"
        video_path.touch()
        
        with patch('subprocess.run') as mock_run:
            mock_run.return_value.returncode = 0
            
            audio_path = self.processor.extract_audio(video_path)
            
            self.assertIsNotNone(audio_path)
            mock_run.assert_called_once()
            
    def test_audio_metadata(self):
        """Test audio metadata extraction"""
        audio_path = Path(self.temp_dir) / "test.wav"
        audio_path.touch()
        
        mock_output = {
            "streams": [{
                "sample_rate": "44100",
                "channels": "2",
                "duration": "120.5",
                "codec_name": "pcm_s16le",
                "bit_rate": "1411200"
            }]
        }
        
        with patch('subprocess.run') as mock_run:
            mock_run.return_value.returncode = 0
            mock_run.return_value.stdout = json.dumps(mock_output)
            
            metadata = self.processor.get_audio_metadata(audio_path)
            
            self.assertIsNotNone(metadata)
            self.assertEqual(metadata.sample_rate, 44100)
            self.assertEqual(metadata.channels, 2)
            
    def test_volume_normalization(self):
        """Test volume normalization"""
        audio_path = Path(self.temp_dir) / "test.wav"
        audio_path.touch()
        
        with patch('subprocess.run') as mock_run:
            mock_run.return_value.returncode = 0
            
            normalized = self.processor.normalize_volume(audio_path)
            
            self.assertIsNotNone(normalized)


class TestTranscriptionEngine(unittest.TestCase):
    """Test transcription engine"""
    
    def setUp(self):
        self.engine = TranscriptionEngine(model_size="base")
        
    @patch('whisper.load_model')
    def test_language_detection(self, mock_load_model):
        """Test language detection"""
        # Mock the model
        mock_model = MagicMock()
        mock_model.detect_language.return_value = (None, {"en": 0.95, "es": 0.05})
        self.engine.model = mock_model
        
        with patch('whisper.load_audio'), patch('whisper.pad_or_trim'), \
             patch('whisper.log_mel_spectrogram'):
            
            audio_path = Path("test.wav")
            language = self.engine.detect_language(audio_path)
            
            self.assertEqual(language, "en")
            
    def test_custom_vocabulary(self):
        """Test custom vocabulary application"""
        self.engine.add_custom_vocabulary({
            "ai": "AI",
            "ml": "Machine Learning"
        })
        
        text = "This is about ai and ml technologies"
        result = self.engine._apply_custom_vocabulary(text)
        
        self.assertIn("AI", result)
        self.assertIn("Machine Learning", result)
        
    def test_punctuation_improvement(self):
        """Test punctuation improvement"""
        segments = [
            TranscriptionSegment("hello world", 0.0, 1.0),
            TranscriptionSegment("how are you", 1.0, 2.0)
        ]
        
        improved = self.engine._improve_punctuation(segments)
        
        self.assertEqual(improved[0].text, "Hello world.")
        self.assertEqual(improved[1].text, "How are you.")


class TestOptimizationManager(unittest.TestCase):
    """Test optimization manager"""
    
    def setUp(self):
        self.manager = OptimizationManager()
        
    def test_task_creation(self):
        """Test task creation and tracking"""
        task = self.manager.create_task("test_1", "Test Task", 100)
        
        self.assertEqual(task.task_id, "test_1")
        self.assertEqual(task.total_steps, 100)
        self.assertEqual(task.status, "pending")
        
    def test_progress_update(self):
        """Test progress updating"""
        task = self.manager.create_task("test_2", "Test Task", 10)
        
        self.manager.update_progress("test_2", 5, "running")
        
        updated_task = self.manager.get_progress("test_2")
        self.assertEqual(updated_task.current_step, 5)
        self.assertEqual(updated_task.progress_percentage, 50.0)
        self.assertEqual(updated_task.status, "running")
        
    def test_memory_manager(self):
        """Test memory management"""
        mem_manager = MemoryManager()
        
        available = mem_manager.get_available_memory()
        self.assertGreater(available, 0)
        
        usage = mem_manager.get_memory_usage()
        self.assertGreaterEqual(usage, 0)
        self.assertLessEqual(usage, 100)
        
    def test_cache_manager(self):
        """Test cache management"""
        with tempfile.TemporaryDirectory() as temp_dir:
            cache_manager = CacheManager(Path(temp_dir))
            
            # Test set and get
            cache_manager.set("test_op", {"param": "value"}, {"result": "data"})
            
            cached = cache_manager.get("test_op", {"param": "value"})
            self.assertIsNotNone(cached)
            self.assertEqual(cached["result"], "data")
            
            # Test cache miss
            missed = cache_manager.get("test_op", {"param": "different"})
            self.assertIsNone(missed)
            
    def test_parallel_processing(self):
        """Test parallel frame processing"""
        frames = [np.zeros((100, 100, 3)) for _ in range(5)]
        
        def process_frame(frame):
            return frame.shape
            
        results = self.manager.parallel_process_frames(frames, process_frame)
        
        self.assertEqual(len(results), 5)
        self.assertEqual(results[0], (100, 100, 3))
        
    def test_system_stats(self):
        """Test system statistics gathering"""
        stats = self.manager.get_system_stats()
        
        self.assertIn('cpu_percent', stats)
        self.assertIn('memory_percent', stats)
        self.assertIn('memory_available_gb', stats)
        self.assertIn('active_tasks', stats)


if __name__ == '__main__':
    unittest.main()