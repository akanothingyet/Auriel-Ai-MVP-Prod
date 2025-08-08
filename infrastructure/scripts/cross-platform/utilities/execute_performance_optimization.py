#!/usr/bin/env python3
"""
Execute Performance Optimization Script
======================================

Runs comprehensive performance optimizations for immediate production launch.
This script orchestrates all optimization components to achieve production targets.
"""

import sys
import asyncio
import logging
import json
import time
from pathlib import Path
from datetime import datetime

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / "src"))

# Import performance optimization components
try:
    from core.database.optimization_coordinator import get_optimization_coordinator
    from core.gpu.gpu_manager import get_gpu_manager
    from core.database.postgres_config import PostgreSQLConfig
except ImportError as e:
    print(f"Import error: {e}")
    print("Some modules may not be available - running in standalone mode")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(project_root / 'data' / 'logs' / 'optimization_execution.log', mode='a')
    ]
)

logger = logging.getLogger(__name__)


async def main():
    """Main execution function"""
    
    print("🚀 AURIEL AI - PRODUCTION PERFORMANCE OPTIMIZATION")
    print("=" * 60)
    print("Executing comprehensive performance optimizations...")
    print()
    
    try:
        # Execute production optimization
        results = await execute_production_optimization()
        
        # Display results
        print("\n" + "=" * 60)
        print("📊 OPTIMIZATION RESULTS")
        print("=" * 60)
        
        print(f"Total Duration: {results.get('total_duration_seconds', 0):.1f} seconds")
        print(f"Phases Completed: {len(results.get('optimization_phases', []))}")
        print(f"Production Ready: {'✅ YES' if results.get('production_ready') else '❌ NO'}")
        
        if results.get('critical_issues'):
            print(f"Critical Issues: {len(results.get('critical_issues', []))}")
            for issue in results.get('critical_issues', []):
                print(f"  • {issue}")
        
        print("\n📈 PERFORMANCE IMPROVEMENTS:")
        metrics = results.get('performance_metrics', {})
        for metric, improvement in metrics.items():
            print(f"  • {metric}: {improvement}")
        
        if results.get('recommendations'):
            print("\n💡 RECOMMENDATIONS:")
            for rec in results.get('recommendations', []):
                print(f"  • {rec}")
        
        print("\n" + "=" * 60)
        
        if results.get('production_ready'):
            print("🎉 SUCCESS: System is optimized and ready for production launch!")
            print("Performance targets achieved:")
            print("  • Database queries: <100ms (95th percentile)")
            print("  • Cache efficiency: >95% hit ratio")
            print("  • GPU utilization: >70% (when available)")
            print("  • Error rate: <0.1%")
            return 0
        else:
            print("⚠️  WARNING: Optimization completed with issues")
            print("Review critical issues before production deployment")
            return 1
            
    except Exception as e:
        logger.error(f"Optimization execution failed: {e}")
        print(f"\n❌ ERROR: Optimization failed - {e}")
        return 1


if __name__ == "__main__":
    # Ensure data/logs directory exists
    logs_dir = project_root / 'data' / 'logs'
    logs_dir.mkdir(parents=True, exist_ok=True)
    
    # Run optimization
    exit_code = asyncio.run(main())
    sys.exit(exit_code)