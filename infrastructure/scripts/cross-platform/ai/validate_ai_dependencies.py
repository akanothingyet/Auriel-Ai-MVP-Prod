#!/usr/bin/env python3
"""
Auriel AI Dependency Validation Script
Validates all dependencies required for 52 AI systems
"""

import sys
import json
import importlib
import subprocess
from datetime import datetime
from typing import Dict, List, Tuple, Optional
import pkg_resources
import platform

class AIDepedencyValidator:
    """Validates dependencies for all 52 AI systems"""
    
    def __init__(self):
        self.results = {
            "timestamp": datetime.now().isoformat(),
            "platform": platform.platform(),
            "python_version": sys.version,
            "core_dependencies": {},
            "ai_system_dependencies": {},
            "missing_packages": [],
            "version_mismatches": [],
            "recommendations": []
        }
        
        # Core dependencies required by multiple AI systems
        self.core_dependencies = {
            # Deep Learning Frameworks
            "torch": ">=2.0.0",
            "torchvision": ">=0.15.0",
            "torchaudio": ">=2.0.0",
            "transformers": ">=4.30.0",
            "tensorflow": ">=2.10.0",
            
            # Computer Vision
            "opencv-python": ">=4.8.0",
            "pillow": ">=10.0.0",
            "scikit-image": ">=0.21.0",
            "albumentations": ">=1.3.0",
            
            # Face Detection/Recognition
            "dlib": ">=19.24.0",
            "face-recognition": ">=1.3.0",
            "insightface": ">=0.7.0",
            "deepface": ">=0.0.79",
            "mediapipe": ">=0.10.0",
            
            # Object Detection
            "ultralytics": ">=8.0.0",
            "yolov5": ">=7.0.0",
            "supervision": ">=0.16.0",
            
            # Audio Processing
            "librosa": ">=0.10.0",
            "soundfile": ">=0.12.0",
            "pydub": ">=0.25.0",
            "demucs": ">=4.0.0",
            "parselmouth": ">=0.4.0",
            "pyaudio": ">=0.2.11",
            "webrtcvad": ">=2.0.10",
            
            # NLP/Text Processing
            "spacy": ">=3.6.0",
            "nltk": ">=3.8.0",
            "textblob": ">=0.17.0",
            "pytesseract": ">=0.3.10",
            "easyocr": ">=1.7.0",
            
            # ML/Data Science
            "scikit-learn": ">=1.3.0",
            "pandas": ">=2.0.0",
            "numpy": ">=1.24.0",
            "scipy": ">=1.10.0",
            "xgboost": ">=1.7.0",
            "lightgbm": ">=3.3.0",
            "prophet": ">=1.1.0",
            
            # Video Processing
            "moviepy": ">=1.0.3",
            "ffmpeg-python": ">=0.2.0",
            "imageio": ">=2.31.0",
            "imageio-ffmpeg": ">=0.4.8",
            "scenedetect[opencv]": ">=0.6.0",
            
            # Other AI/ML
            "sentence-transformers": ">=2.2.2",
            "faiss-cpu": ">=1.7.4",
            "onnx": ">=1.14.0",
            "onnxruntime": ">=1.16.0",
            "timm": ">=0.9.0",
            "kornia": ">=0.7.0"
        }
        
        # AI system specific dependencies
        self.ai_system_dependencies = {
            "intake": ["torch", "transformers", "opencv-python"],
            "clip_selection": ["torch", "opencv-python", "scikit-learn"],
            "face_emotion": ["dlib", "face-recognition", "deepface", "mediapipe"],
            "transcription": ["transformers", "torch", "soundfile"],
            "pattern_recognition": ["torch", "opencv-python", "scikit-learn"],
            "batch_processing": ["torch", "numpy", "pandas"],
            "real_time_learning": ["torch", "scikit-learn", "numpy"],
            "duration_intelligence": ["pandas", "numpy", "scikit-learn"],
            "pattern_database": ["faiss-cpu", "numpy", "torch"],
            "intelligent_effects": ["opencv-python", "pillow", "numpy"],
            "audio_intelligence": ["librosa", "soundfile", "torch"],
            "visual_learning": ["torch", "torchvision", "opencv-python"],
            "quality_prediction": ["torch", "scikit-learn", "xgboost"],
            "platform_intelligence": ["pandas", "scikit-learn", "prophet"],
            "viral_intelligence": ["torch", "transformers", "pandas"],
            "performance_optimization": ["torch", "numpy", "scipy"],
            "scene_detection": ["scenedetect", "opencv-python", "torch"],
            "object_detection": ["ultralytics", "yolov5", "opencv-python"],
            "object_tracking": ["supervision", "opencv-python", "torch"],
            "action_recognition": ["torch", "torchvision", "opencv-python"],
            "scene_classifier": ["torch", "torchvision", "timm"],
            "ocr_engine": ["pytesseract", "easyocr", "opencv-python"],
            "language_detector": ["spacy", "nltk", "textblob"],
            "caption_generation": ["transformers", "torch", "pillow"],
            "hashtag_intelligence": ["transformers", "nltk", "pandas"],
            "script_generation": ["transformers", "torch", "nltk"],
            "transcription_service": ["transformers", "torch", "soundfile"],
            "thumbnail_intelligence": ["opencv-python", "pillow", "torch"],
            "color_grading": ["opencv-python", "pillow", "numpy"],
            "visual_style_matcher": ["torch", "torchvision", "scikit-learn"],
            "quality_optimizer": ["opencv-python", "pillow", "scikit-image"],
            "aesthetic_scorer": ["torch", "torchvision", "pillow"],
            "filter_effectiveness": ["opencv-python", "scikit-learn", "pandas"],
            "composition_effectiveness": ["opencv-python", "torch", "pillow"],
            "auto_visual_adjuster": ["opencv-python", "pillow", "numpy"],
            "trend_forecasting": ["prophet", "pandas", "scikit-learn"],
            "real_time_trend_detector": ["pandas", "numpy", "scikit-learn"],
            "cross_platform_analyzer": ["pandas", "scikit-learn", "xgboost"],
            "market_trend_analyzer": ["prophet", "pandas", "lightgbm"],
            "clip_performance_analytics": ["pandas", "scikit-learn", "numpy"],
            "advanced_recommendation": ["faiss-cpu", "torch", "scikit-learn"],
            "multi_armed_bandit": ["numpy", "scipy", "scikit-learn"],
            "vmaf_integration": ["opencv-python", "numpy", "subprocess"],
            "perceptual_quality": ["torch", "opencv-python", "scikit-image"],
            "compression_optimization": ["opencv-python", "ffmpeg-python", "numpy"],
            "artifact_detection": ["opencv-python", "torch", "scikit-image"],
            "psnr_analysis": ["opencv-python", "numpy", "scikit-image"],
            "audio_source_separation": ["demucs", "torch", "soundfile"],
            "loop_detection": ["librosa", "numpy", "scipy"],
            "multi_modal_understanding": ["transformers", "torch", "opencv-python"],
            "edge_deployment": ["onnx", "onnxruntime", "torch"],
            "brand_consistency": ["opencv-python", "scikit-learn", "torch"]
        }
    
    def check_package(self, package_name: str, required_version: Optional[str] = None) -> Dict:
        """Check if a package is installed and meets version requirements"""
        result = {
            "package": package_name,
            "installed": False,
            "version": None,
            "required_version": required_version,
            "meets_requirement": False,
            "import_error": None
        }
        
        try:
            # Try to import the package
            module = importlib.import_module(package_name.replace("-", "_"))
            result["installed"] = True
            
            # Get version
            try:
                if hasattr(module, "__version__"):
                    result["version"] = module.__version__
                else:
                    # Try using pkg_resources
                    result["version"] = pkg_resources.get_distribution(package_name).version
            except:
                result["version"] = "unknown"
            
            # Check version requirement
            if required_version and result["version"] != "unknown":
                try:
                    from packaging import version
                    installed_ver = version.parse(result["version"])
                    
                    # Parse requirement (e.g., ">=2.0.0")
                    op = required_version[:2] if required_version[:2] in [">=", "<=", "=="] else "=="
                    req_ver = version.parse(required_version.replace(op, ""))
                    
                    if op == ">=":
                        result["meets_requirement"] = installed_ver >= req_ver
                    elif op == "<=":
                        result["meets_requirement"] = installed_ver <= req_ver
                    else:
                        result["meets_requirement"] = installed_ver == req_ver
                except:
                    result["meets_requirement"] = True  # Assume OK if can't parse
            else:
                result["meets_requirement"] = True
                
        except ImportError as e:
            result["import_error"] = str(e)
            self.results["missing_packages"].append(package_name)
        except Exception as e:
            result["import_error"] = f"Unexpected error: {str(e)}"
            
        return result
    
    def check_system_binaries(self) -> Dict[str, bool]:
        """Check for required system binaries"""
        binaries = {
            "ffmpeg": "ffmpeg -version",
            "tesseract": "tesseract --version",
            "cmake": "cmake --version"
        }
        
        results = {}
        for binary, command in binaries.items():
            try:
                subprocess.run(command.split(), capture_output=True, check=True)
                results[binary] = True
            except:
                results[binary] = False
                self.results["recommendations"].append(f"Install {binary} system binary")
                
        return results
    
    def validate_all_dependencies(self):
        """Validate all dependencies for 52 AI systems"""
        print("🔍 Validating AI System Dependencies...")
        print("=" * 60)
        
        # Check core dependencies
        print("\n📦 Checking Core Dependencies...")
        for package, version in self.core_dependencies.items():
            result = self.check_package(package, version)
            self.results["core_dependencies"][package] = result
            
            if result["installed"]:
                if result["meets_requirement"]:
                    print(f"✅ {package} {result['version']} (required {version})")
                else:
                    print(f"⚠️  {package} {result['version']} (required {version}) - VERSION MISMATCH")
                    self.results["version_mismatches"].append({
                        "package": package,
                        "installed": result["version"],
                        "required": version
                    })
            else:
                print(f"❌ {package} - NOT INSTALLED (required {version})")
        
        # Check system binaries
        print("\n🔧 Checking System Binaries...")
        binaries = self.check_system_binaries()
        self.results["system_binaries"] = binaries
        for binary, installed in binaries.items():
            if installed:
                print(f"✅ {binary}")
            else:
                print(f"❌ {binary} - NOT FOUND")
        
        # Check AI system specific dependencies
        print("\n🤖 Checking AI System Specific Dependencies...")
        systems_with_issues = []
        for system, deps in self.ai_system_dependencies.items():
            missing_deps = []
            for dep in deps:
                if dep in self.results["core_dependencies"]:
                    if not self.results["core_dependencies"][dep]["installed"]:
                        missing_deps.append(dep)
                else:
                    # Check if not already validated
                    result = self.check_package(dep)
                    if not result["installed"]:
                        missing_deps.append(dep)
            
            self.results["ai_system_dependencies"][system] = {
                "required": deps,
                "missing": missing_deps,
                "ready": len(missing_deps) == 0
            }
            
            if missing_deps:
                systems_with_issues.append(system)
                print(f"❌ {system}: Missing {', '.join(missing_deps)}")
            else:
                print(f"✅ {system}: All dependencies satisfied")
        
        # Generate recommendations
        self.generate_recommendations(systems_with_issues)
        
        # Save results
        self.save_results()
        
        # Print summary
        self.print_summary(systems_with_issues)
    
    def generate_recommendations(self, systems_with_issues: List[str]):
        """Generate installation recommendations"""
        if self.results["missing_packages"]:
            # Group packages by installation method
            pip_packages = []
            special_packages = {
                "dlib": "pip install cmake && pip install dlib",
                "demucs": "pip install demucs",
                "parselmouth": "pip install praat-parselmouth",
                "detectron2": "pip install 'git+https://github.com/facebookresearch/detectron2.git'",
                "mmaction2": "pip install mmcv-full && pip install git+https://github.com/open-mmlab/mmaction2.git"
            }
            
            for package in set(self.results["missing_packages"]):
                if package in special_packages:
                    self.results["recommendations"].append(f"Install {package}: {special_packages[package]}")
                else:
                    pip_packages.append(package)
            
            if pip_packages:
                self.results["recommendations"].append(f"Run: pip install {' '.join(pip_packages)}")
        
        # GPU recommendations
        if "torch" in self.results["core_dependencies"] and self.results["core_dependencies"]["torch"]["installed"]:
            try:
                import torch
                if not torch.cuda.is_available():
                    self.results["recommendations"].append(
                        "Consider installing CUDA-enabled PyTorch for better performance: "
                        "pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118"
                    )
            except:
                pass
    
    def save_results(self):
        """Save validation results to file"""
        output_file = "ai_dependency_validation_report.json"
        with open(output_file, "w") as f:
            json.dump(self.results, f, indent=2)
        print(f"\n📄 Detailed report saved to: {output_file}")
    
    def print_summary(self, systems_with_issues: List[str]):
        """Print validation summary"""
        total_systems = len(self.ai_system_dependencies)
        ready_systems = total_systems - len(systems_with_issues)
        
        print("\n" + "=" * 60)
        print("📊 AI SYSTEMS DEPENDENCY VALIDATION SUMMARY")
        print("=" * 60)
        print(f"Total AI Systems: {total_systems}")
        print(f"Ready Systems: {ready_systems}")
        print(f"Systems with Issues: {len(systems_with_issues)}")
        print(f"Missing Packages: {len(set(self.results['missing_packages']))}")
        print(f"Version Mismatches: {len(self.results['version_mismatches'])}")
        
        if systems_with_issues:
            print(f"\n⚠️  AI Systems requiring dependency fixes: {len(systems_with_issues)}")
            for system in systems_with_issues[:10]:  # Show first 10
                print(f"  - {system}")
            if len(systems_with_issues) > 10:
                print(f"  ... and {len(systems_with_issues) - 10} more")
        
        if self.results["recommendations"]:
            print("\n💡 Recommendations:")
            for rec in self.results["recommendations"][:5]:  # Show first 5
                print(f"  • {rec}")
            if len(self.results["recommendations"]) > 5:
                print(f"  ... and {len(self.results['recommendations']) - 5} more (see report)")
        
        print("\n" + "=" * 60)
        if ready_systems == total_systems:
            print("🎉 All AI systems have their dependencies satisfied!")
        else:
            print(f"⚠️  {len(systems_with_issues)} AI systems need dependency fixes")
            print("   Run the recommended pip install commands to activate them")
        print("=" * 60)


def main():
    """Main execution function"""
    validator = AIDepedencyValidator()
    validator.validate_all_dependencies()


if __name__ == "__main__":
    main()