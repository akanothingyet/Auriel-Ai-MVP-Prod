import asyncio
import logging
from enhanced_ai_orchestrator import get_enhanced_ai_orchestrator

# Enable debug logging
logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

async def test():
    print("=== TESTING REAL AI INITIALIZATION ===\n")
    
    o = get_enhanced_ai_orchestrator()
    print(f"Total systems before startup: {len(o.systems)}")
    
    await o.startup_sequence()
    
    print("\n=== CHECKING SPEECH RECOGNITION SYSTEM ===")
    sr = o.systems.get("Speech Recognition")
    if sr:
        print(f"  Found: {sr.name}")
        print(f"  Status: {sr.status}")
        print(f"  Available: {sr.is_available}")
        print(f"  real_ai_available dict: {sr.real_ai_available}")
        print(f"  real_ai_systems dict: {sr.real_ai_systems}")
        
        # Check if contextual transcription is available
        if sr.real_ai_available.get('contextual_transcription', False):
            print(f"  ✅ Contextual transcription marked as available")
            
            # Check if it's actually instantiated
            if 'contextual_transcription' in sr.real_ai_systems:
                ct_system = sr.real_ai_systems['contextual_transcription']
                print(f"  ✅ Contextual transcription system instantiated: {type(ct_system).__name__}")
            else:
                print(f"  ❌ Contextual transcription NOT instantiated in real_ai_systems")
        else:
            print(f"  ❌ Contextual transcription NOT available")
    else:
        print("  ❌ Speech Recognition system not found!")
    
    # Count real AI systems
    print("\n=== REAL AI SYSTEM COUNT ===")
    real_count = 0
    systems_with_real_ai = []
    
    for name, system in o.systems.items():
        # Count systems that have any real AI available
        if hasattr(system, 'real_ai_available') and system.real_ai_available:
            real_ai_types = [k for k, v in system.real_ai_available.items() if v]
            if real_ai_types:
                real_count += 1
                systems_with_real_ai.append(f"{name}: {real_ai_types}")
    
    print(f"Total systems with real AI available: {real_count}/52")
    print("\nSystems with real AI:")
    for s in systems_with_real_ai:
        print(f"  - {s}")
    
    # Check the orchestrator's tracking
    print(f"\n=== ORCHESTRATOR STATS ===")
    stats = o.get_status()
    real_ai_stats = stats.get('real_ai_integration', {})
    print(f"Active integrations: {real_ai_stats.get('active_integrations', 0)}")
    print(f"Integration percentage: {real_ai_stats.get('integration_percentage', 0):.1f}%")
    print(f"Systems by type: {real_ai_stats.get('systems_by_type', {})}")

asyncio.run(test())