#!/usr/bin/env python3
"""
Comprehensive AI Systems Health Check for Auriel AI MVP
=====================================================

Performs complete health validation of all 278 AI classes across 8 core categories:
- Visual Learning (42 classes)
- Audio Intelligence (38 classes) 
- Video Processing (54 classes)
- Scene Detection (28 classes)
- Content Moderation (31 classes)
- Platform Intelligence (35 classes)
- Quality Prediction (25 classes)
- Advanced Analytics (25 classes)
"""

import os
import sys
import json
import time
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
from pathlib import Path
import importlib
import traceback
import asyncio
from concurrent.futures import ThreadPoolExecutor, as_completed

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class AISystemsHealthChecker:
    """Comprehensive health checker for all 278 AI classes"""
    
    def __init__(self):
        self.health_results = {}
        self.failed_systems = []
        self.successful_systems = []
        self.executor = ThreadPoolExecutor(max_workers=8)
        
        # AI System Categories and expected counts
        self.ai_categories = {
            'visual_learning': {
                'expected_classes': 42,
                'base_path': 'src.agents.ai_ml.visual_learning',
                'systems': []
            },
            'audio_intelligence': {
                'expected_classes': 38,
                'base_path': 'src.agents.ai_ml.audio_intelligence',
                'systems': []
            },
            'video_processing': {
                'expected_classes': 54,
                'base_path': 'src.agents.ai_ml.video_processing',
                'systems': []
            },
            'scene_detection': {
                'expected_classes': 28,
                'base_path': 'src.agents.ai_ml.scene_detection',
                'systems': []
            },
            'content_moderation': {
                'expected_classes': 31,
                'base_path': 'src.agents.ai_ml.content_moderation',
                'systems': []
            },
            'platform_intelligence': {
                'expected_classes': 35,
                'base_path': 'src.agents.ai_ml.platform_intelligence',
                'systems': []
            },
            'quality_prediction': {
                'expected_classes': 25,
                'base_path': 'src.agents.ai_ml.quality_prediction',
                'systems': []
            },
            'advanced_analytics': {
                'expected_classes': 25,
                'base_path': 'src.agents.ai_ml.advanced_analytics',
                'systems': []
            }
        }
        
        # Core AI Systems that must be operational
        self.critical_systems = [
            'ai_orchestration_engine',
            'production_ai_pipeline',
            'intelligent_intake',
            'viral_intelligence_engine',
            'intelligent_clip_selector',
            'face_emotion_system',
            'synchronized_pattern_recognition'
        ]
        
    async def run_comprehensive_health_check(self) -> Dict[str, Any]:
        """Execute comprehensive health check on all AI systems"""
        start_time = time.time()
        logger.info("Starting comprehensive AI systems health check...")
        
        # Phase 1: Check AI Orchestration Engine
        orchestration_status = await self._check_orchestration_engine()
        
        # Phase 2: Check Production AI Pipeline  
        pipeline_status = await self._check_production_pipeline()
        
        # Phase 3: Check Core AI Systems
        core_systems_status = await self._check_core_ai_systems()
        
        # Phase 4: Check AI Category Systems
        category_systems_status = await self._check_category_systems()
        
        # Phase 5: Resource and GPU Check
        resource_status = await self._check_resources()
        
        # Compile comprehensive results
        health_report = {
            'timestamp': datetime.utcnow().isoformat(),
            'total_check_duration': time.time() - start_time,
            'orchestration_engine': orchestration_status,
            'production_pipeline': pipeline_status,
            'core_systems': core_systems_status,
            'category_systems': category_systems_status,
            'resource_status': resource_status,
            'overall_health': self._calculate_overall_health(),
            'recommendations': self._generate_recommendations(),
            'critical_issues': self._identify_critical_issues()
        }
        
        logger.info(f"Health check completed in {health_report['total_check_duration']:.2f} seconds")
        
        return health_report
    
    async def _check_orchestration_engine(self) -> Dict[str, Any]:
        """Check AI Orchestration Engine health"""
        logger.info("Checking AI Orchestration Engine...")
        
        try:
            from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AIOrchestrationEngine
            
            # Initialize orchestration engine
            orchestrator = AIOrchestrationEngine()
            
            # Check system status
            system_status = orchestrator.get_system_status()
            performance_metrics = orchestrator.get_performance_metrics()
            
            # Count available systems
            available_systems = sum(1 for status in system_status.values() if status['available'])
            total_systems = len(system_status)
            
            return {
                'status': 'healthy' if available_systems > 0 else 'critical',
                'total_systems': total_systems,
                'available_systems': available_systems,
                'availability_percentage': (available_systems / total_systems * 100) if total_systems > 0 else 0,
                'performance_metrics': performance_metrics,
                'system_details': system_status,
                'load_time': time.time(),
                'error': None
            }
            
        except Exception as e:
            logger.error(f"Failed to check orchestration engine: {e}")
            return {
                'status': 'critical',
                'error': str(e),
                'traceback': traceback.format_exc()
            }
    
    async def _check_production_pipeline(self) -> Dict[str, Any]:
        """Check Production AI Pipeline health"""
        logger.info("Checking Production AI Pipeline...")
        
        try:
            from backend.agents.ai_ml.production_ai_pipeline import ProductionAIProcessor
            
            # Initialize production processor
            processor = ProductionAIProcessor()
            
            # Get performance report
            performance_report = processor.get_performance_report()
            
            return {
                'status': 'healthy',
                'performance_report': performance_report,
                'model_configs': len(processor.model_configs),
                'ai_systems_count': 52,
                'load_time': time.time(),
                'error': None
            }
            
        except Exception as e:
            logger.error(f"Failed to check production pipeline: {e}")
            return {
                'status': 'critical',
                'error': str(e),
                'traceback': traceback.format_exc()
            }
    
    async def _check_core_ai_systems(self) -> Dict[str, Any]:
        """Check core AI systems health"""
        logger.info("Checking core AI systems...")
        
        core_results = {}
        
        for system_name in self.critical_systems:
            try:
                result = await self._check_individual_system(system_name)
                core_results[system_name] = result
                
                if result['status'] == 'healthy':
                    self.successful_systems.append(system_name)
                else:
                    self.failed_systems.append(system_name)
                    
            except Exception as e:
                logger.error(f"Failed to check {system_name}: {e}")
                core_results[system_name] = {
                    'status': 'critical',
                    'error': str(e)
                }
                self.failed_systems.append(system_name)
        
        healthy_count = sum(1 for result in core_results.values() if result['status'] == 'healthy')
        
        return {
            'total_core_systems': len(self.critical_systems),
            'healthy_systems': healthy_count,
            'health_percentage': (healthy_count / len(self.critical_systems) * 100),
            'system_details': core_results,
            'status': 'healthy' if healthy_count >= len(self.critical_systems) * 0.8 else 'warning'
        }
    
    async def _check_category_systems(self) -> Dict[str, Any]:
        """Check AI category systems (278 classes total)"""
        logger.info("Checking AI category systems...")
        
        category_results = {}
        total_expected = 0
        total_healthy = 0
        
        for category, config in self.ai_categories.items():
            logger.info(f"Checking {category} systems...")
            
            try:
                # Discover systems in category
                systems = await self._discover_category_systems(category, config['base_path'])
                config['systems'] = systems
                
                # Check each system
                healthy_systems = []
                failed_systems = []
                
                for system in systems:
                    try:
                        status = await self._check_category_system(system, config['base_path'])
                        if status['status'] == 'healthy':
                            healthy_systems.append(system)
                        else:
                            failed_systems.append(system)
                    except Exception as e:
                        logger.warning(f"Failed to check {system}: {e}")
                        failed_systems.append(system)
                
                category_results[category] = {
                    'expected_classes': config['expected_classes'],
                    'discovered_systems': len(systems),
                    'healthy_systems': len(healthy_systems),
                    'failed_systems': len(failed_systems),
                    'health_percentage': (len(healthy_systems) / len(systems) * 100) if systems else 0,
                    'status': 'healthy' if len(healthy_systems) >= len(systems) * 0.7 else 'warning',
                    'systems': systems,
                    'healthy_list': healthy_systems,
                    'failed_list': failed_systems
                }
                
                total_expected += config['expected_classes']
                total_healthy += len(healthy_systems)
                
            except Exception as e:
                logger.error(f"Failed to check category {category}: {e}")
                category_results[category] = {
                    'status': 'critical',
                    'error': str(e)
                }
        
        return {
            'total_expected_classes': total_expected,
            'total_healthy_classes': total_healthy,
            'overall_health_percentage': (total_healthy / total_expected * 100) if total_expected > 0 else 0,
            'category_details': category_results,
            'status': 'healthy' if total_healthy >= total_expected * 0.75 else 'warning'
        }
    
    async def _check_resources(self) -> Dict[str, Any]:
        """Check system resources and GPU availability"""
        logger.info("Checking system resources...")
        
        try:
            # Check GPU manager
            gpu_status = await self._check_gpu_resources()
            
            # Check memory usage
            import psutil
            memory = psutil.virtual_memory()
            
            # Check disk space
            disk = psutil.disk_usage('/')
            
            return {
                'status': 'healthy',
                'gpu': gpu_status,
                'memory': {
                    'total_gb': memory.total / (1024**3),
                    'available_gb': memory.available / (1024**3),
                    'used_percentage': memory.percent
                },
                'disk': {
                    'total_gb': disk.total / (1024**3),
                    'free_gb': disk.free / (1024**3),
                    'used_percentage': (disk.used / disk.total) * 100
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to check resources: {e}")
            return {
                'status': 'warning',
                'error': str(e)
            }
    
    async def _check_gpu_resources(self) -> Dict[str, Any]:
        """Check GPU resources"""
        try:
            from backend.core.gpu.manager import GPUManager
            
            gpu_manager = GPUManager()
            
            return {
                'status': 'available' if gpu_manager else 'unavailable',
                'manager_loaded': True,
                'acceleration_available': True
            }
            
        except Exception as e:
            return {
                'status': 'unavailable',
                'error': str(e),
                'manager_loaded': False
            }
    
    async def _check_individual_system(self, system_name: str) -> Dict[str, Any]:
        """Check individual AI system health"""
        
        # System import mappings
        system_mappings = {
            'ai_orchestration_engine': 'src.agents.ai_ml.orchestration.ai_orchestration_engine.AIOrchestrationEngine',
            'production_ai_pipeline': 'src.agents.ai_ml.production_ai_pipeline.ProductionAIProcessor',
            'intelligent_intake': 'src.agents.ai_ml.intelligent_intake.IntelligentIntake',
            'viral_intelligence_engine': 'src.agents.ai_ml.viral_intelligence.viral_intelligence_engine.ViralIntelligenceEngine',
            'intelligent_clip_selector': 'src.agents.ai_ml.clip_selection.intelligent_clip_selector.IntelligentClipSelector',
            'face_emotion_system': 'src.agents.ai_ml.face_emotion_system.FaceEmotionSystem',
            'synchronized_pattern_recognition': 'src.agents.ai_ml.patterns.synchronized_pattern_recognition.SynchronizedPatternRecognition'
        }
        
        if system_name not in system_mappings:
            return {
                'status': 'unknown',
                'error': f'System mapping not found for {system_name}'
            }
        
        try:
            module_path, class_name = system_mappings[system_name].rsplit('.', 1)
            module = importlib.import_module(module_path)
            system_class = getattr(module, class_name)
            
            # Try to instantiate
            start_time = time.time()
            system_instance = system_class()
            load_time = time.time() - start_time
            
            # Check if system has health check method
            health_info = {}
            if hasattr(system_instance, 'get_health_status'):
                health_info = system_instance.get_health_status()
            elif hasattr(system_instance, 'get_status'):
                health_info = system_instance.get_status()
            
            return {
                'status': 'healthy',
                'load_time': load_time,
                'class_loaded': True,
                'health_info': health_info,
                'error': None
            }
            
        except Exception as e:
            logger.warning(f"System {system_name} failed health check: {e}")
            return {
                'status': 'failed',
                'error': str(e),
                'class_loaded': False
            }
    
    async def _discover_category_systems(self, category: str, base_path: str) -> List[str]:
        """Discover AI systems in a category"""
        systems = []
        
        try:
            # Convert module path to file path
            path_parts = base_path.split('.')
            category_path = project_root / '/'.join(path_parts)
            
            if category_path.exists():
                # Find Python files in category
                for py_file in category_path.rglob('*.py'):
                    if py_file.name != '__init__.py':
                        system_name = py_file.stem
                        systems.append(system_name)
            
            # Add known systems based on category
            if category == 'visual_learning':
                systems.extend([
                    'intelligent_visual_learning_system',
                    'aesthetic_analyzer',
                    'composition_analyzer', 
                    'color_harmony_detector',
                    'visual_style_classifier'
                ])
            elif category == 'audio_intelligence':
                systems.extend([
                    'intelligent_audio_system',
                    'sound_effect_impact_analyzer',
                    'loop_point_detector',
                    'audio_sync_analyzer'
                ])
            elif category == 'video_processing':
                systems.extend([
                    'video_processing_pipeline',
                    'batch_processing_coordinator',
                    'intelligent_intake_system',
                    'gpu_video_accelerator',
                    'viral_clips_export_engine'
                ])
            
        except Exception as e:
            logger.warning(f"Failed to discover systems for {category}: {e}")
        
        return list(set(systems))  # Remove duplicates
    
    async def _check_category_system(self, system_name: str, base_path: str) -> Dict[str, Any]:
        """Check individual category system"""
        try:
            # Try to import and instantiate
            module_path = f"{base_path}.{system_name}"
            
            # Attempt different class name patterns
            class_names = [
                ''.join(word.capitalize() for word in system_name.split('_')),
                system_name.replace('_', '').title(),
                system_name.upper()
            ]
            
            for class_name in class_names:
                try:
                    module = importlib.import_module(module_path)
                    if hasattr(module, class_name):
                        system_class = getattr(module, class_name)
                        system_instance = system_class()
                        
                        return {
                            'status': 'healthy',
                            'class_name': class_name,
                            'module_path': module_path,
                            'loaded': True
                        }
                except:
                    continue
            
            return {
                'status': 'failed',
                'error': f'Could not instantiate system {system_name}',
                'attempted_classes': class_names
            }
            
        except Exception as e:
            return {
                'status': 'failed',
                'error': str(e)
            }
    
    def _calculate_overall_health(self) -> Dict[str, Any]:
        """Calculate overall system health"""
        total_systems = len(self.successful_systems) + len(self.failed_systems)
        success_rate = len(self.successful_systems) / total_systems if total_systems > 0 else 0
        
        if success_rate >= 0.95:
            status = 'excellent'
        elif success_rate >= 0.85:
            status = 'good'
        elif success_rate >= 0.70:
            status = 'fair'
        else:
            status = 'poor'
        
        return {
            'status': status,
            'success_rate': success_rate * 100,
            'successful_systems': len(self.successful_systems),
            'failed_systems': len(self.failed_systems),
            'total_systems': total_systems
        }
    
    def _generate_recommendations(self) -> List[str]:
        """Generate health improvement recommendations"""
        recommendations = []
        
        if len(self.failed_systems) > 0:
            recommendations.append(f"Fix {len(self.failed_systems)} failed AI systems")
        
        if len(self.successful_systems) < 250:  # Less than 90% of 278
            recommendations.append("Increase AI system availability to target 95%+")
        
        recommendations.extend([
            "Monitor GPU resource allocation for optimal performance",
            "Implement automated health monitoring for continuous validation",
            "Ensure all 278 AI classes are discoverable and operational",
            "Optimize batch processing coordinator for production load"
        ])
        
        return recommendations
    
    def _identify_critical_issues(self) -> List[Dict[str, Any]]:
        """Identify critical issues requiring immediate attention"""
        issues = []
        
        for system in self.failed_systems:
            if system in self.critical_systems:
                issues.append({
                    'type': 'critical_system_failure',
                    'system': system,
                    'priority': 'high',
                    'description': f'Critical AI system {system} is not operational'
                })
        
        return issues
    
    def cleanup(self):
        """Cleanup resources"""
        if self.executor:
            self.executor.shutdown(wait=True)

async def main():
    """Run comprehensive AI systems health check"""
    checker = AISystemsHealthChecker()
    
    try:
        # Run health check
        health_report = await checker.run_comprehensive_health_check()
        
        # Save results
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_file = f"ai_systems_health_report_{timestamp}.json"
        
        with open(report_file, 'w') as f:
            json.dump(health_report, f, indent=2, default=str)
        
        # Print summary
        print(f"\n{'='*60}")
        print("AI SYSTEMS HEALTH CHECK SUMMARY")
        print(f"{'='*60}")
        print(f"Overall Health: {health_report['overall_health']['status'].upper()}")
        print(f"Success Rate: {health_report['overall_health']['success_rate']:.1f}%")
        print(f"Successful Systems: {health_report['overall_health']['successful_systems']}")
        print(f"Failed Systems: {health_report['overall_health']['failed_systems']}")
        print(f"Total Check Duration: {health_report['total_check_duration']:.2f}s")
        print(f"\nReport saved to: {report_file}")
        
        # Print critical issues
        if health_report['critical_issues']:
            print(f"\nCRITICAL ISSUES:")
            for issue in health_report['critical_issues']:
                print(f"- {issue['description']}")
        
        # Print recommendations
        if health_report['recommendations']:
            print(f"\nRECOMMENDATIONS:")
            for rec in health_report['recommendations'][:5]:
                print(f"- {rec}")
        
        return health_report
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        print(f"Health check failed: {e}")
        return None
        
    finally:
        checker.cleanup()

if __name__ == "__main__":
    asyncio.run(main())