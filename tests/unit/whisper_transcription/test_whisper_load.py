#!/usr/bin/env python3
"""
Test script to debug Whisper model loading
"""

import whisper
import torch
import os

print("=== Testing Whisper Model Loading ===\n")

# 1. Check PyTorch and CUDA
print("1. PyTorch and CUDA Status:")
print(f"   PyTorch version: {torch.__version__}")
print(f"   CUDA available: {torch.cuda.is_available()}")
if torch.cuda.is_available():
    print(f"   CUDA version: {torch.version.cuda}")
    print(f"   GPU: {torch.cuda.get_device_name(0)}")

# 2. Try loading different model sizes
print("\n2. Testing Whisper model loading:")

models_to_test = ['tiny', 'base', 'small']
loaded_model = None

for model_size in models_to_test:
    print(f"\n   Trying to load '{model_size}' model...")
    try:
        # Set device
        device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"   Using device: {device}")
        
        # Try to load model
        model = whisper.load_model(model_size, device=device)
        print(f"   ✅ Successfully loaded '{model_size}' model!")
        loaded_model = model
        break
    except Exception as e:
        print(f"   ❌ Failed to load '{model_size}': {e}")
        
        # Try CPU if CUDA failed
        if device == "cuda":
            print(f"   Retrying on CPU...")
            try:
                model = whisper.load_model(model_size, device="cpu")
                print(f"   ✅ Successfully loaded '{model_size}' model on CPU!")
                loaded_model = model
                break
            except Exception as e2:
                print(f"   ❌ Also failed on CPU: {e2}")

# 3. Test transcription if model loaded
if loaded_model:
    print("\n3. Testing transcription with loaded model:")
    
    # Create a simple test by transcribing silence
    try:
        # Create 1 second of silence
        import numpy as np
        audio = np.zeros(16000, dtype=np.float32)  # 1 second at 16kHz
        
        result = loaded_model.transcribe(audio)
        print("   ✅ Transcription test successful!")
        print(f"   Result: {result}")
    except Exception as e:
        print(f"   ❌ Transcription test failed: {e}")
else:
    print("\n❌ No model could be loaded!")
    print("\nPossible solutions:")
    print("1. Check your internet connection (models download on first use)")
    print("2. Clear Whisper cache: ~/.cache/whisper/")
    print("3. Try running as administrator")
    print("4. Check disk space for model download")

# 4. Check Whisper cache directory
print("\n4. Checking Whisper cache:")
cache_dir = os.path.expanduser("~/.cache/whisper")
if os.path.exists(cache_dir):
    print(f"   Cache directory exists: {cache_dir}")
    files = os.listdir(cache_dir)
    if files:
        print("   Cached models:")
        for f in files:
            size_mb = os.path.getsize(os.path.join(cache_dir, f)) / (1024*1024)
            print(f"      - {f} ({size_mb:.1f} MB)")
    else:
        print("   Cache is empty - models will download on first use")
else:
    print("   Cache directory doesn't exist yet")

print("\n=== End of Test ===")