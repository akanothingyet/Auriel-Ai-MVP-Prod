#!/usr/bin/env python3
"""
Auriel AI Systems Status Report Generator
========================================

Generates comprehensive status reports for all 52 AI intelligence systems.

Usage:
    python generate_ai_status_report.py [--format json|html|markdown] [--output report.json]
"""

import os
import sys
import logging
import asyncio
import time
import json
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import argparse
from pathlib import Path
import platform
import psutil

# Add the src directory to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

try:
    from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AIOrchestrationEngine
    from backend.agents.ai_ml.production_ai_pipeline import ProductionAIProcessor
    from backend.agents.ai_ml.viral_intelligence.viral_intelligence_engine import ViralIntelligenceEngine
    from backend.core.platform.detector import PlatformDetector
    from backend.core.gpu.manager import GPUManager
except ImportError as e:
    print(f"Failed to import required modules: {e}")
    sys.exit(1)

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AIStatusReportGenerator:
    """Generates comprehensive status reports for AI systems."""
    
    def __init__(self):
        self.orchestration_engine = None
        self.production_processor = None
        self.viral_intelligence = None
        self.platform_detector = PlatformDetector()
        self.gpu_manager = GPUManager()
        
        # System info
        self.system_info = self._gather_system_info()
        
        logger.info("AI Status Report Generator initialized")
    
    def _gather_system_info(self) -> Dict[str, Any]:
        """Gather basic system information."""
        return {
            'hostname': platform.node(),
            'platform': platform.system(),
            'platform_version': platform.version(),
            'architecture': platform.architecture()[0],
            'processor': platform.processor(),
            'python_version': platform.python_version(),
            'cpu_count': psutil.cpu_count(),
            'total_memory_gb': psutil.virtual_memory().total / (1024**3),
            'disk_total_gb': psutil.disk_usage('/').total / (1024**3),
            'boot_time': datetime.fromtimestamp(psutil.boot_time()).isoformat(),
            'current_time': datetime.now().isoformat()
        }
    
    async def initialize_systems(self) -> bool:
        """Initialize connections to AI systems."""
        logger.info("Initializing AI systems for status report...")
        
        try:
            # Initialize orchestration engine
            self.orchestration_engine = AIOrchestrationEngine()
            await asyncio.sleep(1)
            
            # Initialize production processor
            self.production_processor = ProductionAIProcessor()
            
            # Initialize viral intelligence (optional)
            try:
                self.viral_intelligence = ViralIntelligenceEngine()
            except Exception as e:
                logger.warning(f"Could not initialize viral intelligence: {e}")
            
            logger.info("✅ AI systems initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize AI systems: {e}")
            return False
    
    async def generate_comprehensive_report(self) -> Dict[str, Any]:
        """Generate comprehensive status report."""
        logger.info("Generating comprehensive AI systems status report...")
        
        report = {
            'report_metadata': {
                'generated_at': datetime.now().isoformat(),
                'report_version': '1.0',
                'generator': 'Auriel AI Status Report Generator',
                'report_type': 'comprehensive_ai_systems_status'
            },
            'system_environment': self.system_info,
            'ai_systems_overview': {},
            'orchestration_engine': {},
            'production_pipeline': {},
            'viral_intelligence': {},
            'individual_systems': {},
            'performance_metrics': {},
            'health_assessment': {},
            'recommendations': [],
            'troubleshooting_guide': {}
        }
        
        try:
            # AI Systems Overview
            report['ai_systems_overview'] = await self._generate_overview()
            
            # Orchestration Engine Status
            if self.orchestration_engine:
                report['orchestration_engine'] = await self._analyze_orchestration_engine()
            
            # Production Pipeline Status
            if self.production_processor:
                report['production_pipeline'] = await self._analyze_production_pipeline()
            
            # Viral Intelligence Status
            if self.viral_intelligence:
                report['viral_intelligence'] = await self._analyze_viral_intelligence()
            
            # Individual AI Systems
            report['individual_systems'] = await self._analyze_individual_systems()
            
            # Performance Metrics
            report['performance_metrics'] = await self._gather_performance_metrics()
            
            # Health Assessment
            report['health_assessment'] = await self._assess_system_health()
            
            # Recommendations
            report['recommendations'] = self._generate_recommendations(report)
            
            # Troubleshooting Guide
            report['troubleshooting_guide'] = self._generate_troubleshooting_guide(report)
            
            logger.info("✅ Comprehensive report generated successfully")
            
        except Exception as e:
            logger.error(f"❌ Error generating report: {e}")
            report['error'] = str(e)
        
        return report
    
    async def _generate_overview(self) -> Dict[str, Any]:
        """Generate AI systems overview."""
        overview = {
            'total_ai_systems': 52,
            'system_categories': {
                'Core AI Systems': 16,
                'Scene & Motion Intelligence': 5,
                'Text & Language Intelligence': 6,
                'Visual Enhancement Systems': 8,
                'Trend & Analytics Systems': 7,
                'Quality Assessment Systems': 5,
                'Audio & Specialized Systems': 5
            },
            'initialization_status': 'unknown',
            'overall_health': 'unknown',
            'critical_systems': [],
            'system_readiness': 'unknown'
        }
        
        if self.orchestration_engine:
            system_status = self.orchestration_engine.get_system_status()
            performance_metrics = self.orchestration_engine.get_performance_metrics()
            
            overview.update({
                'initialized_systems': len(system_status),
                'available_systems': performance_metrics.get('available_systems', 0),
                'availability_percentage': performance_metrics.get('availability_percentage', 0),
                'average_performance_score': performance_metrics.get('average_performance_score', 0),
                'initialization_status': 'completed' if len(system_status) > 40 else 'partial',
                'overall_health': 'healthy' if performance_metrics.get('availability_percentage', 0) >= 90 else 'degraded',
                'system_readiness': 'ready' if performance_metrics.get('availability_percentage', 0) >= 85 else 'not_ready'
            })
            
            # Identify critical systems that are down
            critical_systems = ['viral_intelligence', 'clip_selection', 'quality_prediction', 'platform_intelligence']
            for system in critical_systems:
                if system in system_status and not system_status[system].get('available', False):
                    overview['critical_systems'].append(system)
        
        return overview
    
    async def _analyze_orchestration_engine(self) -> Dict[str, Any]:
        """Analyze orchestration engine status."""
        analysis = {
            'status': 'unknown',
            'system_count': 0,
            'available_systems': 0,
            'performance_metrics': {},
            'batch_processing': {},
            'resource_utilization': {},
            'issues': []
        }
        
        try:
            # Get system status
            system_status = self.orchestration_engine.get_system_status()
            performance_metrics = self.orchestration_engine.get_performance_metrics()
            
            analysis.update({
                'status': 'active',
                'system_count': len(system_status),
                'available_systems': performance_metrics.get('available_systems', 0),
                'performance_metrics': performance_metrics
            })
            
            # Batch processing status
            try:
                batch_statuses = self.orchestration_engine.get_all_batch_statuses()
                resource_util = self.orchestration_engine.get_resource_utilization()
                
                analysis['batch_processing'] = {
                    'active_batches': len(batch_statuses),
                    'batch_coordinator_available': hasattr(self.orchestration_engine, 'batch_coordinator') and self.orchestration_engine.batch_coordinator is not None,
                    'resource_allocator_available': hasattr(self.orchestration_engine, 'resource_allocator') and self.orchestration_engine.resource_allocator is not None
                }
                
                analysis['resource_utilization'] = resource_util
                
            except Exception as e:
                analysis['batch_processing']['error'] = str(e)
            
            # Check for issues
            if analysis['available_systems'] < analysis['system_count'] * 0.9:
                analysis['issues'].append(f"Low system availability: {analysis['available_systems']}/{analysis['system_count']}")
            
            if performance_metrics.get('average_performance_score', 0) < 0.8:
                analysis['issues'].append(f"Low average performance score: {performance_metrics.get('average_performance_score', 0):.2f}")
        
        except Exception as e:
            analysis['status'] = 'error'
            analysis['error'] = str(e)
            analysis['issues'].append(f"Failed to analyze orchestration engine: {e}")
        
        return analysis
    
    async def _analyze_production_pipeline(self) -> Dict[str, Any]:
        """Analyze production pipeline status."""
        analysis = {
            'status': 'unknown',
            'model_status': {},
            'performance_report': {},
            'processing_capabilities': {},
            'issues': []
        }
        
        try:
            performance_report = self.production_processor.get_performance_report()
            
            analysis.update({
                'status': 'active',
                'model_status': performance_report.get('model_status', {}),
                'performance_report': performance_report.get('ai_processor_performance', {}),
                'processing_capabilities': performance_report.get('processing_capabilities', {})
            })
            
            # Check for issues
            model_status = analysis['model_status']
            if model_status.get('total_models', 0) != 52:
                analysis['issues'].append(f"Expected 52 models, found {model_status.get('total_models', 0)}")
            
            performance = analysis['performance_report']
            if performance.get('success_rate', 0) < 0.95:
                analysis['issues'].append(f"Low success rate: {performance.get('success_rate', 0):.1%}")
            
            if performance.get('average_processing_time', 0) > 30:
                analysis['issues'].append(f"High processing time: {performance.get('average_processing_time', 0):.1f}s")
        
        except Exception as e:
            analysis['status'] = 'error'
            analysis['error'] = str(e)
            analysis['issues'].append(f"Failed to analyze production pipeline: {e}")
        
        return analysis
    
    async def _analyze_viral_intelligence(self) -> Dict[str, Any]:
        """Analyze viral intelligence system."""
        analysis = {
            'status': 'not_available',
            'intelligence_report': {},
            'pattern_database': {},
            'prediction_accuracy': {},
            'issues': []
        }
        
        if not self.viral_intelligence:
            analysis['issues'].append("Viral intelligence system not initialized")
            return analysis
        
        try:
            # Get intelligence report
            intelligence_report = self.viral_intelligence.get_intelligence_report()
            
            analysis.update({
                'status': 'active',
                'intelligence_report': intelligence_report
            })
            
            # Extract specific metrics
            system_status = intelligence_report.get('system_status', {})
            analysis['pattern_database'] = {
                'size': system_status.get('pattern_database_size', 0),
                'total_predictions': system_status.get('total_predictions', 0),
                'total_optimizations': system_status.get('total_optimizations', 0)
            }
            
            analysis['prediction_accuracy'] = {
                'average_accuracy': system_status.get('average_accuracy', 0)
            }
            
            # Check for issues
            if system_status.get('pattern_database_size', 0) < 100:
                analysis['issues'].append(f"Small pattern database: {system_status.get('pattern_database_size', 0)} patterns")
            
            if system_status.get('average_accuracy', 0) < 0.8:
                analysis['issues'].append(f"Low prediction accuracy: {system_status.get('average_accuracy', 0):.1%}")
        
        except Exception as e:
            analysis['status'] = 'error'
            analysis['error'] = str(e)
            analysis['issues'].append(f"Failed to analyze viral intelligence: {e}")
        
        return analysis
    
    async def _analyze_individual_systems(self) -> Dict[str, Any]:
        """Analyze individual AI systems."""
        systems_analysis = {
            'total_systems': 0,
            'healthy_systems': 0,
            'degraded_systems': 0,
            'failed_systems': 0,
            'system_details': {},
            'category_breakdown': {}
        }
        
        if not self.orchestration_engine:
            systems_analysis['error'] = "Orchestration engine not available"
            return systems_analysis
        
        try:
            system_status = self.orchestration_engine.get_system_status()
            
            # Define system categories
            categories = {
                'Core AI Systems': [
                    'intake', 'clip_selection', 'face_emotion', 'transcription',
                    'pattern_recognition', 'batch_processing', 'real_time_learning',
                    'duration_intelligence', 'pattern_database', 'intelligent_effects',
                    'audio_intelligence', 'visual_learning', 'quality_prediction',
                    'platform_intelligence', 'viral_intelligence', 'performance_optimization'
                ],
                'Scene & Motion Intelligence': [
                    'scene_detection', 'object_detection', 'object_tracking',
                    'action_recognition', 'scene_classifier'
                ],
                'Text & Language Intelligence': [
                    'ocr_engine', 'language_detector', 'caption_generation',
                    'hashtag_intelligence', 'script_generation', 'transcription_service'
                ],
                'Visual Enhancement Systems': [
                    'thumbnail_intelligence', 'color_grading', 'visual_style_matcher',
                    'quality_optimizer', 'aesthetic_scorer', 'filter_effectiveness',
                    'composition_effectiveness', 'auto_visual_adjuster'
                ],
                'Trend & Analytics Systems': [
                    'trend_forecasting', 'real_time_trend_detector', 'cross_platform_analyzer',
                    'market_trend_analyzer', 'clip_performance_analytics', 'advanced_recommendation',
                    'multi_armed_bandit'
                ],
                'Quality Assessment Systems': [
                    'vmaf_integration', 'perceptual_quality', 'compression_optimization',
                    'artifact_detection', 'psnr_analysis'
                ],
                'Audio & Specialized Systems': [
                    'audio_source_separation', 'loop_detection', 'multi_modal_understanding',
                    'edge_deployment', 'brand_consistency'
                ]
            }
            
            # Analyze each category
            for category, system_names in categories.items():
                category_stats = {
                    'total': len(system_names),
                    'healthy': 0,
                    'degraded': 0,
                    'failed': 0,
                    'systems': {}
                }
                
                for system_name in system_names:
                    if system_name in system_status:
                        system_info = system_status[system_name]
                        
                        # Determine system health
                        is_available = system_info.get('available', False)
                        performance_score = system_info.get('performance_score', 0)
                        error_count = system_info.get('error_count', 0)
                        
                        if is_available and performance_score >= 0.8 and error_count == 0:
                            health = 'healthy'
                            category_stats['healthy'] += 1
                            systems_analysis['healthy_systems'] += 1
                        elif is_available and (performance_score >= 0.6 or error_count <= 2):
                            health = 'degraded'
                            category_stats['degraded'] += 1
                            systems_analysis['degraded_systems'] += 1
                        else:
                            health = 'failed'
                            category_stats['failed'] += 1
                            systems_analysis['failed_systems'] += 1
                        
                        category_stats['systems'][system_name] = {
                            'health': health,
                            'available': is_available,
                            'performance_score': performance_score,
                            'error_count': error_count,
                            'last_used': system_info.get('last_used', 'unknown'),
                            'memory_usage': system_info.get('memory_usage', 0),
                            'gpu_usage': system_info.get('gpu_usage', 0)
                        }
                    else:
                        # System not found
                        category_stats['failed'] += 1
                        systems_analysis['failed_systems'] += 1
                        category_stats['systems'][system_name] = {
                            'health': 'failed',
                            'available': False,
                            'error': 'System not found in orchestration engine'
                        }
                
                systems_analysis['category_breakdown'][category] = category_stats
            
            systems_analysis['total_systems'] = sum(
                len(systems) for systems in categories.values()
            )
        
        except Exception as e:
            systems_analysis['error'] = str(e)
        
        return systems_analysis
    
    async def _gather_performance_metrics(self) -> Dict[str, Any]:
        """Gather performance metrics from all systems."""
        metrics = {
            'orchestration_engine': {},
            'production_pipeline': {},
            'system_resources': {},
            'gpu_metrics': {},
            'aggregated_metrics': {}
        }
        
        try:
            # Orchestration engine metrics
            if self.orchestration_engine:
                metrics['orchestration_engine'] = self.orchestration_engine.get_performance_metrics()
            
            # Production pipeline metrics
            if self.production_processor:
                perf_report = self.production_processor.get_performance_report()
                metrics['production_pipeline'] = perf_report.get('ai_processor_performance', {})
            
            # System resource metrics
            metrics['system_resources'] = {
                'cpu_percent': psutil.cpu_percent(interval=1),
                'memory_percent': psutil.virtual_memory().percent,
                'disk_percent': (psutil.disk_usage('/').used / psutil.disk_usage('/').total) * 100,
                'network_io': psutil.net_io_counters()._asdict(),
                'process_count': len(psutil.pids())
            }
            
            # GPU metrics (if available)
            try:
                if hasattr(self.gpu_manager, 'get_utilization'):
                    metrics['gpu_metrics'] = {
                        'utilization': self.gpu_manager.get_utilization(),
                        'available_gpus': getattr(self.gpu_manager, 'available_gpus', 0)
                    }
            except Exception:
                metrics['gpu_metrics'] = {'status': 'not_available'}
            
            # Aggregated metrics
            orchestration_metrics = metrics.get('orchestration_engine', {})
            pipeline_metrics = metrics.get('production_pipeline', {})
            
            metrics['aggregated_metrics'] = {
                'total_requests_processed': (
                    orchestration_metrics.get('total_processed_requests', 0) +
                    pipeline_metrics.get('total_processed', 0)
                ),
                'combined_success_rate': (
                    (orchestration_metrics.get('availability_percentage', 0) / 100 +
                     pipeline_metrics.get('success_rate', 0)) / 2
                ),
                'system_health_score': self._calculate_system_health_score(metrics)
            }
        
        except Exception as e:
            metrics['error'] = str(e)
        
        return metrics
    
    def _calculate_system_health_score(self, metrics: Dict[str, Any]) -> float:
        """Calculate overall system health score."""
        try:
            scores = []
            
            # Orchestration engine score
            orch_metrics = metrics.get('orchestration_engine', {})
            if 'availability_percentage' in orch_metrics:
                scores.append(orch_metrics['availability_percentage'] / 100)
            
            # Production pipeline score
            pipeline_metrics = metrics.get('production_pipeline', {})
            if 'success_rate' in pipeline_metrics:
                scores.append(pipeline_metrics['success_rate'])
            
            # System resource score (inverse of usage)
            sys_metrics = metrics.get('system_resources', {})
            if 'cpu_percent' in sys_metrics and 'memory_percent' in sys_metrics:
                cpu_score = max(0, (100 - sys_metrics['cpu_percent']) / 100)
                memory_score = max(0, (100 - sys_metrics['memory_percent']) / 100)
                scores.extend([cpu_score, memory_score])
            
            return sum(scores) / len(scores) if scores else 0.0
            
        except Exception:
            return 0.0
    
    async def _assess_system_health(self) -> Dict[str, Any]:
        """Assess overall system health."""
        assessment = {
            'overall_status': 'unknown',
            'health_score': 0.0,
            'critical_issues': [],
            'warnings': [],
            'system_readiness': 'unknown',
            'availability_sla': 'unknown',
            'recommendations_priority': []
        }
        
        try:
            # Gather data for assessment
            if self.orchestration_engine:
                performance_metrics = self.orchestration_engine.get_performance_metrics()
                system_status = self.orchestration_engine.get_system_status()
                
                availability_pct = performance_metrics.get('availability_percentage', 0)
                avg_performance = performance_metrics.get('average_performance_score', 0)
                
                # Calculate health score
                health_score = (availability_pct / 100 + avg_performance) / 2
                assessment['health_score'] = health_score
                
                # Determine overall status
                if health_score >= 0.9 and availability_pct >= 95:
                    assessment['overall_status'] = 'excellent'
                    assessment['system_readiness'] = 'production_ready'
                    assessment['availability_sla'] = 'meeting_sla'
                elif health_score >= 0.8 and availability_pct >= 90:
                    assessment['overall_status'] = 'good'
                    assessment['system_readiness'] = 'ready'
                    assessment['availability_sla'] = 'meeting_sla'
                elif health_score >= 0.7 and availability_pct >= 80:
                    assessment['overall_status'] = 'fair'
                    assessment['system_readiness'] = 'limited_ready'
                    assessment['availability_sla'] = 'below_sla'
                elif health_score >= 0.5:
                    assessment['overall_status'] = 'poor'
                    assessment['system_readiness'] = 'not_ready'
                    assessment['availability_sla'] = 'critical_sla'
                else:
                    assessment['overall_status'] = 'critical'
                    assessment['system_readiness'] = 'critical'
                    assessment['availability_sla'] = 'critical_sla'
                
                # Identify issues
                if availability_pct < 90:
                    assessment['critical_issues'].append(
                        f"System availability below 90%: {availability_pct:.1f}%"
                    )
                
                if avg_performance < 0.8:
                    assessment['warnings'].append(
                        f"Average performance score below 80%: {avg_performance:.1%}"
                    )
                
                # Count failed systems
                failed_systems = sum(
                    1 for status in system_status.values()
                    if not status.get('available', False)
                )
                
                if failed_systems > 5:
                    assessment['critical_issues'].append(
                        f"{failed_systems} AI systems are not available"
                    )
                elif failed_systems > 0:
                    assessment['warnings'].append(
                        f"{failed_systems} AI systems are not available"
                    )
            
            # Add system resource warnings
            try:
                cpu_percent = psutil.cpu_percent(interval=1)
                memory_percent = psutil.virtual_memory().percent
                
                if cpu_percent > 90:
                    assessment['critical_issues'].append(f"High CPU usage: {cpu_percent:.1f}%")
                elif cpu_percent > 80:
                    assessment['warnings'].append(f"Elevated CPU usage: {cpu_percent:.1f}%")
                
                if memory_percent > 90:
                    assessment['critical_issues'].append(f"High memory usage: {memory_percent:.1f}%")
                elif memory_percent > 80:
                    assessment['warnings'].append(f"Elevated memory usage: {memory_percent:.1f}%")
            except Exception:
                assessment['warnings'].append("Could not assess system resource usage")
        
        except Exception as e:
            assessment['overall_status'] = 'error'
            assessment['critical_issues'].append(f"Health assessment failed: {e}")
        
        return assessment
    
    def _generate_recommendations(self, report: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate recommendations based on report analysis."""
        recommendations = []
        
        # Health assessment recommendations
        health = report.get('health_assessment', {})
        
        if health.get('overall_status') == 'critical':
            recommendations.append({
                'priority': 'critical',
                'category': 'system_health',
                'title': 'Critical System Issues Detected',
                'description': 'Multiple critical issues detected that require immediate attention',
                'actions': [
                    'Investigate failed AI systems',
                    'Check system resources and scale if needed',
                    'Review error logs for root cause analysis',
                    'Consider rolling back recent changes'
                ]
            })
        
        # Orchestration engine recommendations
        orchestration = report.get('orchestration_engine', {})
        if orchestration.get('status') == 'active':
            availability = orchestration.get('performance_metrics', {}).get('availability_percentage', 0)
            if availability < 90:
                recommendations.append({
                    'priority': 'high',
                    'category': 'orchestration',
                    'title': 'Low AI System Availability',
                    'description': f'System availability is {availability:.1f}%, below recommended 90%',
                    'actions': [
                        'Restart failed AI systems',
                        'Check system dependencies',
                        'Review resource allocation',
                        'Update system configurations'
                    ]
                })
        
        # Production pipeline recommendations
        pipeline = report.get('production_pipeline', {})
        if pipeline.get('status') == 'active':
            success_rate = pipeline.get('performance_report', {}).get('success_rate', 0)
            if success_rate < 0.9:
                recommendations.append({
                    'priority': 'high',
                    'category': 'pipeline',
                    'title': 'Low Processing Success Rate',
                    'description': f'Processing success rate is {success_rate:.1%}, below recommended 90%',
                    'actions': [
                        'Investigate processing failures',
                        'Optimize model configurations',
                        'Check input validation',
                        'Review error handling'
                    ]
                })
        
        # Performance recommendations
        performance = report.get('performance_metrics', {})
        sys_resources = performance.get('system_resources', {})
        
        if sys_resources.get('cpu_percent', 0) > 80:
            recommendations.append({
                'priority': 'medium',
                'category': 'resources',
                'title': 'High CPU Usage',
                'description': f'CPU usage is {sys_resources.get("cpu_percent", 0):.1f}%',
                'actions': [
                    'Consider scaling compute resources',
                    'Optimize processing algorithms',
                    'Implement request queuing',
                    'Profile CPU-intensive operations'
                ]
            })
        
        if sys_resources.get('memory_percent', 0) > 80:
            recommendations.append({
                'priority': 'medium',
                'category': 'resources',
                'title': 'High Memory Usage',
                'description': f'Memory usage is {sys_resources.get("memory_percent", 0):.1f}%',
                'actions': [
                    'Increase available RAM',
                    'Optimize memory usage in AI models',
                    'Implement memory caching strategies',
                    'Review memory leaks'
                ]
            })
        
        # Individual systems recommendations
        individual_systems = report.get('individual_systems', {})
        failed_systems = individual_systems.get('failed_systems', 0)
        
        if failed_systems > 0:
            recommendations.append({
                'priority': 'high',
                'category': 'ai_systems',
                'title': f'{failed_systems} AI Systems Failed',
                'description': f'{failed_systems} AI systems are not functioning properly',
                'actions': [
                    'Check individual system logs',
                    'Restart failed systems',
                    'Verify system dependencies',
                    'Update system configurations'
                ]
            })
        
        # General optimization recommendations
        recommendations.append({
            'priority': 'low',
            'category': 'optimization',
            'title': 'Continuous Optimization',
            'description': 'Regular maintenance and optimization recommendations',
            'actions': [
                'Schedule regular health checks',
                'Update AI models with new training data',
                'Monitor and tune performance metrics',
                'Plan for capacity scaling',
                'Implement automated alerting'
            ]
        })
        
        return recommendations
    
    def _generate_troubleshooting_guide(self, report: Dict[str, Any]) -> Dict[str, Any]:
        """Generate troubleshooting guide based on report."""
        guide = {
            'common_issues': [],
            'system_specific_guides': {},
            'emergency_procedures': [],
            'contact_information': {}
        }
        
        # Common issues based on report
        health = report.get('health_assessment', {})
        
        if health.get('critical_issues'):
            guide['common_issues'].extend([
                {
                    'issue': 'AI Systems Not Available',
                    'symptoms': ['Low availability percentage', 'Failed system status'],
                    'solutions': [
                        'Check orchestration engine logs',
                        'Restart AI orchestration service',
                        'Verify system dependencies',
                        'Check resource availability'
                    ]
                },
                {
                    'issue': 'High Resource Usage',
                    'symptoms': ['High CPU/memory usage', 'Slow response times'],
                    'solutions': [
                        'Scale compute resources',
                        'Optimize AI model configurations',
                        'Implement request throttling',
                        'Review system capacity planning'
                    ]
                }
            ])
        
        # System-specific guides
        orchestration = report.get('orchestration_engine', {})
        if orchestration.get('issues'):
            guide['system_specific_guides']['orchestration_engine'] = {
                'description': 'AI Orchestration Engine troubleshooting',
                'common_problems': [
                    'System initialization failures',
                    'Batch processing issues',
                    'Resource allocation problems'
                ],
                'diagnostic_commands': [
                    'Check orchestration engine logs',
                    'Verify GPU availability',
                    'Test individual AI system responses'
                ],
                'recovery_steps': [
                    'Restart orchestration engine',
                    'Clear processing queues',
                    'Reset resource allocations'
                ]
            }
        
        # Emergency procedures
        guide['emergency_procedures'] = [
            {
                'scenario': 'Complete System Failure',
                'immediate_actions': [
                    'Stop all processing',
                    'Save current state',
                    'Notify system administrators',
                    'Switch to backup systems if available'
                ]
            },
            {
                'scenario': 'Critical Performance Degradation',
                'immediate_actions': [
                    'Reduce processing load',
                    'Scale up resources',
                    'Identify bottlenecks',
                    'Implement emergency optimizations'
                ]
            }
        ]
        
        # Contact information (placeholder)
        guide['contact_information'] = {
            'technical_support': 'support@aurielai.com',
            'emergency_contact': 'emergency@aurielai.com',
            'documentation': 'https://docs.aurielai.com',
            'status_page': 'https://status.aurielai.com'
        }
        
        return guide
    
    def format_report(self, report: Dict[str, Any], format_type: str = 'json') -> str:
        """Format report in specified format."""
        if format_type == 'json':
            return json.dumps(report, indent=2, default=str)
        
        elif format_type == 'markdown':
            return self._format_markdown_report(report)
        
        elif format_type == 'html':
            return self._format_html_report(report)
        
        else:
            raise ValueError(f"Unsupported format: {format_type}")
    
    def _format_markdown_report(self, report: Dict[str, Any]) -> str:
        """Format report as Markdown."""
        md_lines = []
        
        # Header
        md_lines.extend([
            "# Auriel AI Systems Status Report",
            "",
            f"**Generated:** {report['report_metadata']['generated_at']}",
            f"**Report Version:** {report['report_metadata']['report_version']}",
            ""
        ])
        
        # Executive Summary
        overview = report.get('ai_systems_overview', {})
        health = report.get('health_assessment', {})
        
        md_lines.extend([
            "## Executive Summary",
            "",
            f"- **Total AI Systems:** {overview.get('total_ai_systems', 'Unknown')}",
            f"- **Available Systems:** {overview.get('available_systems', 'Unknown')}",
            f"- **Availability:** {overview.get('availability_percentage', 0):.1f}%",
            f"- **Overall Health:** {health.get('overall_status', 'Unknown').title()}",
            f"- **Health Score:** {health.get('health_score', 0):.2f}/1.0",
            f"- **System Readiness:** {health.get('system_readiness', 'Unknown').replace('_', ' ').title()}",
            ""
        ])
        
        # System Categories
        individual_systems = report.get('individual_systems', {})
        category_breakdown = individual_systems.get('category_breakdown', {})
        
        if category_breakdown:
            md_lines.extend([
                "## System Categories",
                "",
                "| Category | Total | Healthy | Degraded | Failed |",
                "|----------|-------|---------|----------|--------|"
            ])
            
            for category, stats in category_breakdown.items():
                md_lines.append(
                    f"| {category} | {stats['total']} | {stats['healthy']} | {stats['degraded']} | {stats['failed']} |"
                )
            
            md_lines.append("")
        
        # Critical Issues
        critical_issues = health.get('critical_issues', [])
        if critical_issues:
            md_lines.extend([
                "## Critical Issues",
                ""
            ])
            for issue in critical_issues:
                md_lines.append(f"- ⚠️ {issue}")
            md_lines.append("")
        
        # Recommendations
        recommendations = report.get('recommendations', [])
        if recommendations:
            md_lines.extend([
                "## Recommendations",
                ""
            ])
            
            for rec in recommendations[:5]:  # Top 5 recommendations
                priority_emoji = {
                    'critical': '🚨',
                    'high': '🔴',
                    'medium': '🟡',
                    'low': '🟢'
                }.get(rec.get('priority', 'low'), '📋')
                
                md_lines.extend([
                    f"### {priority_emoji} {rec.get('title', 'Recommendation')}",
                    "",
                    f"**Priority:** {rec.get('priority', 'Unknown').title()}",
                    f"**Category:** {rec.get('category', 'Unknown').title()}",
                    "",
                    rec.get('description', ''),
                    "",
                    "**Actions:**"
                ])
                
                for action in rec.get('actions', []):
                    md_lines.append(f"- {action}")
                
                md_lines.append("")
        
        # System Environment
        system_env = report.get('system_environment', {})
        md_lines.extend([
            "## System Environment",
            "",
            f"- **Platform:** {system_env.get('platform', 'Unknown')} {system_env.get('platform_version', '')}",
            f"- **Architecture:** {system_env.get('architecture', 'Unknown')}",
            f"- **CPU Cores:** {system_env.get('cpu_count', 'Unknown')}",
            f"- **Total Memory:** {system_env.get('total_memory_gb', 0):.1f} GB",
            f"- **Python Version:** {system_env.get('python_version', 'Unknown')}",
            ""
        ])
        
        return "\n".join(md_lines)
    
    def _format_html_report(self, report: Dict[str, Any]) -> str:
        """Format report as HTML."""
        html_template = """
<!DOCTYPE html>
<html>
<head>
    <title>Auriel AI Systems Status Report</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; }
        .header { background-color: #f0f0f0; padding: 20px; border-radius: 5px; }
        .section { margin: 20px 0; }
        .critical { color: #d32f2f; }
        .warning { color: #f57c00; }
        .success { color: #388e3c; }
        table { border-collapse: collapse; width: 100%; }
        th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
        th { background-color: #f2f2f2; }
        .recommendation { background-color: #f9f9f9; padding: 15px; margin: 10px 0; border-radius: 5px; }
    </style>
</head>
<body>
    <div class="header">
        <h1>🤖 Auriel AI Systems Status Report</h1>
        <p><strong>Generated:</strong> {generated_at}</p>
        <p><strong>Report Version:</strong> {report_version}</p>
    </div>
    
    <div class="section">
        <h2>📊 Executive Summary</h2>
        <ul>
            <li><strong>Total AI Systems:</strong> {total_systems}</li>
            <li><strong>Available Systems:</strong> {available_systems}</li>
            <li><strong>Availability:</strong> {availability_pct}%</li>
            <li><strong>Overall Health:</strong> <span class="{health_class}">{overall_status}</span></li>
            <li><strong>Health Score:</strong> {health_score}/1.0</li>
        </ul>
    </div>
    
    {critical_issues_section}
    {recommendations_section}
    {system_categories_section}
    
    <div class="section">
        <h2>💻 System Environment</h2>
        <ul>
            <li><strong>Platform:</strong> {platform}</li>
            <li><strong>Architecture:</strong> {architecture}</li>
            <li><strong>CPU Cores:</strong> {cpu_count}</li>
            <li><strong>Total Memory:</strong> {total_memory_gb} GB</li>
            <li><strong>Python Version:</strong> {python_version}</li>
        </ul>
    </div>
</body>
</html>
        """
        
        # Extract data for template
        metadata = report.get('report_metadata', {})
        overview = report.get('ai_systems_overview', {})
        health = report.get('health_assessment', {})
        system_env = report.get('system_environment', {})
        
        # Determine health class
        overall_status = health.get('overall_status', 'unknown')
        health_class = {
            'excellent': 'success',
            'good': 'success',
            'fair': 'warning',
            'poor': 'critical',
            'critical': 'critical'
        }.get(overall_status, 'warning')
        
        # Critical issues section
        critical_issues = health.get('critical_issues', [])
        critical_issues_section = ""
        if critical_issues:
            critical_issues_section = """
            <div class="section">
                <h2>⚠️ Critical Issues</h2>
                <ul>
            """
            for issue in critical_issues:
                critical_issues_section += f"<li class='critical'>{issue}</li>"
            critical_issues_section += "</ul></div>"
        
        # Recommendations section
        recommendations = report.get('recommendations', [])
        recommendations_section = ""
        if recommendations:
            recommendations_section = "<div class='section'><h2>💡 Recommendations</h2>"
            for rec in recommendations[:3]:  # Top 3 recommendations
                priority_emoji = {
                    'critical': '🚨',
                    'high': '🔴',
                    'medium': '🟡',
                    'low': '🟢'
                }.get(rec.get('priority', 'low'), '📋')
                
                recommendations_section += f"""
                <div class="recommendation">
                    <h3>{priority_emoji} {rec.get('title', 'Recommendation')}</h3>
                    <p><strong>Priority:</strong> {rec.get('priority', 'Unknown').title()}</p>
                    <p>{rec.get('description', '')}</p>
                    <p><strong>Actions:</strong></p>
                    <ul>
                """
                for action in rec.get('actions', []):
                    recommendations_section += f"<li>{action}</li>"
                recommendations_section += "</ul></div>"
            recommendations_section += "</div>"
        
        # System categories section
        individual_systems = report.get('individual_systems', {})
        category_breakdown = individual_systems.get('category_breakdown', {})
        system_categories_section = ""
        
        if category_breakdown:
            system_categories_section = """
            <div class="section">
                <h2>🔧 System Categories</h2>
                <table>
                    <tr>
                        <th>Category</th>
                        <th>Total</th>
                        <th>Healthy</th>
                        <th>Degraded</th>
                        <th>Failed</th>
                    </tr>
            """
            for category, stats in category_breakdown.items():
                system_categories_section += f"""
                <tr>
                    <td>{category}</td>
                    <td>{stats['total']}</td>
                    <td class="success">{stats['healthy']}</td>
                    <td class="warning">{stats['degraded']}</td>
                    <td class="critical">{stats['failed']}</td>
                </tr>
                """
            system_categories_section += "</table></div>"
        
        # Fill template
        return html_template.format(
            generated_at=metadata.get('generated_at', 'Unknown'),
            report_version=metadata.get('report_version', 'Unknown'),
            total_systems=overview.get('total_ai_systems', 'Unknown'),
            available_systems=overview.get('available_systems', 'Unknown'),
            availability_pct=f"{overview.get('availability_percentage', 0):.1f}",
            overall_status=overall_status.title(),
            health_class=health_class,
            health_score=f"{health.get('health_score', 0):.2f}",
            critical_issues_section=critical_issues_section,
            recommendations_section=recommendations_section,
            system_categories_section=system_categories_section,
            platform=f"{system_env.get('platform', 'Unknown')} {system_env.get('platform_version', '')}",
            architecture=system_env.get('architecture', 'Unknown'),
            cpu_count=system_env.get('cpu_count', 'Unknown'),
            total_memory_gb=f"{system_env.get('total_memory_gb', 0):.1f}",
            python_version=system_env.get('python_version', 'Unknown')
        )


async def main():
    """Main function for status report generation."""
    parser = argparse.ArgumentParser(description="Generate Auriel AI Systems Status Report")
    parser.add_argument(
        "--format",
        choices=["json", "markdown", "html"],
        default="json",
        help="Output format (default: json)"
    )
    parser.add_argument(
        "--output",
        type=str,
        help="Output file path"
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging"
    )
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Create report generator
    generator = AIStatusReportGenerator()
    
    try:
        # Initialize systems
        if not await generator.initialize_systems():
            logger.error("❌ Failed to initialize AI systems")
            return 1
        
        # Generate report
        logger.info("🔄 Generating comprehensive status report...")
        report = await generator.generate_comprehensive_report()
        
        # Format report
        formatted_report = generator.format_report(report, args.format)
        
        # Output report
        if args.output:
            with open(args.output, 'w') as f:
                f.write(formatted_report)
            logger.info(f"✅ Report saved to {args.output}")
        else:
            print(formatted_report)
        
        return 0
        
    except Exception as e:
        logger.error(f"💥 Report generation failed: {e}")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)