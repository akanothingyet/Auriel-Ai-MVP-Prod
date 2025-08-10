# DEPENDENCIES REFERENCE - All 52 Systems

Complete dependency reference for all Auriel AI systems with exact version specifications.

## Quick Installation Commands

### Video Analysis Systems (1-12)
```bash
# System 1: Scene Detection
pip install opencv-python==4.8.1.78 scikit-learn==1.3.0 numpy==1.24.3

# System 2: Object Detection
pip install ultralytics==8.0.196 torch==2.0.1 torchvision==0.15.1

# System 3: Motion Tracking  
pip install opencv-python==4.8.1.78 scipy==1.11.2

# System 4: Action Recognition
pip install torch==2.0.1 torchvision==0.15.1 opencv-python==4.8.1.78

# System 5: Face Recognition
pip install face-recognition==1.3.0 opencv-python==4.8.1.78

# System 6: Emotion Detection
pip install deepface==0.0.79 tensorflow==2.13.0

# System 7: Text Extraction
pip install easyocr==1.7.0 opencv-python==4.8.1.78

# System 8: Color Analysis
pip install scikit-image==0.21.0 matplotlib==3.7.2

# System 9: Scene Motion Intelligence
pip install opencv-python==4.8.1.78 scikit-learn==1.3.0

# System 10: Pattern Recognition Database
pip install faiss-cpu==1.7.4 numpy==1.24.3

# System 11: Synchronized Pattern Recognition
pip install librosa==0.10.1 opencv-python==4.8.1.78

# System 12: Story Arc Detection
pip install transformers==4.35.0 torch==2.0.1
```

### Audio Intelligence Systems (13-22)
```bash
# System 13: Audio Analysis Engine
pip install librosa==0.10.1 scipy==1.11.2

# System 14: Music Matching System
pip install librosa==0.10.1 scikit-learn==1.3.0

# System 15: Speech Analysis Engine
pip install librosa==0.10.1 scipy==1.11.2

# System 16: Music Copyright Detection
pip install librosa==0.10.1 requests==2.31.0

# System 17: Advanced Transcription (Whisper)
pip install openai-whisper==20231117 torch==2.0.1

# System 18: Audio Intelligence System
pip install librosa==0.10.1 numpy==1.24.3

# System 19: Advanced Audio Analysis Suite
pip install librosa==0.10.1 matplotlib==3.7.2

# System 20: Music/Speech Separator
pip install demucs==4.0.0 torch==2.0.1

# System 21: Audio Quality Assessment
pip install librosa==0.10.1 scipy==1.11.2

# System 22: Loop Point Detection
pip install librosa==0.10.1 numpy==1.24.3
```

### Content Intelligence Systems (23-32)
```bash
# System 23: Viral Prediction Engine
pip install scikit-learn==1.3.0 xgboost==1.7.6

# System 24: Trend Analysis System
pip install pandas==2.1.0 scikit-learn==1.3.0

# System 25: Quality Scoring Engine
pip install scikit-learn==1.3.0 numpy==1.24.3

# System 26: Edit Suggestion Engine
pip install scikit-learn==1.3.0 opencv-python==4.8.1.78

# System 27: Viral Intelligence Engine
pip install transformers==4.35.0 torch==2.0.1

# System 28: Quality Prediction
pip install scikit-learn==1.3.0 pandas==2.1.0

# System 29: Platform Intelligence
pip install requests==2.31.0 pandas==2.1.0

# System 30: Duration Intelligence
pip install numpy==1.24.3 scipy==1.11.2

# System 31: Competitive Intelligence
pip install requests==2.31.0 beautifulsoup4==4.12.2

# System 32: Multimodal CLIP
pip install transformers==4.35.0 torch==2.0.1 Pillow==10.0.0
```

### Content Creation Systems (33-40)
```bash
# System 33: Caption & Hook Generator
pip install transformers==4.35.0 torch==2.0.1

# System 34: Thumbnail Intelligence
pip install Pillow==10.0.0 opencv-python==4.8.1.78

# System 35: Effects Recommendation Engine
pip install opencv-python==4.8.1.78 scikit-learn==1.3.0

# System 36: Visual Learning Pipeline
pip install torch==2.0.1 torchvision==0.15.1

# System 37: Color Grading Engine
pip install opencv-python==4.8.1.78 scikit-image==0.21.0

# System 38: Content Creation Assistant
pip install transformers==4.35.0 torch==2.0.1

# System 39: Video Processing Suite
pip install ffmpeg-python==0.2.0 opencv-python==4.8.1.78

# System 40: Export Optimization
pip install ffmpeg-python==0.2.0 Pillow==10.0.0
```

### Discovery & Optimization Systems (41-46)
```bash
# System 41: Hashtag Intelligence
pip install transformers==4.35.0 requests==2.31.0

# System 42: Trend Prediction
pip install pandas==2.1.0 scikit-learn==1.3.0

# System 43: Posting Time Optimization
pip install pandas==2.1.0 numpy==1.24.3

# System 44: Real-time Trend Surfing
pip install requests==2.31.0 websockets==11.0.3

# System 45: Recommendation Engine
pip install scikit-learn==1.3.0 pandas==2.1.0

# System 46: Cross-Platform Learning
pip install torch==2.0.1 scikit-learn==1.3.0
```

