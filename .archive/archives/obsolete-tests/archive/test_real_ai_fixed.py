import asyncio
from enhanced_ai_orchestrator import get_enhanced_ai_orchestrator

async def test():
    o = get_enhanced_ai_orchestrator()
    await o.startup_sequence()
    
    # Wait a bit for all initialization to complete
    await asyncio.sleep(2)
    
    print("\n=== FINAL REAL AI STATUS ===")
    
    # Check Speech Recognition
    sr = o.systems.get("Speech Recognition")
    if sr and hasattr(sr, 'real_ai_available'):
        print(f"Speech Recognition real_ai_available: {sr.real_ai_available}")
        print(f"Speech Recognition real_ai_systems keys: {list(sr.real_ai_systems.keys()) if hasattr(sr, 'real_ai_systems') else 'No real_ai_systems'}")
    
    # Count systems with real AI
    real_count = 0
    for name, system in o.systems.items():
        if hasattr(system, 'real_ai_available') and system.real_ai_available:
            real_ai_types = [k for k, v in system.real_ai_available.items() if v]
            if real_ai_types:
                real_count += 1
    
    print(f"\nSystems with real AI: {real_count}/52")
    
    # Use health_check instead of get_status
    health = o.health_check()
    real_ai_stats = health.get('real_ai_integration', {})
    print(f"\nOrchestrator real AI stats:")
    print(f"  Active integrations: {real_ai_stats.get('active_integrations', 0)}")
    print(f"  Integration percentage: {real_ai_stats.get('integration_percentage', 0):.1f}%")
    print(f"  Systems by type: {real_ai_stats.get('systems_by_type', {})}")

asyncio.run(test())