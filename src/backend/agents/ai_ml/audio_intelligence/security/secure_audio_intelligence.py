"""
Secure Audio Intelligence - Security Layer

Provides comprehensive security validation, input sanitization, and protection
for the Audio Intelligence System components.
"""

import numpy as np
import hashlib
import hmac
import time
from typing import Dict, List, Tuple, Optional, Any, Union
from dataclasses import dataclass
from datetime import datetime, timedelta
import logging
import re
from pathlib import Path

logger = logging.getLogger(__name__)

@dataclass
class SecurityValidationResult:
    """Result of security validation"""
    is_valid: bool
    threat_level: str  # 'none', 'low', 'medium', 'high', 'critical'
    threats_detected: List[str]
    sanitized_data: Optional[Any]
    validation_time: float
    recommendation: str

class AudioSecurityValidator:
    """Validates audio data for security threats and malicious content"""
    
    def __init__(self):
        self.max_audio_duration = 3600  # 1 hour max
        self.max_sample_rate = 192000   # 192kHz max
        self.max_file_size = 100 * 1024 * 1024  # 100MB max
        self.min_audio_duration = 0.1  # 0.1 second min
        
        # Rate limiting
        self.request_history: Dict[str, List[datetime]] = {}
        self.max_requests_per_minute = 60
        self.max_requests_per_hour = 1000
        
        # Known malicious patterns
        self.suspicious_patterns = [
            b'\\x90\\x90\\x90\\x90',  # NOP sled
            b'\\x41\\x41\\x41\\x41',  # Buffer overflow pattern
            b'\\xff\\xfe\\xff\\xfe',  # Binary payload pattern
        ]
    
    def validate_audio_input(self, audio_data: np.ndarray, 
                           sample_rate: int,
                           client_id: str = "unknown") -> SecurityValidationResult:
        """Comprehensive audio input validation"""
        start_time = time.time()
        threats = []
        threat_level = "none"
        
        try:
            # Rate limiting check
            if not self._check_rate_limits(client_id):
                return SecurityValidationResult(
                    is_valid=False,
                    threat_level="high",
                    threats_detected=["Rate limit exceeded"],
                    sanitized_data=None,
                    validation_time=time.time() - start_time,
                    recommendation="Reduce request frequency"
                )
            
            # Basic input validation
            basic_validation = self._validate_basic_parameters(audio_data, sample_rate)
            if not basic_validation["valid"]:
                threats.extend(basic_validation["threats"])
                threat_level = "medium"
            
            # Audio content validation
            content_validation = self._validate_audio_content(audio_data)
            if not content_validation["valid"]:
                threats.extend(content_validation["threats"])
                threat_level = max(threat_level, content_validation["threat_level"], key=lambda x: ["none", "low", "medium", "high", "critical"].index(x))
            
            # Malicious pattern detection
            pattern_validation = self._detect_malicious_patterns(audio_data)
            if not pattern_validation["valid"]:
                threats.extend(pattern_validation["threats"])
                threat_level = "critical"
            
            # Data sanitization
            sanitized_data = self._sanitize_audio_data(audio_data) if threats else audio_data
            
            # Overall validation result
            is_valid = threat_level in ["none", "low"]
            
            return SecurityValidationResult(
                is_valid=is_valid,
                threat_level=threat_level,
                threats_detected=threats,
                sanitized_data=sanitized_data,
                validation_time=time.time() - start_time,
                recommendation=self._get_security_recommendation(threats, threat_level)
            )
            
        except Exception as e:
            logger.error(f"Error during security validation: {e}")
            return SecurityValidationResult(
                is_valid=False,
                threat_level="critical",
                threats_detected=[f"Validation error: {str(e)}"],
                sanitized_data=None,
                validation_time=time.time() - start_time,
                recommendation="Reject input due to validation failure"
            )
    
    def _check_rate_limits(self, client_id: str) -> bool:
        """Check if client is within rate limits"""
        now = datetime.now()
        
        # Initialize client history if not exists
        if client_id not in self.request_history:
            self.request_history[client_id] = []
        
        history = self.request_history[client_id]
        
        # Remove old requests (older than 1 hour)
        cutoff_time = now - timedelta(hours=1)
        history[:] = [req_time for req_time in history if req_time > cutoff_time]
        
        # Check hourly limit
        if len(history) >= self.max_requests_per_hour:
            logger.warning(f"Client {client_id} exceeded hourly rate limit")
            return False
        
        # Check per-minute limit
        minute_cutoff = now - timedelta(minutes=1)
        recent_requests = [req_time for req_time in history if req_time > minute_cutoff]
        if len(recent_requests) >= self.max_requests_per_minute:
            logger.warning(f"Client {client_id} exceeded per-minute rate limit")
            return False
        
        # Add current request
        history.append(now)
        return True
    
    def _validate_basic_parameters(self, audio_data: np.ndarray, sample_rate: int) -> Dict[str, Any]:
        """Validate basic audio parameters"""
        threats = []
        
        # Check audio data type and shape
        if not isinstance(audio_data, np.ndarray):
            threats.append("Invalid audio data type")
        
        if audio_data.dtype not in [np.float32, np.float64, np.int16, np.int32]:
            threats.append("Unsupported audio data type")
        
        if len(audio_data.shape) > 2:
            threats.append("Invalid audio data dimensions")
        
        # Check sample rate
        if not isinstance(sample_rate, int) or sample_rate <= 0:
            threats.append("Invalid sample rate")
        
        if sample_rate > self.max_sample_rate:
            threats.append(f"Sample rate too high: {sample_rate} > {self.max_sample_rate}")
        
        # Check audio duration
        if len(audio_data) > 0:
            duration = len(audio_data) / sample_rate
            if duration > self.max_audio_duration:
                threats.append(f"Audio too long: {duration:.1f}s > {self.max_audio_duration}s")
            elif duration < self.min_audio_duration:
                threats.append(f"Audio too short: {duration:.1f}s < {self.min_audio_duration}s")
        else:
            threats.append("Empty audio data")
        
        # Check for NaN or infinite values
        if np.any(np.isnan(audio_data)) or np.any(np.isinf(audio_data)):
            threats.append("Audio contains NaN or infinite values")
        
        # Check amplitude range
        if np.max(np.abs(audio_data)) > 10.0:  # Reasonable amplitude limit
            threats.append("Audio amplitude out of range")
        
        return {
            "valid": len(threats) == 0,
            "threats": threats
        }
    
    def _validate_audio_content(self, audio_data: np.ndarray) -> Dict[str, Any]:
        """Validate audio content for suspicious characteristics"""
        threats = []
        threat_level = "none"
        
        try:
            # Check for unusual patterns that might indicate embedded data
            
            # 1. Excessive DC offset (might indicate hidden data)
            dc_offset = np.mean(audio_data)
            if abs(dc_offset) > 0.1:
                threats.append("Suspicious DC offset detected")
                threat_level = "low"
            
            # 2. Check for unusual frequency content in high frequencies
            if len(audio_data) > 1024:
                fft = np.fft.fft(audio_data[:1024])
                high_freq_energy = np.sum(np.abs(fft[512:]))
                total_energy = np.sum(np.abs(fft))
                
                if total_energy > 0 and (high_freq_energy / total_energy) > 0.3:
                    threats.append("Unusual high-frequency content detected")
                    threat_level = "low"
            
            # 3. Check for repetitive patterns (might indicate steganography)
            if len(audio_data) > 100:
                # Simple autocorrelation check
                sample_chunk = audio_data[:1000] if len(audio_data) > 1000 else audio_data
                autocorr = np.correlate(sample_chunk, sample_chunk, mode='full')
                autocorr = autocorr[autocorr.size // 2:]
                
                # Look for high correlation at non-zero lags
                if len(autocorr) > 10:
                    max_lag_corr = np.max(autocorr[10:]) / autocorr[0] if autocorr[0] != 0 else 0
                    if max_lag_corr > 0.8:
                        threats.append("Highly repetitive pattern detected")
                        threat_level = "medium"
            
            # 4. Check for silent regions with non-zero values (potential hidden data)
            if len(audio_data) > 100:
                # Find "silent" regions (very low amplitude)
                silent_threshold = np.std(audio_data) * 0.01
                silent_mask = np.abs(audio_data) < silent_threshold
                
                if np.sum(silent_mask) > len(audio_data) * 0.1:  # More than 10% silent
                    silent_values = audio_data[silent_mask]
                    if np.std(silent_values) > silent_threshold * 0.1:
                        threats.append("Structured data in silent regions")
                        threat_level = "medium"
            
        except Exception as e:
            logger.error(f"Error in content validation: {e}")
            threats.append("Content validation error")
            threat_level = "medium"
        
        return {
            "valid": threat_level in ["none", "low"],
            "threats": threats,
            "threat_level": threat_level
        }
    
    def _detect_malicious_patterns(self, audio_data: np.ndarray) -> Dict[str, Any]:
        """Detect known malicious patterns in audio data"""
        threats = []
        
        try:
            # Convert audio to bytes for pattern matching
            audio_bytes = audio_data.astype(np.float32).tobytes()
            
            # Check for suspicious binary patterns
            for pattern in self.suspicious_patterns:
                if pattern in audio_bytes:
                    threats.append(f"Malicious pattern detected: {pattern.hex()}")
            
            # Check for unusual byte sequences that might indicate payload
            # Look for long sequences of identical bytes
            if len(audio_bytes) > 100:
                for i in range(0, min(len(audio_bytes) - 50, 1000), 10):
                    chunk = audio_bytes[i:i+50]
                    if len(set(chunk)) < 3:  # Very low entropy
                        threats.append("Low entropy region detected (potential payload)")
                        break
            
        except Exception as e:
            logger.error(f"Error in pattern detection: {e}")
            threats.append("Pattern detection error")
        
        return {
            "valid": len(threats) == 0,
            "threats": threats
        }
    
    def _sanitize_audio_data(self, audio_data: np.ndarray) -> np.ndarray:
        """Sanitize audio data by removing potential threats"""
        try:
            sanitized = audio_data.copy()
            
            # Remove NaN and infinite values
            sanitized = np.nan_to_num(sanitized, nan=0.0, posinf=1.0, neginf=-1.0)
            
            # Clamp amplitude to reasonable range
            sanitized = np.clip(sanitized, -10.0, 10.0)
            
            # Remove DC offset
            sanitized = sanitized - np.mean(sanitized)
            
            # Apply gentle high-frequency filtering to remove potential hidden data
            if len(sanitized) > 1024:
                # Simple low-pass filtering (remove very high frequencies)
                fft = np.fft.fft(sanitized)
                # Zero out highest 10% of frequencies
                cutoff = int(len(fft) * 0.9)
                fft[cutoff:] = 0
                fft[:len(fft)-cutoff] = 0
                sanitized = np.real(np.fft.ifft(fft))
            
            return sanitized
            
        except Exception as e:
            logger.error(f"Error in data sanitization: {e}")
            return audio_data  # Return original if sanitization fails
    
    def _get_security_recommendation(self, threats: List[str], threat_level: str) -> str:
        """Get security recommendation based on threats"""
        if threat_level == "critical":
            return "REJECT: Critical security threat detected"
        elif threat_level == "high":
            return "REJECT: High security risk detected"
        elif threat_level == "medium":
            return "CAUTION: Process with enhanced monitoring"
        elif threat_level == "low":
            return "PROCEED: Minor issues detected, apply sanitization"
        else:
            return "SAFE: No security threats detected"

class SecureAudioIntelligence:
    """Secure wrapper for audio intelligence operations"""
    
    def __init__(self, api_key: str = None):
        self.validator = AudioSecurityValidator()
        self.api_key = api_key
        self.session_tokens: Dict[str, datetime] = {}
        self.audit_log: List[Dict[str, Any]] = []
    
    def authenticate_request(self, token: str, client_id: str) -> bool:
        """Authenticate API request"""
        if not self.api_key:
            return True  # No authentication required
        
        try:
            # Simple token validation (in production, use proper JWT or OAuth)
            expected_token = hashlib.sha256(f"{client_id}{self.api_key}".encode()).hexdigest()
            return hmac.compare_digest(token, expected_token)
        except Exception as e:
            logger.error(f"Authentication error: {e}")
            return False
    
    def create_session_token(self, client_id: str) -> str:
        """Create a session token for a client"""
        timestamp = datetime.now()
        token_data = f"{client_id}{timestamp.isoformat()}{self.api_key or 'default'}"
        token = hashlib.sha256(token_data.encode()).hexdigest()
        
        # Store token with expiration
        self.session_tokens[token] = timestamp + timedelta(hours=1)
        
        return token
    
    def validate_session_token(self, token: str) -> bool:
        """Validate session token"""
        if token not in self.session_tokens:
            return False
        
        # Check if token has expired
        if datetime.now() > self.session_tokens[token]:
            del self.session_tokens[token]
            return False
        
        return True
    
    def secure_audio_analysis(self, audio_data: np.ndarray, 
                            sample_rate: int,
                            client_id: str,
                            session_token: str = None) -> Dict[str, Any]:
        """Perform secure audio analysis with full validation"""
        
        # Log the request
        request_log = {
            "timestamp": datetime.now().isoformat(),
            "client_id": client_id,
            "audio_duration": len(audio_data) / sample_rate if len(audio_data) > 0 else 0,
            "sample_rate": sample_rate
        }
        
        try:
            # Session validation
            if session_token and not self.validate_session_token(session_token):
                request_log["status"] = "REJECTED"
                request_log["reason"] = "Invalid session token"
                self.audit_log.append(request_log)
                return {
                    "success": False,
                    "error": "Invalid session token",
                    "threat_level": "high"
                }
            
            # Security validation
            validation_result = self.validator.validate_audio_input(audio_data, sample_rate, client_id)
            
            request_log["validation"] = {
                "is_valid": validation_result.is_valid,
                "threat_level": validation_result.threat_level,
                "threats": validation_result.threats_detected,
                "validation_time": validation_result.validation_time
            }
            
            # Reject if high threat level
            if validation_result.threat_level in ["high", "critical"]:
                request_log["status"] = "REJECTED"
                request_log["reason"] = f"Security threat: {validation_result.threat_level}"
                self.audit_log.append(request_log)
                
                return {
                    "success": False,
                    "error": "Security validation failed",
                    "threat_level": validation_result.threat_level,
                    "threats": validation_result.threats_detected,
                    "recommendation": validation_result.recommendation
                }
            
            # Use sanitized data if available
            analysis_data = validation_result.sanitized_data if validation_result.sanitized_data is not None else audio_data
            
            request_log["status"] = "PROCESSED"
            request_log["data_sanitized"] = validation_result.sanitized_data is not None
            self.audit_log.append(request_log)
            
            return {
                "success": True,
                "sanitized_data": analysis_data,
                "validation_result": validation_result,
                "security_status": "validated"
            }
            
        except Exception as e:
            logger.error(f"Error in secure audio analysis: {e}")
            request_log["status"] = "ERROR"
            request_log["error"] = str(e)
            self.audit_log.append(request_log)
            
            return {
                "success": False,
                "error": f"Processing error: {str(e)}",
                "threat_level": "medium"
            }
    
    def get_audit_log(self, hours: int = 24) -> List[Dict[str, Any]]:
        """Get audit log for specified time period"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        return [
            log_entry for log_entry in self.audit_log
            if datetime.fromisoformat(log_entry["timestamp"]) > cutoff_time
        ]
    
    def get_security_metrics(self) -> Dict[str, Any]:
        """Get security metrics and statistics"""
        if not self.audit_log:
            return {"total_requests": 0}
        
        total_requests = len(self.audit_log)
        rejected_requests = len([log for log in self.audit_log if log.get("status") == "REJECTED"])
        error_requests = len([log for log in self.audit_log if log.get("status") == "ERROR"])
        
        # Threat level distribution
        threat_levels = [log.get("validation", {}).get("threat_level", "none") for log in self.audit_log]
        threat_distribution = {level: threat_levels.count(level) for level in set(threat_levels)}
        
        # Client activity
        client_activity = {}
        for log in self.audit_log:
            client = log.get("client_id", "unknown")
            client_activity[client] = client_activity.get(client, 0) + 1
        
        return {
            "total_requests": total_requests,
            "rejected_requests": rejected_requests,
            "error_requests": error_requests,
            "success_rate": (total_requests - rejected_requests - error_requests) / total_requests if total_requests > 0 else 0,
            "threat_distribution": threat_distribution,
            "client_activity": client_activity,
            "active_sessions": len(self.session_tokens)
        }
    
    def cleanup_expired_sessions(self) -> int:
        """Clean up expired session tokens"""
        now = datetime.now()
        expired_tokens = [token for token, expiry in self.session_tokens.items() if now > expiry]
        
        for token in expired_tokens:
            del self.session_tokens[token]
        
        return len(expired_tokens)