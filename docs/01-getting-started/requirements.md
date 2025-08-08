# System Requirements

This page outlines the hardware and software requirements for running Auriel AI.

## Minimum Requirements

### Hardware
- **CPU**: 8 cores (Intel i7 / AMD Ryzen 7 / Apple M1)
- **RAM**: 16GB DDR4/DDR5 
- **Storage**: 50GB free space (SSD recommended)
- **Network**: Broadband internet connection

### Software
- **Operating System**: 
  - macOS 12.0+ (Apple Silicon recommended)
  - Linux Ubuntu 20.04+ / Debian 11+
  - Windows 10/11 Pro (with WSL2)
- **Docker**: Docker Desktop 4.15+
- **Python**: 3.11 or higher
- **Node.js**: 20.0 or higher
- **Git**: Latest version

## Recommended Requirements

### Hardware
- **CPU**: 12+ cores (Intel i9 / AMD Ryzen 9 / Apple M2/M3)
- **RAM**: 32GB+ DDR4/DDR5
- **Storage**: 200GB+ free space (NVMe SSD)
- **GPU**: NVIDIA RTX 4060+ or Apple Silicon
- **Network**: High-speed broadband (100+ Mbps)

### Software
- **Operating System**: macOS 14+ (Apple Silicon)
- **Docker**: Latest Docker Desktop
- **Python**: 3.11+ with pip
- **Node.js**: 20+ with npm
- **FFmpeg**: Latest version

## Platform-Specific Requirements

### macOS (Recommended Platform)

#### Apple Silicon (M1/M2/M3)
- **Advantages**: Native GPU acceleration, optimized AI processing
- **RAM**: 16GB unified memory minimum, 32GB+ recommended
- **Storage**: 100GB+ available space

#### Intel Mac
- **CPU**: Intel i7 2.6GHz or higher
- **RAM**: 32GB recommended (AI processing is more RAM-intensive)
- **GPU**: Discrete GPU recommended for faster processing

### Linux (Ubuntu/Debian)

#### Minimum
- **Distribution**: Ubuntu 20.04 LTS or Debian 11
- **Kernel**: 5.4 or higher
- **RAM**: 16GB minimum
- **GPU**: Optional NVIDIA GPU with CUDA support

#### With GPU Acceleration
- **GPU**: NVIDIA RTX 3060+ with 8GB+ VRAM
- **CUDA**: Version 11.8 or higher
- **cuDNN**: Version 8.6 or higher
- **Driver**: NVIDIA 525.60.13 or higher

### Windows

#### System Requirements
- **OS**: Windows 10 Pro/11 Pro (WSL2 support required)
- **WSL**: Windows Subsystem for Linux 2
- **Docker**: Docker Desktop with WSL2 backend
- **PowerShell**: 7.0 or higher

#### GPU Support
- **GPU**: NVIDIA RTX 3060+ with Windows GPU support
- **CUDA**: Windows CUDA toolkit 11.8+

## Storage Requirements

### By Component
- **Base System**: 5GB
- **Docker Images**: 15GB  
- **Database**: 2-10GB (grows with usage)
- **Video Storage**: 50-500GB (depends on usage)
- **AI Models**: 10GB
- **Logs & Cache**: 5GB

### Processing Requirements
- **Temporary Space**: 5x video file size during processing
- **Example**: Processing a 1GB video needs 5GB free space
- **Recommendation**: Keep 100GB+ free for smooth operation

## Network Requirements

### Bandwidth
- **Minimum**: 25 Mbps download / 10 Mbps upload
- **Recommended**: 100 Mbps download / 50 Mbps upload
- **Heavy Usage**: 1 Gbps for multiple concurrent users

### Ports Used
- **8055**: Directus admin interface
- **5432**: PostgreSQL database
- **6379**: Redis cache
- **3001**: MCP server API
- **3000**: WebSocket server (if enabled)

## Browser Requirements

### Supported Browsers
- **Chrome**: 110+ (recommended)
- **Firefox**: 110+
- **Safari**: 16+ (macOS)
- **Edge**: 110+ (Windows)

