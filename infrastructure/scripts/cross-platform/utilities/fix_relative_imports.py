#!/usr/bin/env python3
"""Fix relative imports that go beyond package boundaries"""
import re
from pathlib import Path

def fix_relative_imports_in_file(file_path):
    """Fix relative imports in a single file"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        original_content = content
        
        # Fix imports like from ....python. or from .....python.
        # Replace with absolute imports from backend.python.
        content = re.sub(r'from \.{4,}python\.', 'from backend.python.', content)
        
        if content != original_content:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            return True
        return False
    except Exception as e:
        print(f"Error processing {file_path}: {e}")
        return False

def main():
    """Fix all files with problematic relative imports"""
    root_path = Path(".")
    fixed_count = 0
    
    # List of files to fix
    files_to_fix = [
        "backend/core/startup/startup_orchestrator.py",
        "backend/agents/ai_ml/clip_selection/secure_clip_selector.py",
        "backend/agents/ai_ml/core/pipelines.py",
        "backend/agents/ai_ml/core/gpu_manager.py",
        "backend/agents/ai_ml/face_emotion_intelligence/secure_face_emotion_system.py",
        "backend/core/startup/health_check.py",
        "backend/core/startup/process_manager.py",
        "backend/core/startup/pattern_cache.py",
        "backend/core/startup/config_manager.py",
        "backend/core/startup/state_manager.py"
    ]
    
    for file_path in files_to_fix:
        full_path = root_path / file_path
        if full_path.exists():
            if fix_relative_imports_in_file(full_path):
                fixed_count += 1
                print(f"Fixed imports in: {file_path}")
    
    print(f"\nFixed {fixed_count} files")

if __name__ == "__main__":
    main()