#!/usr/bin/env python3
"""
Critical Dependency Test for Auriel AI
=====================================

Tests if the most critical AI dependencies can be imported without errors.
This helps identify which pip conflicts actually prevent server startup.
"""

import sys
from typing import Dict, Tuple, Any

def test_dependency(name: str, import_statement: str, is_critical: bool = True) -> Tuple[bool, str]:
    """Test if a dependency can be imported successfully."""
    try:
        exec(import_statement)
        return True, "✅ SUCCESS"
    except ImportError as e:
        status = "❌ CRITICAL FAILURE" if is_critical else "⚠️ WARNING"
        return False, f"{status}: {str(e)}"
    except Exception as e:
        return False, f"❌ ERROR: {str(e)}"

def main():
    """Test critical dependencies for Auriel AI server."""
    print("Auriel AI Critical Dependency Test")
    print("=" * 50)
    
    # Define dependencies to test
    dependencies = {
        # Core AI/ML Libraries (CRITICAL for AI systems)
        "PyTorch": ("import torch", True),
        "Transformers": ("from transformers import pipeline", True), 
        "OpenAI Whisper": ("import whisper", True),
        "WhisperX": ("import whisperx", False),  # Not critical if missing
        "TensorFlow": ("import tensorflow as tf", False),  # Many systems don't need TF
        
        # Computer Vision (CRITICAL for video processing)
        "OpenCV": ("import cv2", True),
        "PIL/Pillow": ("from PIL import Image", True),
        "NumPy": ("import numpy as np", True),
        
        # Audio Processing (CRITICAL for audio systems)
        "librosa": ("import librosa", True),
        "soundfile": ("import soundfile as sf", True),
        "PyAudio": ("import pyaudio", False),  # Not critical for all systems
        
        # Core Web Framework (CRITICAL for server)
        "FastAPI": ("from fastapi import FastAPI", True),
        "Uvicorn": ("import uvicorn", True),
        "Pydantic": ("from pydantic import BaseModel", True),
        
        # Utility Libraries
        "Requests": ("import requests", True),
        "asyncio": ("import asyncio", True),
        "pathlib": ("from pathlib import Path", True),
        
        # Advanced AI Libraries (NON-CRITICAL for basic operation)
        "albumentations": ("import albumentations", False),
        "pytorch-lightning": ("import pytorch_lightning", False),
        "pyannote.audio": ("import pyannote.audio", False),
        "aider-chat": ("import aider", False),  # External tool, not part of Auriel
    }
    
    results = {}
    critical_failures = []
    
    for name, (import_stmt, is_critical) in dependencies.items():
        print(f"\nTesting {name}...")
        success, message = test_dependency(name, import_stmt, is_critical)
        results[name] = (success, message, is_critical)
        print(f"  {message}")
        
        if not success and is_critical:
            critical_failures.append(name)
    
    # Summary
    print("\n" + "=" * 50)
    print("DEPENDENCY TEST SUMMARY")
    print("=" * 50)
    
    total_deps = len(dependencies)
    successful = sum(1 for success, _, _ in results.values() if success)
    critical_deps = sum(1 for _, _, is_critical in results.values() if is_critical)
    critical_successes = sum(1 for success, _, is_critical in results.values() if success and is_critical)
    
    print(f"Total dependencies tested: {total_deps}")
    print(f"Successfully imported: {successful}/{total_deps}")
    print(f"Critical dependencies: {critical_deps}")
    print(f"Critical successes: {critical_successes}/{critical_deps}")
    
    if critical_failures:
        print(f"\n❌ CRITICAL FAILURES (will prevent server startup):")
        for name in critical_failures:
            print(f"   - {name}")
        
        print(f"\n🔧 RECOMMENDATION:")
        print(f"   Fix these critical dependencies before starting the server.")
        return False
    else:
        print(f"\n✅ ALL CRITICAL DEPENDENCIES AVAILABLE!")
        print(f"   The Auriel AI server should be able to start.")
        
        non_critical_failures = [name for name, (success, _, is_critical) in results.items() 
                                if not success and not is_critical]
        if non_critical_failures:
            print(f"\n⚠️ Non-critical warnings (can be ignored):")
            for name in non_critical_failures:
                print(f"   - {name}")
        
        return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)