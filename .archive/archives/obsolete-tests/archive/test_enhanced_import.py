#!/usr/bin/env python3
"""
Test Enhanced AI Orchestrator Import
====================================

Test if the enhanced orchestrator can be imported without hanging.
"""

import time
import sys

def test_import():
    """Test importing the enhanced orchestrator"""
    print("🔧 Testing Enhanced AI Orchestrator Import...")
    print("=" * 50)
    
    start_time = time.time()
    
    try:
        print("Importing enhanced_ai_orchestrator...")
        from enhanced_ai_orchestrator import get_enhanced_ai_orchestrator
        import_time = time.time() - start_time
        print(f"✅ Import successful in {import_time:.2f}s")
        
        print("Creating orchestrator instance...")
        start_create = time.time()
        orchestrator = get_enhanced_ai_orchestrator()
        create_time = time.time() - start_create
        print(f"✅ Orchestrator created in {create_time:.2f}s")
        
        total_time = time.time() - start_time
        print(f"🎉 TOTAL SUCCESS: Enhanced orchestrator ready in {total_time:.2f}s")
        
        # Check status
        print(f"Systems count: {len(orchestrator.systems)}")
        print(f"Startup complete: {orchestrator.startup_complete}")
        
        return True
        
    except Exception as e:
        error_time = time.time() - start_time
        print(f"❌ Import failed after {error_time:.2f}s: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_import()
    
    if success:
        print("\n🎉 SUCCESS! Enhanced orchestrator can be imported safely.")
        print("The server should now start without hanging!")
    else:
        print("\n❌ FAILED! Still issues with import.")
        print("Check the error messages above.")
        
    print("\n" + "=" * 50)