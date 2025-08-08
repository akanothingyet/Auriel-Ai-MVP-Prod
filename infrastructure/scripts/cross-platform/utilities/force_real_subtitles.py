#!/usr/bin/env python3
"""
Force enable real subtitles by fixing the initialization issue
"""

import os
import sys

# Fix the import paths
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), 'backend'))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

# Now patch the enhanced_ai_orchestrator to ensure all systems get transcription
print("Patching enhanced_ai_orchestrator.py to enable transcription for all systems...")

orchestrator_file = "enhanced_ai_orchestrator.py"

# Read the file
with open(orchestrator_file, 'r', encoding='utf-8') as f:
    content = f.read()

# Find the line that checks for transcription keywords
old_check = "if CONTEXTUAL_TRANSCRIPTION_AVAILABLE and transcription_keyword_match:"
new_check = "if CONTEXTUAL_TRANSCRIPTION_AVAILABLE:"  # Remove keyword check

if old_check in content:
    content = content.replace(old_check, new_check)
    
    # Write back
    with open(orchestrator_file, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("✅ Patched! All AI systems will now have transcription enabled.")
    print("\nNow start the server:")
    print("python auriel_real_server.py")
else:
    print("❌ Could not find the line to patch. The file might have been modified already.")
    print("\nChecking current state...")
    
    # Check how many systems would get transcription
    if "if CONTEXTUAL_TRANSCRIPTION_AVAILABLE:" in content and "transcription_keyword_match" not in content:
        print("✅ Already patched! All systems should have transcription.")
    else:
        print("The file structure might be different than expected.")
        
print("\n" + "="*50)
print("Alternative: Run the server with enhanced logging to see what's happening:")
print("python auriel_real_server.py")
print("\nWatch for [TRANSCRIPT] messages in the console output.")