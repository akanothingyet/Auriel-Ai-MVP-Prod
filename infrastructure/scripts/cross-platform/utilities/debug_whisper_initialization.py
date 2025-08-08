#!/usr/bin/env python3
"""
Debug Whisper Initialization
===========================

Find where Whisper is being initialized in the codebase.
"""

import os
import sys
import re
from pathlib import Path

# Fix Unicode output on Windows
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def find_whisper_initializations(root_dir):
    """Find all places where Whisper models are loaded"""
    
    patterns = [
        r'whisper\.load_model',
        r'TranscriptionEngine\s*\(',
        r'import\s+whisper',
        r'WhisperModel',
        r'self\.model\s*=.*whisper',
        r'_load_model.*whisper'
    ]
    
    results = {}
    
    for root, dirs, files in os.walk(root_dir):
        # Skip some directories
        if any(skip in root for skip in ['.git', '__pycache__', 'node_modules', '.pytest_cache']):
            continue
            
        for file in files:
            if file.endswith('.py'):
                file_path = os.path.join(root, file)
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        
                    for pattern in patterns:
                        matches = re.finditer(pattern, content, re.IGNORECASE | re.MULTILINE)
                        for match in matches:
                            if file_path not in results:
                                results[file_path] = []
                            
                            # Get line number
                            line_num = content[:match.start()].count('\n') + 1
                            
                            # Get the line content
                            lines = content.split('\n')
                            if line_num <= len(lines):
                                line_content = lines[line_num - 1].strip()
                                results[file_path].append({
                                    'pattern': pattern,
                                    'line': line_num,
                                    'content': line_content
                                })
                                
                except Exception as e:
                    pass
    
    return results

def main():
    print("="*80)
    print("WHISPER INITIALIZATION ANALYSIS")
    print("="*80)
    
    # Search for Whisper initializations
    root_dir = os.path.dirname(os.path.abspath(__file__))
    results = find_whisper_initializations(root_dir)
    
    # Group by type
    imports = []
    loads = []
    engines = []
    
    for file_path, matches in results.items():
        rel_path = os.path.relpath(file_path, root_dir)
        for match in matches:
            if 'import' in match['pattern']:
                imports.append((rel_path, match))
            elif 'load_model' in match['pattern']:
                loads.append((rel_path, match))
            elif 'TranscriptionEngine' in match['pattern']:
                engines.append((rel_path, match))
    
    # Display results
    print(f"\n📦 WHISPER IMPORTS ({len(imports)} found):")
    for path, match in imports[:10]:  # Show first 10
        print(f"   {path}:{match['line']} - {match['content'][:80]}")
    if len(imports) > 10:
        print(f"   ... and {len(imports) - 10} more")
    
    print(f"\n🔄 WHISPER MODEL LOADS ({len(loads)} found):")
    for path, match in loads:
        print(f"   {path}:{match['line']} - {match['content'][:80]}")
    
    print(f"\n🎙️ TRANSCRIPTION ENGINE INSTANCES ({len(engines)} found):")
    for path, match in engines:
        print(f"   {path}:{match['line']} - {match['content'][:80]}")
    
    # Recommendations
    print("\n💡 RECOMMENDATIONS:")
    
    if len(loads) > 1:
        print("   ⚠️ Multiple Whisper model loads detected - this could cause memory issues!")
        print("   ✅ Solution: Use the shared Whisper service instead")
        
    if len(engines) > 5:
        print(f"   ⚠️ {len(engines)} TranscriptionEngine instances found")
        print("   ✅ Solution: Replace with shared service calls")
    
    # Check if shared service is being used
    shared_service_uses = 0
    for file_path, matches in results.items():
        for match in matches:
            if 'shared_whisper' in match['content'].lower() or 'get_shared_whisper' in match['content']:
                shared_service_uses += 1
    
    if shared_service_uses > 0:
        print(f"   ✅ Shared Whisper service is being used in {shared_service_uses} places")
    else:
        print("   ⚠️ Shared Whisper service is not being used yet")
    
    print("\n" + "="*80)

if __name__ == "__main__":
    main()