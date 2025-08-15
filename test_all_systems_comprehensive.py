#!/usr/bin/env python3
"""
Comprehensive AI Systems Validation Test
========================================

Tests all 52 AI systems to determine:
1. Which systems load successfully
2. Which have real AI implementations vs mock/placeholder
3. Which can actually process video/audio data
4. Which contribute meaningful results for viral short creation
"""

import os
import sys
import asyncio
import logging
import time
import json
from pathlib import Path
from typing import Dict, List, Any, Optional

# Add project paths
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "src"))
sys.path.insert(0, str(project_root / "src" / "backend"))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class SystemStatus:
    FULLY_WORKING = "✅ Fully Working"
    PARTIALLY_WORKING = "⚠️ Partially Working" 
    NOT_WORKING = "❌ Not Working"
    MOCK_ONLY = "🔄 Mock/Placeholder Only"
    LOAD_FAILED = "💥 Load Failed"

class SystemValidator:
    def __init__(self):
        self.results = {}
        self.test_video_path = None
        self.critical_systems = [
            '01', '02', '13', '23', '24', '30', '32', '33', '39'
        ]
        
    def find_test_video(self) -> Optional[str]:
        """Find a test video file for processing"""
        test_paths = [
            "test_video.mp4",
            "sample.mp4", 
            "demo.mp4",
            str(project_root / "test_video.mp4"),
            str(project_root / "assets" / "test.mp4")
        ]
        
        for path in test_paths:
            if os.path.exists(path):
                return path
        
        # Create a minimal test video if none found
        return self.create_minimal_test_video()
    
    def create_minimal_test_video(self) -> str:
        """Create a minimal test video for testing"""
        try:
            import cv2
            import numpy as np
            
            test_path = str(project_root / "minimal_test.mp4")
            
            # Create a simple 5-second test video
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(test_path, fourcc, 30.0, (640, 480))
            
            for frame_num in range(150):  # 5 seconds at 30fps
                # Create a simple colored frame
                frame = np.zeros((480, 640, 3), dtype=np.uint8)
                color = (frame_num % 255, (frame_num * 2) % 255, (frame_num * 3) % 255)
                cv2.rectangle(frame, (100, 100), (540, 380), color, -1)
                out.write(frame)
            
            out.release()
            logger.info(f"Created minimal test video: {test_path}")
            return test_path
            
        except Exception as e:
            logger.warning(f"Could not create test video: {e}")
            return None

    async def test_system_loading(self, system_id: str) -> Dict[str, Any]:
        """Test if a system can be loaded"""
        result = {
            'system_id': system_id,
            'load_success': False,
            'load_error': None,
            'instance': None,
            'load_time': 0.0
        }
        
        start_time = time.time()
        
        try:
            # Try to import the system
            module_path = f"src.backend.systems.system_{system_id.zfill(2)}_*"
            
            # Find the actual system directory
            systems_dir = project_root / "src" / "backend" / "systems"
            system_dirs = list(systems_dir.glob(f"system_{system_id.zfill(2)}_*"))
            
            if not system_dirs:
                result['load_error'] = f"System directory not found for {system_id}"
                return result
            
            system_dir = system_dirs[0]
            main_engine_path = system_dir / "main_engine.py"
            
            if not main_engine_path.exists():
                result['load_error'] = f"main_engine.py not found in {system_dir}"
                return result
            
            # Add to Python path and import
            sys.path.insert(0, str(system_dir))
            
            try:
                import importlib.util
                spec = importlib.util.spec_from_file_location(
                    f"system_{system_id}_engine", 
                    main_engine_path
                )
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                
                # Find the engine class
                engine_class = None
                for attr_name in dir(module):
                    attr = getattr(module, attr_name)
                    if (isinstance(attr, type) and 
                        attr_name.endswith('Engine') and 
                        attr_name != 'BaseAIEngine'):
                        engine_class = attr
                        break
                
                if engine_class:
                    instance = engine_class()
                    result['instance'] = instance
                    result['load_success'] = True
                else:
                    result['load_error'] = "No engine class found"
                    
            except Exception as import_error:
                result['load_error'] = f"Import failed: {str(import_error)}"
            
        except Exception as e:
            result['load_error'] = f"System loading failed: {str(e)}"
        
        result['load_time'] = time.time() - start_time
        return result

    async def test_system_functionality(self, system_id: str, instance: Any) -> Dict[str, Any]:
        """Test the actual functionality of a loaded system"""
        result = {
            'has_real_ai': False,
            'can_process_video': False,
            'processing_success': False,
            'is_mock': False,
            'functionality_score': 0,
            'test_results': {},
            'error': None
        }
        
        try:
            # Check for mock/placeholder indicators
            if hasattr(instance, 'model') and isinstance(instance.model, dict):
                if instance.model.get('type') == 'placeholder':
                    result['is_mock'] = True
                    result['functionality_score'] = 1
                    return result
            
            # Test if it has a process method
            if hasattr(instance, 'process') or hasattr(instance, 'process_video'):
                result['can_process_video'] = True
                result['functionality_score'] += 2
                
                # Try to process test video if available
                if self.test_video_path:
                    try:
                        if hasattr(instance, 'process_video'):
                            test_result = instance.process_video(self.test_video_path)
                        elif hasattr(instance, 'process'):
                            test_result = await instance.process(self.test_video_path)
                        else:
                            test_result = None
                        
                        if test_result and isinstance(test_result, dict):
                            result['processing_success'] = True
                            result['test_results'] = test_result
                            result['functionality_score'] += 3
                            
                            # Check if results look real (not just mock data)
                            if self.analyze_result_quality(test_result):
                                result['has_real_ai'] = True
                                result['functionality_score'] += 5
                            
                    except Exception as process_error:
                        result['error'] = f"Processing failed: {str(process_error)}"
            
            # Check for AI model indicators
            if hasattr(instance, 'model') and instance.model is not None:
                if not isinstance(instance.model, dict) or instance.model.get('type') != 'placeholder':
                    result['has_real_ai'] = True
                    result['functionality_score'] += 3
            
            # Check for ML libraries usage
            ai_indicators = ['tensorflow', 'torch', 'sklearn', 'librosa', 'cv2', 'transformers']
            for indicator in ai_indicators:
                if indicator in str(type(instance)) or hasattr(instance, indicator):
                    result['functionality_score'] += 1
                    
        except Exception as e:
            result['error'] = f"Functionality test failed: {str(e)}"
        
        return result

    def analyze_result_quality(self, result: Dict[str, Any]) -> bool:
        """Analyze if processing results look real vs mock"""
        mock_indicators = [
            'mock', 'placeholder', 'demo', 'test_data', 'dummy',
            'not_implemented', 'coming_soon', 'todo'
        ]
        
        result_str = json.dumps(result, default=str).lower()
        
        # Check for mock indicators
        for indicator in mock_indicators:
            if indicator in result_str:
                return False
        
        # Check for meaningful data structures
        meaningful_indicators = [
            'confidence', 'score', 'features', 'analysis', 
            'detection', 'classification', 'prediction'
        ]
        
        meaningful_count = 0
        for indicator in meaningful_indicators:
            if indicator in result_str:
                meaningful_count += 1
        
        # Check for actual numerical results
        has_numbers = any(
            isinstance(v, (int, float)) and v != 0 
            for v in self.extract_numeric_values(result)
        )
        
        return meaningful_count >= 2 and has_numbers

    def extract_numeric_values(self, data: Any) -> List[float]:
        """Extract numeric values from nested data structure"""
        numbers = []
        
        if isinstance(data, (int, float)):
            numbers.append(float(data))
        elif isinstance(data, dict):
            for value in data.values():
                numbers.extend(self.extract_numeric_values(value))
        elif isinstance(data, list):
            for item in data:
                numbers.extend(self.extract_numeric_values(item))
        
        return numbers

    def categorize_system(self, load_result: Dict, func_result: Dict) -> str:
        """Categorize system based on test results"""
        if not load_result['load_success']:
            return SystemStatus.LOAD_FAILED
        
        if func_result['is_mock']:
            return SystemStatus.MOCK_ONLY
        
        score = func_result['functionality_score']
        
        if score >= 8 and func_result['has_real_ai'] and func_result['processing_success']:
            return SystemStatus.FULLY_WORKING
        elif score >= 4 and func_result['can_process_video']:
            return SystemStatus.PARTIALLY_WORKING
        else:
            return SystemStatus.NOT_WORKING

    async def test_all_systems(self) -> Dict[str, Dict]:
        """Test all 52 AI systems"""
        logger.info("Starting comprehensive AI systems validation...")
        
        # Find test video
        self.test_video_path = self.find_test_video()
        if self.test_video_path:
            logger.info(f"Using test video: {self.test_video_path}")
        else:
            logger.warning("No test video available - processing tests will be limited")
        
        results = {}
        
        # Test each system
        for system_num in range(1, 53):  # 52 systems
            system_id = str(system_num).zfill(2)
            logger.info(f"Testing System {system_id}...")
            
            # Test loading
            load_result = await self.test_system_loading(system_id)
            
            # Test functionality if loaded successfully
            func_result = {}
            if load_result['load_success']:
                func_result = await self.test_system_functionality(
                    system_id, load_result['instance']
                )
            
            # Categorize system
            status = self.categorize_system(load_result, func_result)
            
            results[system_id] = {
                'system_id': system_id,
                'status': status,
                'load_result': load_result,
                'functionality_result': func_result,
                'is_critical': system_id in self.critical_systems
            }
            
            logger.info(f"System {system_id}: {status}")
        
        return results

    def generate_report(self, results: Dict[str, Dict]) -> str:
        """Generate comprehensive report"""
        report = []
        report.append("# Auriel AI - 52 Systems Functionality Report")
        report.append("=" * 50)
        report.append("")
        
        # Summary statistics
        status_counts = {}
        critical_working = 0
        critical_total = 0
        
        for result in results.values():
            status = result['status']
            status_counts[status] = status_counts.get(status, 0) + 1
            
            if result['is_critical']:
                critical_total += 1
                if status == SystemStatus.FULLY_WORKING:
                    critical_working += 1
        
        report.append("## Summary")
        report.append(f"Total Systems Tested: {len(results)}")
        report.append("")
        
        for status, count in status_counts.items():
            percentage = (count / len(results)) * 100
            report.append(f"{status}: {count} systems ({percentage:.1f}%)")
        
        report.append("")
        report.append(f"Critical Systems Working: {critical_working}/{critical_total}")
        report.append("")
        
        # Detailed breakdown by category
        categories = {
            SystemStatus.FULLY_WORKING: [],
            SystemStatus.PARTIALLY_WORKING: [],
            SystemStatus.MOCK_ONLY: [],
            SystemStatus.NOT_WORKING: [],
            SystemStatus.LOAD_FAILED: []
        }
        
        for system_id, result in results.items():
            categories[result['status']].append((system_id, result))
        
        # Generate detailed sections
        for status, systems in categories.items():
            if systems:
                report.append(f"## {status} ({len(systems)} systems)")
                report.append("")
                
                for system_id, result in systems:
                    critical_marker = " 🔥 CRITICAL" if result['is_critical'] else ""
                    report.append(f"### System {system_id}{critical_marker}")
                    
                    load_result = result['load_result']
                    func_result = result['functionality_result']
                    
                    if load_result['load_success']:
                        if func_result:
                            score = func_result['functionality_score']
                            report.append(f"- Functionality Score: {score}/10")
                            report.append(f"- Has Real AI: {func_result['has_real_ai']}")
                            report.append(f"- Can Process Video: {func_result['can_process_video']}")
                            report.append(f"- Processing Success: {func_result['processing_success']}")
                            
                            if func_result.get('error'):
                                report.append(f"- Error: {func_result['error']}")
                    else:
                        report.append(f"- Load Error: {load_result['load_error']}")
                    
                    report.append("")
        
        # Critical path analysis
        report.append("## Critical Path Analysis for Viral Short Creation")
        report.append("")
        
        critical_systems_info = {
            '01': 'Scene Detection - Essential for identifying key moments',
            '02': 'Object Detection - Identifies subjects and objects',
            '13': 'Audio Analysis - Critical for music and speech analysis',
            '23': 'Viral Prediction - Core intelligence for viral potential',
            '24': 'Trend Analysis - Market intelligence',
            '30': 'Duration Intelligence - Optimal length recommendations',
            '32': 'Multimodal CLIP - Content understanding',
            '33': 'Caption Hook - Engagement optimization',
            '39': 'Video Processing - Core video manipulation'
        }
        
        working_critical = []
        broken_critical = []
        
        for system_id, description in critical_systems_info.items():
            result = results.get(system_id, {})
            status = result.get('status', 'Unknown')
            
            if status == SystemStatus.FULLY_WORKING:
                working_critical.append(f"✅ System {system_id}: {description}")
            else:
                broken_critical.append(f"❌ System {system_id}: {description} - Status: {status}")
        
        if working_critical:
            report.append("### Working Critical Systems")
            report.extend(working_critical)
            report.append("")
        
        if broken_critical:
            report.append("### Broken Critical Systems")
            report.extend(broken_critical)
            report.append("")
        
        # Recommendations
        report.append("## Recommendations")
        report.append("")
        
        fully_working_count = len(categories[SystemStatus.FULLY_WORKING])
        total_systems = len(results)
        
        if fully_working_count < total_systems * 0.3:
            report.append("🚨 **CRITICAL**: Less than 30% of systems are fully functional")
            report.append("- Focus on fixing core systems first")
            report.append("- Implement proper AI models for mock systems")
        elif critical_working < critical_total:
            report.append("⚠️ **WARNING**: Critical systems are not fully operational")
            report.append("- Viral short creation pipeline is compromised")
            report.append("- Prioritize fixing critical path systems")
        else:
            report.append("✅ **GOOD**: Core functionality appears operational")
            report.append("- Focus on enhancing partially working systems")
            report.append("- Improve AI model accuracy and performance")
        
        return "\n".join(report)

async def main():
    """Main test execution"""
    validator = SystemValidator()
    
    try:
        results = await validator.test_all_systems()
        report = validator.generate_report(results)
        
        # Save report
        report_path = project_root / "AI_SYSTEMS_FUNCTIONALITY_REPORT.md"
        with open(report_path, 'w') as f:
            f.write(report)
        
        print(report)
        print(f"\nDetailed report saved to: {report_path}")
        
        # Save raw results as JSON
        json_path = project_root / "ai_systems_test_results.json"
        with open(json_path, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        
        print(f"Raw test results saved to: {json_path}")
        
    except Exception as e:
        logger.error(f"Test execution failed: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(main())