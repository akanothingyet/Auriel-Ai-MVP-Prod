#!/usr/bin/env python3
"""
AI Systems Availability Diagnostic Tool
=======================================

Investigates why AI Systems Availability shows 0.0% despite 95+ discovered systems.
Provides detailed diagnosis and fixes for orchestration engine system loading.
"""

import os
import sys
import logging
import traceback
from pathlib import Path
from typing import Dict, List, Any, Optional
import json

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class AISystemsAvailabilityDiagnostic:
    """Diagnostic tool for AI systems availability issues."""
    
    def __init__(self):
        self.issues_found = []
        self.fixes_applied = []
        self.orchestration_status = {}
        
    def diagnose_orchestration_engine(self):
        """Diagnose orchestration engine initialization issues."""
        logger.info("🔍 Diagnosing AI Orchestration Engine...")
        
        try:
            # Try to import and initialize orchestration engine
            from backend.agents.ai_ml.orchestration.ai_orchestration_engine import (
                AIOrchestrationEngine, AISystemType
            )
            
            logger.info("✅ Successfully imported AIOrchestrationEngine")
            
            # Try to create an instance
            try:
                engine = AIOrchestrationEngine()
                logger.info("✅ Successfully created AIOrchestrationEngine instance")
                
                # Get system status
                system_status = engine.get_system_status()
                performance_metrics = engine.get_performance_metrics()
                
                self.orchestration_status = {
                    'total_systems': performance_metrics.get('total_systems', 0),
                    'available_systems': performance_metrics.get('available_systems', 0),
                    'availability_percentage': performance_metrics.get('availability_percentage', 0.0),
                    'system_details': system_status
                }
                
                logger.info(f"📊 Orchestration Status: {performance_metrics['available_systems']}/{performance_metrics['total_systems']} systems available ({performance_metrics['availability_percentage']:.1f}%)")
                
                # Analyze failed systems
                failed_systems = []
                for system_name, details in system_status.items():
                    if not details['available']:
                        failed_systems.append({
                            'name': system_name,
                            'error_count': details['error_count'],
                            'performance_score': details['performance_score']
                        })
                
                if failed_systems:
                    self.issues_found.append({
                        'type': 'system_initialization_failures',
                        'description': f'{len(failed_systems)} AI systems failed to initialize',
                        'failed_systems': failed_systems
                    })
                
                # Cleanup
                engine.cleanup()
                
            except Exception as e:
                self.issues_found.append({
                    'type': 'orchestration_engine_initialization_failure',
                    'description': f'Failed to initialize AIOrchestrationEngine: {str(e)}',
                    'traceback': traceback.format_exc()
                })
                logger.error(f"❌ Failed to initialize AIOrchestrationEngine: {e}")
                
        except ImportError as e:
            self.issues_found.append({
                'type': 'orchestration_engine_import_failure',
                'description': f'Failed to import AIOrchestrationEngine: {str(e)}',
                'traceback': traceback.format_exc()
            })
            logger.error(f"❌ Failed to import AIOrchestrationEngine: {e}")
    
    def diagnose_individual_systems(self):
        """Diagnose individual AI system files and imports."""
        logger.info("🔍 Diagnosing individual AI systems...")
        
        # Core AI systems from orchestration engine
        systems_to_check = [
            ('IntelligentIntakeSystem', 'src/agents/ai_ml/video_processing/intelligent_intake_system.py'),
            ('IntelligentClipSelector', 'src/agents/ai_ml/clip_selection/intelligent_clip_selector.py'),
            ('IntelligentFaceEmotionSystem', 'src/agents/ai_ml/face_emotion/intelligent_face_emotion_system.py'),
            ('ContextualTranscriptionIntelligence', 'src/agents/ai_ml/contextual_transcription/contextual_transcription_intelligence.py'),
            ('IntelligentSynchronizedPatternRecognizer', 'src/agents/ai_ml/patterns/synchronized_pattern_recognition.py'),
            ('IntelligentBatchProcessor', 'src/agents/ai_ml/batch_processing/batch_processor.py'),
            ('RealTimeLearningEngine', 'src/agents/ai_ml/real_time_learning/real_time_learning_engine.py'),
            ('DurationIntelligence', 'src/agents/ai_ml/duration_intelligence/duration_intelligence.py'),
            ('PatternDatabase', 'src/agents/ai_ml/patterns/pattern_database.py'),
            ('IntelligentEffectSelector', 'src/agents/ai_ml/intelligent_effects/intelligent_effect_selector.py'),
            ('IntelligentAudioSystem', 'src/agents/ai_ml/audio_intelligence/intelligent_audio_system.py'),
            ('IntelligentVisualLearningSystem', 'src/agents/ai_ml/visual_learning/intelligent_visual_learning_system.py'),
            ('QualityPredictionEngine', 'src/agents/ai_ml/quality_prediction/quality_prediction_engine.py'),
            ('IntelligentPlatformProfiles', 'src/agents/ai_ml/platform_intelligence/intelligent_platform_profiles.py'),
            ('ViralIntelligenceEngine', 'src/agents/ai_ml/viral_intelligence/viral_intelligence_engine.py'),
            ('PerformanceOptimizationEngine', 'src/agents/ai_ml/performance_optimization/performance_optimization_engine.py')
        ]
        
        available_systems = 0
        missing_files = []
        import_failures = []
        
        for class_name, file_path in systems_to_check:
            full_path = project_root / file_path
            
            # Check if file exists
            if not full_path.exists():
                missing_files.append({'class_name': class_name, 'file_path': file_path})
                logger.warning(f"❌ Missing file: {file_path}")
                continue
            
            # Try to import the class
            try:
                module_path = file_path.replace('/', '.').replace('.py', '')
                module = __import__(module_path, fromlist=[class_name])
                system_class = getattr(module, class_name)
                
                # Try to instantiate (for basic systems)
                try:
                    if class_name == 'IntelligentPlatformProfiles':
                        # Special case - requires config
                        continue
                    
                    instance = system_class()
                    available_systems += 1
                    logger.info(f"✅ {class_name} - Available")
                    
                except Exception as e:
                    import_failures.append({
                        'class_name': class_name,
                        'file_path': file_path,
                        'error': str(e),
                        'stage': 'instantiation'
                    })
                    logger.warning(f"⚠️ {class_name} - Import OK, Instantiation Failed: {e}")
                    
            except Exception as e:
                import_failures.append({
                    'class_name': class_name,
                    'file_path': file_path,
                    'error': str(e),
                    'stage': 'import'
                })
                logger.warning(f"❌ {class_name} - Import Failed: {e}")
        
        if missing_files:
            self.issues_found.append({
                'type': 'missing_system_files',
                'description': f'{len(missing_files)} AI system files are missing',
                'missing_files': missing_files
            })
            
        if import_failures:
            self.issues_found.append({
                'type': 'system_import_failures',
                'description': f'{len(import_failures)} AI systems failed to import or instantiate',
                'import_failures': import_failures
            })
        
        logger.info(f"📊 Individual Systems Check: {available_systems}/{len(systems_to_check)} systems available")
    
    def diagnose_dependencies(self):
        """Diagnose missing dependencies that might cause system failures."""
        logger.info("🔍 Diagnosing system dependencies...")
        
        required_modules = [
            'torch', 'torchvision', 'transformers', 'opencv-python', 'numpy',
            'scipy', 'scikit-learn', 'pandas', 'librosa', 'Pillow'
        ]
        
        missing_dependencies = []
        for module in required_modules:
            try:
                __import__(module.replace('-', '_'))
                logger.info(f"✅ {module} - Available")
            except ImportError:
                missing_dependencies.append(module)
                logger.warning(f"❌ {module} - Missing")
        
        if missing_dependencies:
            self.issues_found.append({
                'type': 'missing_dependencies',
                'description': f'{len(missing_dependencies)} required dependencies are missing',
                'missing_dependencies': missing_dependencies
            })
    
    def apply_fixes(self):
        """Apply fixes for identified issues."""
        logger.info("🔧 Applying fixes for identified issues...")
        
        for issue in self.issues_found:
            if issue['type'] == 'missing_system_files':
                self._create_missing_system_files(issue['missing_files'])
            elif issue['type'] == 'system_import_failures':
                self._fix_import_failures(issue['import_failures'])
    
    def _create_missing_system_files(self, missing_files):
        """Create stub implementations for missing system files."""
        for missing_file in missing_files:
            file_path = project_root / missing_file['file_path']
            class_name = missing_file['class_name']
            
            # Create directory if it doesn't exist
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Create stub implementation
            stub_content = f'''"""
{class_name} - Stub Implementation
Generated by AI Systems Availability Diagnostic Tool
"""

import logging
from typing import Dict, Any, Optional, List
from ..core.base_model import BaseModel

logger = logging.getLogger(__name__)

class {class_name}(BaseModel):
    """Stub implementation for {class_name}."""
    
    def __init__(self):
        """Initialize {class_name}."""
        super().__init__()
        self.is_initialized = True
        logger.info(f"{class_name} initialized (stub implementation)")
    
    def process(self, data: Any) -> Dict[str, Any]:
        """Process data (stub implementation)."""
        return {{"status": "processed", "system": "{class_name}", "data": data}}
    
    def analyze_video(self, video_path: str) -> Dict[str, Any]:
        """Analyze video (stub implementation)."""
        return {{"video_path": video_path, "analysis": "stub_analysis", "system": "{class_name}"}}
    
    def predict_quality(self, data: Any) -> float:
        """Predict quality (stub implementation)."""
        return 0.85  # Default quality score
'''
            
            with open(file_path, 'w') as f:
                f.write(stub_content)
            
            logger.info(f"📝 Created stub implementation: {missing_file['file_path']}")
            self.fixes_applied.append(f"Created stub for {class_name}")
    
    def _fix_import_failures(self, import_failures):
        """Fix common import failure issues."""
        for failure in import_failures:
            if 'base_model' in failure['error'] or 'BaseModel' in failure['error']:
                # Fix BaseModel import issues
                self._fix_base_model_import(failure['file_path'])
    
    def _fix_base_model_import(self, file_path):
        """Fix BaseModel import issues in a file."""
        full_path = project_root / file_path
        
        if not full_path.exists():
            return
        
        try:
            with open(full_path, 'r') as f:
                content = f.read()
            
            # Fix common import patterns
            fixes = [
                ('from ..core.base_model import BaseModel', 'from ...core.base_model import BaseModel'),
                ('from backend.agents.ai_ml.core.base_model import BaseModel', 'from ..core.base_model import BaseModel'),
            ]
            
            for old_import, new_import in fixes:
                if old_import in content and new_import not in content:
                    content = content.replace(old_import, new_import)
                    
                    with open(full_path, 'w') as f:
                        f.write(content)
                    
                    logger.info(f"🔧 Fixed BaseModel import in: {file_path}")
                    self.fixes_applied.append(f"Fixed BaseModel import in {file_path}")
                    break
                    
        except Exception as e:
            logger.warning(f"Failed to fix imports in {file_path}: {e}")
    
    def generate_report(self) -> Dict[str, Any]:
        """Generate comprehensive diagnostic report."""
        from datetime import datetime
        return {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'orchestration_status': self.orchestration_status,
            'issues_found': len(self.issues_found),
            'issues_details': self.issues_found,
            'fixes_applied': len(self.fixes_applied),
            'fixes_details': self.fixes_applied,
            'recommendations': self._generate_recommendations()
        }
    
    def _generate_recommendations(self) -> List[str]:
        """Generate recommendations based on findings."""
        recommendations = []
        
        if any(issue['type'] == 'missing_dependencies' for issue in self.issues_found):
            recommendations.append("Install missing Python dependencies: pip install torch torchvision transformers opencv-python")
        
        if any(issue['type'] == 'missing_system_files' for issue in self.issues_found):
            recommendations.append("Missing system files created with stub implementations - replace with actual implementations")
        
        if any(issue['type'] == 'system_import_failures' for issue in self.issues_found):
            recommendations.append("Review and fix import path issues in AI system files")
        
        availability = self.orchestration_status.get('availability_percentage', 0)
        if availability < 50:
            recommendations.append("Critical: Less than 50% of AI systems are available - immediate intervention required")
        elif availability < 85:
            recommendations.append("Warning: System availability below target - investigation needed")
        
        return recommendations

