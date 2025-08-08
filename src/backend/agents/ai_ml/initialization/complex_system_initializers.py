"""
Complex AI System Initializers
Provides specialized initialization for AI systems with complex dependencies
"""

import logging
import subprocess
import sys
import os
from typing import Dict, Any, Optional, List
from pathlib import Path

logger = logging.getLogger(__name__)


class ComplexSystemInitializer:
    """Handles initialization of complex AI systems with multiple dependencies"""
    
    @staticmethod
    def initialize_face_emotion_system() -> Optional[Any]:
        """Initialize face emotion system with all required dependencies"""
        try:
            # First check for system dependencies
            missing_deps = []
            
            # Check dlib
            try:
                import dlib
                logger.info("✅ dlib is installed")
            except ImportError:
                missing_deps.append("dlib")
                logger.warning("❌ dlib is not installed")
            
            # Check face_recognition
            try:
                import face_recognition
                logger.info("✅ face_recognition is installed")
            except ImportError:
                missing_deps.append("face-recognition")
                logger.warning("❌ face_recognition is not installed")
            
            # Check mediapipe
            try:
                import mediapipe
                logger.info("✅ mediapipe is installed")
            except ImportError:
                missing_deps.append("mediapipe")
                logger.warning("❌ mediapipe is not installed")
            
            # Check deepface
            try:
                import deepface
                logger.info("✅ deepface is installed")
            except ImportError:
                missing_deps.append("deepface")
                logger.warning("❌ deepface is not installed")
            
            # Install missing dependencies
            if missing_deps:
                logger.info(f"Installing missing dependencies: {missing_deps}")
                for dep in missing_deps:
                    try:
                        if dep == "dlib":
                            # Special handling for dlib
                            subprocess.check_call([sys.executable, "-m", "pip", "install", "cmake"])
                        subprocess.check_call([sys.executable, "-m", "pip", "install", dep])
                        logger.info(f"✅ Successfully installed {dep}")
                    except subprocess.CalledProcessError:
                        logger.error(f"❌ Failed to install {dep}")
                        return None
            
            # Now try to initialize the system
            from ..face_emotion_system import FaceEmotionSystem
            system = FaceEmotionSystem()
            logger.info("✅ Face emotion system initialized successfully")
            return system
            
        except Exception as e:
            logger.error(f"Failed to initialize face emotion system: {e}")
            return None
    
    @staticmethod
    def initialize_object_detection_system() -> Optional[Any]:
        """Initialize object detection system with YOLO models"""
        try:
            # Check for required packages
            missing_deps = []
            
            # Check ultralytics
            try:
                import ultralytics
                logger.info("✅ ultralytics is installed")
            except ImportError:
                missing_deps.append("ultralytics")
                logger.warning("❌ ultralytics is not installed")
            
            # Check yolov5
            try:
                import yolov5
                logger.info("✅ yolov5 is installed")
            except ImportError:
                missing_deps.append("yolov5")
                logger.warning("❌ yolov5 is not installed")
            
            # Check supervision
            try:
                import supervision
                logger.info("✅ supervision is installed")
            except ImportError:
                missing_deps.append("supervision")
                logger.warning("❌ supervision is not installed")
            
            # Install missing dependencies
            if missing_deps:
                logger.info(f"Installing missing dependencies: {missing_deps}")
                for dep in missing_deps:
                    try:
                        subprocess.check_call([sys.executable, "-m", "pip", "install", dep])
                        logger.info(f"✅ Successfully installed {dep}")
                    except subprocess.CalledProcessError:
                        logger.error(f"❌ Failed to install {dep}")
                        return None
            
            # Try to initialize YOLO detector first
            try:
                from ..scene_motion_intelligence.yolo_object_detector import YOLOObjectDetector
                system = YOLOObjectDetector(model_size="m", device="auto")
                logger.info("✅ YOLO object detection system initialized successfully")
                return system
            except Exception as e:
                logger.warning(f"YOLO detector failed, trying alternative: {e}")
                
                # Fallback to simpler object detection
                from ..object_detection.detection_engine import ObjectDetectionEngine
                system = ObjectDetectionEngine(model_size="m", device="cpu")
                logger.info("✅ Alternative object detection system initialized")
                return system
                
        except Exception as e:
            logger.error(f"Failed to initialize object detection system: {e}")
            return None
    
    @staticmethod
    def initialize_audio_intelligence_system() -> Optional[Any]:
        """Initialize audio intelligence system with audio processing libraries"""
        try:
            missing_deps = []
            
            # Check librosa
            try:
                import librosa
                logger.info("✅ librosa is installed")
            except ImportError:
                missing_deps.append("librosa")
                logger.warning("❌ librosa is not installed")
            
            # Check demucs for source separation
            try:
                import demucs
                logger.info("✅ demucs is installed")
            except ImportError:
                missing_deps.append("demucs")
                logger.warning("❌ demucs is not installed")
            
            # Check parselmouth
            try:
                import parselmouth
                logger.info("✅ parselmouth is installed")
            except ImportError:
                # Try alternative
                try:
                    import praat_parselmouth as parselmouth
                    logger.info("✅ praat_parselmouth is installed")
                except ImportError:
                    missing_deps.append("praat-parselmouth")
                    logger.warning("❌ parselmouth is not installed")
            
            # Install missing dependencies
            if missing_deps:
                logger.info(f"Installing missing dependencies: {missing_deps}")
                for dep in missing_deps:
                    try:
                        subprocess.check_call([sys.executable, "-m", "pip", "install", dep])
                        logger.info(f"✅ Successfully installed {dep}")
                    except subprocess.CalledProcessError:
                        logger.error(f"❌ Failed to install {dep}")
                        return None
            
            # Initialize audio system
            from ..audio_intelligence.intelligent_audio_system import IntelligentAudioSystem
            system = IntelligentAudioSystem()
            logger.info("✅ Audio intelligence system initialized successfully")
            return system
            
        except Exception as e:
            logger.error(f"Failed to initialize audio intelligence system: {e}")
            return None
    
    @staticmethod
    def initialize_transcription_system() -> Optional[Any]:
        """Initialize transcription system with Whisper models"""
        try:
            # Check for Whisper
            try:
                import whisper
                logger.info("✅ whisper is installed")
            except ImportError:
                logger.warning("❌ whisper is not installed, installing...")
                try:
                    subprocess.check_call([sys.executable, "-m", "pip", "install", "openai-whisper"])
                    import whisper
                    logger.info("✅ Successfully installed whisper")
                except:
                    logger.error("❌ Failed to install whisper")
                    return None
            
            # Initialize transcription system
            from ..transcription_intelligence.contextual_transcription_intelligence import ContextualTranscriptionIntelligence
            system = ContextualTranscriptionIntelligence()
            logger.info("✅ Transcription system initialized successfully")
            return system
            
        except Exception as e:
            logger.error(f"Failed to initialize transcription system: {e}")
            return None
    
    @staticmethod
    def initialize_ocr_system() -> Optional[Any]:
        """Initialize OCR system with multiple engines"""
        try:
            missing_deps = []
            
            # Check pytesseract
            try:
                import pytesseract
                logger.info("✅ pytesseract is installed")
            except ImportError:
                missing_deps.append("pytesseract")
                logger.warning("❌ pytesseract is not installed")
            
            # Check easyocr
            try:
                import easyocr
                logger.info("✅ easyocr is installed")
            except ImportError:
                missing_deps.append("easyocr")
                logger.warning("❌ easyocr is not installed")
            
            # Install missing dependencies
            if missing_deps:
                logger.info(f"Installing missing dependencies: {missing_deps}")
                for dep in missing_deps:
                    try:
                        subprocess.check_call([sys.executable, "-m", "pip", "install", dep])
                        logger.info(f"✅ Successfully installed {dep}")
                    except subprocess.CalledProcessError:
                        logger.error(f"❌ Failed to install {dep}")
                        return None
            
            # Check for tesseract binary
            try:
                subprocess.run(["tesseract", "--version"], capture_output=True, check=True)
                logger.info("✅ tesseract binary is installed")
            except:
                logger.warning("⚠️  tesseract binary not found. Install with: brew install tesseract (macOS) or apt-get install tesseract-ocr (Linux)")
            
            # Initialize OCR system
            from ..text_extraction.ocr_engine import OCREngine
            system = OCREngine()
            logger.info("✅ OCR system initialized successfully")
            return system
            
        except Exception as e:
            logger.error(f"Failed to initialize OCR system: {e}")
            return None
    
    @staticmethod
    def initialize_trend_forecasting_system() -> Optional[Any]:
        """Initialize trend forecasting with Prophet and time series libraries"""
        try:
            missing_deps = []
            
            # Check prophet
            try:
                import prophet
                logger.info("✅ prophet is installed")
            except ImportError:
                missing_deps.append("prophet")
                logger.warning("❌ prophet is not installed")
            
            # Check additional ML libraries
            for lib in ["xgboost", "lightgbm"]:
                try:
                    __import__(lib)
                    logger.info(f"✅ {lib} is installed")
                except ImportError:
                    missing_deps.append(lib)
                    logger.warning(f"❌ {lib} is not installed")
            
            # Install missing dependencies
            if missing_deps:
                logger.info(f"Installing missing dependencies: {missing_deps}")
                for dep in missing_deps:
                    try:
                        subprocess.check_call([sys.executable, "-m", "pip", "install", dep])
                        logger.info(f"✅ Successfully installed {dep}")
                    except subprocess.CalledProcessError:
                        logger.error(f"❌ Failed to install {dep}")
                        return None
            
            # Initialize trend forecasting
            from ..trend_forecasting.trend_forecasting_engine import TrendForecastingEngine
            system = TrendForecastingEngine()
            logger.info("✅ Trend forecasting system initialized successfully")
            return system
            
        except Exception as e:
            logger.error(f"Failed to initialize trend forecasting system: {e}")
            return None
    
    @staticmethod
    def download_nlp_models():
        """Download required NLP models"""
        try:
            # Download spaCy models
            try:
                import spacy
                # Check if model is already installed
                try:
                    spacy.load("en_core_web_sm")
                    logger.info("✅ spaCy language model already installed")
                except:
                    subprocess.check_call([sys.executable, "-m", "spacy", "download", "en_core_web_sm"])
                    logger.info("✅ Downloaded spaCy language model")
            except:
                logger.warning("⚠️  Failed to download spaCy model")
            
            # Download NLTK data
            try:
                import nltk
                import ssl
                
                # Handle SSL certificate issues
                try:
                    _create_unverified_https_context = ssl._create_unverified_context
                except AttributeError:
                    pass
                else:
                    ssl._create_default_https_context = _create_unverified_https_context
                
                # Download required NLTK data
                nltk_data = ['punkt', 'vader_lexicon', 'stopwords', 'wordnet']
                for data in nltk_data:
                    try:
                        nltk.data.find(f'tokenizers/{data}')
                        logger.info(f"✅ NLTK {data} already downloaded")
                    except:
                        nltk.download(data, quiet=True)
                        logger.info(f"✅ Downloaded NLTK {data}")
            except:
                logger.warning("⚠️  Failed to download NLTK data")
                
        except Exception as e:
            logger.error(f"Failed to download NLP models: {e}")


