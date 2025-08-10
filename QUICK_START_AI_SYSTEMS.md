# Quick Start: Add New AI System (5 Minutes)

Fast-track guide for developers to implement and test new AI systems in Auriel AI.

## 1. Create Your AI System (2 minutes)

### Step 1: Choose System Type & ID
```bash
# Pick a unique system type - examples:
SYSTEM_ID="my_new_classifier"
SYSTEM_NAME="My New Classifier"
CATEGORY="visual_enhancement"  # or: core, scene_motion, text_language, etc.
```

### Step 2: Create System File
```bash
# Create in appropriate category folder
mkdir -p "src/backend/agents/ai_ml/${CATEGORY}"
touch "src/backend/agents/ai_ml/${CATEGORY}/${SYSTEM_ID}.py"
```

### Step 3: Implement Using Template
```python
# src/backend/agents/ai_ml/visual_enhancement/my_new_classifier.py
from ..core.base_ai_system import BaseAISystem
from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)

class MyNewClassifier(BaseAISystem):
    """My new AI classification system"""
    
    def __init__(self, config=None, **kwargs):
        super().__init__(config, **kwargs)
        self.name = "My New Classifier"
        self.version = "1.0.0"
        # Initialize your model/service here
        logger.info(f"✅ {self.name} initialized")
    
    def _process_request(self, request_data: Any) -> Dict[str, Any]:
        """Process classification request"""
        try:
            # Your AI processing logic here
            input_data = request_data.get('data', '')
            
            # Example processing
            result = {
                'classification': 'positive',  # Your ML result
                'confidence': 0.95,
                'processing_time': 0.1,
                'metadata': {
                    'input_type': type(input_data).__name__,
                    'system_id': self.system_id
                }
            }
            
            logger.info(f"✅ Classification complete: {result['classification']}")
            return result
            
        except Exception as e:
            logger.error(f"❌ Classification failed: {e}")
            raise
    
    def _system_health_check(self) -> Dict[str, Any]:
        """System-specific health checks"""
        return {
            'model_loaded': True,
            'memory_usage': self.get_memory_usage(),
            'capabilities': ['classification', 'confidence_scoring'],
            'ready_for_requests': True
        }
```

## 2. Register System (30 seconds)

Add to registry at `src/backend/agents/ai_ml/orchestration/ai_systems_registry.py`:

```python
# Add new system type to AISystemType enum (if new)
class AISystemType(Enum):
    # ... existing systems ...
    MY_NEW_CLASSIFIER = "my_new_classifier"

# Add to _register_all_systems() method
self.systems[AISystemType.MY_NEW_CLASSIFIER] = AISystemConfig(
    system_type=AISystemType.MY_NEW_CLASSIFIER,
    name="My New Classifier",
    description="Classification system with confidence scoring",
    module_path="..visual_enhancement.my_new_classifier",
    class_name="MyNewClassifier",
    is_implemented=True,
    gpu_required=False,  # Set to True if needed
    category="visual_enhancement"
)
```

## 3. Test Immediately (30 seconds)

```bash
# Start server (if not running)
python infrastructure/scripts/cross-platform/ai/auriel_real_server.py

# Test your system
python test_ai_system.py --system my_new_classifier

# Or test all systems
python test_ai_system.py --all
```

## 4. Verify Integration (1 minute)

```bash
# Check system is registered
python test_ai_system.py --list-systems

# Health check
python test_ai_system.py --health-check

# Process test data
curl -X POST http://localhost:7777/api/v1/ai/systems/my_new_classifier/process \
  -H "Content-Type: application/json" \
  -d '{"data": "test input"}'
```

## 5. Production Checklist

- [ ] System responds to health checks
- [ ] Processing returns expected format
- [ ] Error handling works correctly
- [ ] Performance is acceptable (<2s typical)
- [ ] GPU requirements set correctly
- [ ] Logging is informative

## Quick Templates

### GPU-Powered Vision System
```python
class GPUVisionSystem(BaseAISystem):
    def __init__(self, config=None, **kwargs):
        super().__init__(config, **kwargs)
        import torch
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        # Load your model
    
    def _process_request(self, request_data: Any) -> Dict[str, Any]:
        import cv2
        image_path = request_data.get('image_path')
        image = cv2.imread(image_path)
        # Your vision processing
        return {'detected_objects': [], 'confidence': 0.9}
```

### Audio Processing System
```python
class AudioProcessor(BaseAISystem):
    def _process_request(self, request_data: Any) -> Dict[str, Any]:
        import librosa
        audio_path = request_data.get('audio_path')
        y, sr = librosa.load(audio_path)
        # Your audio processing
        return {'features': [], 'duration': len(y)/sr}
```

### Text Analysis System
```python
class TextAnalyzer(BaseAISystem):
    def _process_request(self, request_data: Any) -> Dict[str, Any]:
        text = request_data.get('text', '')
        # Your NLP processing
        return {'sentiment': 'positive', 'entities': []}
```

## Troubleshooting (30 seconds each)

### System Not Found
```bash
# Check registration
grep -r "MY_NEW_CLASSIFIER" src/backend/agents/ai_ml/orchestration/
# Restart server after registration
```

### Import Errors
```bash
# Check file path and class name match registry
# Verify __init__.py files exist in directories
```

### Processing Fails
```bash
# Check logs
tail -f logs/ai_systems.log
# Test with minimal data first
```

### GPU Issues
```bash
# Check CUDA availability
python -c "import torch; print(torch.cuda.is_available())"
# Set gpu_required=False for CPU-only systems
```

## Performance Tips

- Return results in <2 seconds for real-time feel
- Use batch processing for multiple inputs
- Cache models/resources in __init__
- Log meaningful messages for debugging
- Handle all expected input formats gracefully

## Next Steps

1. **Add to UI**: Update frontend to show your system
2. **Webhooks**: Connect to Directus workflows
3. **Monitoring**: Add custom metrics
4. **Documentation**: Update system docs
5. **Tests**: Add unit tests in `tests/unit/`

## Example Working Systems

Check these for reference:
- `src/backend/agents/ai_ml/intelligent_intake/intelligent_intake.py` - File processing
- `src/backend/agents/ai_ml/clip_selector/intelligent_clip_selector.py` - ML-based selection
- `src/backend/agents/ai_ml/face_emotion_system/face_emotion_system.py` - Computer vision

## Commands Summary

```bash
# Quick test workflow
python test_ai_system.py --system YOUR_SYSTEM_ID
python test_ai_system.py --all
python test_ai_system.py --list-systems

# Development workflow  
python infrastructure/scripts/cross-platform/ai/auriel_real_server.py &
python test_ai_system.py --system YOUR_SYSTEM_ID
curl -X POST http://localhost:7777/api/v1/ai/systems/YOUR_SYSTEM_ID/health
```

**Time to first working AI system: 5 minutes!** 🚀