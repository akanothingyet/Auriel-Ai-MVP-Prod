# IDE Configuration Guide for Executive Assistant

## Fixing Python Import Errors in Your IDE

This guide helps you fix the import errors and orange/red underlines in your Python IDE.

## Quick Fix Steps

### 1. Run the Setup Script
```bash
cd /Users/hudsonmolthan/Documents/GitHub/Auriel\ AI\ -\ Repositories/auriel-ai-mvp-mvp/.claude/agents/executive-assistant
python3 setup_python_env.py
```

### 2. Set PYTHONPATH (Immediate Fix)
```bash
source set_pythonpath.sh
```

### 3. Install in Editable Mode (Permanent Fix)
```bash
./install_editable.sh
```

## IDE-Specific Configuration

### VSCode
1. **Python Interpreter**: 
   - Press `Cmd+Shift+P` (Mac) or `Ctrl+Shift+P` (Windows/Linux)
   - Type "Python: Select Interpreter"
   - Choose the Python interpreter you're using

2. **Restart Language Server**:
   - Press `Cmd+Shift+P`
   - Type "Python: Restart Language Server"
   - Wait for it to reload

3. **Settings Already Applied**:
   - The setup script created `.vscode/settings.json`
   - This includes proper `python.analysis.extraPaths`

### PyCharm
1. **Mark Directory as Sources Root**:
   - Right-click on `.claude/agents/executive-assistant`
   - Select "Mark Directory as" → "Sources Root"
   - Do the same for the project root

2. **Configure Python Interpreter**:
   - Go to Preferences → Project → Python Interpreter
   - Add the paths:
     - `/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp`
     - `/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp/.claude/agents/executive-assistant`

3. **Invalidate Caches**:
   - File → Invalidate Caches → Invalidate and Restart

### Sublime Text
1. **Install Anaconda Package** (for Python support)
2. **Project Settings**:
   ```json
   {
       "settings": {
           "python_interpreter": "/usr/bin/python3",
           "extra_paths": [
               "/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp",
               "/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp/.claude/agents/executive-assistant"
           ]
       }
   }
   ```

## Understanding the Import Errors

### Why They Occur
1. **Module Not in Python Path**: Python can't find the modules
2. **IDE Cache**: IDE hasn't updated its index
3. **Missing __init__.py**: Package not properly recognized
4. **Circular Imports**: Modules importing each other

### What We Fixed
1. **Added __init__.py**: Makes directory a proper Python package
2. **Updated PYTHONPATH**: Added all necessary directories
3. **Created .pth file**: Permanent path configuration
4. **VSCode settings**: IDE-specific path configuration

## Testing the Fix

### Test Import in Python
```python
# Run this in Python to test
import sys
sys.path.insert(0, '/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp/.claude/agents/executive-assistant')

from executive_assistant import ExecutiveAssistant
from task_orchestrator import TaskOrchestrator
from workflow_patterns import WorkflowFactory

print("✅ All imports working!")
```

### Test in Terminal
```bash
cd /Users/hudsonmolthan/Documents/GitHub/Auriel\ AI\ -\ Repositories/auriel-ai-mvp-mvp/.claude/agents/executive-assistant
python3 -c "from executive_assistant import ExecutiveAssistant; print('✅ Import successful')"
```

## Common Issues and Solutions

### Issue: "psutil not installed"
```bash
pip install psutil>=5.9.0
# or with --user flag
pip install --user psutil>=5.9.0
```

### Issue: "Permission denied" creating .pth file
```bash
# Run with sudo
sudo python3 setup_python_env.py
# Or manually create the file
```

### Issue: Import errors persist in IDE
1. Restart the IDE completely
2. Clear IDE cache
3. Re-select Python interpreter
4. Check that paths don't have special characters

### Issue: "Module not found" when running
```bash
# Always set PYTHONPATH before running
export PYTHONPATH="/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp:$PYTHONPATH"
python3 launch.py
```

## File Structure Reference
```
.claude/agents/executive-assistant/
├── __init__.py              # Package initializer (imports all modules)
├── executive_assistant.py   # Main orchestration module
├── task_orchestrator.py     # Task management
├── workflow_patterns.py     # Workflow patterns
├── terminal_worker.py       # Terminal execution
├── launch.py               # Entry point
├── pyproject.toml          # Modern Python packaging
├── setup.py                # Traditional packaging
├── requirements.txt        # Dependencies
├── set_pythonpath.sh       # Quick PYTHONPATH setup
└── install_editable.sh     # Permanent installation
```

## Verification Checklist

- [ ] No red/orange import errors in IDE
- [ ] `python3 test_workflow.py` runs successfully
- [ ] IDE autocomplete works for imported modules
- [ ] No "unresolved reference" warnings
- [ ] Can run `python3 launch.py` without import errors

## Need More Help?

If you still see import errors after following this guide:

1. **Check Python Version**: Ensure you're using Python 3.7+
2. **Check Working Directory**: Make sure you're in the right directory
3. **Verify File Permissions**: Ensure all files are readable
4. **Review IDE Logs**: Check IDE error logs for specific issues

Remember: The imports are working correctly in Python itself. The IDE errors are just the IDE not finding the modules. The setup_python_env.py script should fix this permanently.