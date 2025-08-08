#!/usr/bin/env python3
"""
Test script to check orchestrator imports and initialization
"""

print("🚀 Testing Enhanced AI Orchestrator...")
print("="*60)

# Test orchestrator import
try:
    from enhanced_ai_orchestrator import get_enhanced_ai_orchestrator
    print("✅ Enhanced AI Orchestrator imported successfully")
    
    # Create orchestrator instance
    orchestrator = get_enhanced_ai_orchestrator()
    print("✅ Enhanced AI Orchestrator instantiated successfully")
    
    # Check health status
    health = orchestrator.health_check()
    real_ai_info = health.get("real_ai_integration", {})
    
    print(f"\n📊 Health Check Results:")
    print(f"   Total systems: {health.get('total_systems', 0)}")
    print(f"   Available systems: {health.get('available_systems', 0)}")
    print(f"   Status: {health.get('status', 'unknown')}")
    
    print(f"\n🤖 Real AI Integration:")
    print(f"   Active integrations: {real_ai_info.get('active_integrations', 0)}")
    print(f"   Total possible: {real_ai_info.get('total_possible_integrations', 0)}")
    print(f"   Active systems: {real_ai_info.get('active_systems', [])}")
    print(f"   Systems by type: {real_ai_info.get('systems_by_type', {})}")
    print(f"   Global availability: {real_ai_info.get('global_availability', {})}")
    
    # Check individual systems for real AI integration
    system_status = orchestrator.get_system_status()
    
    print(f"\n📋 Individual System Real AI Status:")
    real_ai_systems = []
    for name, status in system_status.items():
        real_ai_integration = status.get("real_ai_integration", {})
        real_ai_count = real_ai_integration.get("real_ai_systems_available", 0)
        if real_ai_count > 0:
            real_ai_systems.append({
                "name": name,
                "real_ai_types": real_ai_integration.get("real_ai_types", []),
                "count": real_ai_count
            })
            print(f"   ✅ {name}: {real_ai_integration.get('real_ai_types', [])} ({real_ai_count} systems)")
    
    if not real_ai_systems:
        print("   ❌ No systems are using real AI")
        print("\n🔍 Debug: Checking system names for keyword matching...")
        for name in system_status.keys():
            contains_keywords = []
            if "face" in name.lower():
                contains_keywords.append("face")
            if "audio" in name.lower():
                contains_keywords.append("audio")
            if "speech" in name.lower():
                contains_keywords.append("speech")
            if "transcription" in name.lower():
                contains_keywords.append("transcription")
            if "object" in name.lower():
                contains_keywords.append("object")
            if "action" in name.lower():
                contains_keywords.append("action")
            
            if contains_keywords:
                print(f"      📝 '{name}' contains keywords: {contains_keywords}")
    
    print(f"\n✅ Found {len(real_ai_systems)} systems using real AI")
    
except Exception as e:
    print(f"❌ Enhanced AI Orchestrator test failed: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "="*60)
print("🚀 Enhanced AI Orchestrator Testing Complete!")