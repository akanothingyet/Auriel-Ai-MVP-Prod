"""
Dependency Validation System for Auriel AI
==========================================

Validates critical dependencies at startup to prevent runtime errors
and conflicts, especially the ffmpeg package conflict issue.
"""

import sys
import importlib
import subprocess
import logging
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
import pkg_resources

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """Result of a dependency validation check."""
    success: bool
    message: str
    details: Optional[str] = None
    fix_suggestion: Optional[str] = None


class DependencyValidator:
    """Validates critical system dependencies."""
    
    def __init__(self):
        self.validation_results: List[ValidationResult] = []
        self.critical_failures: List[str] = []
        
    def validate_ffmpeg_installation(self) -> ValidationResult:
        """
        Validate FFmpeg installation and prevent package conflicts.
        
        This is the most critical validation to prevent the ffmpeg/ffmpeg-python
        import conflict that causes clip generation failures.
        """
        try:
            # Check if conflicting 'ffmpeg' package is installed
            try:
                installed_packages = [pkg.project_name.lower() for pkg in pkg_resources.working_set]
                
                if 'ffmpeg' in installed_packages and 'ffmpeg-python' in installed_packages:
                    return ValidationResult(
                        success=False,
                        message="CRITICAL: Conflicting ffmpeg packages detected",
                        details="Both 'ffmpeg' and 'ffmpeg-python' packages are installed",
                        fix_suggestion="Run: pip uninstall ffmpeg && pip install ffmpeg-python>=0.2.0"
                    )
                elif 'ffmpeg' in installed_packages:
                    return ValidationResult(
                        success=False,
                        message="CRITICAL: Wrong ffmpeg package installed",
                        details="The 'ffmpeg' package is installed instead of 'ffmpeg-python'",
                        fix_suggestion="Run: pip uninstall ffmpeg && pip install ffmpeg-python>=0.2.0"
                    )
            except Exception as e:
                logger.warning(f"Could not check installed packages: {e}")
            
            # Test import of ffmpeg-python
            try:
                import ffmpeg
                
                # Verify it's the correct ffmpeg-python package by checking for expected methods
                if not hasattr(ffmpeg, 'input') or not hasattr(ffmpeg, 'output'):
                    return ValidationResult(
                        success=False,
                        message="CRITICAL: Incorrect ffmpeg package detected",
                        details="Import succeeded but missing expected ffmpeg-python methods",
                        fix_suggestion="Run: pip uninstall ffmpeg && pip install ffmpeg-python>=0.2.0"
                    )
                
                # Test basic functionality
                try:
                    # Try to create a simple input stream to test functionality
                    test_stream = ffmpeg.input("color=size=64x64:duration=0.1", f="lavfi")
                    if test_stream is None:
                        raise Exception("Failed to create test stream")
                        
                except Exception as e:
                    return ValidationResult(
                        success=False,
                        message="ffmpeg-python functional test failed",
                        details=f"Basic ffmpeg-python functionality test failed: {e}",
                        fix_suggestion="Check FFmpeg binary installation and PATH"
                    )
                
                return ValidationResult(
                    success=True,
                    message="ffmpeg-python package validated successfully"
                )
                
            except ImportError as e:
                return ValidationResult(
                    success=False,
                    message="CRITICAL: ffmpeg-python package not found",
                    details=f"Import error: {e}",
                    fix_suggestion="Run: pip install ffmpeg-python>=0.2.0"
                )
                
        except Exception as e:
            return ValidationResult(
                success=False,
                message="ffmpeg validation failed with unexpected error",
                details=str(e),
                fix_suggestion="Check system configuration and try reinstalling ffmpeg-python"
            )
    
    def validate_ffmpeg_binary(self) -> ValidationResult:
        """Validate that the FFmpeg binary is available on the system."""
        try:
            result = subprocess.run(
                ['ffmpeg', '-version'],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode == 0:
                # Extract version info
                version_line = result.stdout.split('\\n')[0]
                return ValidationResult(
                    success=True,
                    message="FFmpeg binary validated successfully",
                    details=version_line
                )
            else:
                return ValidationResult(
                    success=False,
                    message="FFmpeg binary validation failed",
                    details=result.stderr,
                    fix_suggestion="Install FFmpeg binary: https://ffmpeg.org/download.html"
                )
                
        except subprocess.TimeoutExpired:
            return ValidationResult(
                success=False,
                message="FFmpeg binary validation timed out",
                fix_suggestion="Check FFmpeg installation and system PATH"
            )
        except FileNotFoundError:
            return ValidationResult(
                success=False,
                message="FFmpeg binary not found",
                fix_suggestion="Install FFmpeg binary and add to PATH: https://ffmpeg.org/download.html"
            )
        except Exception as e:
            return ValidationResult(
                success=False,
                message="FFmpeg binary validation failed",
                details=str(e),
                fix_suggestion="Check FFmpeg installation"
            )
    
    def validate_video_processing_dependencies(self) -> List[ValidationResult]:
        """Validate all video processing related dependencies."""
        results = []
        
        # Critical dependencies for video processing
        critical_deps = [
            ('cv2', 'opencv-python', 'Computer vision operations'),
            ('numpy', 'numpy', 'Numerical operations'),
            ('PIL', 'pillow', 'Image processing')
        ]
        
        for import_name, package_name, description in critical_deps:
            try:
                importlib.import_module(import_name)
                results.append(ValidationResult(
                    success=True,
                    message=f"{description} dependency validated",
                    details=f"{package_name} imported successfully"
                ))
            except ImportError as e:
                results.append(ValidationResult(
                    success=False,
                    message=f"CRITICAL: {description} dependency missing",
                    details=str(e),
                    fix_suggestion=f"Run: pip install {package_name}"
                ))
        
        return results
    
    def validate_ai_ml_dependencies(self) -> List[ValidationResult]:
        """Validate AI/ML dependencies required for clip generation."""
        results = []
        
        # AI/ML dependencies for intelligent clip generation
        ai_deps = [
            ('torch', 'torch', 'PyTorch ML framework'),
            ('transformers', 'transformers', 'Hugging Face transformers'),
            ('whisper', 'openai-whisper', 'Audio transcription'),
            ('sklearn', 'scikit-learn', 'Machine learning utilities')
        ]
        
        for import_name, package_name, description in ai_deps:
            try:
                importlib.import_module(import_name)
                results.append(ValidationResult(
                    success=True,
                    message=f"{description} validated",
                    details=f"{package_name} available"
                ))
            except ImportError as e:
                # These are warnings, not critical failures for basic video processing
                results.append(ValidationResult(
                    success=False,
                    message=f"WARNING: {description} not available",
                    details=str(e),
                    fix_suggestion=f"For advanced AI features, install: pip install {package_name}"
                ))
        
        return results
    
    def run_full_validation(self) -> Dict[str, any]:
        """
        Run complete dependency validation suite.
        
        Returns:
            Dictionary with validation summary and detailed results
        """
        self.validation_results.clear()
        self.critical_failures.clear()
        
        logger.info("Starting Auriel AI dependency validation...")
        
        # Critical validations that will prevent system startup
        critical_validations = [
            ("FFmpeg Package", self.validate_ffmpeg_installation),
            ("FFmpeg Binary", self.validate_ffmpeg_binary),
        ]
        
        # Run critical validations
        for name, validation_func in critical_validations:
            try:
                result = validation_func()
                self.validation_results.append(result)
                
                if not result.success:
                    self.critical_failures.append(name)
                    logger.error(f"❌ {name}: {result.message}")
                    if result.details:
                        logger.error(f"   Details: {result.details}")
                    if result.fix_suggestion:
                        logger.error(f"   Fix: {result.fix_suggestion}")
                else:
                    logger.info(f"✅ {name}: {result.message}")
                    
            except Exception as e:
                error_result = ValidationResult(
                    success=False,
                    message=f"{name} validation failed with exception",
                    details=str(e)
                )
                self.validation_results.append(error_result)
                self.critical_failures.append(name)
                logger.error(f"❌ {name}: Validation exception: {e}")
        
        # Run video processing validations
        video_results = self.validate_video_processing_dependencies()
        self.validation_results.extend(video_results)
        
        for result in video_results:
            if not result.success:
                self.critical_failures.append("Video Processing Dependencies")
                logger.error(f"❌ {result.message}")
            else:
                logger.info(f"✅ {result.message}")
        
        # Run AI/ML validations (warnings only)
        ai_results = self.validate_ai_ml_dependencies()
        self.validation_results.extend(ai_results)
        
        for result in ai_results:
            if not result.success:
                logger.warning(f"⚠️ {result.message}")
            else:
                logger.info(f"✅ {result.message}")
        
        # Summary
        total_validations = len(self.validation_results)
        successful_validations = len([r for r in self.validation_results if r.success])
        critical_failures = len(self.critical_failures)
        
        summary = {
            'total_validations': total_validations,
            'successful_validations': successful_validations,
            'failed_validations': total_validations - successful_validations,
            'critical_failures': critical_failures,
            'critical_failure_names': self.critical_failures,
            'can_start': critical_failures == 0,
            'results': self.validation_results
        }
        
        if critical_failures == 0:
            logger.info(f"✅ All critical dependencies validated successfully ({successful_validations}/{total_validations} passed)")
        else:
            logger.error(f"❌ {critical_failures} critical dependency failures prevent startup")
            
        return summary
    
    def get_validation_report(self) -> str:
        """Generate a human-readable validation report."""
        if not self.validation_results:
            return "No validation results available. Run validation first."
        
        report = ["Auriel AI Dependency Validation Report", "=" * 40, ""]
        
        # Summary
        total = len(self.validation_results)
        successful = len([r for r in self.validation_results if r.success])
        failed = total - successful
        
        report.extend([
            f"Total Validations: {total}",
            f"Successful: {successful}",
            f"Failed: {failed}",
            f"Critical Failures: {len(self.critical_failures)}",
            ""
        ])
        
        # Detailed results
        for i, result in enumerate(self.validation_results, 1):
            status = "✅ PASS" if result.success else "❌ FAIL"
            report.append(f"{i}. {status}: {result.message}")
            
            if result.details:
                report.append(f"   Details: {result.details}")
            if result.fix_suggestion:
                report.append(f"   Fix: {result.fix_suggestion}")
            report.append("")
        
        return "\\n".join(report)


def validate_dependencies() -> bool:
    """
    Convenience function to run dependency validation.
    
    Returns:
        True if all critical dependencies are valid, False otherwise
    """
    validator = DependencyValidator()
    summary = validator.run_full_validation()
    return summary['can_start']


def validate_and_exit_on_failure():
    """
    Run dependency validation and exit the process if critical failures are found.
    This should be called at the start of the application.
    """
    if not validate_dependencies():
        logger.error("Critical dependency failures detected. Exiting.")
        logger.error("Fix the dependency issues above and restart the application.")
        sys.exit(1)
    
    logger.info("All critical dependencies validated. Starting application...")


if __name__ == "__main__":
    # Command-line validation
    print("Auriel AI Dependency Validator")
    print("=" * 30)
    
    validator = DependencyValidator()
    summary = validator.run_full_validation()
    
    print("\\n" + validator.get_validation_report())
    
    if summary['can_start']:
        print("✅ All critical dependencies are satisfied!")
        sys.exit(0)
    else:
        print("❌ Critical dependency failures detected!")
        print("Fix the issues above before starting Auriel AI.")
        sys.exit(1)