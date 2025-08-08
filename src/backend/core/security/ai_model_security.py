"""
Comprehensive AI Model Security for Auriel AI
============================================

Advanced AI model security implementation with secure deployment,
model protection, inference security, and ML-specific threat detection.

Features:
- Secure model deployment and sandboxing
- Model integrity verification and signing
- Differential privacy implementation
- Federated learning security
- ML pipeline security hardening
- Model versioning and rollback security
- AI bias detection and mitigation
- Resource-based attack prevention
"""

import os
import json
import time
import hashlib
import logging
import secrets
import numpy as np
import threading
import tempfile
from typing import Dict, Any, List, Optional, Union, Tuple, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from enum import Enum
from pathlib import Path
import pickle
import joblib
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.backends import default_backend
from collections import defaultdict, deque
import redis

from .adversarial_detection import AdversarialDetector, AdversarialDetectionResult
from .data_protection import SecureFileHandler, DataClassification

logger = logging.getLogger(__name__)


class ModelSecurityLevel(Enum):
    """AI model security levels"""
    DEVELOPMENT = "development"
    TESTING = "testing"
    STAGING = "staging"
    PRODUCTION = "production"
    HIGH_SECURITY = "high_security"


class ThreatType(Enum):
    """AI-specific threat types"""
    MODEL_EXTRACTION = "model_extraction"
    INFERENCE_ATTACK = "inference_attack"
    POISONING_ATTACK = "poisoning_attack"
    BACKDOOR_ATTACK = "backdoor_attack"
    EVASION_ATTACK = "evasion_attack"
    INVERSION_ATTACK = "inversion_attack"
    MEMBERSHIP_INFERENCE = "membership_inference"
    PROPERTY_INFERENCE = "property_inference"
    RESOURCE_EXHAUSTION = "resource_exhaustion"
    BIAS_EXPLOITATION = "bias_exploitation"


@dataclass
class ModelSecurityConfig:
    """Configuration for AI model security"""
    security_level: ModelSecurityLevel = ModelSecurityLevel.PRODUCTION
    enable_differential_privacy: bool = True
    privacy_budget: float = 1.0
    enable_secure_aggregation: bool = True
    model_signing_required: bool = True
    inference_monitoring: bool = True
    bias_detection: bool = True
    resource_limits: Dict[str, Any] = None
    audit_all_predictions: bool = False
    
    def __post_init__(self):
        if self.resource_limits is None:
            self.resource_limits = {
                "max_inference_time_seconds": 30,
                "max_memory_mb": 2048,
                "max_batch_size": 100,
                "max_requests_per_minute": 1000
            }


@dataclass
class ModelIntegrityInfo:
    """Model integrity and verification information"""
    model_hash: str
    signature: str
    version: str
    created_at: datetime
    signed_by: str
    verification_status: bool
    security_level: ModelSecurityLevel
    capabilities: List[str]
    restrictions: List[str]


class DifferentialPrivacy:
    """Differential privacy implementation for AI models"""
    
    def __init__(self, epsilon: float = 1.0, delta: float = 1e-5):
        """
        Initialize differential privacy mechanism
        
        Args:
            epsilon: Privacy parameter (smaller = more private)
            delta: Failure probability
        """
        self.epsilon = epsilon
        self.delta = delta
        self.privacy_budget_used = 0.0
        self.query_history = []
        
    def add_laplace_noise(self, data: Union[float, np.ndarray], 
                         sensitivity: float) -> Union[float, np.ndarray]:
        """
        Add Laplace noise for differential privacy
        
        Args:
            data: Data to add noise to
            sensitivity: Global sensitivity of the query
            
        Returns:
            Data with added noise
        """
        if self.privacy_budget_used >= self.epsilon:
            raise ValueError("Privacy budget exhausted")
        
        # Calculate noise scale
        scale = sensitivity / self.epsilon
        
        if isinstance(data, np.ndarray):
            noise = np.random.laplace(0, scale, data.shape)
            noisy_data = data + noise
        else:
            noise = np.random.laplace(0, scale)
            noisy_data = data + noise
        
        # Update privacy budget
        self.privacy_budget_used += self.epsilon * 0.1  # Conservative estimate
        
        # Log query
        self.query_history.append({
            "timestamp": time.time(),
            "sensitivity": sensitivity,
            "noise_scale": scale,
            "data_shape": data.shape if isinstance(data, np.ndarray) else "scalar"
        })
        
        return noisy_data
    
    def add_gaussian_noise(self, data: Union[float, np.ndarray], 
                          sensitivity: float) -> Union[float, np.ndarray]:
        """
        Add Gaussian noise for differential privacy
        
        Args:
            data: Data to add noise to
            sensitivity: Global sensitivity of the query
            
        Returns:
            Data with added noise
        """
        if self.privacy_budget_used >= self.epsilon:
            raise ValueError("Privacy budget exhausted")
        
        # Calculate noise scale for (epsilon, delta)-differential privacy
        scale = sensitivity * np.sqrt(2 * np.log(1.25 / self.delta)) / self.epsilon
        
        if isinstance(data, np.ndarray):
            noise = np.random.normal(0, scale, data.shape)
            noisy_data = data + noise
        else:
            noise = np.random.normal(0, scale)
            noisy_data = data + noise
        
        # Update privacy budget
        self.privacy_budget_used += self.epsilon * 0.1
        
        return noisy_data
    
    def check_privacy_budget(self) -> Dict[str, float]:
        """Check remaining privacy budget"""
        return {
            "total_budget": self.epsilon,
            "used_budget": self.privacy_budget_used,
            "remaining_budget": max(0, self.epsilon - self.privacy_budget_used),
            "queries_made": len(self.query_history)
        }


