# AI Core - Intelligence Systems Hub

## Overview

The AI Core is the intelligence engine of Auriel AI, managing 4 production systems with architecture designed to scale to 52 total systems. It provides a unified interface for video analysis, processing, and optimization through the central orchestrator.

## Architecture

```
ai-core/
├── orchestrator.py              # Central AI Systems Coordinator
├── __init__.py                 # Base AI system interfaces
├── production/                 # 4 Working AI Systems (ACTIVE)
│   ├── whisper/               # Speech-to-text system
│   │   ├── shared_whisper_service.py
│   │   └── __init__.py
│   ├── subtitles/             # Subtitle generation engine  
│   │   ├── subtitle_intelligence_engine.py
│   │   └── __init__.py
│   ├── video/                 # Video processing system
│   │   └── __init__.py        # [PLACEHOLDER]
│   └── clips/                 # Clip extraction system
│       └── __init__.py        # [PLACEHOLDER]
└── development/               # 48 Future AI Systems (PLANNED)
    ├── tier-1/                # Foundation systems (8)
    ├── tier-2/                # Enhancement systems (20)  
    └── tier-3/                # Advanced systems (20)
```

## Production Systems Status

### ✅ 1. Whisper Transcription System
**Location**: `production/whisper/`  
**Status**: FULLY FUNCTIONAL  
**Capabilities**:
- OpenAI Whisper model integration
- Singleton service for memory efficiency
- Multi-language transcription support
- Word-level timestamp generation
- GPU/CPU automatic fallback
- Model size optimization (tiny → large)

**Key Features**:
```python
from production.whisper.shared_whisper_service import get_shared_whisper_service

whisper = get_shared_whisper_service()
whisper.initialize(model_size="base")
result = whisper.transcribe("video.mp4", word_timestamps=True)
```

### ✅ 2. Subtitle Intelligence Engine
**Location**: `production/subtitles/`  
**Status**: FULLY FUNCTIONAL  
**Capabilities**:
- Intelligent subtitle generation from Whisper output
- Karaoke-style word-level timing
- Multiple format support (SRT, VTT, ASS)
- Auto-formatting and line breaking
- Reading speed optimization
- Visual styling options

**Key Features**:
```python
from production.subtitles.subtitle_intelligence_engine import create_subtitle_intelligence_engine

engine = create_subtitle_intelligence_engine()
subtitles = engine.generate_subtitles(transcription_data)
```

### 🔄 3. Video Processing System
**Location**: `production/video/`  
**Status**: PLACEHOLDER - NEEDS IMPLEMENTATION  
**Planned Capabilities**:
- FFmpeg integration for video manipulation
- Format conversion and optimization
- Resolution and quality adjustment
- Thumbnail generation
- Metadata extraction
- Compression optimization

### 🔄 4. Clip Extraction System
**Location**: `production/clips/`  
**Status**: PLACEHOLDER - NEEDS IMPLEMENTATION  
**Planned Capabilities**:
- Viral segment detection algorithms
- Automated clip boundary detection
- Quality scoring and ranking
- Platform-specific optimization (TikTok, YouTube, Instagram)
- Batch clip generation
- Export format customization

## Central Orchestrator

**File**: `orchestrator.py`  
**Status**: FULLY FUNCTIONAL

The orchestrator provides unified access to all AI systems:

### Key Features
- **System Discovery**: Automatic registration of available AI systems
- **Processing Pipeline**: Coordinate multi-system video analysis  
- **Load Balancing**: Distribute workload across systems
- **Health Monitoring**: Track system status and performance
- **Metrics Collection**: Gather performance data
- **Error Handling**: Graceful failure recovery

### Usage Example
```python
from orchestrator import get_orchestrator

orchestrator = get_orchestrator()

# Process video through AI pipeline
results = await orchestrator.process_video(
    video_path="video.mp4", 
    pipeline="default"
)

# Check system health
health = orchestrator.get_system_health()
print(f"Systems online: {health['total_systems']}")

# Get performance metrics
metrics = orchestrator.get_system_metrics()
```

### Processing Pipelines

#### Default Pipeline
1. **Whisper**: Extract audio transcription with word timing
2. **Subtitles**: Generate formatted subtitles from transcription
3. **Clips**: Detect viral segments (when implemented)
4. **Video**: Process and optimize output (when implemented)

#### Custom Pipelines (Future)
- **Audio-Only**: Whisper → Subtitles  
- **Quick-Analysis**: Lightweight processing
- **Full-Intelligence**: All 52 systems (future)

## Development Systems (48 Planned)

### Tier 1: Foundation Systems (8 Systems)
**Status**: PLANNING PHASE
- Scene Detection System
- Object Recognition System  
- Motion Tracking System
- Audio Analysis System
- Color Analysis System
- Text Detection System
- Face Detection System
- Emotion Recognition System

### Tier 2: Enhancement Systems (20 Systems)  
**Status**: ROADMAP DEFINED
- Advanced audio processing
- Visual enhancement systems
- Content optimization engines
- Platform-specific processors
- Quality assessment tools

