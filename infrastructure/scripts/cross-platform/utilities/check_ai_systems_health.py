#!/usr/bin/env python3
"""
AI Systems Health Check Script
Verifies the operational status of all AI systems in Auriel AI
"""

import sys
import logging
from datetime import datetime
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AIOrchestrationEngine, AISystemType
from backend.agents.ai_ml.production_ai_pipeline import ProductionAIProcessor

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def check_orchestration_engine():
    """Check the AI orchestration engine and all its systems"""
    logger.info("=" * 80)
    logger.info("AI SYSTEMS HEALTH CHECK REPORT")
    logger.info("=" * 80)
    logger.info(f"Timestamp: {datetime.now().isoformat()}")
    logger.info("")
    
    try:
        # Initialize orchestration engine
        logger.info("Initializing AI Orchestration Engine...")
        engine = AIOrchestrationEngine()
        
        # Get system status
        system_status = engine.get_system_status()
        performance_metrics = engine.get_performance_metrics()
        
        logger.info(f"\nORCHESTRATION ENGINE STATUS:")
        logger.info(f"Total Systems Defined: {performance_metrics['total_systems']}")
        logger.info(f"Available Systems: {performance_metrics['available_systems']}")
        logger.info(f"Availability: {performance_metrics['availability_percentage']:.1f}%")
        logger.info(f"Average Performance Score: {performance_metrics['average_performance_score']:.3f}")
        logger.info(f"Platform: {performance_metrics['platform']}")
        
        logger.info("\nINDIVIDUAL SYSTEM STATUS:")
        logger.info("-" * 80)
        logger.info(f"{'System Type':<30} {'Available':<10} {'Loaded':<10} {'Performance':<12} {'Errors':<8}")
        logger.info("-" * 80)
        
        operational_systems = []
        non_operational_systems = []
        
        for system_type, status in system_status.items():
            available = "✅" if status['available'] else "❌"
            loaded = "✅" if status['loaded'] else "❌"
            perf_score = status['performance_score']
            error_count = status['error_count']
            
            logger.info(f"{system_type:<30} {available:<10} {loaded:<10} {perf_score:<12.3f} {error_count:<8}")
            
            if status['available'] and status['loaded']:
                operational_systems.append(system_type)
            else:
                non_operational_systems.append(system_type)
        
        logger.info("-" * 80)
        
        # Summary
        logger.info("\nSUMMARY:")
        logger.info(f"✅ Operational Systems: {len(operational_systems)}")
        for system in operational_systems:
            logger.info(f"   - {system}")
        
        if non_operational_systems:
            logger.info(f"\n❌ Non-Operational Systems: {len(non_operational_systems)}")
            for system in non_operational_systems:
                logger.info(f"   - {system}")
        
        # Check discrepancy with expected 52 systems
        logger.info("\nSYSTEM COUNT ANALYSIS:")
        logger.info(f"Expected Systems (per documentation): 52")
        logger.info(f"Actual Systems in Orchestration Engine: {len(system_status)}")
        
        if len(system_status) != 52:
            logger.warning(f"⚠️  DISCREPANCY: Only {len(system_status)} systems found instead of 52")
            logger.info("\nThe following systems are defined in the orchestration engine:")
            for i, system_type in enumerate(AISystemType, 1):
                logger.info(f"   {i:2d}. {system_type.value}")
        
        # Cleanup
        engine.cleanup()
        
        return len(operational_systems), len(non_operational_systems)
        
    except Exception as e:
        logger.error(f"Error checking orchestration engine: {e}")
        return 0, 0

def check_production_pipeline():
    """Check the production AI pipeline"""
    logger.info("\n" + "=" * 80)
    logger.info("PRODUCTION AI PIPELINE CHECK")
    logger.info("=" * 80)
    
    try:
        # Initialize production processor
        processor = ProductionAIProcessor()
        
        logger.info("Production AI Processor initialized successfully")
        logger.info(f"Model configurations: {len(processor.model_configs)}")
        
        for model_name, config in processor.model_configs.items():
            logger.info(f"   - {model_name}")
        
        logger.info("\nProduction pipeline claims to have 52 AI systems but implements them as:")
        logger.info("   - Stage 1: Video Intelligence & Analysis (AI Systems 1-15)")
        logger.info("   - Stage 2: Content Understanding & Optimization (AI Systems 16-30)")
        logger.info("   - Stage 3: Platform & Performance Intelligence (AI Systems 31-45)")
        logger.info("   - Stage 4: Advanced AI Features (AI Systems 46-52)")
        
        return True
        
    except Exception as e:
        logger.error(f"Error checking production pipeline: {e}")
        return False

def generate_health_report():
    """Generate comprehensive health report"""
    operational, non_operational = check_orchestration_engine()
    pipeline_ok = check_production_pipeline()
    
    logger.info("\n" + "=" * 80)
    logger.info("FINAL HEALTH CHECK REPORT")
    logger.info("=" * 80)
    
    if operational == 16 and non_operational == 0:
        logger.info("✅ All 16 AI systems in orchestration engine are operational")
    else:
        logger.warning(f"⚠️  {operational} operational, {non_operational} non-operational systems")
    
    logger.info("\n📋 FINDINGS:")
    logger.info("1. The AI Orchestration Engine defines 16 distinct AI system types")
    logger.info("2. The Production AI Pipeline claims 52 systems but groups them into 4 stages")
    logger.info("3. The 52 systems appear to be conceptual groupings rather than individual implementations")
    logger.info("4. Actual implemented systems in orchestration engine:")
    logger.info("   - Intake, Clip Selection, Face/Emotion, Transcription")
    logger.info("   - Pattern Recognition, Batch Processing, Real-time Learning")
    logger.info("   - Duration Intelligence, Pattern Database, Intelligent Effects")
    logger.info("   - Audio Intelligence, Visual Learning, Quality Prediction")
    logger.info("   - Platform Intelligence, Viral Intelligence, Performance Optimization")
    logger.info("   - GUI Interface")
    
    logger.info("\n📊 RECOMMENDATION:")
    logger.info("The system architecture uses 16 core AI systems that are orchestrated to provide")
    logger.info("the functionality of 52 conceptual AI capabilities through various combinations")
    logger.info("and configurations. All 16 core systems should be operational for full functionality.")
    
    # Save report
    report_path = Path(__file__).parent / "ai_systems_health_report.txt"
    with open(report_path, 'w') as f:
        f.write(f"AI SYSTEMS HEALTH CHECK REPORT\n")
        f.write(f"Generated: {datetime.now().isoformat()}\n\n")
        f.write(f"Operational Systems: {operational}/16\n")
        f.write(f"Non-operational Systems: {non_operational}\n")
        f.write(f"Production Pipeline: {'OK' if pipeline_ok else 'ERROR'}\n\n")
        f.write("See console output for detailed analysis.\n")
    
    logger.info(f"\n📄 Report saved to: {report_path}")

if __name__ == "__main__":
    generate_health_report()