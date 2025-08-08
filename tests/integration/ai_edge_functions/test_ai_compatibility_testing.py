"""
AI Model Compatibility Testing System - Checkpoint 15.1.5
==========================================================

Comprehensive compatibility testing system for AI model dependencies including:
- Model dependency validation and version compatibility
- Edge Function integration compatibility testing
- Python-TypeScript interface compatibility validation
- Resource requirement compatibility checking
"""

import asyncio
import json
import logging
import time
import subprocess
import sys
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple, Union, Set
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
import requests
import importlib.util
import pkg_resources
from packaging import version
import psutil
import platform

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class CompatibilityStatus(Enum):
    """Status of compatibility test."""
    COMPATIBLE = "compatible"
    INCOMPATIBLE = "incompatible"
    WARNING = "warning"
    UNKNOWN = "unknown"


class DependencyType(Enum):
    """Types of dependencies to test."""
    PYTHON_PACKAGE = "python_package"
    SYSTEM_LIBRARY = "system_library"
    EDGE_FUNCTION = "edge_function"
    GPU_DRIVER = "gpu_driver"
    HARDWARE = "hardware"
    RUNTIME = "runtime"


class CompatibilityLevel(Enum):
    """Levels of compatibility testing."""
    BASIC = "basic"
    STANDARD = "standard"
    COMPREHENSIVE = "comprehensive"
    STRESS = "stress"


@dataclass
class DependencyRequirement:
    """Requirement for a model dependency."""
    name: str
    dependency_type: DependencyType
    version_requirement: str
    required: bool = True
    description: str = ""
    compatibility_notes: str = ""


@dataclass
class CompatibilityTestCase:
    """Individual compatibility test case."""
    test_id: str
    test_name: str
    model_id: str
    dependency: DependencyRequirement
    test_level: CompatibilityLevel
    expected_result: CompatibilityStatus
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class CompatibilityTestResult:
    """Result of compatibility test."""
    test_id: str
    model_id: str
    dependency_name: str
    dependency_type: DependencyType
    status: CompatibilityStatus
    installed_version: Optional[str] = None
    required_version: str = ""
    compatibility_score: float = 0.0
    error_message: Optional[str] = None
    warnings: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    execution_time_ms: int = 0
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ModelCompatibilityReport:
    """Comprehensive compatibility report for a model."""
    model_id: str
    model_version: str
    compatibility_level: CompatibilityLevel
    overall_status: CompatibilityStatus
    overall_score: float
    test_results: List[CompatibilityTestResult] = field(default_factory=list)
    critical_issues: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    system_info: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)