### Tier 3: Advanced Systems (20 Systems)
**Status**: FUTURE DEVELOPMENT  
- Viral prediction algorithms
- Advanced content intelligence
- Cross-platform optimization
- Machine learning optimization
- Advanced analytics systems

See [52 Systems Roadmap](../../52_SYSTEMS_ROADMAP.md) for complete development plan.

## System Integration

### Base AI System Interface
All systems implement the `BaseAISystem` interface:

```python
class BaseAISystem:
    def get_info(self) -> SystemInfo
    def health_check(self) -> HealthStatus  
    def get_metrics(self) -> SystemMetrics
    async def process(self, input_data: Dict) -> Any
    async def shutdown(self) -> None
```

### System Registration
Systems register with the orchestrator:

```python
# Register new AI system
orchestrator.register_system("my_system", MyAISystem())

# Check registered systems
systems = orchestrator.list_systems()
```

## Development Guidelines

### Adding New AI Systems

1. **Create System Directory**
   ```bash
   mkdir -p production/new_system/
   touch production/new_system/__init__.py
   touch production/new_system/new_system_engine.py
   ```

2. **Implement Base Interface**
   ```python
   from .. import BaseAISystem
   
   class NewAISystem(BaseAISystem):
       def get_info(self) -> SystemInfo:
           return SystemInfo(name="New System", version="1.0.0")
           
       async def process(self, input_data: Dict) -> Any:
           # System processing logic
           pass
   ```

3. **Register with Orchestrator**
   ```python
   # In orchestrator._initialize_production_systems()
   new_system = NewAISystem()
   self.register_system("new_system", new_system)
   ```

### Testing AI Systems

```bash
# Run specific system tests
pytest tests/unit/ai_core/ -v

# Test orchestrator
python -c "
from src.ai_core.orchestrator import get_orchestrator
health = get_orchestrator().get_system_health()
print(f'AI Systems Status: {health}')
"

# Integration tests
pytest tests/integration/ai_edge_functions/ -v
```

## Performance Considerations

### Memory Management
- **Whisper Service**: Singleton pattern prevents multiple model loading
- **GPU Optimization**: Automatic CUDA detection and fallback
- **Model Caching**: Efficient model reuse across requests

### Scaling Architecture
- **Async Processing**: Non-blocking system operations
- **Pipeline Parallelization**: Systems can run in parallel when possible
- **Resource Monitoring**: Track CPU, memory, and GPU usage

### Error Handling
- **Graceful Degradation**: Systems fail independently
- **Automatic Retry**: Transient error recovery
- **Fallback Systems**: CPU fallback for GPU systems

## Monitoring & Observability

### Health Checks
- Individual system health monitoring
- Overall orchestrator status
- Resource utilization tracking
- Error rate monitoring

### Metrics Collection
- Processing time per system
- Success/failure rates  
- Resource consumption
- Queue lengths and processing backlogs

### Logging
- Structured logging with correlation IDs
- Debug information for development
- Production-ready log levels
- Integration with monitoring tools

## Next Development Steps

### Immediate (Phase 1)
1. **Implement Video Processing System**
   - FFmpeg integration
   - Basic video manipulation
   - Format conversion

2. **Implement Clip Extraction System**
   - Simple segment detection
   - Basic viral analysis
   - Export functionality

### Short Term (Phase 2)  
1. **Enhanced Integration Testing**
   - Full pipeline validation
   - Performance benchmarking
   - Load testing

2. **Production Optimization**
   - Caching layer implementation
   - Resource pooling
   - Performance tuning

### Long Term (Phase 3)
1. **Tier 1 System Development**
   - Scene detection implementation
   - Object recognition system
   - Motion tracking capabilities

2. **Advanced Features**
   - Custom pipeline builder
   - A/B testing framework
   - Advanced analytics

## Troubleshooting

### Common Issues

**Whisper Model Loading Fails**
```bash
# Check CUDA availability
python -c "import torch; print(torch.cuda.is_available())"

# Try smaller model
whisper.initialize(model_size="tiny")
```

**Orchestrator Registration Issues**
```bash
# Check system imports
python -c "from src.ai_core.production.whisper.shared_whisper_service import get_shared_whisper_service; print('OK')"
```

**Memory Issues**
```bash
# Monitor GPU memory
nvidia-smi

# Clear CUDA cache
python -c "import torch; torch.cuda.empty_cache()"
```

### Debug Mode
```bash
# Enable debug logging
export LOG_LEVEL=DEBUG
python src/backend/main.py
```

## References

- [Working Systems Documentation](../../WORKING_SYSTEMS_DOCUMENTATION.md) - Detailed system documentation
- [52 Systems Roadmap](../../52_SYSTEMS_ROADMAP.md) - Complete development roadmap  
- [API Reference](../../API_REFERENCE.md) - AI system API documentation
- [Production Runbook](../../PRODUCTION_RUNBOOK.md) - Operations procedures