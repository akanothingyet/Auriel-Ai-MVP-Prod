# 🛡️ Auriel AI GPU Safety System

## RTX 3070 Protection Guide

This safety system prevents GPU overload and monitor blackouts when running Auriel AI's 52 AI systems.

## 🚀 Safe Startup Files

### Primary Startup (Recommended)
- **`start_auriel_safe.py`** - Python script with full GPU monitoring
- **`start_auriel_safe.bat`** - Windows batch file with user-friendly interface

### Emergency Tools
- **`emergency_gpu_shutdown.py`** - Emergency process termination
- **`emergency_gpu_shutdown.bat`** - Emergency shutdown with Windows interface

## 📊 Safety Features

### GPU Monitoring
- **Real-time memory tracking** - Updates every 2 seconds
- **Temperature monitoring** - Prevents thermal throttling
- **Process monitoring** - Tracks GPU-using applications
- **Automatic safety checks** - Before each AI system activation

### Safety Limits
- **70% Memory Limit** - Normal operation threshold
- **75% Critical Limit** - Emergency shutdown trigger
- **83°C Temperature** - Thermal protection limit
- **95% Utilization** - Processing load limit

### Gradual Initialization
Instead of loading all 52 AI systems at once, the system uses stages:

1. **Stage 1: Essential Core (3 max concurrent)**
   - AI orchestration engine
   - Intelligent intake
   - Viral intelligence engine

2. **Stage 2: Video Processing (2 max concurrent)**
   - Intelligent clip selector
   - Pattern recognition
   - Transcription intelligence

3. **Stage 3: AI Analysis (1 max concurrent)**
   - Face emotion system
   - Object detection (YOLO)
   - Scene detection

4. **Stage 4: Enhancement (2 max concurrent)**
   - Quality prediction
   - Performance optimization
   - Real-time learning

5. **Stage 5: Intelligence (3 max concurrent)**
   - Batch processing
   - Platform intelligence
   - Duration intelligence

## 🟢 Status Indicators

The system shows real-time GPU status with color-coded indicators:

- 🟢 **Green (Safe)** - Memory usage under 60%
- 🟠 **Orange (Caution)** - Memory usage 60-70%
- 🟡 **Yellow (Warning)** - Memory usage 70-75%
- 🔴 **Red (Critical)** - Memory usage over 75% (Emergency shutdown)

## 🚀 How to Use Safe Startup

### Option 1: Windows Batch File (Easiest)
```batch
# Double-click this file:
start_auriel_safe.bat
```

### Option 2: Python Script (More Control)
```bash
python start_auriel_safe.py
```

### What Happens During Startup:
1. **Initial GPU Check** - Verifies system is safe to start
2. **Monitoring Activation** - Starts real-time GPU monitoring
3. **Staged AI Loading** - Gradually activates AI systems
4. **Safety Pauses** - Allows GPU to stabilize between stages
5. **Server Launch** - Starts the web server once AI systems are ready

## 🚨 Emergency Procedures

### If System Becomes Unresponsive:
1. **Press Ctrl+C** in the startup window for graceful shutdown
2. **Run Emergency Shutdown** if Ctrl+C doesn't work:
   ```batch
   emergency_gpu_shutdown.bat
   ```
3. **Force Restart** if emergency shutdown fails

### If Monitor Goes Black:
1. **Don't panic** - this is usually temporary
2. **Wait 30 seconds** for potential auto-recovery
3. **Press Ctrl+Alt+Del** to access Task Manager
4. **End GPU processes** manually if needed
5. **Restart computer** as last resort

### If GPU Memory Stays High:
1. **Check for stuck processes** in Task Manager
2. **Look for Python processes** using high memory
3. **End AI-related processes** manually
4. **Restart if memory doesn't clear**

## 📋 Monitoring Features

### Real-time Display
The system continuously shows:
- **GPU Memory Usage** - Current MB used and percentage
- **Temperature** - Current GPU temperature (if available)
- **Processing Load** - GPU utilization percentage
- **Active AI Systems** - Count of successfully loaded systems

### Logging
All safety events are logged to:
- **`auriel_safe_startup.log`** - Detailed technical log
- **Console output** - Real-time status updates

## ⚙️ Advanced Configuration

### Customizing Safety Limits
Edit the `SafetyLimits` class in `start_auriel_safe.py`:

```python
@dataclass
class SafetyLimits:
    max_memory_percent: float = 70.0      # Main safety limit
    max_temperature_celsius: float = 83.0  # Temperature limit
    max_utilization_percent: float = 95.0  # Utilization limit
    warning_memory_percent: float = 60.0   # Warning threshold
    critical_memory_percent: float = 75.0  # Emergency threshold
```

### Adjusting Initialization Stages
Modify the `ai_system_stages` dictionary to change:
- **System groupings** - Which AI systems load together
- **Concurrency limits** - How many systems load simultaneously
- **Stage descriptions** - User-friendly stage names

## 🔧 Troubleshooting

### Common Issues

**"nvidia-smi not found"**
- GPU monitoring will use fallback process monitoring
- System will still work but with less precise monitoring
- Consider installing NVIDIA drivers with CUDA toolkit

**"Python not found"**
- Install Python 3.8+ from python.org
- Add Python to system PATH during installation
- Restart command prompt after installation

**"Required packages missing"**
- Script will auto-install missing packages
- If auto-install fails, run manually: `pip install psutil fastapi uvicorn`

**"GPU safety limit reached"**
- Other applications may be using GPU memory
- Close unnecessary applications (browsers, games, etc.)
- Restart computer to clear GPU memory

### Performance Tips

1. **Close unnecessary applications** before startup
2. **Update GPU drivers** for better memory management  
3. **Increase virtual memory** if system RAM is low
4. **Monitor background processes** that might use GPU

## 📞 Support

If you continue to experience GPU overload issues:

1. **Check system specifications** - Ensure RTX 3070 meets minimum requirements
2. **Monitor system temperatures** - Ensure adequate cooling
3. **Review error logs** - Check `auriel_safe_startup.log` for specific errors
4. **Consider hardware upgrades** - More RAM can reduce GPU memory pressure

## 🔒 Safety Guarantees

This system provides:
- ✅ **Automatic monitoring** - Continuous GPU health checks
- ✅ **Graceful degradation** - Reduces load before problems occur
- ✅ **Emergency protection** - Immediate shutdown if limits exceeded
- ✅ **Process recovery** - Restarts failed AI systems safely
- ✅ **User control** - Manual override options available

**Remember**: The goal is to keep your RTX 3070 running smoothly while maximizing AI system performance. When in doubt, the system errs on the side of caution to protect your hardware.