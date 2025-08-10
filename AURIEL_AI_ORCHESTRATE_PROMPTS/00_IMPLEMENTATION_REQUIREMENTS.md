# AURIEL AI - Critical Implementation Requirements

## Auto-Update Enabled: Hot-Reload AI System Development

---

## CRITICAL IMPLEMENTATION REQUIREMENTS

### Dependencies Installation Requirements
All AI systems must include specific pip install commands with exact versions:
```bash
pip install opencv-python==4.8.1.78
pip install torch==2.0.1
pip install transformers==4.35.0
```

### File Creation Specifications
Each system must create these exact files:
- `src/backend/agents/ai_ml/[category]/[system_name]/[system_name]_engine.py`
- `src/backend/agents/ai_ml/[category]/[system_name]/__init__.py`
- `src/backend/agents/ai_ml/[category]/[system_name]/config.yaml`
- `docs/52-systems/[category]/[system_name]/README.md`

### Base Class Inheritance Requirements
All engines must inherit from BaseAISystem:
```python
from src.backend.core.base_ai_system import BaseAISystem

class SystemNameEngine(BaseAISystem):
    def __init__(self):
        super().__init__()
        self.system_id = "XX"
        self.system_name = "System Name"
```

### Registry Entry Requirements
Each system must register itself in the AI orchestrator registry:
```python
# In src/ai-core/orchestrator.py
from src.backend.agents.ai_ml.category.system_name.system_name_engine import SystemNameEngine

self.systems["XX"] = SystemNameEngine()
```

### Fallback Processing Requirements
All systems must implement graceful fallback:
```python
def process_video(self, video_path, metadata=None):
    try:
        return self._primary_process(video_path, metadata)
    except Exception as e:
        self.logger.error(f"Primary processing failed: {e}")
        return self._fallback_process(video_path, metadata)
```

### Health Check Requirements
Each system must implement health check endpoint:
```python
def health_check(self):
    return {
        "status": "ready",
        "system_id": self.system_id,
        "dependencies": self._check_dependencies(),
        "gpu_available": torch.cuda.is_available() if hasattr(self, 'requires_gpu') else None
    }
```

### Config File Requirements
Standard config.yaml template:
```yaml
system:
  id: "XX"
  name: "System Name"
  version: "1.0.0"
  requires_gpu: true/false
  
processing:
  batch_size: 32
  timeout: 300
  max_retries: 3

models:
  primary_model: "path/to/model"
  fallback_model: "path/to/fallback"
```

### Standard File Structure Template
```
src/backend/agents/ai_ml/[category]/[system_name]/
├── __init__.py
├── [system_name]_engine.py
├── config.yaml
├── models/
│   └── (model files)
└── utils/
    └── helpers.py
```

### Testing Protocol Template
```python
# test_[system_name].py
import pytest
from src.backend.agents.ai_ml.category.system_name.system_name_engine import SystemNameEngine

def test_system_initialization():
    engine = SystemNameEngine()
    assert engine.system_id == "XX"
    assert engine.health_check()["status"] == "ready"

def test_video_processing():
    engine = SystemNameEngine()
    result = engine.process_video("test_video.mp4")
    assert result is not None
    assert "analysis" in result
```

---

## QUICK START - Fully Automated Server
The orchestration is now completely automated! Just run:

```bash
python infrastructure\scripts\cross-platform\ai\auriel_real_server.py
```

The server automatically:
- ✅ Loads all AI systems (detects and initializes)
- ✅ Enables hot-reload monitoring (file changes auto-reload)  
- ✅ Creates missing directories (auto-scaffolds structure)
- ✅ Runs health checks (validates system integrity)
- ✅ Shows status dashboard (real-time system status)
- ✅ WebSocket monitoring at `ws://localhost:7777/ws/ai-systems`

## Updated Development Workflow
1. **No Server Restarts Needed**: Hot-reload enabled for all AI systems
2. **Auto-Detection**: New system files are automatically loaded
3. **Instant Testing**: Use `test_ai_system.py` for immediate validation
4. **Real-Time Monitoring**: WebSocket dashboard shows live system status
5. **Zero Configuration**: Everything auto-initializes on startup

## How to Use This Document
1. Copy the entire prompt for the system you want to implement
2. Paste it into Claude Code
3. The system will be fully documented and implemented
4. Files auto-reload - no restart needed
5. Test immediately via WebSocket or API

---

## COMPLETE SYSTEM PROMPT TEMPLATE

Every system implementation must follow this exact 9-step format:

### Template Structure

```
/orchestrate [system_name] - [brief description]

Reference documents for implementation context:
- AURIEL_AI_ORCHESTRATE_PROMPTS/00_IMPLEMENTATION_REQUIREMENTS.md
- src/backend/core/base_ai_system.py
- src/ai-core/orchestrator.py

### STEP 1: Dependencies Installation
Install required packages with exact versions:
```bash
pip install [package]===[version]
pip install [package2]===[version2]
```

### STEP 2: Directory Structure Creation
Create directory structure:
```
src/backend/agents/ai_ml/[category]/[system_name]/
├── __init__.py
├── [system_name]_engine.py
├── config.yaml
├── models/
└── utils/
```

### STEP 3: Implementation Files
Create main engine file with:
- BaseAISystem inheritance
- Required methods (process_video, health_check, _fallback_process)
- Proper error handling and logging
- GPU/CPU compatibility
- System ID and name registration

### STEP 4: Configuration File (config.yaml)
Standard configuration with:
- System metadata (id, name, version)
- Processing parameters (batch_size, timeout, retries)
- Model paths and settings
- Hardware requirements

### STEP 5: Package Initialization (__init__.py)
Proper module exports and imports

### STEP 6: Documentation Requirements
Create comprehensive README.md with:
- System overview and purpose
- Technical specifications
- API usage examples
- Integration instructions
- Troubleshooting guide

### STEP 7: Testing Instructions
Provide test cases for:
- System initialization
- Health check validation
- Video processing functionality
- Error handling scenarios
- Performance benchmarks

### STEP 8: Integration Verification
What to look for:
- System appears in orchestrator registry
- Health check returns "ready" status
- WebSocket monitoring shows active
- API endpoints respond correctly
- Hot-reload functionality works

### STEP 9: System Registration
Add system to orchestrator registry:
```python
# In src/ai-core/orchestrator.py
from src.backend.agents.ai_ml.[category].[system_name].[system_name]_engine import [SystemName]Engine

self.systems["[ID]"] = [SystemName]Engine()
```
```

### Usage Instructions
1. Replace all `[placeholders]` with actual system details
2. Follow the exact step numbering (1-9)
3. Include all required code blocks and examples
4. Ensure each step is complete before moving to next
5. Test system integration after implementation
6. Verify hot-reload and monitoring functionality