def initialize_all_complex_systems() -> Dict[str, Any]:
    """Initialize all complex AI systems and return status"""
    initializer = ComplexSystemInitializer()
    results = {
        'face_emotion': None,
        'object_detection': None,
        'audio_intelligence': None,
        'transcription': None,
        'ocr': None,
        'trend_forecasting': None,
        'success_count': 0,
        'failed_count': 0
    }
    
    # Download NLP models first
    initializer.download_nlp_models()
    
    # Initialize each complex system
    systems_to_init = [
        ('face_emotion', initializer.initialize_face_emotion_system),
        ('object_detection', initializer.initialize_object_detection_system),
        ('audio_intelligence', initializer.initialize_audio_intelligence_system),
        ('transcription', initializer.initialize_transcription_system),
        ('ocr', initializer.initialize_ocr_system),
        ('trend_forecasting', initializer.initialize_trend_forecasting_system)
    ]
    
    for system_name, init_func in systems_to_init:
        logger.info(f"\n🔄 Initializing {system_name} system...")
        system = init_func()
        results[system_name] = system
        
        if system is not None:
            results['success_count'] += 1
            logger.info(f"✅ {system_name} initialization successful")
        else:
            results['failed_count'] += 1
            logger.error(f"❌ {system_name} initialization failed")
    
    logger.info(f"\n📊 Complex system initialization complete: "
                f"{results['success_count']} successful, {results['failed_count']} failed")
    
    return results