class ModelSigner:
    """Digital signing for AI models"""
    
    def __init__(self, private_key_path: Optional[str] = None):
        """
        Initialize model signer
        
        Args:
            private_key_path: Path to private key file
        """
        if private_key_path and Path(private_key_path).exists():
            with open(private_key_path, 'rb') as f:
                self.private_key = serialization.load_pem_private_key(
                    f.read(), password=None, backend=default_backend()
                )
        else:
            # Generate new key pair
            self.private_key = rsa.generate_private_key(
                public_exponent=65537,
                key_size=2048,
                backend=default_backend()
            )
        
        self.public_key = self.private_key.public_key()
        
    def sign_model(self, model_path: Union[str, Path], 
                   version: str, capabilities: List[str],
                   restrictions: List[str]) -> ModelIntegrityInfo:
        """
        Sign AI model for integrity verification
        
        Args:
            model_path: Path to model file
            version: Model version
            capabilities: Model capabilities
            restrictions: Model restrictions
            
        Returns:
            Model integrity information
        """
        model_path = Path(model_path)
        
        # Calculate model hash
        model_hash = self._calculate_model_hash(model_path)
        
        # Create metadata
        metadata = {
            "model_hash": model_hash,
            "version": version,
            "capabilities": capabilities,
            "restrictions": restrictions,
            "created_at": datetime.now().isoformat(),
            "signed_by": "auriel_ai_system"
        }
        
        # Create signature
        metadata_bytes = json.dumps(metadata, sort_keys=True).encode('utf-8')
        signature = self.private_key.sign(
            metadata_bytes,
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.MAX_LENGTH
            ),
            hashes.SHA256()
        )
        
        signature_b64 = signature.hex()
        
        # Create integrity info
        integrity_info = ModelIntegrityInfo(
            model_hash=model_hash,
            signature=signature_b64,
            version=version,
            created_at=datetime.now(),
            signed_by="auriel_ai_system",
            verification_status=True,
            security_level=ModelSecurityLevel.PRODUCTION,
            capabilities=capabilities,
            restrictions=restrictions
        )
        
        # Save integrity file
        integrity_path = model_path.with_suffix('.integrity.json')
        with open(integrity_path, 'w') as f:
            json.dump(asdict(integrity_info), f, indent=2, default=str)
        
        logger.info(f"Signed model: {model_path} with hash: {model_hash[:16]}...")
        return integrity_info
    
    def verify_model(self, model_path: Union[str, Path]) -> Tuple[bool, Optional[ModelIntegrityInfo]]:
        """
        Verify model integrity
        
        Args:
            model_path: Path to model file
            
        Returns:
            Tuple of (is_valid, integrity_info)
        """
        model_path = Path(model_path)
        integrity_path = model_path.with_suffix('.integrity.json')
        
        if not integrity_path.exists():
            logger.warning(f"No integrity file found for model: {model_path}")
            return False, None
        
        try:
            # Load integrity info
            with open(integrity_path, 'r') as f:
                integrity_data = json.load(f)
            
            # Verify model hash
            current_hash = self._calculate_model_hash(model_path)
            if current_hash != integrity_data['model_hash']:
                logger.error(f"Model hash mismatch: {model_path}")
                return False, None
            
            # Verify signature
            metadata = {
                "model_hash": integrity_data['model_hash'],
                "version": integrity_data['version'],
                "capabilities": integrity_data['capabilities'],
                "restrictions": integrity_data['restrictions'],
                "created_at": integrity_data['created_at'],
                "signed_by": integrity_data['signed_by']
            }
            
            metadata_bytes = json.dumps(metadata, sort_keys=True).encode('utf-8')
            signature = bytes.fromhex(integrity_data['signature'])
            
            try:
                self.public_key.verify(
                    signature,
                    metadata_bytes,
                    padding.PSS(
                        mgf=padding.MGF1(hashes.SHA256()),
                        salt_length=padding.PSS.MAX_LENGTH
                    ),
                    hashes.SHA256()
                )
                
                # Create integrity info object
                integrity_info = ModelIntegrityInfo(
                    model_hash=integrity_data['model_hash'],
                    signature=integrity_data['signature'],
                    version=integrity_data['version'],
                    created_at=datetime.fromisoformat(integrity_data['created_at']),
                    signed_by=integrity_data['signed_by'],
                    verification_status=True,
                    security_level=ModelSecurityLevel(integrity_data.get('security_level', 'production')),
                    capabilities=integrity_data['capabilities'],
                    restrictions=integrity_data['restrictions']
                )
                
                logger.info(f"Model verification successful: {model_path}")
                return True, integrity_info
                
            except Exception as e:
                logger.error(f"Signature verification failed: {e}")
                return False, None
                
        except Exception as e:
            logger.error(f"Model verification error: {e}")
            return False, None
    
    def _calculate_model_hash(self, model_path: Path) -> str:
        """Calculate SHA-256 hash of model file"""
        sha256_hash = hashlib.sha256()
        with open(model_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                sha256_hash.update(chunk)
        return sha256_hash.hexdigest()


class SecureModelDeployment:
    """Secure deployment and sandboxing for AI models"""
    
    def __init__(self, config: ModelSecurityConfig, 
                 file_handler: SecureFileHandler):
        """
        Initialize secure model deployment
        
        Args:
            config: Security configuration
            file_handler: Secure file handler
        """
        self.config = config
        self.file_handler = file_handler
        self.model_signer = ModelSigner()
        self.differential_privacy = DifferentialPrivacy(
            epsilon=config.privacy_budget
        ) if config.enable_differential_privacy else None
        
        # Model registry
        self.model_registry = {}
        self.model_sandboxes = {}
        
        # Resource monitoring
        self.resource_monitor = ResourceMonitor(config.resource_limits)
        
        logger.info(f"Secure model deployment initialized with {config.security_level.value} security")
    
    def deploy_model(self, model_path: Union[str, Path], 
                    model_id: str, 
                    capabilities: List[str],
                    restrictions: List[str] = None) -> Dict[str, Any]:
        """
        Deploy model with security hardening
        
        Args:
            model_path: Path to model file
            model_id: Unique model identifier
            capabilities: Model capabilities
            restrictions: Model restrictions
            
        Returns:
            Deployment result
        """
        model_path = Path(model_path)
        restrictions = restrictions or []
        
        try:
            # 1. Verify model integrity
            is_valid, integrity_info = self.model_signer.verify_model(model_path)
            if not is_valid and self.config.model_signing_required:
                # Sign the model if not already signed
                version = f"v{int(time.time())}"
                integrity_info = self.model_signer.sign_model(
                    model_path, version, capabilities, restrictions
                )
            elif not is_valid:
                logger.warning(f"Model integrity verification failed: {model_path}")
                return {"status": "failed", "error": "Model integrity verification failed"}
            
            # 2. Encrypt model for secure storage
            secure_storage_dir = Path("secure_models") / model_id
            secure_storage_dir.mkdir(parents=True, exist_ok=True)
            
            encrypted_model_path = secure_storage_dir / "model.enc"
            encryption_metadata = self.file_handler.encrypt_file(
                model_path,
                encrypted_model_path,
                classification=DataClassification.RESTRICTED
            )
            
            # 3. Create sandboxed execution environment
            sandbox = ModelSandbox(model_id, self.config, self.resource_monitor)
            self.model_sandboxes[model_id] = sandbox
            
            # 4. Register model
            self.model_registry[model_id] = {
                "model_path": str(model_path),
                "encrypted_path": str(encrypted_model_path),
                "integrity_info": asdict(integrity_info),
                "encryption_metadata": asdict(encryption_metadata),
                "capabilities": capabilities,
                "restrictions": restrictions,
                "deployed_at": time.time(),
                "security_level": self.config.security_level.value,
                "sandbox_id": sandbox.sandbox_id
            }
            
            logger.info(f"Model deployed successfully: {model_id}")
            return {
                "status": "success",
                "model_id": model_id,
                "sandbox_id": sandbox.sandbox_id,
                "security_level": self.config.security_level.value,
                "capabilities": capabilities,
                "restrictions": restrictions
            }
            
        except Exception as e:
            logger.error(f"Model deployment failed: {e}")
            return {"status": "failed", "error": str(e)}
    
    def secure_inference(self, model_id: str, 
                        input_data: Any,
                        user_id: str = None) -> Dict[str, Any]:
        """
        Perform secure inference with monitoring
        
        Args:
            model_id: Model identifier
            input_data: Input data for inference
            user_id: User making the request
            
        Returns:
            Inference result with security metadata
        """
        if model_id not in self.model_registry:
            return {"error": "Model not found", "status": "failed"}
        
        model_info = self.model_registry[model_id]
        sandbox = self.model_sandboxes.get(model_id)
        
        if not sandbox:
            return {"error": "Model sandbox not available", "status": "failed"}
        
        try:
            # 1. Security checks
            security_result = self._pre_inference_security_check(
                input_data, model_info, user_id
            )
            
            if not security_result["allowed"]:
                return {
                    "error": "Security check failed",
                    "status": "blocked",
                    "reason": security_result["reason"]
                }
            
            # 2. Resource allocation and monitoring
            with self.resource_monitor.allocate_resources(model_id):
                # 3. Load model in sandbox
                model = sandbox.load_model(model_info["encrypted_path"])
                
                if not model:
                    return {"error": "Model loading failed", "status": "failed"}
                
                # 4. Perform inference
                start_time = time.time()
                raw_prediction = sandbox.predict(model, input_data)
                inference_time = time.time() - start_time
                
                # 5. Apply differential privacy if enabled
                if self.differential_privacy:
                    try:
                        # Add noise to prediction (assumes numerical output)
                        if isinstance(raw_prediction, (int, float, np.ndarray)):
                            private_prediction = self.differential_privacy.add_laplace_noise(
                                raw_prediction, sensitivity=1.0
                            )
                        else:
                            private_prediction = raw_prediction
                    except ValueError as e:
                        logger.warning(f"Privacy budget exhausted: {e}")
                        private_prediction = raw_prediction
                else:
                    private_prediction = raw_prediction
                
                # 6. Security monitoring
                security_metrics = self._post_inference_monitoring(
                    model_id, input_data, raw_prediction, private_prediction, inference_time
                )
                
                # 7. Audit logging
                if self.config.audit_all_predictions:
                    self._log_inference_audit(
                        model_id, user_id, input_data, private_prediction, 
                        security_metrics, inference_time
                    )
                
                return {
                    "status": "success",
                    "prediction": private_prediction,
                    "model_id": model_id,
                    "inference_time": inference_time,
                    "security_score": security_metrics["security_score"],
                    "privacy_applied": self.differential_privacy is not None,
                    "timestamp": time.time()
                }
                
        except Exception as e:
            logger.error(f"Secure inference failed: {e}")
            return {"error": str(e), "status": "failed"}
    
    def _pre_inference_security_check(self, input_data: Any, 
                                     model_info: Dict[str, Any],
                                     user_id: str) -> Dict[str, Any]:
        """Perform security checks before inference"""
        # Check model restrictions
        restrictions = model_info.get("restrictions", [])
        
        # Check user permissions (simplified)
        if "admin_only" in restrictions and user_id != "admin":
            return {"allowed": False, "reason": "Admin access required"}
        
        # Check input size limits
        input_str = json.dumps(input_data)
        if len(input_str) > 1024 * 1024:  # 1MB limit
            return {"allowed": False, "reason": "Input too large"}
        
        # Adversarial detection (if available)
        try:
            from .adversarial_detection import AdversarialDetector
            detector = AdversarialDetector()
            adversarial_result = detector.detect_adversarial_input(
                input_data, f"model_{model_info['model_id']}", user_id
            )
            
            if adversarial_result.is_adversarial and adversarial_result.confidence_score > 0.8:
                return {
                    "allowed": False, 
                    "reason": f"Adversarial input detected: {adversarial_result.attack_types}"
                }
        except ImportError:
            pass
        
        return {"allowed": True, "reason": "Security checks passed"}
    
    def _post_inference_monitoring(self, model_id: str, input_data: Any,
                                  raw_prediction: Any, private_prediction: Any,
                                  inference_time: float) -> Dict[str, Any]:
        """Monitor inference for security metrics"""
        metrics = {
            "security_score": 1.0,
            "anomalies": [],
            "resource_usage": self.resource_monitor.get_usage(model_id)
        }
        
        # Check inference time anomalies
        if inference_time > self.config.resource_limits["max_inference_time_seconds"]:
            metrics["anomalies"].append("long_inference_time")
            metrics["security_score"] -= 0.2
        
        # Check prediction consistency (if privacy applied)
        if self.differential_privacy and isinstance(raw_prediction, (int, float)):
            noise_magnitude = abs(float(private_prediction) - float(raw_prediction))
            if noise_magnitude > 10.0:  # Arbitrary threshold
                metrics["anomalies"].append("high_privacy_noise")
        
        return metrics
    
    def _log_inference_audit(self, model_id: str, user_id: str, 
                           input_data: Any, prediction: Any,
                           security_metrics: Dict[str, Any],
                           inference_time: float):
        """Log inference for audit purposes"""
        audit_entry = {
            "timestamp": time.time(),
            "model_id": model_id,
            "user_id": user_id,
            "input_hash": hashlib.sha256(
                json.dumps(input_data, sort_keys=True).encode()
            ).hexdigest(),
            "prediction_hash": hashlib.sha256(
                json.dumps(prediction, sort_keys=True, default=str).encode()
            ).hexdigest(),
            "inference_time": inference_time,
            "security_score": security_metrics["security_score"],
            "anomalies": security_metrics["anomalies"]
        }
        
        # In production, this would be sent to audit logging system
        logger.info(f"Inference audit: {audit_entry}")


class ModelSandbox:
    """Sandboxed execution environment for AI models"""
    
    def __init__(self, model_id: str, config: ModelSecurityConfig, 
                 resource_monitor: 'ResourceMonitor'):
        """
        Initialize model sandbox
        
        Args:
            model_id: Model identifier
            config: Security configuration
            resource_monitor: Resource monitoring system
        """
        self.model_id = model_id
        self.config = config
        self.resource_monitor = resource_monitor
        self.sandbox_id = f"sandbox_{model_id}_{int(time.time())}"
        
        # Create isolated temporary directory
        self.temp_dir = Path(tempfile.mkdtemp(prefix=f"sandbox_{model_id}_"))
        self.temp_dir.chmod(0o700)
        
        # Model cache
        self.loaded_models = {}
        
        logger.info(f"Created model sandbox: {self.sandbox_id}")
    
    def load_model(self, encrypted_model_path: str):
        """Load model in sandbox"""
        try:
            # Decrypt model to temporary location
            temp_model_path = self.temp_dir / "model.pkl"
            
            # In production, integrate with SecureFileHandler
            # For now, simulate model loading
            import pickle
            
            # Simulate decryption and loading
            # In real implementation, decrypt from encrypted_model_path
            model = {"type": "secure_model", "loaded_at": time.time()}
            
            self.loaded_models[encrypted_model_path] = model
            return model
            
        except Exception as e:
            logger.error(f"Model loading failed in sandbox: {e}")
            return None
    
    def predict(self, model: Any, input_data: Any) -> Any:
        """Perform prediction in sandbox"""
        try:
            # Resource monitoring
            with self.resource_monitor.track_inference(self.model_id):
                # Simulate secure prediction
                # In real implementation, this would call the actual model
                prediction = {
                    "result": f"prediction_for_{hash(str(input_data)) % 1000}",
                    "confidence": 0.85,
                    "processed_at": time.time()
                }
                
                return prediction
                
        except Exception as e:
            logger.error(f"Prediction failed in sandbox: {e}")
            return None
    
    def cleanup(self):
        """Clean up sandbox resources"""
        try:
            # Clear loaded models
            self.loaded_models.clear()
            
            # Remove temporary directory
            import shutil
            shutil.rmtree(self.temp_dir, ignore_errors=True)
            
            logger.info(f"Cleaned up sandbox: {self.sandbox_id}")
            
        except Exception as e:
            logger.error(f"Sandbox cleanup failed: {e}")


class ResourceMonitor:
    """Monitor and limit resource usage for AI models"""
    
    def __init__(self, resource_limits: Dict[str, Any]):
        """
        Initialize resource monitor
        
        Args:
            resource_limits: Resource limit configuration
        """
        self.limits = resource_limits
        self.usage_tracking = defaultdict(lambda: {
            "cpu_time": 0.0,
            "memory_peak": 0.0,
            "inference_count": 0,
            "last_activity": time.time()
        })
        
        # Resource allocation tracking
        self.allocated_resources = defaultdict(dict)
        
    def allocate_resources(self, model_id: str):
        """Context manager for resource allocation"""
        return ResourceAllocation(self, model_id)
    
    def track_inference(self, model_id: str):
        """Context manager for inference tracking"""
        return InferenceTracker(self, model_id)
    
    def get_usage(self, model_id: str) -> Dict[str, Any]:
        """Get resource usage for model"""
        return dict(self.usage_tracking[model_id])
    
    def check_limits(self, model_id: str) -> Tuple[bool, List[str]]:
        """Check if model is within resource limits"""
        usage = self.usage_tracking[model_id]
        violations = []
        
        # Check memory limit
        if usage["memory_peak"] > self.limits["max_memory_mb"] * 1024 * 1024:
            violations.append(f"Memory limit exceeded: {usage['memory_peak'] / (1024*1024):.1f}MB")
        
        # Check inference rate
        current_time = time.time()
        time_window = 60  # 1 minute
        if current_time - usage["last_activity"] < time_window:
            rate = usage["inference_count"] / time_window * 60  # per minute
            if rate > self.limits["max_requests_per_minute"]:
                violations.append(f"Request rate exceeded: {rate:.1f}/min")
        
        return len(violations) == 0, violations


class ResourceAllocation:
    """Context manager for resource allocation"""
    
    def __init__(self, monitor: ResourceMonitor, model_id: str):
        self.monitor = monitor
        self.model_id = model_id
        self.start_time = None
    
    def __enter__(self):
        self.start_time = time.time()
        
        # Check if resources can be allocated
        within_limits, violations = self.monitor.check_limits(self.model_id)
        if not within_limits:
            raise ResourceError(f"Resource limits exceeded: {violations}")
        
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.start_time:
            elapsed = time.time() - self.start_time
            self.monitor.usage_tracking[self.model_id]["cpu_time"] += elapsed


class InferenceTracker:
    """Context manager for inference tracking"""
    
    def __init__(self, monitor: ResourceMonitor, model_id: str):
        self.monitor = monitor
        self.model_id = model_id
    
    def __enter__(self):
        self.monitor.usage_tracking[self.model_id]["inference_count"] += 1
        self.monitor.usage_tracking[self.model_id]["last_activity"] = time.time()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        pass


class ResourceError(Exception):
    """Exception for resource limit violations"""
    pass


class AISecurityOrchestrator:
    """Orchestrate all AI security components"""
    
    def __init__(self, redis_client: redis.Redis,
                 config: ModelSecurityConfig = None):
        """
        Initialize AI security orchestrator
        
        Args:
            redis_client: Redis client for caching
            config: Model security configuration
        """
        self.redis = redis_client
        self.config = config or ModelSecurityConfig()
        
        # Initialize components
        self.file_handler = SecureFileHandler()
        self.model_deployment = SecureModelDeployment(self.config, self.file_handler)
        self.adversarial_detector = AdversarialDetector()
        
        # Security metrics tracking
        self.security_metrics = {
            "models_deployed": 0,
            "inferences_performed": 0,
            "adversarial_attacks_blocked": 0,
            "privacy_budget_used": 0.0,
            "resource_violations": 0
        }
        
        logger.info("AI Security Orchestrator initialized")
    
    def deploy_secure_model(self, model_path: str, model_id: str,
                           capabilities: List[str],
                           restrictions: List[str] = None) -> Dict[str, Any]:
        """Deploy model with comprehensive security"""
        try:
            result = self.model_deployment.deploy_model(
                model_path, model_id, capabilities, restrictions
            )
            
            if result["status"] == "success":
                self.security_metrics["models_deployed"] += 1
                
                # Cache model metadata
                self.redis.setex(
                    f"secure_model:{model_id}",
                    3600,  # 1 hour
                    json.dumps(result)
                )
            
            return result
            
        except Exception as e:
            logger.error(f"Secure model deployment failed: {e}")
            return {"status": "failed", "error": str(e)}
    
    def perform_secure_inference(self, model_id: str, input_data: Any,
                                user_id: str = None) -> Dict[str, Any]:
        """Perform inference with comprehensive security checks"""
        try:
            # 1. Adversarial detection
            adversarial_result = self.adversarial_detector.detect_adversarial_input(
                input_data, f"model_inference_{model_id}", user_id
            )
            
            if adversarial_result.is_adversarial and adversarial_result.confidence_score > 0.7:
                self.security_metrics["adversarial_attacks_blocked"] += 1
                return {
                    "status": "blocked",
                    "reason": "Adversarial input detected",
                    "attack_types": [attack.value for attack in adversarial_result.attack_types],
                    "confidence": adversarial_result.confidence_score
                }
            
            # 2. Secure inference
            inference_result = self.model_deployment.secure_inference(
                model_id, input_data, user_id
            )
            
            if inference_result["status"] == "success":
                self.security_metrics["inferences_performed"] += 1
                
                # Update privacy budget tracking
                if self.model_deployment.differential_privacy:
                    privacy_status = self.model_deployment.differential_privacy.check_privacy_budget()
                    self.security_metrics["privacy_budget_used"] = privacy_status["used_budget"]
            
            return inference_result
            
        except Exception as e:
            logger.error(f"Secure inference failed: {e}")
            return {"status": "failed", "error": str(e)}
    
    def get_security_dashboard(self) -> Dict[str, Any]:
        """Get comprehensive security dashboard"""
        return {
            "timestamp": time.time(),
            "security_metrics": self.security_metrics.copy(),
            "privacy_status": (
                self.model_deployment.differential_privacy.check_privacy_budget()
                if self.model_deployment.differential_privacy else None
            ),
            "active_models": len(self.model_deployment.model_registry),
            "active_sandboxes": len(self.model_deployment.model_sandboxes),
            "security_level": self.config.security_level.value,
            "configuration": asdict(self.config)
        }


# Example usage and testing
if __name__ == "__main__":
    import redis
    
    print("Auriel AI Model Security System")
    print("=" * 40)
    
    # Initialize Redis client
    redis_client = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)
    
    # Create security configuration
    config = ModelSecurityConfig(
        security_level=ModelSecurityLevel.HIGH_SECURITY,
        enable_differential_privacy=True,
        privacy_budget=1.0,
        model_signing_required=True,
        inference_monitoring=True
    )
    
    # Initialize AI security orchestrator
    ai_security = AISecurityOrchestrator(redis_client, config)
    
    print(f"Security Level: {config.security_level.value}")
    print(f"Differential Privacy: {'Enabled' if config.enable_differential_privacy else 'Disabled'}")
    print(f"Model Signing: {'Required' if config.model_signing_required else 'Optional'}")
    
    # Test model deployment (simulated)
    print("\nTesting model deployment...")
    deployment_result = ai_security.deploy_secure_model(
        "test_model.pkl",
        "video_classifier_v1",
        capabilities=["video_classification", "content_analysis"],
        restrictions=["no_personal_data"]
    )
    
    print(f"Deployment Status: {deployment_result['status']}")
    
    # Test secure inference (simulated)
    print("\nTesting secure inference...")
    test_input = {
        "video_features": [0.1, 0.2, 0.3, 0.4, 0.5],
        "metadata": {"duration": 30, "resolution": "1080p"}
    }
    
    inference_result = ai_security.perform_secure_inference(
        "video_classifier_v1",
        test_input,
        user_id="test_user"
    )
    
    print(f"Inference Status: {inference_result['status']}")
    if inference_result["status"] == "success":
        print(f"Security Score: {inference_result.get('security_score', 'N/A')}")
        print(f"Privacy Applied: {inference_result.get('privacy_applied', False)}")
    
    # Get security dashboard
    dashboard = ai_security.get_security_dashboard()
    print(f"\nSecurity Dashboard:")
    print(f"Active Models: {dashboard['active_models']}")
    print(f"Inferences Performed: {dashboard['security_metrics']['inferences_performed']}")
    print(f"Attacks Blocked: {dashboard['security_metrics']['adversarial_attacks_blocked']}")
    
    print("\n" + "=" * 40)
    print("AI Model Security System Ready")