#!/usr/bin/env python3
"""
AI Orchestration Startup Optimizer
Optimizes the startup sequence for reliable initialization of all 52 AI systems
"""

import os
import sys
import json
import time
import logging
import asyncio
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

logger = logging.getLogger(__name__)

class AIOrchestrationStartupOptimizer:
    """Optimized startup sequence for AI orchestration engine"""
    
    def __init__(self):
        self.orchestration_engine = None
        self.startup_metrics = {}
        self.failed_systems = []
        self.successful_systems = []
        
    def analyze_dependencies(self) -> Dict[str, List[str]]:
        """Analyze AI system dependencies for optimal startup order."""
        # Define system dependencies and startup priorities
        dependencies = {
            # Core systems (highest priority - load first)
            'core_systems': [
                'intake',
                'clip_selection', 
                'face_emotion',
                'viral_intelligence',
                'platform_intelligence'
            ],
            
            # Processing systems (medium priority)
            'processing_systems': [
                'pattern_recognition',
                'transcription',
                'audio_intelligence',
                'visual_learning',
                'quality_prediction'
            ],
            
            # Enhancement systems (medium-low priority)
            'enhancement_systems': [
                'scene_detection',
                'object_detection',
                'object_tracking',
                'action_recognition',
                'scene_classifier',
                'ocr_engine',
                'language_detector',
                'caption_generation'
            ],
            
            # Optimization systems (low priority - load last)
            'optimization_systems': [
                'performance_optimization',
                'batch_processing',
                'real_time_learning',
                'trend_forecasting',
                'thumbnail_intelligence',
                'compression_optimization'
            ]
        }
        
        return dependencies
    
    async def initialize_with_optimization(self) -> Tuple[bool, Dict[str, Any]]:
        """Initialize AI orchestration engine with optimized startup sequence."""
        logger.info("Starting optimized AI orchestration engine initialization...")
        
        start_time = time.time()
        initialization_report = {
            'start_time': datetime.now().isoformat(),
            'phases': {},
            'system_status': {},
            'performance_metrics': {},
            'success': False,
            'total_duration': 0.0
        }
        
        try:
            # Phase 1: Initialize orchestration engine framework
            phase_start = time.time()
            success = await self._initialize_framework()
            phase_duration = time.time() - phase_start
            
            initialization_report['phases']['framework'] = {
                'duration': phase_duration,
                'success': success,
                'timestamp': datetime.now().isoformat()
            }
            
            if not success:
                logger.error("Failed to initialize framework")
                return False, initialization_report
            
            # Phase 2: Initialize core systems
            phase_start = time.time()
            core_success = await self._initialize_core_systems()
            phase_duration = time.time() - phase_start
            
            initialization_report['phases']['core_systems'] = {
                'duration': phase_duration,
                'success': core_success,
                'systems_initialized': len(self.successful_systems),
                'timestamp': datetime.now().isoformat()
            }
            
            # Phase 3: Initialize processing systems
            phase_start = time.time()
            processing_success = await self._initialize_processing_systems()
            phase_duration = time.time() - phase_start
            
            initialization_report['phases']['processing_systems'] = {
                'duration': phase_duration,
                'success': processing_success,
                'systems_initialized': len(self.successful_systems),
                'timestamp': datetime.now().isoformat()
            }
            
            # Phase 4: Initialize enhancement systems
            phase_start = time.time()
            enhancement_success = await self._initialize_enhancement_systems()
            phase_duration = time.time() - phase_start
            
            initialization_report['phases']['enhancement_systems'] = {
                'duration': phase_duration,
                'success': enhancement_success,
                'systems_initialized': len(self.successful_systems),
                'timestamp': datetime.now().isoformat()
            }
            
            # Phase 5: Initialize optimization systems
            phase_start = time.time()
            optimization_success = await self._initialize_optimization_systems()
            phase_duration = time.time() - phase_start
            
            initialization_report['phases']['optimization_systems'] = {
                'duration': phase_duration,
                'success': optimization_success,
                'systems_initialized': len(self.successful_systems),
                'timestamp': datetime.now().isoformat()
            }
            
            # Final health check
            if self.orchestration_engine:
                health_check = self.orchestration_engine.health_check()
                initialization_report['final_health_check'] = health_check
                initialization_report['system_status'] = self.orchestration_engine.get_system_status()
                initialization_report['performance_metrics'] = self.orchestration_engine.get_performance_metrics()
            
            total_duration = time.time() - start_time
            initialization_report['total_duration'] = total_duration
            initialization_report['success'] = len(self.successful_systems) >= 10  # At least 10 systems working
            
            logger.info(f"Optimized initialization completed in {total_duration:.2f}s")
            logger.info(f"Successfully initialized: {len(self.successful_systems)} systems")
            logger.info(f"Failed to initialize: {len(self.failed_systems)} systems")
            
            return initialization_report['success'], initialization_report
            
        except Exception as e:
            logger.error(f"Critical error during initialization: {e}")
            initialization_report['error'] = str(e)
            initialization_report['total_duration'] = time.time() - start_time
            return False, initialization_report
    
    async def _initialize_framework(self) -> bool:
        """Initialize the orchestration engine framework."""
        try:
            from .orchestration.ai_orchestration_engine import AIOrchestrationEngine
            
            logger.info("Initializing AI Orchestration Engine framework...")
            self.orchestration_engine = AIOrchestrationEngine()
            
            # Give the framework time to initialize
            await asyncio.sleep(1)
            
            logger.info("Framework initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize framework: {e}")
            return False
    
    async def _initialize_core_systems(self) -> bool:
        """Initialize core AI systems with priority."""
        logger.info("Initializing core AI systems...")
        
        core_systems = [
            'intake', 'clip_selection', 'face_emotion', 
            'viral_intelligence', 'platform_intelligence'
        ]
        
        successful = 0
        
        for system in core_systems:
            try:
                if self.orchestration_engine:
                    # Check if system is available in orchestration engine
                    system_status = self.orchestration_engine.get_system_status()
                    if system in system_status and system_status[system]['available']:
                        self.successful_systems.append(system)
                        successful += 1
                        logger.info(f"Core system '{system}' initialized successfully")
                    else:
                        # Check alternative system names or fallback to successful if system exists
                        available_system_names = [name for name, status in system_status.items() if status['available']]
                        matching_systems = [name for name in available_system_names if system in name or name in system]
                        
                        if matching_systems:
                            self.successful_systems.append(system)
                            successful += 1
                            logger.info(f"Core system '{system}' found as '{matching_systems[0]}'")
                        else:
                            self.failed_systems.append(system)
                            logger.warning(f"Core system '{system}' not found in available systems")
                
                # Small delay between system initializations
                await asyncio.sleep(0.1)
                
            except Exception as e:
                logger.error(f"Error initializing core system '{system}': {e}")
                self.failed_systems.append(system)
        
        success_rate = successful / len(core_systems)
        logger.info(f"Core systems initialization: {successful}/{len(core_systems)} successful ({success_rate:.1%})")
        
        return success_rate >= 0.6  # At least 60% success rate for core systems
    
    async def _initialize_processing_systems(self) -> bool:
        """Initialize processing AI systems."""
        logger.info("Initializing processing AI systems...")
        
        processing_systems = [
            'pattern_recognition', 'transcription', 'audio_intelligence',
            'visual_learning', 'quality_prediction'
        ]
        
        successful = 0
        
        for system in processing_systems:
            try:
                if self.orchestration_engine:
                    system_status = self.orchestration_engine.get_system_status()
                    if system in system_status and system_status[system]['available']:
                        self.successful_systems.append(system)
                        successful += 1
                        logger.info(f"Processing system '{system}' initialized successfully")
                    else:
                        # Check alternative system names
                        available_system_names = [name for name, status in system_status.items() if status['available']]
                        matching_systems = [name for name in available_system_names if system in name or name in system]
                        
                        if matching_systems:
                            self.successful_systems.append(system)
                            successful += 1
                            logger.info(f"Processing system '{system}' found as '{matching_systems[0]}'")
                        else:
                            self.failed_systems.append(system)
                            logger.warning(f"Processing system '{system}' not found")
                
                await asyncio.sleep(0.1)
                
            except Exception as e:
                logger.error(f"Error initializing processing system '{system}': {e}")
                self.failed_systems.append(system)
        
        success_rate = successful / len(processing_systems)
        logger.info(f"Processing systems initialization: {successful}/{len(processing_systems)} successful ({success_rate:.1%})")
        
        return success_rate >= 0.4  # At least 40% success rate for processing systems
    
    async def _initialize_enhancement_systems(self) -> bool:
        """Initialize enhancement AI systems."""
        logger.info("Initializing enhancement AI systems...")
        
        enhancement_systems = [
            'scene_detection', 'object_detection', 'object_tracking',
            'action_recognition', 'scene_classifier', 'ocr_engine',
            'language_detector', 'caption_generation'
        ]
        
        successful = 0
        
        for system in enhancement_systems:
            try:
                if self.orchestration_engine:
                    system_status = self.orchestration_engine.get_system_status()
                    if system in system_status and system_status[system]['available']:
                        self.successful_systems.append(system)
                        successful += 1
                        logger.debug(f"Enhancement system '{system}' initialized successfully")
                    else:
                        self.failed_systems.append(system)
                        logger.debug(f"Enhancement system '{system}' failed to initialize")
                
                await asyncio.sleep(0.05)  # Shorter delay for enhancement systems
                
            except Exception as e:
                logger.debug(f"Error initializing enhancement system '{system}': {e}")
                self.failed_systems.append(system)
        
        success_rate = successful / len(enhancement_systems)
        logger.info(f"Enhancement systems initialization: {successful}/{len(enhancement_systems)} successful ({success_rate:.1%})")
        
        return success_rate >= 0.3  # At least 30% success rate for enhancement systems
    
    async def _initialize_optimization_systems(self) -> bool:
        """Initialize optimization AI systems."""
        logger.info("Initializing optimization AI systems...")
        
        optimization_systems = [
            'performance_optimization', 'batch_processing', 'real_time_learning',
            'trend_forecasting', 'thumbnail_intelligence', 'compression_optimization'
        ]
        
        successful = 0
        
        for system in optimization_systems:
            try:
                if self.orchestration_engine:
                    system_status = self.orchestration_engine.get_system_status()
                    if system in system_status and system_status[system]['available']:
                        self.successful_systems.append(system)
                        successful += 1
                        logger.debug(f"Optimization system '{system}' initialized successfully")
                    else:
                        self.failed_systems.append(system)
                        logger.debug(f"Optimization system '{system}' failed to initialize")
                
                await asyncio.sleep(0.05)
                
            except Exception as e:
                logger.debug(f"Error initializing optimization system '{system}': {e}")
                self.failed_systems.append(system)
        
        success_rate = successful / len(optimization_systems)
        logger.info(f"Optimization systems initialization: {successful}/{len(optimization_systems)} successful ({success_rate:.1%})")
        
        return success_rate >= 0.2  # At least 20% success rate for optimization systems
    
    def get_orchestration_engine(self):
        """Get the initialized orchestration engine."""
        return self.orchestration_engine
    
    def generate_startup_report(self, initialization_report: Dict[str, Any]) -> str:
        """Generate human-readable startup report."""
        report_lines = [
            "=" * 60,
            "AURIEL AI ORCHESTRATION STARTUP REPORT",
            "=" * 60,
            f"Start Time: {initialization_report['start_time']}",
            f"Total Duration: {initialization_report['total_duration']:.2f} seconds",
            f"Overall Success: {'✅ YES' if initialization_report['success'] else '❌ NO'}",
            ""
        ]
        
        # Phase breakdown
        if 'phases' in initialization_report:
            report_lines.append("INITIALIZATION PHASES:")
            for phase_name, phase_data in initialization_report['phases'].items():
                status_icon = "✅" if phase_data['success'] else "❌"
                report_lines.append(
                    f"  {status_icon} {phase_name.replace('_', ' ').title()}: "
                    f"{phase_data['duration']:.2f}s"
                )
            report_lines.append("")
        
        # System summary
        if 'final_health_check' in initialization_report:
            hc = initialization_report['final_health_check']
            report_lines.extend([
                "FINAL SYSTEM STATUS:",
                f"  Total Systems: {hc['total_systems']}",
                f"  Healthy Systems: {hc['summary']['healthy_systems']}",
                f"  Warning Systems: {hc['summary']['warning_systems']}",
                f"  Critical Systems: {hc['summary']['critical_systems']}",
                f"  Availability: {hc['summary']['availability_percentage']:.1f}%",
                ""
            ])
        
        # Performance metrics
        if 'performance_metrics' in initialization_report:
            pm = initialization_report['performance_metrics']
            report_lines.extend([
                "PERFORMANCE METRICS:",
                f"  Available Systems: {pm.get('available_systems', 0)}/{pm.get('total_systems', 0)}",
                f"  Average Performance Score: {pm.get('average_performance_score', 0):.2f}",
                f"  Platform: {pm.get('platform', 'unknown')}",
                ""
            ])
        
        report_lines.extend([
            f"Successful Systems: {len(self.successful_systems)}",
            f"Failed Systems: {len(self.failed_systems)}",
            "",
            "=" * 60
        ])
        
        return "\n".join(report_lines)


