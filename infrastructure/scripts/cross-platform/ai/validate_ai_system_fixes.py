#!/usr/bin/env python3
"""
Validate AI System Fixes
========================

Validates that the AI system import errors and class naming issues have been resolved.
"""

import sys
import os
from pathlib import Path

# Add src to path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

def validate_intelligent_intake():
    """Validate IntelligentIntake system."""
    try:
        from agents.ai_ml.intelligent_intake import IntelligentIntake
        
        # Test instantiation
        system = IntelligentIntake()
        
        # Test basic functionality
        result = system.analyze_video("test_video.mp4", {"test": True})
        assert 'intake_id' in result
        assert 'analysis' in result
        
        print("✅ IntelligentIntake: All validations passed")
        return True
    except Exception as e:
        print(f"❌ IntelligentIntake validation failed: {e}")
        return False

def validate_face_emotion_system():
    """Validate FaceEmotionSystem."""
    try:
        from agents.ai_ml.face_emotion_system import FaceEmotionSystem
        
        # Test instantiation
        system = FaceEmotionSystem()
        
        # Test basic functionality
        result = system.analyze_emotions("test_video.mp4")
        assert 'id' in result
        assert 'summary' in result
        assert 'timeline' in result
        
        print("✅ FaceEmotionSystem: All validations passed")
        return True
    except Exception as e:
        print(f"❌ FaceEmotionSystem validation failed: {e}")
        return False

def validate_viral_intelligence_engine():
    """Validate ViralIntelligenceEngine."""
    try:
        from agents.ai_ml.viral_intelligence.viral_intelligence_engine import ViralIntelligenceEngine, ModelConfig
        
        # Test ModelConfig.exists() method
        config = ModelConfig()
        assert hasattr(config, 'exists'), "ModelConfig missing exists method"
        assert callable(config.exists), "ModelConfig.exists is not callable"
        assert config.exists('name') == True, "ModelConfig.exists('name') should return True"
        assert config.exists('nonexistent_key') == False, "ModelConfig.exists('nonexistent_key') should return False"
        
        # Test instantiation
        system = ViralIntelligenceEngine()
        
        # Test basic functionality
        result = system.predict_viral_potential("test_video.mp4")
        assert 'viral_score' in result
        assert 'status' in result
        
        print("✅ ViralIntelligenceEngine: All validations passed")
        return True
    except Exception as e:
        print(f"❌ ViralIntelligenceEngine validation failed: {e}")
        return False

def validate_base_ai_system():
    """Validate BaseAISystem integration."""
    try:
        from agents.ai_ml.core.base_ai_system import BaseAISystem
        from agents.ai_ml.intelligent_intake import IntelligentIntake
        from agents.ai_ml.face_emotion_system import FaceEmotionSystem
        
        # Test inheritance
        assert issubclass(IntelligentIntake, BaseAISystem), "IntelligentIntake should inherit from BaseAISystem"
        assert issubclass(FaceEmotionSystem, BaseAISystem), "FaceEmotionSystem should inherit from BaseAISystem"
        
        # Test instantiation and basic methods
        intake = IntelligentIntake()
        assert hasattr(intake, 'health_check'), "IntelligentIntake should have health_check method"
        assert hasattr(intake, 'activate'), "IntelligentIntake should have activate method"
        
        face = FaceEmotionSystem()
        assert hasattr(face, 'health_check'), "FaceEmotionSystem should have health_check method"
        assert hasattr(face, 'activate'), "FaceEmotionSystem should have activate method"
        
        print("✅ BaseAISystem integration: All validations passed")
        return True
    except Exception as e:
        print(f"❌ BaseAISystem integration validation failed: {e}")
        return False

def validate_class_naming():
    """Validate class naming consistency."""
    try:
        # Test new class names
        from agents.ai_ml.intelligent_intake import IntelligentIntake
        from agents.ai_ml.face_emotion_system import FaceEmotionSystem
        
        # Test backward compatibility aliases
        from agents.ai_ml.intelligent_intake import IntelligentIntakeSystem
        from agents.ai_ml.face_emotion_system import IntelligentFaceEmotionSystem
        
        # Verify aliases work
        assert IntelligentIntakeSystem == IntelligentIntake
        assert IntelligentFaceEmotionSystem == FaceEmotionSystem
        
        print("✅ Class naming consistency: All validations passed")
        return True
    except Exception as e:
        print(f"❌ Class naming consistency validation failed: {e}")
        return False

def main():
    """Run all validations."""
    print("AI System Fixes Validation")
    print("=" * 40)
    
    validations = [
        ("IntelligentIntake System", validate_intelligent_intake),
        ("FaceEmotionSystem", validate_face_emotion_system),
        ("ViralIntelligenceEngine", validate_viral_intelligence_engine),
        ("BaseAISystem Integration", validate_base_ai_system),
        ("Class Naming Consistency", validate_class_naming),
    ]
    
    results = []
    
    for name, validator in validations:
        print(f"\nValidating {name}...")
        success = validator()
        results.append((name, success))
    
    # Summary
    print(f"\n{'='*40}")
    print("VALIDATION SUMMARY")
    print(f"{'='*40}")
    
    passed = sum(1 for _, success in results if success)
    total = len(results)
    
    for name, success in results:
        status = "✅ PASSED" if success else "❌ FAILED"
        print(f"{status}: {name}")
    
    print(f"\nResult: {passed}/{total} validations passed")
    
    if passed == total:
        print("\n🎉 All AI system fixes validated successfully!")
        print("\nFixed Issues:")
        print("1. ✅ IntelligentIntake class naming issue resolved")
        print("2. ✅ FaceEmotionSystem class naming issue resolved") 
        print("3. ✅ ViralIntelligenceEngine ModelConfig.exists() method working")
        print("4. ✅ All systems now inherit from BaseAISystem properly")
        print("5. ✅ Import paths are consistent")
        print("6. ✅ Backward compatibility aliases maintained")
        return 0
    else:
        print(f"\n❌ {total - passed} validation(s) failed - issues remain")
        return 1

if __name__ == "__main__":
    sys.exit(main())