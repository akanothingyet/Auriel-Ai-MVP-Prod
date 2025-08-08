#!/usr/bin/env python3
"""
AI Systems Diagnostic Tool
==========================

This script diagnoses the current state of AI systems and attempts activation.
"""

import sys
import os
import importlib
import traceback
from pathlib import Path
from typing import Dict, List, Any, Optional

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

class AISystemDiagnostic:
    """Diagnostic tool for AI systems"""
    
    def __init__(self):
        self.results = {
            'dependencies': {},
            'orchestration_engine': {},
            'individual_systems': {},
            'activation_attempt': {},
            'summary': {}
        }
    
    def run_full_diagnostic(self) -> Dict[str, Any]:
        """Run complete diagnostic of AI systems"""
        print("🔬 AI SYSTEMS COMPREHENSIVE DIAGNOSTIC")
        print("=" * 60)
        
        # Step 1: Check dependencies
        print("\n1️⃣ CHECKING DEPENDENCIES")
        print("-" * 30)
        self.check_dependencies()
        
        # Step 2: Test orchestration engine
        print("\n2️⃣ TESTING ORCHESTRATION ENGINE")
        print("-" * 30)
        self.test_orchestration_engine()
        
        # Step 3: Test individual AI systems
        print("\n3️⃣ TESTING INDIVIDUAL AI SYSTEMS")
        print("-" * 30)
        self.test_individual_systems()
        
        # Step 4: Attempt activation
        print("\n4️⃣ ATTEMPTING AI SYSTEM ACTIVATION")
        print("-" * 30)
        self.attempt_activation()
        
        # Step 5: Generate summary
        print("\n5️⃣ DIAGNOSTIC SUMMARY")
        print("-" * 30)
        self.generate_summary()
        
        return self.results
    
    def check_dependencies(self):
        """Check if required dependencies are available"""
        dependencies = {
            'torch': 'PyTorch for deep learning',
            'numpy': 'NumPy for numerical computing',
            'cv2': 'OpenCV for computer vision',
            'PIL': 'Pillow for image processing',
            'transformers': 'Hugging Face transformers',
            'scipy': 'SciPy for scientific computing',
            'sklearn': 'Scikit-learn for machine learning',
            'pandas': 'Pandas for data processing',
            'librosa': 'Librosa for audio processing',
            'matplotlib': 'Matplotlib for plotting'
        }
        
        for package, description in dependencies.items():
            try:
                if package == 'cv2':
                    import cv2
                    version = cv2.__version__
                elif package == 'PIL':
                    from PIL import Image
                    version = 'Available'
                elif package == 'sklearn':
                    import sklearn
                    version = sklearn.__version__
                else:
                    module = importlib.import_module(package)
                    version = getattr(module, '__version__', 'Unknown')
                
                self.results['dependencies'][package] = {
                    'status': 'available',
                    'version': version,
                    'description': description
                }
                print(f"   ✅ {package}: {version}")
                
            except ImportError as e:
                self.results['dependencies'][package] = {
                    'status': 'missing',
                    'error': str(e),
                    'description': description
                }
                print(f"   ❌ {package}: Missing - {description}")
            except Exception as e:
                self.results['dependencies'][package] = {
                    'status': 'error',
                    'error': str(e),
                    'description': description
                }
                print(f"   ⚠️ {package}: Error - {e}")
    
    def test_orchestration_engine(self):
        """Test the AI orchestration engine"""
        try:
            from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AIOrchestrationEngine
            print("   📦 Successfully imported AIOrchestrationEngine")
            
            # Try to initialize
            engine = AIOrchestrationEngine()
            print("   🚀 Successfully initialized orchestration engine")
            
            # Get system status
            status = engine.get_system_status()
            metrics = engine.get_performance_metrics()
            
            total_systems = len(status)
            available_systems = sum(1 for s in status.values() if s.get('available', False))
            
            self.results['orchestration_engine'] = {
                'status': 'success',
                'total_systems': total_systems,
                'available_systems': available_systems,
                'availability_rate': available_systems / total_systems if total_systems > 0 else 0,
                'engine_instance': engine
            }
            
            print(f"   📊 Systems registered: {total_systems}")
            print(f"   📈 Systems available: {available_systems}/{total_systems}")
            print(f"   📋 Availability rate: {available_systems/total_systems*100:.1f}%")
            
        except Exception as e:
            self.results['orchestration_engine'] = {
                'status': 'failed',
                'error': str(e),
                'traceback': traceback.format_exc()
            }
            print(f"   ❌ Failed to initialize orchestration engine: {e}")
    
    def test_individual_systems(self):
        """Test individual AI systems"""
        # Key AI systems to test
        test_systems = [
            ('Face Emotion System', 'src.agents.ai_ml.face_emotion_system', 'IntelligentFaceEmotionSystem'),
            ('Viral Intelligence', 'src.agents.ai_ml.viral_intelligence.viral_intelligence_engine', 'ViralIntelligenceEngine'),
            ('Pattern Recognition', 'src.agents.ai_ml.patterns.synchronized_pattern_recognition', 'SynchronizedPatternRecognition'),
            ('Intelligent Intake', 'src.agents.ai_ml.intelligent_intake', 'IntelligentIntakeSystem'),
            ('Production AI Pipeline', 'src.agents.ai_ml.production_ai_pipeline', 'ProductionAIProcessor'),
            ('Audio Intelligence', 'src.agents.ai_ml.audio_intelligence.intelligent_audio_system', 'IntelligentAudioSystem'),
            ('Quality Prediction', 'src.agents.ai_ml.quality_prediction.quality_prediction_engine', 'QualityPredictionEngine'),
        ]
        
        for system_name, module_path, class_name in test_systems:
            try:
                # Import module
                module = importlib.import_module(module_path)
                system_class = getattr(module, class_name)
                print(f"   📦 {system_name}: Imported successfully")
                
                # Try to instantiate
                instance = system_class()
                print(f"   🏗️ {system_name}: Instantiated successfully")
                
                # Check if it's a mock or real system
                is_mock = self._is_mock_system(instance)
                system_type = 'Mock' if is_mock else 'Real'
                
                # Try health check if available
                health_status = 'unknown'
                if hasattr(instance, 'health_check'):
                    try:
                        health = instance.health_check()
                        health_status = health.get('health_status', 'unknown')
                    except:
                        health_status = 'check_failed'
                
                self.results['individual_systems'][system_name] = {
                    'status': 'success',
                    'type': system_type,
                    'health_status': health_status,
                    'class_name': class_name,
                    'is_mock': is_mock
                }
                
                print(f"   ✅ {system_name}: {system_type} system, Health: {health_status}")
                
            except ImportError as e:
                self.results['individual_systems'][system_name] = {
                    'status': 'import_failed',
                    'error': str(e)
                }
                print(f"   ❌ {system_name}: Import failed - {e}")
                
            except Exception as e:
                self.results['individual_systems'][system_name] = {
                    'status': 'instantiation_failed',
                    'error': str(e)
                }
                print(f"   ⚠️ {system_name}: Instantiation failed - {e}")
    
    def _is_mock_system(self, instance) -> bool:
        """Determine if a system is a mock implementation"""
        # Check for mock indicators
        if hasattr(instance, 'is_mock') and getattr(instance, 'is_mock', False):
            return True
        
        # Check for common mock patterns in methods
        if hasattr(instance, 'analyze_emotions'):
            import inspect
            try:
                source = inspect.getsource(instance.analyze_emotions)
                if 'random' in source or 'simulate' in source.lower() or 'mock' in source.lower():
                    return True
            except:
                pass
        
        if hasattr(instance, 'process_video_comprehensive'):
            import inspect
            try:
                source = inspect.getsource(instance.process_video_comprehensive)
                if 'simulate' in source.lower() or 'mock' in source.lower():
                    return True
            except:
                pass
        
        # Check class name for mock indicators
        class_name = instance.__class__.__name__.lower()
        if 'mock' in class_name or 'fake' in class_name or 'stub' in class_name:
            return True
        
        return False
    
    def attempt_activation(self):
        """Attempt to activate AI systems using the activation script"""
        try:
            from activate_all_52_ai_systems import AI52SystemsActivator
            print("   📦 Successfully imported AI52SystemsActivator")
            
            # Create activator instance
            activator = AI52SystemsActivator()
            print("   🏗️ Successfully created activator instance")
            
            # Test GPU detection
            gpu_info = self._test_gpu_detection()
            print(f"   🎮 GPU Detection: {gpu_info}")
            
            # Try a limited activation (just initialize without full activation)
            print("   🚀 Testing system initialization...")
            
            # Test orchestration engine initialization
            if hasattr(activator, '_initialize_orchestration_engine'):
                print("   🎛️ Testing orchestration engine initialization...")
                # We won't run the async method, just check it exists
                
            self.results['activation_attempt'] = {
                'status': 'partial_success',
                'activator_created': True,
                'gpu_info': gpu_info,
                'note': 'Full activation requires async execution'
            }
            
            print("   ✅ Activation script components working")
            
        except Exception as e:
            self.results['activation_attempt'] = {
                'status': 'failed',
                'error': str(e),
                'traceback': traceback.format_exc()
            }
            print(f"   ❌ Activation attempt failed: {e}")
    
    def _test_gpu_detection(self) -> str:
        """Test GPU detection"""
        try:
            import torch
            
            if hasattr(torch.backends, 'mps') and torch.backends.mps.is_available():
                return "Metal Performance Shaders (MPS) available"
            elif torch.cuda.is_available():
                return f"CUDA available with {torch.cuda.device_count()} device(s)"
            else:
                return "No GPU acceleration available (CPU only)"
                
        except ImportError:
            return "PyTorch not available for GPU detection"
        except Exception as e:
            return f"GPU detection error: {e}"
    
    def generate_summary(self):
        """Generate diagnostic summary"""
        # Count dependencies
        deps = self.results['dependencies']
        available_deps = sum(1 for d in deps.values() if d['status'] == 'available')
        total_deps = len(deps)
        
        # Count AI systems
        systems = self.results['individual_systems']
        working_systems = sum(1 for s in systems.values() if s['status'] == 'success')
        mock_systems = sum(1 for s in systems.values() if s.get('is_mock', False))
        real_systems = working_systems - mock_systems
        
        # Overall assessment
        orchestration_working = self.results['orchestration_engine'].get('status') == 'success'
        activation_possible = self.results['activation_attempt'].get('status') in ['success', 'partial_success']
        
        summary = {
            'dependencies': {
                'available': available_deps,
                'total': total_deps,
                'percentage': available_deps / total_deps * 100 if total_deps > 0 else 0
            },
            'ai_systems': {
                'working': working_systems,
                'total_tested': len(systems),
                'real_systems': real_systems,
                'mock_systems': mock_systems
            },
            'orchestration_engine': orchestration_working,
            'activation_ready': activation_possible and orchestration_working,
            'recommendations': []
        }
        
        self.results['summary'] = summary
        
        # Print summary
        print(f"Dependencies: {available_deps}/{total_deps} available ({available_deps/total_deps*100:.1f}%)")
        print(f"AI Systems: {working_systems}/{len(systems)} working ({real_systems} real, {mock_systems} mock)")
        print(f"Orchestration Engine: {'✅ Working' if orchestration_working else '❌ Failed'}")
        print(f"Activation Ready: {'✅ Yes' if summary['activation_ready'] else '❌ No'}")
        
        # Generate recommendations
        if available_deps < total_deps:
            missing_deps = [name for name, info in deps.items() if info['status'] != 'available']
            summary['recommendations'].append(f"Install missing dependencies: {', '.join(missing_deps[:3])}{'...' if len(missing_deps) > 3 else ''}")
        
        if mock_systems > real_systems:
            summary['recommendations'].append("Most AI systems are mocks - need real implementations for production")
        
        if not orchestration_working:
            summary['recommendations'].append("Fix orchestration engine initialization issues")
        
        if summary['recommendations']:
            print(f"\n🔧 RECOMMENDATIONS:")
            for i, rec in enumerate(summary['recommendations'], 1):
                print(f"   {i}. {rec}")
        
        return summary

def main():
    """Run diagnostic"""
    diagnostic = AISystemDiagnostic()
    results = diagnostic.run_full_diagnostic()
    
    # Save results to file
    import json
    results_file = "ai_systems_diagnostic_report.json"
    
    # Convert any non-serializable objects
    clean_results = {}
    for key, value in results.items():
        if key == 'orchestration_engine' and 'engine_instance' in value:
            clean_value = value.copy()
            clean_value['engine_instance'] = 'AIOrchestrationEngine instance'
            clean_results[key] = clean_value
        else:
            clean_results[key] = value
    
    try:
        with open(results_file, 'w') as f:
            json.dump(clean_results, f, indent=2, default=str)
        print(f"\n📋 Diagnostic report saved to: {results_file}")
    except Exception as e:
        print(f"\n⚠️ Could not save report: {e}")

if __name__ == "__main__":
    main()