# Video Pipeline Orchestrator

## Overview

The Video Pipeline Orchestrator is a comprehensive video processing system that automatically integrates **all available AI systems** into the video analysis and editing workflow. It discovers, runs, and aggregates insights from multiple AI systems to make intelligent editing decisions and generate viral clips.

## Key Features

### 🤖 Automatic AI System Integration
- **Dynamic Discovery**: Automatically discovers all available AI systems in the platform
- **Parallel Processing**: Runs multiple AI systems simultaneously for maximum performance
- **Graceful Degradation**: Continues processing even if some AI systems fail
- **Tier-based Weighting**: Prioritizes insights from higher-tier AI systems

### 🧠 Intelligent Decision Making
- **Insight Aggregation**: Combines results from multiple AI systems into unified intelligence
- **Weighted Scoring**: Uses confidence levels and system tiers to weight decisions
- **Decision Tracking**: Records which AI systems contributed to each editing decision
- **Comprehensive Attribution**: Provides detailed reasoning for all AI-driven choices

### 🎬 Advanced Clip Generation
- **Multi-AI Analysis**: Uses combined insights from emotion detection, scene analysis, viral prediction, etc.
- **Platform Optimization**: Generates clips optimized for TikTok, YouTube Shorts, Instagram Reels
- **Quality Enhancement**: Applies advanced video processing with GPU acceleration
- **Viral Scoring**: Calculates viral potential based on aggregated AI analysis

### 📊 Detailed Reporting
- **AI Contributions**: Tracks what each AI system contributed to the final result
- **Edit Decisions**: Documents all editing decisions with reasoning and attribution  
- **Performance Metrics**: Monitors processing time, success rates, and system health
- **Error Handling**: Provides detailed error reporting and recovery strategies

## Architecture

```
Video Input
     ↓
🔍 AI System Discovery
     ↓
🤖 Parallel AI Processing
   ├── Video Analysis Systems
   ├── Audio Analysis Systems  
   ├── Content Understanding Systems
   ├── Viral Optimization Systems
   └── Platform Optimization Systems
     ↓
🧠 Insight Aggregation
     ↓
✂️ Intelligent Decision Making
     ↓
🎬 Clip Generation & Enhancement
     ↓
📊 Comprehensive Results
```

## Usage

### Basic Usage

```python
from src.backend.core.video_pipeline_orchestrator import get_video_pipeline_orchestrator

# Get orchestrator instance
orchestrator = get_video_pipeline_orchestrator()

# Process video with all AI systems
result = await orchestrator.process_video_complete(
    video_path="your_video.mp4",
    options={'max_clips': 5}
)

# Access results
print(f"Generated {len(result.clips_generated)} clips")
print(f"Used {len(result.ai_systems_used)} AI systems") 
print(f"Viral score: {result.viral_score}")
```

### Advanced Usage with Progress Tracking

```python
async def progress_callback(stage, progress, systems_done, clips_generated):
    print(f"{stage}: {progress:.1f}% | Systems: {systems_done} | Clips: {clips_generated}")

result = await orchestrator.process_video_complete(
    video_path="video.mp4",
    options={
        'max_clips': 3,
        'quality_preset': 'high',
        'platform_optimization': True
    },
    progress_callback=progress_callback
)
```

## Output Format

### Comprehensive Result Object

```python
PipelineResult {
    # Basic Info
    video_id: str
    input_path: str
    success: bool
    total_processing_time: float
    
    # AI System Results
    ai_systems_used: List[str]
    ai_contributions: Dict[str, AISystemContribution]
    systems_successful: int
    systems_failed: int
    
    # Generated Content
    clips_generated: List[Dict[str, Any]]
    edit_decisions: List[EditDecision]
    
    # Analysis Results
    aggregated_insights: Dict[str, Any]
    viral_score: float
    platform_recommendations: Dict[str, Any]
}
```

### AI System Contributions

```python
AISystemContribution {
    system_name: str
    system_tier: str          # 'production', 'tier-1', 'tier-2', 'tier-3'
    confidence: float         # 0.0 - 1.0
    insights: Dict[str, Any]  # Extracted insights from this system
    recommendations: List[str] # Actionable recommendations
    processing_time: float
    success: bool
    error_message: Optional[str]
}
```

### Edit Decisions

