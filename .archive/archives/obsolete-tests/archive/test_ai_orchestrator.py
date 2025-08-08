#!/usr/bin/env python3
"""Test AI orchestrator initialization"""
import sys
import os
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.absolute()
sys.path.insert(0, str(project_root))

def test_ai_orchestrator():
    """Test if AI orchestrator can initialize"""
    try:
        print("Testing AI orchestrator initialization...")
        from backend.api.orchestrator.ai_orchestrator import get_ai_orchestrator
        
        orchestrator = get_ai_orchestrator()
        print("✅ AI orchestrator imported successfully!")
        
        # Check system status
        status = orchestrator.get_system_status()
        print(f"System status: {status}")
        
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print(f"Module path issue: {e.name if hasattr(e, 'name') else 'Unknown'}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_ai_orchestrator()
    sys.exit(0 if success else 1)