### Browser Features Required
- **JavaScript**: ES2022 support
- **WebSocket**: For real-time updates
- **Local Storage**: For user preferences
- **FileAPI**: For video uploads

## Software Dependencies

### Core Dependencies
```bash
# Python packages (automatically installed)
torch>=2.0.0
torchvision>=0.15.0
opencv-python>=4.8.0
ffmpeg-python>=0.2.0
whisper>=1.0.0
transformers>=4.30.0

# Node.js packages (automatically installed)  
next>=14.0.0
react>=18.0.0
directus>=10.0.0
```

### System Dependencies
- **FFmpeg**: Video/audio processing (critical)
- **ImageMagick**: Image processing (optional)
- **PostgreSQL Client**: Database tools (optional)
- **Redis CLI**: Cache management (optional)

## Performance Expectations

### Processing Times
Based on recommended hardware:

#### Video Analysis (per minute of video)
- **Apple M2**: 30-45 seconds
- **Intel i9**: 60-90 seconds  
- **AMD Ryzen 9**: 45-75 seconds
- **With GPU**: 20-30 seconds

#### Clip Generation
- **Short clips (15s)**: 10-30 seconds
- **Medium clips (30s)**: 30-60 seconds
- **Long clips (60s)**: 60-120 seconds

### Concurrent Processing
- **16GB RAM**: 1-2 videos simultaneously
- **32GB RAM**: 3-5 videos simultaneously  
- **64GB RAM**: 8-10 videos simultaneously

## Compatibility Matrix

### Operating System Support

| OS | Version | Support Level | GPU Support |
|---|---|---|---|
| macOS (Apple Silicon) | 12.0+ | Full ✅ | Native GPU |
| macOS (Intel) | 12.0+ | Full ✅ | Limited |
| Ubuntu | 20.04+ | Full ✅ | NVIDIA CUDA |
| Debian | 11+ | Full ✅ | NVIDIA CUDA |
| Windows 10/11 Pro | Latest | Partial ⚠️ | NVIDIA CUDA |
| Windows Home | Latest | Limited ⚠️ | No |

### Docker Support

| Platform | Docker Version | Notes |
|---|---|---|
| macOS | Desktop 4.15+ | Recommended |
| Linux | Engine 20.10+ | Native performance |
| Windows | Desktop 4.15+ + WSL2 | Requires Pro/Enterprise |

## Resource Monitoring

### Recommended Monitoring
```bash
# Check CPU usage
htop  # Linux/macOS
Get-Process  # Windows

# Check memory usage  
free -h  # Linux
memory_pressure  # macOS
Get-WmiObject -Class Win32_OperatingSystem  # Windows

# Check disk space
df -h  # Linux/macOS
Get-PSDrive  # Windows

# Check GPU usage (NVIDIA)
nvidia-smi

# Check Docker resources
docker stats
```

### Warning Thresholds
- **CPU**: >90% sustained usage
- **RAM**: >85% usage
- **Disk**: <10GB free space
- **GPU Memory**: >90% usage

## Optimization Tips

### For Limited Resources
1. **Reduce concurrent processing**: Process one video at a time
2. **Lower quality settings**: Use CRF 28 instead of 23
3. **Smaller batch sizes**: Process shorter video segments
4. **Disable GPU features**: If causing instability

### For Maximum Performance
1. **Use Apple Silicon**: Best performance per watt
2. **Add NVIDIA GPU**: Significant speedup for AI processing
3. **Use NVMe SSD**: Faster video read/write
4. **Increase RAM**: More concurrent processing capability

## Getting Help

### Performance Issues
- **[Performance Guide](../05-operations/monitoring.md)** - Optimize your setup
- **[Troubleshooting](../02-guides/troubleshooting.md)** - Common performance problems

### Hardware Recommendations  
- **[GitHub Discussions](https://github.com/your-org/auriel-ai-mvp/discussions)** - Community hardware recommendations
- **[Issues](https://github.com/your-org/auriel-ai-mvp/issues)** - Report compatibility problems

---

**Ready to install?** → [Installation Guide](installation.md)