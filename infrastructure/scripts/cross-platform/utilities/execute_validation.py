#!/usr/bin/env python3
"""Execute Terminal 2 validation inline."""

import sys
import json
import time
from pathlib import Path
from datetime import datetime

# Execute validation directly
def run_inline_validation():
    print("🔍 Terminal 2 Deployment Validation")
    print("=" * 50)
    print("Validating AI Systems Monitoring Infrastructure")
    print("=" * 50)
    
    project_root = Path(__file__).parent
    
    # 1. Check prerequisite files
    print("\n🔍 Validating prerequisite files...")
    
    required_files = {
        'launch_terminal_2.py': 'Terminal 2 launch script',
        'start_ai_orchestration.py': 'AI orchestration starter', 
        'terminal_2_ai_systems_monitor.py': 'Terminal 2 monitor',
        'terminal_2_memory_manager.py': 'Memory manager',
        'src/agents/ai_ml/orchestration/ai_orchestration_engine.py': 'AI orchestration engine',
        'scripts/processing/ai-orchestration/ai_orchestration_service.py': 'AI service endpoint'
    }
    
    all_files_present = True
    for file_path, description in required_files.items():
        file_exists = (project_root / file_path).exists()
        
        if file_exists:
            print(f"✅ {description}: {file_path}")
        else:
            print(f"❌ {description}: {file_path} - MISSING")
            all_files_present = False
    
    # 2. Check AI systems discovery
    print("\n🔍 Simulating AI systems discovery...")
    
    ai_ml_dir = project_root / "src" / "agents" / "ai_ml"
    total_estimated_systems = 0
    scanned_files = 0
    
    if ai_ml_dir.exists():
        for python_file in ai_ml_dir.rglob("*.py"):
            if python_file.name != "__init__.py":
                scanned_files += 1
                try:
                    with open(python_file, 'r') as f:
                        content = f.read()
                    
                    # Count class definitions
                    class_count = content.count('class ')
                    total_estimated_systems += class_count
                except:
                    pass
    
    print(f"🎯 Discovered approximately {total_estimated_systems} AI system classes")
    print(f"📂 Scanned {scanned_files} AI/ML Python files")
    
    # 3. Test AI orchestration import
    print("\n🤖 Validating AI orchestration configuration...")
    
    ai_config_valid = False
    try:
        sys.path.insert(0, str(project_root))
        from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AIOrchestrationEngine
        
        print("✅ AI orchestration engine importable")
        ai_config_valid = True
    except Exception as e:
        print(f"❌ AI orchestration engine import failed: {e}")
    
    # 4. Test status logging
    print("\n📝 Validating status logging setup...")
    
    status_log = Path("/tmp/auriel-ai-status-ai.log")
    logging_valid = False
    
    try:
        status_log.parent.mkdir(exist_ok=True)
        test_message = f"[{datetime.now().isoformat()}] TERMINAL_2_VALIDATOR - TEST: Status logging validation test\n"
        
        with open(status_log, 'a') as f:
            f.write(test_message)
        
        if status_log.exists():
            print("✅ Status logging setup valid")
            logging_valid = True
    except Exception as e:
        print(f"❌ Status logging failed: {e}")
    
    # 5. Check for existing services
    print("\n🔍 Checking for existing services...")
    
    try:
        import requests
        response = requests.get('http://localhost:8001/health', timeout=2)
        if response.status_code == 200:
            print("✅ AI orchestration service already running")
        else:
            print(f"⚠️  AI orchestration service responding with status {response.status_code}")
    except:
        print("ℹ️  AI orchestration service not currently running")
    
    # 6. Generate report
    successful_validations = sum([all_files_present, ai_config_valid, logging_valid, total_estimated_systems > 0])
    total_validations = 4
    
    if successful_validations == total_validations:
        overall_status = "READY"
    elif successful_validations >= 3:
        overall_status = "MOSTLY_READY"
    else:
        overall_status = "NOT_READY"
    
    print(f"""
╔═══════════════════════════════════════════════════════════════════════════════╗
║                    TERMINAL 2 DEPLOYMENT VALIDATION REPORT                   ║
╠═══════════════════════════════════════════════════════════════════════════════╣
║  Overall Status: {overall_status:^15}                                        ║
║  Validation Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S'):^20}                               ║
║  Components Ready: {successful_validations}/{total_validations}                                                ║
║  AI Systems Found: {total_estimated_systems:^15}                                       ║
║                                                                               ║
║  Component Validation:                                                        ║
║    {'✅' if all_files_present else '❌'} Prerequisite Files                                              ║
║    {'✅' if ai_config_valid else '❌'} AI Orchestration Configuration                               ║
║    {'✅' if logging_valid else '❌'} Status Logging Setup                                            ║
║    {'✅' if total_estimated_systems > 0 else '❌'} AI Systems Discovery                                              ║
║                                                                               ║
║  Next Steps:                                                                  ║
║    1. Run: python3 launch_terminal_2.py                                      ║
║    2. Monitor: tail -f /tmp/auriel-ai-status-ai.log                         ║
║    3. Validate: curl http://localhost:8001/health                           ║
║    4. Coordinate with Terminal 3 for testing integration                     ║
╚═══════════════════════════════════════════════════════════════════════════════╝""")
    
    # Export results
    validation_results = {
        'timestamp': datetime.now().isoformat(),
        'overall_status': overall_status,
        'prerequisite_files': all_files_present,
        'ai_orchestration_config': ai_config_valid,
        'status_logging': logging_valid,
        'ai_systems_discovered': total_estimated_systems,
        'scanned_files': scanned_files,
        'successful_validations': successful_validations,
        'total_validations': total_validations
    }
    
    results_file = project_root / f"terminal_2_validation_report_{int(time.time())}.json"
    with open(results_file, 'w') as f:
        json.dump(validation_results, f, indent=2, default=str)
    
    print(f"\n📊 Validation results exported to: {results_file}")
    
    return overall_status in ["READY", "MOSTLY_READY"]

if __name__ == '__main__':
    success = run_inline_validation()
    
    if success:
        print("\n🎯 Terminal 2 validation successful!")
        print("🚀 Ready to proceed with deployment")
    else:
        print("\n💥 Terminal 2 validation encountered issues")
        print("🔧 Review validation report for details")