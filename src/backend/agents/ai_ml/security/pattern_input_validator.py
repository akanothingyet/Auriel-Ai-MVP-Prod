"""
Synchronized Pattern Input Validator
====================================

Validates multi-modal inputs for pattern recognition to prevent security vulnerabilities.
"""

import torch
import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Union
import logging
import hashlib
import json
from pathlib import Path

try:
    from backend.python.core.security.input_validator import InputValidator
    from backend.core.security.audit_logger import AuditLogger, AuditEventType
except ImportError:
    # Fallback if backend module is not available
    InputValidator = None
    AuditLogger = None
    AuditEventType = None

logger = logging.getLogger(__name__)


class PatternInputValidator:
    """Validates synchronized pattern recognition inputs for security"""
    
    def __init__(self, 
                 max_tensor_size: int = 100 * 1024 * 1024,  # 100MB
                 max_sequence_length: int = 10000,
                 max_feature_dim: int = 2048,
                 enable_strict_mode: bool = True):
        """
        Initialize pattern input validator.
        
        Args:
            max_tensor_size: Maximum allowed tensor size in bytes
            max_sequence_length: Maximum sequence length
            max_feature_dim: Maximum feature dimension
            enable_strict_mode: Enable strict validation mode
        """
        self.max_tensor_size = max_tensor_size
        self.max_sequence_length = max_sequence_length
        self.max_feature_dim = max_feature_dim
        self.enable_strict_mode = enable_strict_mode
        
        self.input_validator = InputValidator()
        self.audit_logger = AuditLogger()
        
        # Valid tensor shapes for each modality
        self.valid_shapes = {
            'audio': [(None, 128), (None, 256), (None, 512)],
            'visual': [(None, 512), (None, 1024), (None, 2048)],
            'text': [(None, 256), (None, 512), (None, 768)],
            'emotion': [(None, 64), (None, 128), (None, 256)],
            'movement': [(None, 128), (None, 256), (None, 512)],
            'temporal': [(None, None, 64), (None, None, 128)]
        }
        
        # Value ranges for different modalities
        self.value_ranges = {
            'audio': (-1.0, 1.0),
            'visual': (0.0, 1.0),
            'text': (-10.0, 10.0),
            'emotion': (0.0, 1.0),
            'movement': (-5.0, 5.0),
            'temporal': (-1.0, 1.0)
        }
        
    def validate_content_input(self, 
                              content_input: Any,
                              content_id: Optional[str] = None) -> Tuple[bool, Dict[str, Any]]:
        """
        Validate complete content input for pattern recognition.
        
        Args:
            content_input: ContentInput object with multi-modal data
            content_id: Optional content identifier
            
        Returns:
            Tuple of (is_valid, validation_report)
        """
        report = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'sanitized_data': {},
            'validation_details': {}
        }
        
        try:
            # Validate content ID
            if content_id:
                if not self._validate_content_id(content_id):
                    report['errors'].append('Invalid content ID format')
                    report['is_valid'] = False
                    
            # Validate all modalities
            modalities = {
                'audio': content_input.audio_features,
                'visual': content_input.visual_features,
                'text': content_input.text_features,
                'emotion': content_input.emotion_features,
                'movement': content_input.movement_features,
                'temporal': content_input.temporal_sequence
            }
            
            for modality_name, features in modalities.items():
                is_valid, modality_report = self._validate_modality(
                    modality_name, features
                )
                
                report['validation_details'][modality_name] = modality_report
                
                if not is_valid:
                    report['errors'].extend(modality_report.get('errors', []))
                    report['is_valid'] = False
                else:
                    report['sanitized_data'][modality_name] = modality_report.get('sanitized_features')
                    
            # Validate metadata
            if hasattr(content_input, 'metadata'):
                metadata_valid, metadata_report = self._validate_metadata(
                    content_input.metadata
                )
                
                report['validation_details']['metadata'] = metadata_report
                
                if not metadata_valid:
                    report['errors'].extend(metadata_report.get('errors', []))
                    report['is_valid'] = False
                    
            # Cross-modal validation
            if report['is_valid']:
                cross_valid, cross_report = self._validate_cross_modal_consistency(
                    modalities
                )
                
                report['validation_details']['cross_modal'] = cross_report
                
                if not cross_valid:
                    report['warnings'].extend(cross_report.get('warnings', []))
                    
            # Log validation result
            if not report['is_valid']:
                self.audit_logger.log_security_event(
                    AuditEventType.SECURITY_VIOLATION,
                    {
                        'reason': 'Invalid pattern input',
                        'content_id': content_id,
                        'errors': report['errors']
                    }
                )
                
        except Exception as e:
            logger.error(f"Error during input validation: {e}")
            report['is_valid'] = False
            report['errors'].append(f"Validation error: {str(e)}")
            
        return report['is_valid'], report
        
    def _validate_modality(self, 
                          modality_name: str,
                          features: Union[torch.Tensor, np.ndarray]) -> Tuple[bool, Dict[str, Any]]:
        """Validate features for a specific modality"""
        report = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'sanitized_features': None,
            'stats': {}
        }
        
        try:
            # Convert to tensor if needed
            if isinstance(features, np.ndarray):
                features = torch.from_numpy(features)
                
            # Check tensor validity
            if not isinstance(features, torch.Tensor):
                report['errors'].append(f"Invalid feature type for {modality_name}")
                report['is_valid'] = False
                return False, report
                
            # Check for NaN or Inf
            if torch.isnan(features).any() or torch.isinf(features).any():
                report['errors'].append(f"NaN or Inf values in {modality_name}")
                report['is_valid'] = False
                return False, report
                
            # Check tensor size
            tensor_size = features.element_size() * features.nelement()
            if tensor_size > self.max_tensor_size:
                report['errors'].append(
                    f"Tensor size {tensor_size} exceeds limit for {modality_name}"
                )
                report['is_valid'] = False
                return False, report
                
            # Validate shape
            shape_valid = self._validate_shape(modality_name, features.shape)
            if not shape_valid:
                report['errors'].append(
                    f"Invalid shape {features.shape} for {modality_name}"
                )
                report['is_valid'] = False
                return False, report
                
            # Validate value range
            if modality_name in self.value_ranges:
                min_val, max_val = self.value_ranges[modality_name]
                if features.min() < min_val or features.max() > max_val:
                    if self.enable_strict_mode:
                        report['errors'].append(
                            f"Values out of range [{min_val}, {max_val}] for {modality_name}"
                        )
                        report['is_valid'] = False
                        return False, report
                    else:
                        # Clamp values
                        features = torch.clamp(features, min_val, max_val)
                        report['warnings'].append(
                            f"Values clamped to [{min_val}, {max_val}] for {modality_name}"
                        )
                        
            # Compute statistics
            report['stats'] = {
                'shape': list(features.shape),
                'min': float(features.min()),
                'max': float(features.max()),
                'mean': float(features.mean()),
                'std': float(features.std()),
                'size_bytes': tensor_size
            }
            
            # Sanitize features
            report['sanitized_features'] = features.detach().clone()
            
        except Exception as e:
            logger.error(f"Error validating {modality_name}: {e}")
            report['errors'].append(f"Validation error: {str(e)}")
            report['is_valid'] = False
            
        return report['is_valid'], report
        
    def _validate_shape(self, modality_name: str, shape: torch.Size) -> bool:
        """Validate tensor shape for a modality"""
        if modality_name not in self.valid_shapes:
            return True  # No specific shape constraints
            
        valid_shapes = self.valid_shapes[modality_name]
        
        for valid_shape in valid_shapes:
            if len(shape) != len(valid_shape):
                continue
                
            match = True
            for i, (dim, valid_dim) in enumerate(zip(shape, valid_shape)):
                if valid_dim is not None and dim != valid_dim:
                    match = False
                    break
                elif valid_dim is None and i == 0:
                    # First dimension (batch/sequence) check
                    if dim > self.max_sequence_length:
                        match = False
                        break
                elif valid_dim is None:
                    # Feature dimension check
                    if dim > self.max_feature_dim:
                        match = False
                        break
                        
            if match:
                return True
                
        return False
        
    def _validate_content_id(self, content_id: str) -> bool:
        """Validate content ID format"""
        if not content_id or len(content_id) > 255:
            return False
            
        # Allow alphanumeric, underscore, hyphen
        import re
        pattern = re.compile(r'^[a-zA-Z0-9_\-]+$')
        return bool(pattern.match(content_id))
        
    def _validate_metadata(self, metadata: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
        """Validate metadata dictionary"""
        report = {
            'is_valid': True,
            'errors': [],
            'warnings': []
        }
        
        # Check metadata size
        metadata_str = json.dumps(metadata)
        if len(metadata_str) > 10 * 1024:  # 10KB limit
            report['errors'].append("Metadata too large")
            report['is_valid'] = False
            
        # Validate specific fields
        allowed_keys = {
            'duration', 'fps', 'resolution', 'category', 'platform',
            'language', 'tags', 'timestamp', 'source'
        }
        
        for key in metadata.keys():
            if key not in allowed_keys and self.enable_strict_mode:
                report['warnings'].append(f"Unknown metadata key: {key}")
                
        # Validate duration if present
        if 'duration' in metadata:
            duration = metadata['duration']
            if not isinstance(duration, (int, float)) or duration <= 0 or duration > 3600:
                report['errors'].append("Invalid duration value")
                report['is_valid'] = False
                
        return report['is_valid'], report
        
    def _validate_cross_modal_consistency(self, 
                                        modalities: Dict[str, torch.Tensor]) -> Tuple[bool, Dict[str, Any]]:
        """Validate consistency across modalities"""
        report = {
            'is_valid': True,
            'warnings': [],
            'consistency_scores': {}
        }
        
        # Check temporal alignment
        temporal_lengths = []
        for name, features in modalities.items():
            if features.dim() >= 2:
                temporal_lengths.append((name, features.shape[0]))
                
        if temporal_lengths:
            lengths = [l[1] for l in temporal_lengths]
            if len(set(lengths)) > 1:
                report['warnings'].append(
                    f"Inconsistent temporal dimensions: {temporal_lengths}"
                )
                
        # Check feature correlations
        if 'audio' in modalities and 'visual' in modalities:
            audio_energy = modalities['audio'].abs().mean()
            visual_energy = modalities['visual'].abs().mean()
            
            energy_ratio = audio_energy / (visual_energy + 1e-8)
            if energy_ratio > 100 or energy_ratio < 0.01:
                report['warnings'].append(
                    f"Unusual audio-visual energy ratio: {energy_ratio:.2f}"
                )
                
        return report['is_valid'], report
        
    def sanitize_pattern_output(self, 
                               pattern_data: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitize pattern recognition output before returning to user"""
        sanitized = {}
        
        # Remove sensitive internal data
        sensitive_keys = {
            'model_weights', 'internal_state', 'debug_info',
            'raw_features', 'gradient_data'
        }
        
        for key, value in pattern_data.items():
            if key not in sensitive_keys:
                if isinstance(value, torch.Tensor):
                    # Convert tensors to lists with limited precision
                    sanitized[key] = value.detach().cpu().numpy().round(4).tolist()
                elif isinstance(value, (list, dict)):
                    # Recursively sanitize nested structures
                    sanitized[key] = self._sanitize_nested(value)
                else:
                    sanitized[key] = value
                    
        return sanitized
        
    def _sanitize_nested(self, data: Union[List, Dict]) -> Union[List, Dict]:
        """Recursively sanitize nested data structures"""
        if isinstance(data, dict):
            return {k: self._sanitize_nested(v) if isinstance(v, (list, dict)) else v 
                   for k, v in data.items()}
        elif isinstance(data, list):
            return [self._sanitize_nested(item) if isinstance(item, (list, dict)) else item 
                   for item in data]
        return data
        
    def compute_input_hash(self, 
                          content_input: Any) -> str:
        """Compute secure hash of input for caching/deduplication"""
        hasher = hashlib.sha256()
        
        # Hash all modality features
        modalities = [
            content_input.audio_features,
            content_input.visual_features,
            content_input.text_features,
            content_input.emotion_features,
            content_input.movement_features
        ]
        
        for features in modalities:
            if isinstance(features, torch.Tensor):
                hasher.update(features.detach().cpu().numpy().tobytes())
            elif isinstance(features, np.ndarray):
                hasher.update(features.tobytes())
                
        # Hash metadata
        if hasattr(content_input, 'metadata'):
            hasher.update(json.dumps(content_input.metadata, sort_keys=True).encode())
            
        return hasher.hexdigest()