### Safety & Compliance Systems (47-48)
```bash
# System 47: Content Moderation
pip install transformers==4.35.0 torch==2.0.1

# System 48: Brand Consistency
pip install opencv-python==4.8.1.78 scikit-learn==1.3.0
```

### Core Processing Systems (49-52)
```bash
# System 49: Performance Analytics
pip install pandas==2.1.0 numpy==1.24.3 psutil==5.9.5

# System 50: A/B Testing Framework
pip install scipy==1.11.2 pandas==2.1.0 numpy==1.24.3

# System 51: Performance Optimization
pip install scikit-learn==1.3.0 numpy==1.24.3 psutil==5.9.5

# System 52: Quality Assurance
pip install pytest==7.4.0 opencv-python==4.8.1.78 numpy==1.24.3
```

## Consolidated Installation Script

### All Dependencies at Once
```bash
# Core ML/AI Libraries
pip install torch==2.0.1
pip install torchvision==0.15.1
pip install transformers==4.35.0
pip install scikit-learn==1.3.0
pip install numpy==1.24.3
pip install scipy==1.11.2
pip install pandas==2.1.0

# Computer Vision
pip install opencv-python==4.8.1.78
pip install ultralytics==8.0.196
pip install scikit-image==0.21.0
pip install Pillow==10.0.0

# Audio Processing
pip install librosa==0.10.1
pip install openai-whisper==20231117
pip install demucs==4.0.0

# Specialized Libraries
pip install face-recognition==1.3.0
pip install deepface==0.0.79
pip install easyocr==1.7.0
pip install faiss-cpu==1.7.4
pip install xgboost==1.7.6

# System and Web
pip install psutil==5.9.5
pip install requests==2.31.0
pip install websockets==11.0.3
pip install beautifulsoup4==4.12.2

# Video Processing
pip install ffmpeg-python==0.2.0

# Visualization and Utils
pip install matplotlib==3.7.2
pip install PyYAML==6.0
pip install pytest==7.4.0

# Deep Learning Frameworks
pip install tensorflow==2.13.0

# Motion Tracking (if needed)
pip install filterpy==1.4.5
pip install lap==0.4.0
pip install soundfile==0.12.1
```

## System Requirements

### Hardware Requirements
- **CPU**: Multi-core processor (8+ cores recommended)
- **RAM**: 16GB minimum, 32GB recommended
- **GPU**: NVIDIA GPU with 8GB+ VRAM for systems requiring GPU acceleration
- **Storage**: 100GB+ available space for models and processing

### Software Requirements
- **Python**: 3.8+ (3.9 recommended)
- **CUDA**: 11.8+ (for GPU-accelerated systems)
- **FFmpeg**: Latest version (for video processing)
- **OS**: Linux (Ubuntu 20.04+), Windows 10+, or macOS 10.15+

### GPU-Dependent Systems
These systems require GPU acceleration for optimal performance:
- System 2: Object Detection (YOLO)
- System 4: Action Recognition
- System 17: Advanced Transcription (Whisper)
- System 20: Music/Speech Separator (Demucs)
- System 27: Viral Intelligence Engine
- System 32: Multimodal CLIP
- System 36: Visual Learning Pipeline

### Installation Notes

1. **Virtual Environment Recommended**:
   ```bash
   python -m venv auriel_ai_env
   source auriel_ai_env/bin/activate  # Linux/Mac
   # or
   auriel_ai_env\Scripts\activate  # Windows
   ```

2. **PyTorch GPU Setup**:
   ```bash
   # For CUDA 11.8
   pip install torch==2.0.1 torchvision==0.15.1 --index-url https://download.pytorch.org/whl/cu118
   ```

3. **FFmpeg Installation**:
   - Ubuntu: `sudo apt install ffmpeg`
   - macOS: `brew install ffmpeg`
   - Windows: Download from https://ffmpeg.org/

4. **Common Issues**:
   - For face-recognition issues on Windows: Install Visual Studio Build Tools
   - For audio processing: Ensure system audio drivers are updated
   - For GPU issues: Verify CUDA installation and driver compatibility

## Troubleshooting

### Common Dependency Conflicts
1. **PyTorch Version Conflicts**: Ensure all PyTorch-related packages use compatible versions
2. **OpenCV Issues**: Use opencv-python (headless) for server environments
3. **Audio Library Conflicts**: Install audio libraries in specific order: librosa → soundfile → others

### Version Compatibility Matrix
| Python | PyTorch | Transformers | OpenCV | Notes |
|--------|---------|--------------|---------|--------|
| 3.8    | 2.0.1   | 4.35.0      | 4.8.1.78| Tested |
| 3.9    | 2.0.1   | 4.35.0      | 4.8.1.78| Recommended |
| 3.10   | 2.0.1   | 4.35.0      | 4.8.1.78| Supported |
| 3.11   | 2.0.1   | 4.35.0      | 4.8.1.78| Beta |

---

*This reference contains all exact version specifications for the 52 AI systems in Auriel AI. Use these versions to ensure compatibility and optimal performance.*