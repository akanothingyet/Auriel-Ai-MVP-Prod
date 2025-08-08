#!/usr/bin/env python3
"""
Install AI/ML Dependencies for Auriel AI Orchestration Service
"""

import subprocess
import sys
import os
from pathlib import Path

def run_pip_install(packages, description="packages"):
    """Run pip install with error handling"""
    print(f"\n📦 Installing {description}...")
    
    cmd = [sys.executable, "-m", "pip", "install", "--upgrade"] + packages
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        
        if result.returncode == 0:
            print(f"✅ Successfully installed {description}")
            return True
        else:
            print(f"❌ Failed to install {description}")
            print(f"Error: {result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        print(f"❌ Timeout installing {description}")
        return False
    except Exception as e:
        print(f"❌ Exception installing {description}: {e}")
        return False

def install_critical_dependencies():
    """Install most critical dependencies first"""
    critical_deps = [
        "cryptography>=41.0.0",
        "torch>=2.0.0", 
        "torchvision>=0.15.0",
        "transformers>=4.30.0",
        "opencv-python>=4.8.0",
        "scikit-learn>=1.3.0",
        "faiss-cpu>=1.7.4",
        "sentence-transformers>=2.2.2"
    ]
    
    return run_pip_install(critical_deps, "critical AI/ML dependencies")

def install_media_processing():
    """Install media processing dependencies"""
    media_deps = [
        "pillow>=10.0.0",
        "imageio>=2.31.0", 
        "imageio-ffmpeg>=0.4.8",
        "librosa>=0.10.0",
        "soundfile>=0.12.0",
        "ffmpeg-python>=0.2.0",
        "moviepy>=1.0.3"
    ]
    
    return run_pip_install(media_deps, "media processing dependencies")

def install_ml_utilities():
    """Install ML utility dependencies"""
    ml_deps = [
        "h5py>=3.9.0",
        "joblib>=1.3.0", 
        "onnx>=1.14.0",
        "onnxruntime>=1.16.0",
        "statsmodels>=0.14.0",
        "pandas>=2.0.0",
        "matplotlib>=3.7.0",
        "seaborn>=0.12.0"
    ]
    
    return run_pip_install(ml_deps, "ML utility dependencies")

def install_ai_systems():
    """Install AI system specific dependencies"""
    ai_deps = [
        "openai-whisper>=20230314",
        "insightface>=0.7.0",
        "deepface>=0.0.79",
        "prophet>=1.1.0",
        "xgboost>=1.7.0",
        "lightgbm>=3.3.0",
        # Computer Vision AI Systems
        "ultralytics>=8.0.0",  # YOLO models
        "dlib>=19.24.2",  # Face detection
        "mediapipe>=0.10.0",  # Media processing
        "face-recognition>=1.3.0",  # Face recognition
        "supervision>=0.16.0",  # Computer vision utilities
        # NLP AI Systems
        "spacy>=3.6.0",
        "nltk>=3.8.0", 
        "textblob>=0.17.0",
        # OCR AI Systems
        "pytesseract>=0.3.10",
        "easyocr>=1.7.0",
        # Audio AI Systems
        "parselmouth>=0.4.0",
        "speechbrain>=0.5.16",
        "webrtcvad>=2.0.10"
    ]
    
    return run_pip_install(ai_deps, "AI system dependencies")

def install_advanced_ai():
    """Install advanced AI dependencies (optional - may fail on some systems)"""
    advanced_deps = [
        "diffusers>=0.14.0",
        "accelerate>=0.16.0",
        "demucs>=4.0.0",
        "pydub>=0.25.0",
        "noisereduce>=2.0.0",
        "nudenet>=2.0.0",
        # Advanced Computer Vision
        "timm>=0.9.0",  # Image models
        "albumentations>=1.3.0",  # Image augmentation
        "kornia>=0.7.0",  # Differentiable CV
        # Advanced NLP
        "huggingface-hub>=0.17.0",
        "datasets>=2.14.0",
        "tokenizers>=0.15.0",
        # Advanced Audio Processing
        "torchaudio>=2.1.0",
        "asteroid>=0.7.0",  # Audio source separation
        # Video Understanding
        "pytorchvideo>=0.1.5",
        "scenedetect[opencv]>=0.6.0",
        # ML Optimization
        "optuna>=3.4.0",
        "wandb>=0.16.0",
        "tensorboard>=2.15.0"
    ]
    
    print(f"\n🔬 Installing advanced AI dependencies (optional)...")
    success_count = 0
    
    for dep in advanced_deps:
        if run_pip_install([dep], f"advanced dependency: {dep}"):
            success_count += 1
        else:
            print(f"⚠️  Skipping {dep} - not critical for basic functionality")
    
    print(f"✅ Installed {success_count}/{len(advanced_deps)} advanced dependencies")
    return success_count > 0

def install_gpu_acceleration():
    """Install GPU acceleration libraries (optional)"""
    print(f"\n🚀 Installing GPU acceleration libraries (optional)...")
    
    # Check for NVIDIA GPU first
    nvidia_available = False
    try:
        result = subprocess.run(['nvidia-smi'], capture_output=True, text=True)
        if result.returncode == 0:
            nvidia_available = True
            print("✅ NVIDIA GPU detected")
    except FileNotFoundError:
        print("ℹ️  No NVIDIA GPU detected, skipping CUDA packages")
    
    gpu_deps = []
    if nvidia_available:
        gpu_deps = [
            "cupy-cuda12x>=12.0.0",  # CuPy for CUDA
            "faiss-gpu>=1.7.4",  # GPU version of FAISS
            "onnxruntime-gpu>=1.16.0",  # GPU ONNX runtime
        ]
    
    if not gpu_deps:
        print("ℹ️  No GPU acceleration packages to install")
        return True
    
    success_count = 0
    for dep in gpu_deps:
        if run_pip_install([dep], f"GPU dependency: {dep}"):
            success_count += 1
        else:
            print(f"⚠️  Skipping {dep} - GPU acceleration not critical")
    
    print(f"✅ Installed {success_count}/{len(gpu_deps)} GPU acceleration packages")
    return True

def install_model_downloads():
    """Download required model data"""
    print(f"\n📥 Downloading AI model data...")
    
    try:
        # Download spaCy models
        spacy_models = ["en_core_web_sm", "en_core_web_md"]
        for model in spacy_models:
            try:
                print(f"📥 Downloading spaCy model: {model}")
                subprocess.run([sys.executable, "-m", "spacy", "download", model], 
                             capture_output=True, check=True)
                print(f"✅ Downloaded {model}")
            except subprocess.CalledProcessError:
                print(f"⚠️  Failed to download {model} - continuing...")
        
        # Download NLTK data
        try:
            import nltk
            print("📥 Downloading NLTK data...")
            nltk.download('punkt', quiet=True)
            nltk.download('vader_lexicon', quiet=True)
            nltk.download('stopwords', quiet=True)
            nltk.download('wordnet', quiet=True)
            print("✅ Downloaded NLTK data")
        except Exception as e:
            print(f"⚠️  Failed to download NLTK data: {e}")
        
        return True
    except Exception as e:
        print(f"⚠️  Model downloads had issues: {e}")
        return False

def test_imports():
    """Test critical imports"""
    print("\n🔍 Testing critical imports...")
    
    critical_imports = [
        ("torch", "PyTorch"),
        ("transformers", "Transformers"),
        ("cv2", "OpenCV"),
        ("cryptography", "Cryptography"),
        ("faiss", "FAISS"),
        ("sentence_transformers", "Sentence Transformers"),
        ("sklearn", "Scikit-learn"),
        ("PIL", "Pillow"),
        ("librosa", "Librosa"),
        ("spacy", "spaCy"),
        ("nltk", "NLTK"),
        ("ultralytics", "YOLO"),
        ("mediapipe", "MediaPipe"),
        ("whisper", "OpenAI Whisper"),
        ("deepface", "DeepFace"),
        ("pytesseract", "Tesseract OCR")
    ]
    
    success_count = 0
    for module, name in critical_imports:
        try:
            __import__(module)
            print(f"✅ {name}")
            success_count += 1
        except ImportError:
            print(f"❌ {name}")
    
    print(f"\n📊 Successfully imported {success_count}/{len(critical_imports)} critical modules")
    return success_count == len(critical_imports)

def main():
    """Main installation function"""
    print("🚀 Auriel AI Dependencies Installation")
    print("=" * 50)
    
    # Update pip first
    print("📦 Updating pip...")
    subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "pip"], 
                  capture_output=True)
    
    # Install in phases to handle dependencies better
    phases = [
        ("Critical AI/ML Dependencies", install_critical_dependencies),
        ("Media Processing Dependencies", install_media_processing), 
        ("ML Utility Dependencies", install_ml_utilities),
        ("AI System Dependencies", install_ai_systems),
        ("Advanced AI Dependencies", install_advanced_ai),
        ("GPU Acceleration Libraries", install_gpu_acceleration),
        ("AI Model Downloads", install_model_downloads)
    ]
    
    success_count = 0
    for phase_name, phase_func in phases:
        print(f"\n🔄 Phase: {phase_name}")
        if phase_func():
            success_count += 1
        else:
            print(f"⚠️  Phase {phase_name} had issues - continuing...")
    
    print(f"\n📊 Completed {success_count}/{len(phases)} installation phases")
    
    # Test imports
    if test_imports():
        print("\n🎉 All critical dependencies installed successfully!")
        print("🚀 AI Orchestration Service is ready to start!")
        return True
    else:
        print("\n⚠️  Some dependencies are missing. Try running again or install manually.")
        return False

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)