class AICompatibilityTestingSystem:
    """
    Comprehensive compatibility testing system for AI model dependencies.
    
    Features:
    - Model dependency validation and version compatibility
    - Edge Function integration compatibility testing
    - Python-TypeScript interface compatibility validation
    - Resource requirement compatibility checking
    """
    
    def __init__(self, base_path: Optional[Path] = None, edge_function_url: str = "http://localhost:54321/functions/v1"):
        """
        Initialize AI compatibility testing system.
        
        Args:
            base_path: Base path for test data and results
            edge_function_url: Base URL for Supabase Edge Functions
        """
        self.base_path = Path(base_path) if base_path else Path("tests/ai_compatibility")
        self.base_path.mkdir(parents=True, exist_ok=True)
        
        # Edge Function configuration
        self.edge_function_url = edge_function_url
        
        # System paths
        self.requirements_path = self.base_path / "requirements"
        self.results_path = self.base_path / "results"
        self.reports_path = self.base_path / "reports"
        
        # Create directories
        for path in [self.requirements_path, self.results_path, self.reports_path]:
            path.mkdir(parents=True, exist_ok=True)
        
        # System state
        self.model_requirements: Dict[str, List[DependencyRequirement]] = {}
        self.compatibility_history: Dict[str, List[CompatibilityTestResult]] = {}
        self.system_info: Dict[str, Any] = {}
        
        # Load existing data
        self._load_model_requirements()
        self._load_compatibility_history()
        self._collect_system_info()
        
        # AI models registry
        self.ai_models = self._load_ai_model_registry()
        
        # Default requirements for common models
        self._initialize_default_requirements()
    
    def _load_ai_model_registry(self) -> Dict[str, Dict[str, Any]]:
        """Load AI model registry from Edge Function."""
        try:
            response = requests.get(f"{self.edge_function_url}/ai-model-registry/list-models", timeout=10)
            if response.status_code == 200:
                data = response.json()
                return {model['model_id']: model for model in data.get('models', [])}
            else:
                logger.warning(f"Failed to load AI model registry: {response.status_code}")
                return self._get_default_model_registry()
        except Exception as e:
            logger.warning(f"Error loading AI model registry: {e}")
            return self._get_default_model_registry()
    
    def _get_default_model_registry(self) -> Dict[str, Dict[str, Any]]:
        """Get default model registry for testing."""
        return {
            'pattern_recognizer': {
                'model_id': 'pattern_recognizer',
                'model_name': 'Viral Pattern Recognition',
                'category': 'patterns',
                'capabilities': ['pattern_detection', 'viral_prediction'],
                'version': '1.0.0'
            },
            'face_emotion_engine': {
                'model_id': 'face_emotion_engine',
                'model_name': 'Face Emotion Analysis',
                'category': 'face_emotion',
                'capabilities': ['face_detection', 'emotion_recognition'],
                'version': '1.0.0'
            },
            'intelligent_audio_system': {
                'model_id': 'intelligent_audio_system',
                'model_name': 'Intelligent Audio Processing',
                'category': 'audio_intelligence',
                'capabilities': ['audio_analysis', 'quality_assessment'],
                'version': '1.0.0'
            }
        }
    
    def _load_model_requirements(self):
        """Load model requirements from files."""
        for req_file in self.requirements_path.glob("requirements_*.json"):
            try:
                with open(req_file, 'r') as f:
                    data = json.load(f)
                    for model_id, requirements_data in data.items():
                        self.model_requirements[model_id] = []
                        for req_data in requirements_data:
                            requirement = DependencyRequirement(
                                name=req_data['name'],
                                dependency_type=DependencyType(req_data['dependency_type']),
                                version_requirement=req_data['version_requirement'],
                                required=req_data.get('required', True),
                                description=req_data.get('description', ''),
                                compatibility_notes=req_data.get('compatibility_notes', '')
                            )
                            self.model_requirements[model_id].append(requirement)
            except Exception as e:
                logger.warning(f"Failed to load model requirements from {req_file}: {e}")
    
    def _save_model_requirements(self, model_id: str):
        """Save model requirements to file."""
        if model_id not in self.model_requirements:
            return
        
        req_file = self.requirements_path / f"requirements_{model_id}.json"
        try:
            data = {model_id: []}
            for requirement in self.model_requirements[model_id]:
                data[model_id].append({
                    'name': requirement.name,
                    'dependency_type': requirement.dependency_type.value,
                    'version_requirement': requirement.version_requirement,
                    'required': requirement.required,
                    'description': requirement.description,
                    'compatibility_notes': requirement.compatibility_notes
                })
            
            with open(req_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save model requirements for {model_id}: {e}")
    
    def _load_compatibility_history(self):
        """Load compatibility test history."""
        for result_file in self.results_path.glob("compatibility_*.json"):
            try:
                with open(result_file, 'r') as f:
                    data = json.load(f)
                    for model_id, results_data in data.items():
                        if model_id not in self.compatibility_history:
                            self.compatibility_history[model_id] = []
                        
                        for result_data in results_data:
                            result = CompatibilityTestResult(
                                test_id=result_data['test_id'],
                                model_id=result_data['model_id'],
                                dependency_name=result_data['dependency_name'],
                                dependency_type=DependencyType(result_data['dependency_type']),
                                status=CompatibilityStatus(result_data['status']),
                                installed_version=result_data.get('installed_version'),
                                required_version=result_data.get('required_version', ''),
                                compatibility_score=result_data.get('compatibility_score', 0.0),
                                error_message=result_data.get('error_message'),
                                warnings=result_data.get('warnings', []),
                                recommendations=result_data.get('recommendations', []),
                                execution_time_ms=result_data.get('execution_time_ms', 0),
                                timestamp=datetime.fromisoformat(result_data['timestamp']),
                                metadata=result_data.get('metadata', {})
                            )
                            self.compatibility_history[model_id].append(result)
            except Exception as e:
                logger.warning(f"Failed to load compatibility history from {result_file}: {e}")
    
    def _save_compatibility_history(self, model_id: str):
        """Save compatibility test history."""
        if model_id not in self.compatibility_history:
            return
        
        result_file = self.results_path / f"compatibility_{model_id}.json"
        try:
            data = {model_id: []}
            for result in self.compatibility_history[model_id]:
                data[model_id].append({
                    'test_id': result.test_id,
                    'model_id': result.model_id,
                    'dependency_name': result.dependency_name,
                    'dependency_type': result.dependency_type.value,
                    'status': result.status.value,
                    'installed_version': result.installed_version,
                    'required_version': result.required_version,
                    'compatibility_score': result.compatibility_score,
                    'error_message': result.error_message,
                    'warnings': result.warnings,
                    'recommendations': result.recommendations,
                    'execution_time_ms': result.execution_time_ms,
                    'timestamp': result.timestamp.isoformat(),
                    'metadata': result.metadata
                })
            
            with open(result_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save compatibility history for {model_id}: {e}")
    
    def _collect_system_info(self):
        """Collect system information for compatibility testing."""
        try:
            self.system_info = {
                'platform': platform.platform(),
                'python_version': sys.version,
                'architecture': platform.architecture(),
                'processor': platform.processor(),
                'cpu_count': psutil.cpu_count(),
                'memory_gb': round(psutil.virtual_memory().total / (1024**3), 2),
                'operating_system': platform.system(),
                'os_version': platform.version(),
                'machine_type': platform.machine(),
                'hostname': platform.node(),
                'collected_at': datetime.now().isoformat()
            }
            
            # Check for GPU availability
            try:
                import torch
                self.system_info['gpu_available'] = torch.cuda.is_available()
                if torch.cuda.is_available():
                    self.system_info['gpu_count'] = torch.cuda.device_count()
                    self.system_info['gpu_name'] = torch.cuda.get_device_name(0)
            except ImportError:
                self.system_info['gpu_available'] = False
            
        except Exception as e:
            logger.warning(f"Failed to collect system info: {e}")
            self.system_info = {'error': str(e)}
    
    def _initialize_default_requirements(self):
        """Initialize default requirements for common AI models."""
        # Pattern Recognition Model Requirements
        pattern_recognizer_reqs = [
            DependencyRequirement(
                name="torch",
                dependency_type=DependencyType.PYTHON_PACKAGE,
                version_requirement=">=1.9.0",
                required=True,
                description="PyTorch deep learning framework"
            ),
            DependencyRequirement(
                name="numpy",
                dependency_type=DependencyType.PYTHON_PACKAGE,
                version_requirement=">=1.19.0",
                required=True,
                description="Numerical computing library"
            ),
            DependencyRequirement(
                name="scikit-learn",
                dependency_type=DependencyType.PYTHON_PACKAGE,
                version_requirement=">=0.24.0",
                required=True,
                description="Machine learning library"
            ),
            DependencyRequirement(
                name="opencv-python",
                dependency_type=DependencyType.PYTHON_PACKAGE,
                version_requirement=">=4.5.0",
                required=True,
                description="Computer vision library"
            ),
            DependencyRequirement(
                name="recognize-patterns",
                dependency_type=DependencyType.EDGE_FUNCTION,
                version_requirement=">=1.0.0",
                required=True,
                description="Pattern recognition Edge Function"
            )
        ]
        
        # Face Emotion Model Requirements
        face_emotion_reqs = [
            DependencyRequirement(
                name="torch",
                dependency_type=DependencyType.PYTHON_PACKAGE,
                version_requirement=">=1.9.0",
                required=True,
                description="PyTorch deep learning framework"
            ),
            DependencyRequirement(
                name="opencv-python",
                dependency_type=DependencyType.PYTHON_PACKAGE,
                version_requirement=">=4.5.0",
                required=True,
                description="Computer vision library"
            ),
            DependencyRequirement(
                name="dlib",
                dependency_type=DependencyType.PYTHON_PACKAGE,
                version_requirement=">=19.22.0",
                required=False,
                description="Facial landmark detection"
            ),
            DependencyRequirement(
                name="moderate-content",
                dependency_type=DependencyType.EDGE_FUNCTION,
                version_requirement=">=1.0.0",
                required=True,
                description="Content moderation Edge Function"
            )
        ]
        
        # Audio Intelligence Model Requirements
        audio_intelligence_reqs = [
            DependencyRequirement(
                name="librosa",
                dependency_type=DependencyType.PYTHON_PACKAGE,
                version_requirement=">=0.8.0",
                required=True,
                description="Audio analysis library"
            ),
            DependencyRequirement(
                name="soundfile",
                dependency_type=DependencyType.PYTHON_PACKAGE,
                version_requirement=">=0.10.0",
                required=True,
                description="Audio file I/O library"
            ),
            DependencyRequirement(
                name="numpy",
                dependency_type=DependencyType.PYTHON_PACKAGE,
                version_requirement=">=1.19.0",
                required=True,
                description="Numerical computing library"
            ),
            DependencyRequirement(
                name="process-video",
                dependency_type=DependencyType.EDGE_FUNCTION,
                version_requirement=">=1.0.0",
                required=True,
                description="Video processing Edge Function"
            )
        ]
        
        # Store default requirements
        self.model_requirements['pattern_recognizer'] = pattern_recognizer_reqs
        self.model_requirements['face_emotion_engine'] = face_emotion_reqs
        self.model_requirements['intelligent_audio_system'] = audio_intelligence_reqs
        
        # Save to files
        for model_id in ['pattern_recognizer', 'face_emotion_engine', 'intelligent_audio_system']:
            self._save_model_requirements(model_id)
    
    async def run_compatibility_testing(self, model_id: str, 
                                       compatibility_level: CompatibilityLevel = CompatibilityLevel.STANDARD) -> ModelCompatibilityReport:
        """
        Run comprehensive compatibility testing for a model.
        
        Args:
            model_id: ID of the model to test
            compatibility_level: Level of testing to perform
            
        Returns:
            Comprehensive compatibility report
        """
        logger.info(f"Running {compatibility_level.value} compatibility testing for {model_id}")
        
        start_time = time.time()
        
        # Get model requirements
        if model_id not in self.model_requirements:
            logger.warning(f"No requirements defined for model {model_id}")
            return ModelCompatibilityReport(
                model_id=model_id,
                model_version=self.ai_models.get(model_id, {}).get('version', 'unknown'),
                compatibility_level=compatibility_level,
                overall_status=CompatibilityStatus.UNKNOWN,
                overall_score=0.0,
                critical_issues=[f"No requirements defined for model {model_id}"]
            )
        
        requirements = self.model_requirements[model_id]
        model_version = self.ai_models.get(model_id, {}).get('version', 'unknown')
        
        # Run compatibility tests
        test_results = []
        
        for requirement in requirements:
            logger.info(f"Testing dependency: {requirement.name} ({requirement.dependency_type.value})")
            
            result = await self._test_dependency_compatibility(
                model_id=model_id,
                requirement=requirement,
                compatibility_level=compatibility_level
            )
            
            test_results.append(result)
        
        # Analyze results
        report = self._analyze_compatibility_results(
            model_id=model_id,
            model_version=model_version,
            compatibility_level=compatibility_level,
            test_results=test_results
        )
        
        # Store results in history
        if model_id not in self.compatibility_history:
            self.compatibility_history[model_id] = []
        
        self.compatibility_history[model_id].extend(test_results)
        self._save_compatibility_history(model_id)
        
        # Save report
        await self._save_compatibility_report(report)
        
        execution_time = time.time() - start_time
        logger.info(f"Compatibility testing completed for {model_id} in {execution_time:.2f}s")
        logger.info(f"Overall status: {report.overall_status.value}, Score: {report.overall_score:.2f}")
        
        return report
    
    async def _test_dependency_compatibility(self, model_id: str, 
                                           requirement: DependencyRequirement,
                                           compatibility_level: CompatibilityLevel) -> CompatibilityTestResult:
        """Test compatibility of a specific dependency."""
        test_id = f"compat_{model_id}_{requirement.name}_{int(time.time())}"
        start_time = time.time()
        
        try:
            if requirement.dependency_type == DependencyType.PYTHON_PACKAGE:
                result = await self._test_python_package_compatibility(test_id, model_id, requirement)
            elif requirement.dependency_type == DependencyType.EDGE_FUNCTION:
                result = await self._test_edge_function_compatibility(test_id, model_id, requirement)
            elif requirement.dependency_type == DependencyType.SYSTEM_LIBRARY:
                result = await self._test_system_library_compatibility(test_id, model_id, requirement)
            elif requirement.dependency_type == DependencyType.GPU_DRIVER:
                result = await self._test_gpu_driver_compatibility(test_id, model_id, requirement)
            elif requirement.dependency_type == DependencyType.HARDWARE:
                result = await self._test_hardware_compatibility(test_id, model_id, requirement)
            else:
                result = CompatibilityTestResult(
                    test_id=test_id,
                    model_id=model_id,
                    dependency_name=requirement.name,
                    dependency_type=requirement.dependency_type,
                    status=CompatibilityStatus.UNKNOWN,
                    error_message=f"Unsupported dependency type: {requirement.dependency_type.value}"
                )
            
            result.execution_time_ms = int((time.time() - start_time) * 1000)
            return result
            
        except Exception as e:
            logger.error(f"Failed to test dependency {requirement.name}: {e}")
            return CompatibilityTestResult(
                test_id=test_id,
                model_id=model_id,
                dependency_name=requirement.name,
                dependency_type=requirement.dependency_type,
                status=CompatibilityStatus.INCOMPATIBLE,
                error_message=f"Test execution failed: {str(e)}",
                execution_time_ms=int((time.time() - start_time) * 1000)
            )
    
    async def _test_python_package_compatibility(self, test_id: str, model_id: str, 
                                               requirement: DependencyRequirement) -> CompatibilityTestResult:
        """Test Python package compatibility."""
        try:
            # Check if package is installed
            try:
                installed_version = pkg_resources.get_distribution(requirement.name).version
            except pkg_resources.DistributionNotFound:
                return CompatibilityTestResult(
                    test_id=test_id,
                    model_id=model_id,
                    dependency_name=requirement.name,
                    dependency_type=requirement.dependency_type,
                    status=CompatibilityStatus.INCOMPATIBLE,
                    required_version=requirement.version_requirement,
                    error_message=f"Package {requirement.name} is not installed",
                    recommendations=[f"Install {requirement.name} with: pip install {requirement.name}"]
                )
            
            # Check version compatibility
            req_version = requirement.version_requirement
            compatible, warnings = self._check_version_compatibility(installed_version, req_version)
            
            if compatible:
                status = CompatibilityStatus.WARNING if warnings else CompatibilityStatus.COMPATIBLE
                compatibility_score = 0.8 if warnings else 1.0
            else:
                status = CompatibilityStatus.INCOMPATIBLE
                compatibility_score = 0.0
            
            # Additional import test
            import_success = True
            import_error = None
            try:
                importlib.import_module(requirement.name.replace('-', '_'))
            except ImportError as e:
                import_success = False
                import_error = str(e)
                if status == CompatibilityStatus.COMPATIBLE:
                    status = CompatibilityStatus.WARNING
                    warnings.append(f"Package import failed: {import_error}")
            
            result = CompatibilityTestResult(
                test_id=test_id,
                model_id=model_id,
                dependency_name=requirement.name,
                dependency_type=requirement.dependency_type,
                status=status,
                installed_version=installed_version,
                required_version=req_version,
                compatibility_score=compatibility_score,
                warnings=warnings,
                metadata={
                    'import_success': import_success,
                    'import_error': import_error
                }
            )
            
            if not compatible:
                result.error_message = f"Version incompatible: installed {installed_version}, required {req_version}"
                result.recommendations = [f"Update {requirement.name} to version {req_version}"]
            
            return result
            
        except Exception as e:
            return CompatibilityTestResult(
                test_id=test_id,
                model_id=model_id,
                dependency_name=requirement.name,
                dependency_type=requirement.dependency_type,
                status=CompatibilityStatus.INCOMPATIBLE,
                error_message=f"Package compatibility test failed: {str(e)}"
            )
    
    async def _test_edge_function_compatibility(self, test_id: str, model_id: str, 
                                              requirement: DependencyRequirement) -> CompatibilityTestResult:
        """Test Edge Function compatibility."""
        try:
            # Try to call the Edge Function
            function_name = requirement.name
            test_url = f"{self.edge_function_url}/{function_name}/health"
            
            try:
                response = requests.get(test_url, timeout=5)
                if response.status_code == 200:
                    # Function is accessible
                    result_data = response.json() if response.headers.get('content-type', '').startswith('application/json') else {}
                    
                    status = CompatibilityStatus.COMPATIBLE
                    compatibility_score = 1.0
                    warnings = []
                    
                    # Check response structure
                    if not isinstance(result_data, dict):
                        warnings.append("Edge Function response format unexpected")
                        status = CompatibilityStatus.WARNING
                        compatibility_score = 0.8
                    
                elif response.status_code == 404:
                    # Function not found
                    return CompatibilityTestResult(
                        test_id=test_id,
                        model_id=model_id,
                        dependency_name=requirement.name,
                        dependency_type=requirement.dependency_type,
                        status=CompatibilityStatus.INCOMPATIBLE,
                        error_message=f"Edge Function {function_name} not found",
                        recommendations=[f"Deploy Edge Function {function_name}"]
                    )
                else:
                    # Function error
                    return CompatibilityTestResult(
                        test_id=test_id,
                        model_id=model_id,
                        dependency_name=requirement.name,
                        dependency_type=requirement.dependency_type,
                        status=CompatibilityStatus.WARNING,
                        compatibility_score=0.6,
                        error_message=f"Edge Function returned status {response.status_code}",
                        warnings=[f"Edge Function health check returned {response.status_code}"]
                    )
                
            except requests.RequestException as e:
                return CompatibilityTestResult(
                    test_id=test_id,
                    model_id=model_id,
                    dependency_name=requirement.name,
                    dependency_type=requirement.dependency_type,
                    status=CompatibilityStatus.INCOMPATIBLE,
                    error_message=f"Failed to connect to Edge Function: {str(e)}",
                    recommendations=["Check Edge Function deployment and network connectivity"]
                )
            
            # Test actual function call
            try:
                test_payload = self._generate_test_payload(model_id, function_name)
                if test_payload:
                    call_url = f"{self.edge_function_url}/{function_name}"
                    call_response = requests.post(call_url, json=test_payload, timeout=10)
                    
                    if call_response.status_code != 200:
                        warnings.append(f"Function call test returned {call_response.status_code}")
                        if status == CompatibilityStatus.COMPATIBLE:
                            status = CompatibilityStatus.WARNING
                            compatibility_score = 0.7
                
            except Exception as e:
                warnings.append(f"Function call test failed: {str(e)}")
                if status == CompatibilityStatus.COMPATIBLE:
                    status = CompatibilityStatus.WARNING
                    compatibility_score = 0.7
            
            return CompatibilityTestResult(
                test_id=test_id,
                model_id=model_id,
                dependency_name=requirement.name,
                dependency_type=requirement.dependency_type,
                status=status,
                compatibility_score=compatibility_score,
                warnings=warnings,
                metadata={
                    'function_url': test_url,
                    'response_status': response.status_code
                }
            )
            
        except Exception as e:
            return CompatibilityTestResult(
                test_id=test_id,
                model_id=model_id,
                dependency_name=requirement.name,
                dependency_type=requirement.dependency_type,
                status=CompatibilityStatus.INCOMPATIBLE,
                error_message=f"Edge Function compatibility test failed: {str(e)}"
            )
    
    async def _test_system_library_compatibility(self, test_id: str, model_id: str, 
                                               requirement: DependencyRequirement) -> CompatibilityTestResult:
        """Test system library compatibility."""
        try:
            # Check if library is available
            library_name = requirement.name
            
            # Common library check commands
            check_commands = {
                'ffmpeg': ['ffmpeg', '-version'],
                'cuda': ['nvcc', '--version'],
                'opencv': ['pkg-config', '--modversion', 'opencv4'],
                'gstreamer': ['gst-launch-1.0', '--version']
            }
            
            if library_name in check_commands:
                try:
                    result = subprocess.run(
                        check_commands[library_name],
                        capture_output=True,
                        text=True,
                        timeout=5
                    )
                    
                    if result.returncode == 0:
                        # Library is available
                        output = result.stdout.strip()
                        installed_version = self._extract_version_from_output(output)
                        
                        return CompatibilityTestResult(
                            test_id=test_id,
                            model_id=model_id,
                            dependency_name=requirement.name,
                            dependency_type=requirement.dependency_type,
                            status=CompatibilityStatus.COMPATIBLE,
                            installed_version=installed_version,
                            required_version=requirement.version_requirement,
                            compatibility_score=1.0,
                            metadata={'check_output': output}
                        )
                    else:
                        return CompatibilityTestResult(
                            test_id=test_id,
                            model_id=model_id,
                            dependency_name=requirement.name,
                            dependency_type=requirement.dependency_type,
                            status=CompatibilityStatus.INCOMPATIBLE,
                            error_message=f"Library check failed: {result.stderr}",
                            recommendations=[f"Install {library_name} system library"]
                        )
                        
                except subprocess.TimeoutExpired:
                    return CompatibilityTestResult(
                        test_id=test_id,
                        model_id=model_id,
                        dependency_name=requirement.name,
                        dependency_type=requirement.dependency_type,
                        status=CompatibilityStatus.WARNING,
                        compatibility_score=0.5,
                        error_message="Library check timed out"
                    )
                except FileNotFoundError:
                    return CompatibilityTestResult(
                        test_id=test_id,
                        model_id=model_id,
                        dependency_name=requirement.name,
                        dependency_type=requirement.dependency_type,
                        status=CompatibilityStatus.INCOMPATIBLE,
                        error_message=f"Library {library_name} not found",
                        recommendations=[f"Install {library_name} system library"]
                    )
            else:
                # Unknown library - assume compatible with warning
                return CompatibilityTestResult(
                    test_id=test_id,
                    model_id=model_id,
                    dependency_name=requirement.name,
                    dependency_type=requirement.dependency_type,
                    status=CompatibilityStatus.WARNING,
                    compatibility_score=0.7,
                    warnings=[f"Cannot verify system library {library_name}"]
                )
                
        except Exception as e:
            return CompatibilityTestResult(
                test_id=test_id,
                model_id=model_id,
                dependency_name=requirement.name,
                dependency_type=requirement.dependency_type,
                status=CompatibilityStatus.INCOMPATIBLE,
                error_message=f"System library test failed: {str(e)}"
            )
    
    async def _test_gpu_driver_compatibility(self, test_id: str, model_id: str, 
                                           requirement: DependencyRequirement) -> CompatibilityTestResult:
        """Test GPU driver compatibility."""
        try:
            # Check if GPU is available
            gpu_available = self.system_info.get('gpu_available', False)
            
            if not gpu_available:
                return CompatibilityTestResult(
                    test_id=test_id,
                    model_id=model_id,
                    dependency_name=requirement.name,
                    dependency_type=requirement.dependency_type,
                    status=CompatibilityStatus.INCOMPATIBLE if requirement.required else CompatibilityStatus.WARNING,
                    error_message="No GPU detected",
                    recommendations=["Install CUDA-compatible GPU"] if requirement.required else ["GPU acceleration not available"]
                )
            
            # Try to get CUDA version
            try:
                import torch
                if torch.cuda.is_available():
                    cuda_version = torch.version.cuda
                    gpu_name = self.system_info.get('gpu_name', 'Unknown GPU')
                    
                    return CompatibilityTestResult(
                        test_id=test_id,
                        model_id=model_id,
                        dependency_name=requirement.name,
                        dependency_type=requirement.dependency_type,
                        status=CompatibilityStatus.COMPATIBLE,
                        installed_version=cuda_version,
                        required_version=requirement.version_requirement,
                        compatibility_score=1.0,
                        metadata={
                            'gpu_name': gpu_name,
                            'gpu_count': self.system_info.get('gpu_count', 0)
                        }
                    )
                else:
                    return CompatibilityTestResult(
                        test_id=test_id,
                        model_id=model_id,
                        dependency_name=requirement.name,
                        dependency_type=requirement.dependency_type,
                        status=CompatibilityStatus.WARNING,
                        compatibility_score=0.5,
                        error_message="CUDA not available through PyTorch"
                    )
                    
            except ImportError:
                return CompatibilityTestResult(
                    test_id=test_id,
                    model_id=model_id,
                    dependency_name=requirement.name,
                    dependency_type=requirement.dependency_type,
                    status=CompatibilityStatus.WARNING,
                    compatibility_score=0.3,
                    error_message="PyTorch not available for GPU testing"
                )
                
        except Exception as e:
            return CompatibilityTestResult(
                test_id=test_id,
                model_id=model_id,
                dependency_name=requirement.name,
                dependency_type=requirement.dependency_type,
                status=CompatibilityStatus.INCOMPATIBLE,
                error_message=f"GPU compatibility test failed: {str(e)}"
            )
    
    async def _test_hardware_compatibility(self, test_id: str, model_id: str, 
                                         requirement: DependencyRequirement) -> CompatibilityTestResult:
        """Test hardware compatibility."""
        try:
            # Parse hardware requirement
            req_name = requirement.name.lower()
            
            if 'memory' in req_name or 'ram' in req_name:
                # Memory requirement
                required_gb = float(requirement.version_requirement.replace('>=', '').replace('GB', '').strip())
                available_gb = self.system_info.get('memory_gb', 0)
                
                if available_gb >= required_gb:
                    return CompatibilityTestResult(
                        test_id=test_id,
                        model_id=model_id,
                        dependency_name=requirement.name,
                        dependency_type=requirement.dependency_type,
                        status=CompatibilityStatus.COMPATIBLE,
                        installed_version=f"{available_gb}GB",
                        required_version=requirement.version_requirement,
                        compatibility_score=1.0,
                        metadata={'available_memory_gb': available_gb}
                    )
                else:
                    return CompatibilityTestResult(
                        test_id=test_id,
                        model_id=model_id,
                        dependency_name=requirement.name,
                        dependency_type=requirement.dependency_type,
                        status=CompatibilityStatus.INCOMPATIBLE,
                        installed_version=f"{available_gb}GB",
                        required_version=requirement.version_requirement,
                        error_message=f"Insufficient memory: {available_gb}GB available, {required_gb}GB required",
                        recommendations=[f"Upgrade system memory to at least {required_gb}GB"]
                    )
            
            elif 'cpu' in req_name:
                # CPU requirement
                cpu_count = self.system_info.get('cpu_count', 0)
                required_cores = int(requirement.version_requirement.replace('>=', '').replace('cores', '').strip())
                
                if cpu_count >= required_cores:
                    return CompatibilityTestResult(
                        test_id=test_id,
                        model_id=model_id,
                        dependency_name=requirement.name,
                        dependency_type=requirement.dependency_type,
                        status=CompatibilityStatus.COMPATIBLE,
                        installed_version=f"{cpu_count} cores",
                        required_version=requirement.version_requirement,
                        compatibility_score=1.0,
                        metadata={'cpu_count': cpu_count}
                    )
                else:
                    return CompatibilityTestResult(
                        test_id=test_id,
                        model_id=model_id,
                        dependency_name=requirement.name,
                        dependency_type=requirement.dependency_type,
                        status=CompatibilityStatus.WARNING,
                        installed_version=f"{cpu_count} cores",
                        required_version=requirement.version_requirement,
                        compatibility_score=0.6,
                        warnings=[f"CPU cores below recommendation: {cpu_count} available, {required_cores} recommended"]
                    )
            
            else:
                # Unknown hardware requirement
                return CompatibilityTestResult(
                    test_id=test_id,
                    model_id=model_id,
                    dependency_name=requirement.name,
                    dependency_type=requirement.dependency_type,
                    status=CompatibilityStatus.WARNING,
                    compatibility_score=0.7,
                    warnings=[f"Cannot verify hardware requirement: {requirement.name}"]
                )
                
        except Exception as e:
            return CompatibilityTestResult(
                test_id=test_id,
                model_id=model_id,
                dependency_name=requirement.name,
                dependency_type=requirement.dependency_type,
                status=CompatibilityStatus.INCOMPATIBLE,
                error_message=f"Hardware compatibility test failed: {str(e)}"
            )
    
    def _check_version_compatibility(self, installed_version: str, 
                                   required_version: str) -> Tuple[bool, List[str]]:
        """Check if installed version meets requirements."""
        warnings = []
        
        try:
            # Parse version requirement
            if required_version.startswith('>='):
                min_version = required_version[2:].strip()
                compatible = version.parse(installed_version) >= version.parse(min_version)
            elif required_version.startswith('<='):
                max_version = required_version[2:].strip()
                compatible = version.parse(installed_version) <= version.parse(max_version)
            elif required_version.startswith('=='):
                exact_version = required_version[2:].strip()
                compatible = version.parse(installed_version) == version.parse(exact_version)
            elif required_version.startswith('>'):
                min_version = required_version[1:].strip()
                compatible = version.parse(installed_version) > version.parse(min_version)
            elif required_version.startswith('<'):
                max_version = required_version[1:].strip()
                compatible = version.parse(installed_version) < version.parse(max_version)
            else:
                # Assume exact match
                compatible = version.parse(installed_version) == version.parse(required_version)
            
            # Check for potential issues
            if compatible:
                # Check if version is much newer (might have breaking changes)
                if required_version.startswith('>='):
                    min_version = required_version[2:].strip()
                    if version.parse(installed_version) > version.parse(min_version):
                        major_diff = version.parse(installed_version).major - version.parse(min_version).major
                        if major_diff > 0:
                            warnings.append(f"Installed version much newer than minimum requirement")
            
            return compatible, warnings
            
        except Exception as e:
            logger.warning(f"Failed to parse version requirement: {e}")
            return True, [f"Could not verify version compatibility: {str(e)}"]
    
    def _extract_version_from_output(self, output: str) -> str:
        """Extract version number from command output."""
        import re
        
        # Common version patterns
        patterns = [
            r'version\s+(\d+\.\d+\.\d+)',
            r'v(\d+\.\d+\.\d+)',
            r'(\d+\.\d+\.\d+)',
            r'Version\s+(\d+\.\d+)',
            r'(\d+\.\d+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, output, re.IGNORECASE)
            if match:
                return match.group(1)
        
        return "unknown"
    
    def _generate_test_payload(self, model_id: str, function_name: str) -> Optional[Dict[str, Any]]:
        """Generate test payload for Edge Function."""
        if function_name == 'recognize-patterns':
            return {
                'video_features': [0.1] * 128,
                'audio_features': [0.1] * 64,
                'metadata': {'duration': 30}
            }
        elif function_name == 'moderate-content':
            return {
                'video_frame': [[0.1] * 224] * 224,
                'content_type': 'video'
            }
        elif function_name == 'process-video':
            return {
                'video_data': 'test_video_data',
                'processing_options': {'audio_analysis': True}
            }
        elif function_name == 'predict-viral-score':
            return {
                'content_features': [0.1] * 100,
                'platform': 'tiktok'
            }
        else:
            return {'test_data': 'compatibility_test'}
    
    def _analyze_compatibility_results(self, model_id: str, model_version: str,
                                     compatibility_level: CompatibilityLevel,
                                     test_results: List[CompatibilityTestResult]) -> ModelCompatibilityReport:
        """Analyze compatibility test results and generate report."""
        if not test_results:
            return ModelCompatibilityReport(
                model_id=model_id,
                model_version=model_version,
                compatibility_level=compatibility_level,
                overall_status=CompatibilityStatus.UNKNOWN,
                overall_score=0.0,
                critical_issues=["No compatibility tests performed"]
            )
        
        # Calculate overall metrics
        total_tests = len(test_results)
        compatible_tests = len([r for r in test_results if r.status == CompatibilityStatus.COMPATIBLE])
        incompatible_tests = len([r for r in test_results if r.status == CompatibilityStatus.INCOMPATIBLE])
        warning_tests = len([r for r in test_results if r.status == CompatibilityStatus.WARNING])
        
        # Calculate overall score
        total_score = sum(r.compatibility_score for r in test_results)
        overall_score = total_score / total_tests if total_tests > 0 else 0.0
        
        # Determine overall status
        if incompatible_tests > 0:
            # Check if incompatible tests are for required dependencies
            critical_failures = [r for r in test_results 
                               if r.status == CompatibilityStatus.INCOMPATIBLE and 
                               any(req.required and req.name == r.dependency_name 
                                   for req in self.model_requirements.get(model_id, []))]
            
            if critical_failures:
                overall_status = CompatibilityStatus.INCOMPATIBLE
            else:
                overall_status = CompatibilityStatus.WARNING
        elif warning_tests > 0:
            overall_status = CompatibilityStatus.WARNING
        else:
            overall_status = CompatibilityStatus.COMPATIBLE
        
        # Collect issues and recommendations
        critical_issues = []
        warnings = []
        recommendations = []
        
        for result in test_results:
            if result.status == CompatibilityStatus.INCOMPATIBLE:
                if result.error_message:
                    critical_issues.append(f"{result.dependency_name}: {result.error_message}")
                recommendations.extend(result.recommendations)
            elif result.status == CompatibilityStatus.WARNING:
                warnings.extend(result.warnings)
                if result.error_message:
                    warnings.append(f"{result.dependency_name}: {result.error_message}")
        
        # Remove duplicates
        critical_issues = list(set(critical_issues))
        warnings = list(set(warnings))
        recommendations = list(set(recommendations))
        
        return ModelCompatibilityReport(
            model_id=model_id,
            model_version=model_version,
            compatibility_level=compatibility_level,
            overall_status=overall_status,
            overall_score=overall_score,
            test_results=test_results,
            critical_issues=critical_issues,
            warnings=warnings,
            recommendations=recommendations,
            system_info=self.system_info
        )
    
    async def _save_compatibility_report(self, report: ModelCompatibilityReport):
        """Save compatibility report to file."""
        report_file = self.reports_path / f"compatibility_report_{report.model_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        try:
            report_data = {
                'model_id': report.model_id,
                'model_version': report.model_version,
                'compatibility_level': report.compatibility_level.value,
                'overall_status': report.overall_status.value,
                'overall_score': report.overall_score,
                'critical_issues': report.critical_issues,
                'warnings': report.warnings,
                'recommendations': report.recommendations,
                'system_info': report.system_info,
                'timestamp': report.timestamp.isoformat(),
                'test_results': [
                    {
                        'test_id': r.test_id,
                        'dependency_name': r.dependency_name,
                        'dependency_type': r.dependency_type.value,
                        'status': r.status.value,
                        'installed_version': r.installed_version,
                        'required_version': r.required_version,
                        'compatibility_score': r.compatibility_score,
                        'error_message': r.error_message,
                        'warnings': r.warnings,
                        'recommendations': r.recommendations,
                        'execution_time_ms': r.execution_time_ms,
                        'metadata': r.metadata
                    }
                    for r in report.test_results
                ]
            }
            
            with open(report_file, 'w') as f:
                json.dump(report_data, f, indent=2)
                
        except Exception as e:
            logger.error(f"Failed to save compatibility report: {e}")
    
    def get_compatibility_history(self, model_id: str, days: int = 30) -> List[Dict[str, Any]]:
        """Get compatibility test history for a model."""
        if model_id not in self.compatibility_history:
            return []
        
        cutoff_date = datetime.now() - timedelta(days=days)
        recent_tests = [
            {
                'test_id': r.test_id,
                'dependency_name': r.dependency_name,
                'status': r.status.value,
                'compatibility_score': r.compatibility_score,
                'timestamp': r.timestamp.isoformat()
            }
            for r in self.compatibility_history[model_id]
            if r.timestamp >= cutoff_date
        ]
        
        return recent_tests
    
    def get_system_compatibility_status(self) -> Dict[str, Any]:
        """Get overall system compatibility status."""
        return {
            'system_info': self.system_info,
            'models_with_requirements': len(self.model_requirements),
            'total_compatibility_tests': sum(len(tests) for tests in self.compatibility_history.values()),
            'models_tracked': list(self.model_requirements.keys()),
            'compatibility_testing_available': True
        }


# Test Cases and Usage Examples

async def test_ai_compatibility_testing_system():
    """Test the AI compatibility testing system."""
    system = AICompatibilityTestingSystem()
    
    model_id = "pattern_recognizer"
    
    try:
        # Run compatibility testing
        print("Running compatibility testing...")
        report = await system.run_compatibility_testing(
            model_id=model_id,
            compatibility_level=CompatibilityLevel.STANDARD
        )
        
        print(f"Compatibility report for {model_id}:")
        print(f"  Overall Status: {report.overall_status.value}")
        print(f"  Overall Score: {report.overall_score:.2f}")
        print(f"  Tests Performed: {len(report.test_results)}")
        
        if report.critical_issues:
            print(f"  Critical Issues: {len(report.critical_issues)}")
            for issue in report.critical_issues[:3]:
                print(f"    - {issue}")
        
        if report.warnings:
            print(f"  Warnings: {len(report.warnings)}")
            for warning in report.warnings[:3]:
                print(f"    - {warning}")
        
        # Get system status
        system_status = system.get_system_compatibility_status()
        print(f"System compatibility status: {system_status}")
        
        return True
        
    except Exception as e:
        print(f"Test failed: {e}")
        return False


if __name__ == "__main__":
    # Run basic tests
    asyncio.run(test_ai_compatibility_testing_system())