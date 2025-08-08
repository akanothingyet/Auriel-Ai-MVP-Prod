#!/usr/bin/env python3
"""
Test script to check AI system imports
"""

print("🧪 Testing AI System Imports...")
print("="*50)

# Test 1: Face Emotion System
print("\n1. Testing Face Emotion System...")
try:
    from backend.agents.ai_ml.face_emotion_system import FaceEmotionSystem
    print("   ✅ Face Emotion System imported successfully")
    print(f"   Class: {FaceEmotionSystem}")
    
    # Try to instantiate
    try:
        system = FaceEmotionSystem()
        print("   ✅ Face Emotion System instantiated successfully")
    except Exception as e:
        print(f"   ⚠️ Face Emotion System instantiation failed: {e}")
        
except ImportError as e:
    print(f"   ❌ Face Emotion System import failed: {e}")

# Test 2: Audio Intelligence
print("\n2. Testing Audio Intelligence System...")
try:
    from backend.agents.ai_ml.audio_intelligence.intelligent_audio_system import IntelligentAudioSystem
    print("   ✅ Audio Intelligence System imported successfully")
    print(f"   Class: {IntelligentAudioSystem}")
    
    # Try to instantiate
    try:
        system = IntelligentAudioSystem()
        print("   ✅ Audio Intelligence System instantiated successfully")
    except Exception as e:
        print(f"   ⚠️ Audio Intelligence System instantiation failed: {e}")
        
except ImportError as e:
    print(f"   ❌ Audio Intelligence System import failed: {e}")

# Test 3: Contextual Transcription
print("\n3. Testing Contextual Transcription System...")
try:
    from backend.agents.ai_ml.contextual_transcription.contextual_transcription_intelligence import ContextualTranscriptionIntelligence
    print("   ✅ Contextual Transcription System imported successfully")
    print(f"   Class: {ContextualTranscriptionIntelligence}")
    
    # Try to instantiate
    try:
        system = ContextualTranscriptionIntelligence()
        print("   ✅ Contextual Transcription System instantiated successfully")
    except Exception as e:
        print(f"   ⚠️ Contextual Transcription System instantiation failed: {e}")
        
except ImportError as e:
    print(f"   ❌ Contextual Transcription System import failed: {e}")

# Test 4: Object Detection
print("\n4. Testing Object Detection System...")
try:
    from backend.agents.ai_ml.object_detection.detection_engine import ObjectDetectionEngine
    print("   ✅ Object Detection System imported successfully")
    print(f"   Class: {ObjectDetectionEngine}")
    
    # Try to instantiate
    try:
        system = ObjectDetectionEngine()
        print("   ✅ Object Detection System instantiated successfully")
    except Exception as e:
        print(f"   ⚠️ Object Detection System instantiation failed: {e}")
        
except ImportError as e:
    print(f"   ❌ Object Detection System import failed: {e}")

# Test 5: Action Recognition
print("\n5. Testing Action Recognition System...")
try:
    from backend.agents.ai_ml.action_recognition.action_engine import ActionRecognitionEngine
    print("   ✅ Action Recognition System imported successfully")
    print(f"   Class: {ActionRecognitionEngine}")
    
    # Try to instantiate
    try:
        system = ActionRecognitionEngine()
        print("   ✅ Action Recognition System instantiated successfully")
    except Exception as e:
        print(f"   ⚠️ Action Recognition System instantiation failed: {e}")
        
except ImportError as e:
    print(f"   ❌ Action Recognition System import failed: {e}")

print("\n" + "="*50)
print("🧪 AI System Import Testing Complete!")