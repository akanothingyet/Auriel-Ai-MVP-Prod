# 🤖 Installing Auriel AI's 52 AI Systems

## 🚀 Quick Install (All Systems)
```bash
cd "C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp"
pip install -r requirements_ai_complete.txt
```

## 📦 Category-by-Category Installation

### 1️⃣ Video Analysis & Detection (12 Systems)
```bash
# Scene detection and cutting optimization
pip install scenedetect[opencv]

# Object detection (1000+ categories)
pip install yolox

# Multi-object tracking
git clone https://github.com/ifzhang/ByteTrack.git
cd ByteTrack && pip install -r requirements.txt && cd ..

# Action recognition (400+ actions)
pip install mmaction2

# Face detection and tracking
pip install insightface

# Emotion analysis (7 emotions)
pip install deepface

# Text extraction (80+ languages)
pip install paddlepaddle paddleocr

# Visual analysis
pip install opencv-python scikit-learn

# Pattern matching (scalable to millions)
pip install faiss-cpu

# NLP and transformers
pip install transformers torch
```

### 2️⃣ Audio Intelligence (10 Systems)
```bash
# Core audio analysis
pip install librosa soundfile

# Audio fingerprinting
pip install pyacoustid

# Voice activity detection
pip install webrtcvad pyAudioAnalysis

# Speech-to-text (99 languages)
pip install openai-whisper

# Advanced audio features (Note: AGPL license)
pip install essentia

# Audio separation (4-stem)
pip install demucs

# Audio processing
pip install pydub

# Noise reduction
pip install noisereduce

# Additional audio tools
pip install scipy numpy
```

### 3️⃣ Content Intelligence & Prediction (10 Systems)
```bash
# ML frameworks
pip install tensorflow xgboost

# Trend forecasting
pip install prophet

# Multi-modal understanding
pip install open_clip_torch

# Additional ML tools
pip install scikit-learn pandas numpy
pip install statsmodels
```

### 4️⃣ Content Creation & Enhancement (8 Systems)
```bash
# LLM for captions (choose one)
pip install transformers  # For Llama/Mistral

# Thumbnail generation
pip install diffusers accelerate

# Color grading
pip install PyOpenColorIO

# Video editing automation
pip install ffmpeg-python moviepy

# Image processing
pip install Pillow imageio imageio-ffmpeg
```

### 5️⃣ Discovery & Optimization (6 Systems)
```bash
# Recommendation engine
pip install implicit

# Analytics and optimization
pip install scipy networkx

# Time series analysis
pip install statsmodels pmdarima
```

### 6️⃣ Safety & Compliance (2 Systems)
```bash
# Content moderation
pip install nudenet

# Additional safety checks
pip install transformers  # Already installed above
```

### 7️⃣ Analytics & Testing (4 Systems)
```bash
# Monitoring
pip install prometheus-client grafana-api

# Performance optimization
pip install ray

# Testing framework
pip install pytest pytest-asyncio
```

## 🔧 Platform-Specific Requirements

### Windows Users
```bash
# May need Visual C++ tools
pip install pywin32

# If you get errors with certain packages
# Install Visual Studio Build Tools:
# https://visualstudio.microsoft.com/downloads/#build-tools-for-visual-studio-2022
```

### GPU Support (Optional but Recommended)
```bash
# For NVIDIA GPUs (check CUDA version first)
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

# For faster inference
pip install onnxruntime-gpu
```

## 📋 Verification Script
Create `verify_ai_install.py`:
```python
#!/usr/bin/env python3
"""Verify AI systems installation"""

import sys

def check_import(module_name, package_name=None):
    if package_name is None:
        package_name = module_name
    try:
        __import__(module_name)
        print(f"✅ {package_name}")
        return True
    except ImportError:
        print(f"❌ {package_name} - pip install {package_name}")
        return False

print("Checking AI Systems Installation...\n")

# Video Analysis
print("🎬 Video Analysis & Detection:")
check_import("scenedetect")
check_import("cv2", "opencv-python")
check_import("insightface")
check_import("deepface")
check_import("paddleocr")
check_import("faiss")

# Audio Intelligence  
print("\n🎵 Audio Intelligence:")
check_import("librosa")
check_import("whisper", "openai-whisper")
check_import("pydub")
check_import("webrtcvad")

# ML/AI
print("\n📊 ML/AI Frameworks:")
check_import("tensorflow")
check_import("torch")
check_import("transformers")
check_import("xgboost")
check_import("prophet")

# Content Creation
print("\n✨ Content Creation:")
check_import("diffusers")
check_import("moviepy")
check_import("ffmpeg")

print("\n✅ Installation check complete!")
```

Run with: `python verify_ai_install.py`

## 🚨 Common Installation Issues

### 1. "Microsoft Visual C++ 14.0 is required"
- Install Visual Studio Build Tools
- Or use pre-built wheels: `pip install [package] --prefer-binary`

### 2. PyTorch Installation
```bash
# Check CUDA version first
nvidia-smi

# Then install matching PyTorch
# CPU only:
pip install torch torchvision torchaudio

# CUDA 11.8:
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

### 3. PaddlePaddle Issues
```bash
# Try the stable version
pip install paddlepaddle==2.4.2

# Or CPU version
pip install paddlepaddle-cpu
```

### 4. Large Downloads
Some packages are large:
- PyTorch: ~2GB
- TensorFlow: ~500MB
- PaddlePaddle: ~500MB
- Whisper models: ~1-5GB (downloaded on first use)

## 💡 Minimal Installation (For Testing)
```bash
# Just the essentials
pip install numpy opencv-python transformers torch

# This enables:
# - Basic video processing
# - Pattern extraction
# - AI predictions
```

## 🎯 Full Installation Time
- Fast internet: 30-60 minutes
- Average internet: 1-2 hours
- First run (model downloads): +30 minutes

## 📊 Disk Space Requirements
- All packages: ~15-20GB
- AI models: ~10-30GB (downloaded as needed)
- Total recommended: 50GB free space

## 🔥 Pro Tips
1. Use virtual environment:
   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```

2. Install in batches to identify issues

3. Some packages have alternatives:
   - `essentia` (AGPL) → Use `librosa` only
   - `paddleocr` → Use `easyocr`
   - `yolox` → Use `ultralytics`

4. For production, consider Docker containers

Ready to process millions of videos with AI! 🚀
