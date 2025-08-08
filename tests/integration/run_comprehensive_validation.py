#!/usr/bin/env python3
"""
Comprehensive Auriel AI Validation Runner
=========================================

Quick execution script for running comprehensive validation of the Auriel AI platform.
This script provides easy access to all validation test suites with simple command-line options.

Usage:
    python run_comprehensive_validation.py [options]

Options:
    --all               Run all validation test suites (default)
    --workflow          Run end-to-end workflow validation only
    --ai-systems        Run AI systems integration validation only  
    --performance       Run performance validation only
    --health            Run system health validation only
    --quick             Run quick validation (health + AI systems)
    --production        Run production readiness validation
    --help              Show this help message

Examples:
    python run_comprehensive_validation.py --all
    python run_comprehensive_validation.py --quick
    python run_comprehensive_validation.py --production
"""

import asyncio
import argparse
import sys
import time
from pathlib import Path
from datetime import datetime

# Import validation modules
from master_validation_orchestrator import MasterValidationOrchestrator
from comprehensive_workflow_validation import ComprehensiveWorkflowValidator
from ai_systems_validation import AISystemsValidator
from performance_validation import PerformanceValidator
from system_health_validation import SystemHealthValidator


def print_banner():
    """Print validation runner banner."""
    print("=" * 80)
    print("🎬 AURIEL AI COMPREHENSIVE VALIDATION RUNNER")
    print("=" * 80)
    print("🎯 Validating complete platform readiness for production deployment")
    print("🤖 Testing: Infrastructure | AI Systems | Performance | End-to-End Workflow")
    print("=" * 80)


def print_suite_info(suite_name: str, description: str):
    """Print information about a test suite."""
    print(f"\n📋 Executing: {suite_name}")
    print(f"📄 Description: {description}")
    print("-" * 60)


async def run_individual_suite(suite_name: str, validator_class):
    """Run an individual validation suite."""
    print_suite_info(suite_name, f"{suite_name.replace('_', ' ').title()} Validation")
    
    start_time = time.time()
    validator = validator_class()
    
    # Run the appropriate validation method
    if hasattr(validator, 'run_complete_validation'):
        result = await validator.run_complete_validation()
    elif hasattr(validator, 'run_ai_systems_validation'):
        result = await validator.run_ai_systems_validation()
    elif hasattr(validator, 'run_performance_validation'):
        result = await validator.run_performance_validation()
    elif hasattr(validator, 'run_system_health_validation'):
        result = await validator.run_system_health_validation()
    else:
        print(f"❌ No validation method found for {suite_name}")
        return None
    
    duration = time.time() - start_time
    
    # Print results summary
    overall_status = result.get('overall_status', 'UNKNOWN')
    success_rate = result.get('success_rate', 0)
    
    print(f"\n✅ {suite_name} completed in {duration:.1f}s")
    print(f"📊 Status: {overall_status}")
    print(f"📈 Success Rate: {success_rate:.1f}%" if success_rate else "📈 Success Rate: N/A")
    
    return result


async def run_quick_validation():
    """Run quick validation (health + AI systems)."""
    print_banner()
    print("🚀 Running Quick Validation (System Health + AI Systems)")
    
    # Run system health validation
    health_result = await run_individual_suite('system_health_validation', SystemHealthValidator)
    
    # Run AI systems validation
    ai_result = await run_individual_suite('ai_systems_validation', AISystemsValidator)
    
    # Summary
    print("\n" + "=" * 80)
    print("🚀 QUICK VALIDATION SUMMARY")
    print("=" * 80)
    
    health_ready = health_result and health_result.get('overall_status') in ['EXCELLENT', 'GOOD', 'ACCEPTABLE']
    ai_ready = ai_result and ai_result.get('overall_status') in ['EXCELLENT', 'GOOD', 'ACCEPTABLE']
    
    print(f"🏥 System Health: {'✅ Ready' if health_ready else '❌ Issues'}")
    print(f"🤖 AI Systems: {'✅ Ready' if ai_ready else '❌ Issues'}")
    print(f"⚡ Quick Status: {'✅ READY FOR TESTING' if health_ready and ai_ready else '❌ NEEDS ATTENTION'}")
    
    return {'health_ready': health_ready, 'ai_ready': ai_ready}


async def run_production_validation():
    """Run production readiness validation."""
    print_banner()
    print("🏭 Running Production Readiness Validation")
    print("⏱️  This comprehensive validation may take 30-60 minutes")
    
    # Run master validation orchestrator
    orchestrator = MasterValidationOrchestrator()
    result = await orchestrator.run_master_validation()
    
    return result


def create_parser():
    """Create command line argument parser."""
    parser = argparse.ArgumentParser(
        description="Comprehensive Auriel AI Validation Runner",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_comprehensive_validation.py --all          # Run all validations
  python run_comprehensive_validation.py --quick        # Quick health check
  python run_comprehensive_validation.py --production   # Full production validation
  python run_comprehensive_validation.py --workflow     # Workflow validation only
        """
    )
    
    parser.add_argument('--all', action='store_true', 
                       help='Run all validation test suites (default)')
    parser.add_argument('--workflow', action='store_true',
                       help='Run end-to-end workflow validation only')
    parser.add_argument('--ai-systems', action='store_true',
                       help='Run AI systems integration validation only')
    parser.add_argument('--performance', action='store_true',
                       help='Run performance validation only')
    parser.add_argument('--health', action='store_true',
                       help='Run system health validation only')
    parser.add_argument('--quick', action='store_true',
                       help='Run quick validation (health + AI systems)')
    parser.add_argument('--production', action='store_true',
                       help='Run full production readiness validation')
    
    return parser


async def main():
    """Main execution function."""
    parser = create_parser()
    args = parser.parse_args()
    
    # If no arguments provided, default to --all
    if not any(vars(args).values()):
        args.all = True
    
    print(f"🕐 Starting validation at {datetime.now().strftime('%H:%M:%S')}")
    
    try:
        if args.production:
            result = await run_production_validation()
            
        elif args.quick:
            result = await run_quick_validation()
            
        elif args.all:
            print_banner()
            print("🎯 Running Complete Validation Suite")
            result = await run_production_validation()
            
        elif args.workflow:
            print_banner()
            result = await run_individual_suite('comprehensive_workflow_validation', ComprehensiveWorkflowValidator)
            
        elif args.ai_systems:
            print_banner()
            result = await run_individual_suite('ai_systems_validation', AISystemsValidator)
            
        elif args.performance:
            print_banner()
            result = await run_individual_suite('performance_validation', PerformanceValidator)
            
        elif args.health:
            print_banner()
            result = await run_individual_suite('system_health_validation', SystemHealthValidator)
        
        # Final summary
        print(f"\n🕐 Validation completed at {datetime.now().strftime('%H:%M:%S')}")
        
        if isinstance(result, dict):
            if 'production_readiness' in result:
                print(f"🏭 Production Ready: {'YES' if result['production_readiness'] else 'NO'}")
            elif 'overall_status' in result:
                print(f"📊 Overall Status: {result['overall_status']}")
        
        print("🎉 Validation runner completed successfully!")
        
    except KeyboardInterrupt:
        print("\n⚠️  Validation interrupted by user")
        sys.exit(1)
        
    except Exception as e:
        print(f"\n❌ Validation failed with error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())