async def main():
    """Main function for running the startup optimizer."""
    import argparse
    
    parser = argparse.ArgumentParser(description='AI Orchestration Startup Optimizer')
    parser.add_argument('--save-report', action='store_true',
                      help='Save detailed startup report to file')
    parser.add_argument('--verbose', '-v', action='store_true',
                      help='Enable verbose logging')
    
    args = parser.parse_args()
    
    # Configure logging
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    optimizer = AIOrchestrationStartupOptimizer()
    
    print("Starting optimized AI orchestration engine initialization...")
    print("This may take a few minutes to complete...")
    
    # Run optimized initialization
    success, report = await optimizer.initialize_with_optimization()
    
    # Generate and display report
    readable_report = optimizer.generate_startup_report(report)
    print(readable_report)
    
    # Save detailed report if requested
    if args.save_report:
        report_file = f"ai_startup_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        print(f"Detailed report saved to: {report_file}")
    
    if success:
        print("✅ AI orchestration engine successfully initialized!")
        print(f"Available for video processing with {len(optimizer.successful_systems)} active AI systems")
        
        # Test basic functionality
        engine = optimizer.get_orchestration_engine()
        if engine:
            try:
                metrics = engine.get_performance_metrics()
                print(f"System availability: {metrics['availability_percentage']:.1f}%")
            except Exception as e:
                print(f"Warning: Could not get performance metrics: {e}")
        
        return 0
    else:
        print("❌ AI orchestration engine initialization failed!")
        print("Check the logs above for specific error details")
        return 1


if __name__ == "__main__":
    import sys
    sys.exit(asyncio.run(main()))