```python
EditDecision {
    decision_id: str
    decision_type: str        # 'clip_selection', 'enhancement', 'optimization'
    timestamp: Tuple[float, float]  # (start_time, end_time)
    confidence: float
    reasoning: str            # Why this decision was made
    contributing_systems: List[str]  # Which AI systems influenced this
    ai_contributions: Dict[str, AISystemContribution]
}
```

### Generated Clips

```python
{
    "id": "clip_1_abc123",
    "output_path": "storage/clips/ai_clip_1_abc123.mp4",
    "start_time": 15.5,
    "end_time": 35.2,
    "duration": 19.7,
    "viral_score": 0.87,
    "format": "1080x1920",  # 9:16 vertical for social media
    "file_size": 15728640,  # bytes
    "ai_analysis": {
        "contributing_systems": ["emotion_detector", "clip_selector", "viral_predictor"],
        "viral_prediction": 0.87,
        "ai_recommendations": [
            "Strong emotional peak detected at 0:18",
            "Optimal length for TikTok engagement", 
            "High retention predicted based on pacing"
        ],
        "decision_reasoning": "Selected based on peak emotional intensity and viral patterns"
    }
}
```

## AI System Integration

### Supported System Categories

1. **Video Analysis Systems**
   - Scene detection
   - Visual intelligence
   - Object recognition
   - Motion analysis

2. **Audio Analysis Systems**
   - Speech recognition
   - Music analysis
   - Audio quality assessment
   - Sound effect detection

3. **Content Understanding Systems**
   - Emotion detection
   - Facial recognition
   - Action recognition
   - Content classification

4. **Viral Optimization Systems**
   - Viral potential prediction
   - Engagement analysis
   - Trend detection
   - Pattern recognition

5. **Platform Optimization Systems**
   - TikTok optimization
   - YouTube Shorts optimization
   - Instagram Reels optimization
   - Cross-platform strategy

### System Weighting

The orchestrator uses tier-based weighting for AI system contributions:

- **Production Systems**: Weight 1.0 (highest priority)
- **Tier-1 Systems**: Weight 0.8 (high priority)
- **Tier-2 Systems**: Weight 0.6 (medium priority)
- **Tier-3 Systems**: Weight 0.4 (lower priority)

## Performance Characteristics

### Processing Pipeline

1. **Discovery Phase** (5% of time)
   - Discover available AI systems
   - Health check and validation
   - Prepare processing tasks

2. **AI Processing Phase** (60% of time)
   - Run AI systems in parallel
   - Monitor progress and handle failures
   - Collect and validate results

3. **Aggregation Phase** (10% of time)
   - Aggregate insights from all systems
   - Calculate weighted scores
   - Make intelligent decisions

4. **Clip Generation Phase** (20% of time)
   - Generate video clips based on AI analysis
   - Apply platform-specific optimizations
   - Create final output files

5. **Finalization Phase** (5% of time)
   - Compile comprehensive results
   - Generate reports and metrics
   - Clean up temporary files

### Performance Metrics

- **Typical Processing Time**: 30-120 seconds per video
- **Parallel AI Systems**: Up to 50+ systems simultaneously
- **Memory Usage**: Optimized for large video files
- **GPU Acceleration**: Supported for video processing
- **Error Recovery**: Graceful degradation with detailed reporting

## Error Handling

The orchestrator provides comprehensive error handling:

### System-Level Errors
- Individual AI system failures don't stop the pipeline
- Failed systems are reported with detailed error messages
- Fallback mechanisms ensure clips are still generated

### Processing Errors
- Video file validation and format checking
- Memory management for large files
- Timeout handling for slow AI systems
- Graceful recovery from partial failures

### Reporting
- Detailed error summaries in results
- System health monitoring
- Performance degradation alerts
- Failure pattern analysis

## Configuration Options

### Processing Options

```python
{
    'max_clips': 5,              # Maximum clips to generate
    'quality_preset': 'high',    # 'low', 'medium', 'high', 'ultra'
    'platform_optimization': True,  # Enable platform-specific optimization
    'detailed_analysis': True,   # Enable detailed AI analysis
    'parallel_workers': 8,       # Number of parallel workers
    'timeout_per_system': 30,    # Timeout per AI system (seconds)
    'min_clip_duration': 10,     # Minimum clip duration (seconds)
    'max_clip_duration': 60,     # Maximum clip duration (seconds)
    'viral_threshold': 0.7       # Minimum viral score for clip selection
}
```

