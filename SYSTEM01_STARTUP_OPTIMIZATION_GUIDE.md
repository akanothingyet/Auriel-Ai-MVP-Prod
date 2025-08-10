# System 01 Scene Detection Engine - Server Optimization Guide

## 🚀 Quick Start - Optimized for System 01 Testing

### 1. Pre-Flight System Optimization
First, run the optimization script to prepare your system:

```bash
# Navigate to project directory
cd "C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp"

# Run system optimization (recommended before every test session)
python optimize_server_for_testing.py
```

**Expected Output:**
- ✅ System resources check
- ✅ Environment variable optimization  
- ✅ Pre-warmed Python imports (10/10 successful)
- ✅ GPU acceleration confirmed (NVIDIA RTX 3070)
- ✅ Memory optimization (11GB+ available)

### 2. Optimized Server Startup Commands

#### 🏆 **RECOMMENDED FOR SYSTEM 01 TESTING:**
```bash
set PYTHONUNBUFFERED=1 && python -O -W ignore infrastructure/scripts/cross-platform/ai/auriel_real_server.py
```

#### 📊 **WITH REAL-TIME PERFORMANCE MONITORING:**
Open two terminals:

**Terminal 1** (Server):
```bash
set PYTHONUNBUFFERED=1 && python -O -W ignore infrastructure/scripts/cross-platform/ai/auriel_real_server.py
```

**Terminal 2** (Monitor):
```bash
python monitor_system01_performance.py
```

#### 🐛 **DEBUG MODE (if issues occur):**
```bash
set PYTHONUNBUFFERED=1 && python infrastructure/scripts/cross-platform/ai/auriel_real_server.py --debug --verbose
```

### 3. System Performance Baseline

**Current System Specifications:**
- **CPU:** 10 cores (20 logical threads) @ 3.7GHz
- **Memory:** 32GB total, 11GB+ available for AI processing
- **GPU:** NVIDIA GeForce RTX 3070 (GPU acceleration enabled)
- **Storage:** 166GB free space

**Performance Targets for System 01:**
- Scene detection processing: **Real-time capable**
- Memory usage: **< 8GB for typical videos**
- GPU utilization: **70-90% optimal range**
- Processing speed: **2-4x CPU, 10-20x with GPU acceleration**

## 🎬 System 01 Scene Detection Engine Ready State

### Verified Dependencies:
- ✅ **PySceneDetect** - Core scene detection (imported in 154ms)
- ✅ **OpenCV** - Video processing (imported in 46ms)
- ✅ **PyTorch** - GPU acceleration (pre-loaded)
- ✅ **FFmpeg** - Video splitting/export
- ✅ **NumPy** - Mathematical operations

### Server Endpoints for Testing:
- **Main Server:** http://localhost:7777
- **AI Status:** http://localhost:7777/api/v1/ai-systems/status
- **Health Check:** http://localhost:7777/health
- **Scene Detection:** http://localhost:7777/api/v1/video/scene-detection

## 📊 Real-Time Performance Monitoring

The performance monitor provides:
- **Live dashboard** with CPU, GPU, memory metrics
- **Performance alerts** for resource bottlenecks
- **Scene detection specific metrics**
- **Automatic logging** to JSON files
- **Final performance report** when stopped

**Monitor Display Example:**
```
🚀 AURIEL AI - SYSTEM 01 SCENE DETECTION PERFORMANCE MONITOR
⏰ Monitoring Time: 5.2 minutes | Update Interval: 2.0s
🖥️  CPU: 🟢  31.4% | 3696 MHz | 10C/20T
💾 Memory: 🟢  65.6% | 20.9GB / 31.9GB | 11.0GB free
🎮 GPU: 🟢  45.2% | 62.1% VRAM | 67°C | 185W
✅ PERFORMANCE STATUS: All systems optimal
```

## 🔧 Environment Optimizations Applied

The optimization script automatically configures:

```bash
# Threading optimizations
OMP_NUM_THREADS=8
MKL_NUM_THREADS=8
NUMEXPR_NUM_THREADS=4

# Memory optimizations
MALLOC_ARENA_MAX=4
PYTHONHASHSEED=0

# CUDA optimizations
CUDA_DEVICE_ORDER=PCI_BUS_ID
CUDA_VISIBLE_DEVICES=0

# Clean output
TF_CPP_MIN_LOG_LEVEL=2
PYTHONWARNINGS=ignore::UserWarning

# FFmpeg configuration
FFMPEG_BINARY=ffmpeg
IMAGEIO_FFMPEG_EXE=ffmpeg
```

## ⚡ Expected Performance for System 01

### Scene Detection Capabilities:
- **Frame-level precision** scene detection
- **Adaptive threshold algorithms** for content-aware analysis
- **GPU accelerated processing** (10-20x speedup vs CPU)
- **Viral hook identification** (3-7 second optimal segments)
- **Batch processing** for multiple videos
- **Real-time processing** for live streams

### Processing Speed Estimates:
- **1080p video:** ~0.5-2x real-time with GPU
- **4K video:** ~0.2-0.8x real-time with GPU
- **Concurrent processing:** Up to 4 videos simultaneously

## 🚨 Troubleshooting

### If Performance Monitor Shows High Usage:
- **CPU > 90%:** Reduce concurrent processing, close other applications
- **Memory > 85%:** Clear browser tabs, restart system if needed
- **GPU > 95%:** Reduce video resolution or batch size

### If Server Fails to Start:
1. Run diagnostic: `python optimize_server_for_testing.py`
2. Check dependencies: All 10/10 imports should be successful
3. Verify ports: Ensure port 7777 is available
4. Use debug mode: Add `--debug --verbose` flags

### Common Issues:
- **Redis not found:** System will work without Redis caching
- **FFmpeg missing:** Install FFmpeg for video processing
- **CUDA errors:** Ensure NVIDIA drivers are updated

## 📈 Success Metrics

**System Ready When:**
- ✅ Server starts without errors
- ✅ All AI systems report healthy status
- ✅ GPU acceleration confirmed
- ✅ Memory usage stable < 85%
- ✅ Scene detection endpoints respond

**Optimal Testing Conditions:**
- 🟢 CPU usage: 30-70% baseline
- 🟢 Memory usage: 60-80% 
- 🟢 GPU utilization: 10-30% idle, 70-90% processing
- 🟢 System temperature: < 75°C

---

## 🎯 Ready for System 01 Testing!

Your Auriel AI server is now optimized for Scene Detection Engine testing. The system will provide:

- **Real-time scene detection** with GPU acceleration
- **Performance monitoring** for optimization insights
- **Automatic alerting** for resource bottlenecks
- **Comprehensive logging** for analysis

**Start testing with confidence!** 🚀