def main():
    """Main diagnostic execution."""
    print("🚀 Starting AI Systems Availability Diagnostic...")
    
    diagnostic = AISystemsAvailabilityDiagnostic()
    
    # Run diagnostics
    diagnostic.diagnose_orchestration_engine()
    diagnostic.diagnose_individual_systems()
    diagnostic.diagnose_dependencies()
    
    # Apply fixes
    diagnostic.apply_fixes()
    
    # Generate report
    report = diagnostic.generate_report()
    
    # Display summary
    print("\\n" + "="*80)
    print("AI SYSTEMS AVAILABILITY DIAGNOSTIC REPORT")
    print("="*80)
    print(f"Orchestration Engine Status: {report['orchestration_status'].get('availability_percentage', 0):.1f}% availability")
    print(f"Issues Found: {report['issues_found']}")
    print(f"Fixes Applied: {report['fixes_applied']}")
    print("\\nRecommendations:")
    for rec in report['recommendations']:
        print(f"  • {rec}")
    
    # Save detailed report
    from datetime import datetime
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    report_file = project_root / "logs" / f"ai_availability_diagnostic_{timestamp}.json"
    report_file.parent.mkdir(exist_ok=True)
    
    with open(report_file, 'w') as f:
        json.dump(report, f, indent=2)
    
    print(f"\\n📄 Detailed report saved: {report_file}")
    
    return 0 if report['orchestration_status'].get('availability_percentage', 0) > 85 else 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)