### Platform Presets

The orchestrator includes optimized presets for major platforms:

- **TikTok**: 9:16 vertical, <30s duration, trending audio optimization
- **YouTube Shorts**: 9:16 vertical, retention optimization, end screens
- **Instagram Reels**: 9:16 vertical, visual effects, hashtag optimization
- **Generic**: Platform-agnostic optimization for maximum compatibility

## Testing and Validation

### Test Scripts

1. **test_video_pipeline_orchestrator.py**: Comprehensive test suite
2. **video_pipeline_usage_example.py**: Usage examples and demonstrations

### Running Tests

```bash
# Run comprehensive test
python test_video_pipeline_orchestrator.py [video_file.mp4]

# Run usage examples
python video_pipeline_usage_example.py

# Run with custom video
python test_video_pipeline_orchestrator.py my_video.mp4
```

## Integration with Existing Systems

### Orchestrator Integration

The Video Pipeline Orchestrator seamlessly integrates with the existing AI orchestrator:

```python
from src.ai_core.orchestrator import get_orchestrator
from src.backend.core.video_pipeline_orchestrator import get_video_pipeline_orchestrator

# Uses the same AI system registry
ai_orchestrator = get_orchestrator()
pipeline_orchestrator = get_video_pipeline_orchestrator()

# Automatically discovers all registered AI systems
result = await pipeline_orchestrator.process_video_complete("video.mp4")
```

### Video Processor Integration

Integrates with existing video processing components:

```python
from src.backend.core.video_processor import VideoProcessor
from src.backend.agents.ai_ml.video_processing.advanced_video_processor import AdvancedVideoProcessor

# Automatically uses advanced video processing capabilities
# Leverages GPU acceleration and professional codecs
# Applies platform-specific optimizations
```

## Future Enhancements

### Planned Features

1. **Real-time Processing**: Stream processing for live content
2. **A/B Testing**: Automated testing of different clip variations
3. **Learning Pipeline**: AI system that learns from viral success patterns
4. **Custom AI Integration**: Easy integration of new AI systems
5. **Advanced Analytics**: Detailed performance prediction and optimization

### Extensibility

The orchestrator is designed for easy extension:

- **Plugin Architecture**: Add new AI systems with minimal code changes
- **Custom Processors**: Integrate specialized video processing algorithms  
- **Platform Adapters**: Add support for new social media platforms
- **Analysis Modules**: Extend insight aggregation with custom logic

## Best Practices

### For Optimal Performance

1. **Use SSD Storage**: Fast disk I/O for video processing
2. **Enable GPU**: Hardware acceleration significantly improves speed
3. **Sufficient RAM**: Ensure adequate memory for parallel AI processing
4. **Clean Input**: Use high-quality source videos for best results

### For Best Results

1. **Quality Source Material**: Start with good quality videos
2. **Appropriate Length**: 30 seconds to 10 minutes works best
3. **Clear Audio**: Good audio quality improves AI analysis
4. **Stable Video**: Minimal camera shake improves processing
5. **Good Lighting**: Better visibility improves AI recognition

### For Production Use

1. **Monitor Performance**: Track processing times and success rates
2. **Handle Failures**: Implement retry logic and fallback strategies
3. **Scale Resources**: Use multiple workers for high throughput
4. **Cache Results**: Store AI analysis results for reprocessing
5. **Regular Maintenance**: Clean up temporary files and monitor disk usage

## Support and Troubleshooting

### Common Issues

1. **Slow Processing**: Check GPU availability, reduce parallel workers
2. **Memory Issues**: Process smaller videos or reduce AI systems
3. **Failed AI Systems**: Check individual system logs and dependencies
4. **Poor Clip Quality**: Verify source video quality and processing settings

### Debugging

Enable detailed logging:

```python
import logging
logging.basicConfig(level=logging.DEBUG)

# Run with debug logging
result = await orchestrator.process_video_complete(video_path)
```

### Getting Help

- Check error messages in `result.error_summary`
- Review individual AI system contributions
- Examine processing metrics for bottlenecks
- Use test scripts to isolate issues

---

The Video Pipeline Orchestrator represents the cutting-edge of AI-driven video processing, automatically leveraging the full power of the Auriel AI platform to create engaging, viral-ready content with complete transparency into the AI decision-making process.