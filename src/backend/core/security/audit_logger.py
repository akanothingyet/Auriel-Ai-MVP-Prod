"""
Security Audit Logger
====================

Comprehensive audit logging for security-critical operations.
"""

import os
import json
import time
import hashlib
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Optional, List, Union
from enum import Enum
import threading
from collections import deque
import traceback

from backend.core.filesystem import SafePath, PathManager
from backend.python.core.security.secure_file_handler import SecureFileHandler
from backend.python.core.security.input_validator import InputValidator

logger = logging.getLogger(__name__)

class AuditEventType(Enum):
    """Types of security audit events"""
    # Authentication events
    AUTH_SUCCESS = "auth.success"
    AUTH_FAILURE = "auth.failure"
    AUTH_REVOKED = "auth.revoked"
    SESSION_CREATED = "session.created"
    SESSION_DESTROYED = "session.destroyed"
    
    # Access control events
    ACCESS_GRANTED = "access.granted"
    ACCESS_DENIED = "access.denied"
    PERMISSION_CHANGED = "permission.changed"
    ROLE_ASSIGNED = "role.assigned"
    
    # Data events
    DATA_READ = "data.read"
    DATA_WRITE = "data.write"
    DATA_DELETE = "data.delete"
    DATA_EXPORT = "data.export"
    
    # Security events
    SECURITY_VIOLATION = "security.violation"
    RATE_LIMIT_EXCEEDED = "security.rate_limit"
    SUSPICIOUS_ACTIVITY = "security.suspicious"
    ADVERSARIAL_INPUT = "security.adversarial"
    
    # File operations
    FILE_UPLOADED = "file.uploaded"
    FILE_VALIDATED = "file.validated"
    FILE_QUARANTINED = "file.quarantined"
    FILE_DELETED = "file.deleted"
    
    # Video processing
    VIDEO_ANALYZED = "video.analyzed"
    VIDEO_PATTERN_DETECTED = "video.pattern"
    VIDEO_SECURITY_CHECK = "video.security"
    
    # Configuration changes
    CONFIG_CHANGED = "config.changed"
    SECURITY_SETTING_CHANGED = "config.security"
    
    # System events
    SYSTEM_START = "system.start"
    SYSTEM_STOP = "system.stop"
    ERROR_OCCURRED = "system.error"
    MAINTENANCE_MODE = "system.maintenance"

class AuditLogger:
    """Secure audit logging for compliance and security monitoring"""
    
    def __init__(self, 
                 log_dir: Optional[str] = None,
                 max_log_size: int = 100 * 1024 * 1024,  # 100MB
                 retention_days: int = 90,
                 enable_encryption: bool = True):
        """
        Initialize audit logger.
        
        Args:
            log_dir: Directory for audit logs
            max_log_size: Maximum size per log file
            retention_days: Days to retain logs
            enable_encryption: Enable log encryption
        """
        self.path_manager = PathManager()
        self.file_handler = SecureFileHandler()
        self.input_validator = InputValidator()
        
        # Setup log directory
        if log_dir:
            self.log_dir = SafePath(log_dir)
        else:
            self.log_dir = self.path_manager.get_home_dir() / ".auriel" / "audit_logs"
            
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # Configuration
        self.max_log_size = max_log_size
        self.retention_days = retention_days
        self.enable_encryption = enable_encryption
        
        # Current log file
        self.current_log_file = None
        self.current_log_size = 0
        
        # Event buffer for batch writing
        self.event_buffer = deque(maxlen=1000)
        self.buffer_lock = threading.Lock()
        
        # Start background writer thread
        self.writer_thread = threading.Thread(target=self._background_writer, daemon=True)
        self.writer_thread.start()
        
        # Log system start
        self.log_event(
            AuditEventType.SYSTEM_START,
            {"message": "Audit logging system initialized"}
        )
        
    def log_event(self,
                  event_type: Union[AuditEventType, str],
                  data: Dict[str, Any],
                  user_id: Optional[str] = None,
                  session_id: Optional[str] = None,
                  ip_address: Optional[str] = None,
                  severity: str = "INFO"):
        """
        Log a security audit event.
        
        Args:
            event_type: Type of event
            data: Event data
            user_id: User identifier
            session_id: Session identifier
            ip_address: Client IP address
            severity: Event severity (INFO, WARNING, ERROR, CRITICAL)
        """
        try:
            # Create audit entry
            audit_entry = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "event_type": str(event_type.value if isinstance(event_type, AuditEventType) else event_type),
                "severity": severity,
                "user_id": user_id,
                "session_id": session_id,
                "ip_address": ip_address,
                "data": data,
                "process_id": os.getpid(),
                "thread_id": threading.get_ident()
            }
            
            # Add event hash for integrity
            entry_json = json.dumps(audit_entry, sort_keys=True)
            audit_entry["hash"] = hashlib.sha256(entry_json.encode()).hexdigest()
            
            # Add to buffer
            with self.buffer_lock:
                self.event_buffer.append(audit_entry)
                
        except Exception as e:
            logger.error(f"Failed to log audit event: {e}")
            
    def log_authentication(self,
                         success: bool,
                         username: str,
                         auth_method: str,
                         ip_address: Optional[str] = None,
                         reason: Optional[str] = None):
        """Log authentication attempt"""
        event_type = AuditEventType.AUTH_SUCCESS if success else AuditEventType.AUTH_FAILURE
        
        data = {
            "username": username,
            "auth_method": auth_method,
            "success": success
        }
        
        if reason:
            data["reason"] = reason
            
        self.log_event(
            event_type,
            data,
            user_id=username if success else None,
            ip_address=ip_address,
            severity="INFO" if success else "WARNING"
        )
        
    def log_access(self,
                   resource: str,
                   action: str,
                   granted: bool,
                   user_id: str,
                   reason: Optional[str] = None):
        """Log access control decision"""
        event_type = AuditEventType.ACCESS_GRANTED if granted else AuditEventType.ACCESS_DENIED
        
        data = {
            "resource": resource,
            "action": action,
            "granted": granted
        }
        
        if reason:
            data["reason"] = reason
            
        self.log_event(
            event_type,
            data,
            user_id=user_id,
            severity="INFO" if granted else "WARNING"
        )
        
    def log_security_violation(self,
                             violation_type: str,
                             details: Dict[str, Any],
                             user_id: Optional[str] = None,
                             ip_address: Optional[str] = None):
        """Log security violation"""
        self.log_event(
            AuditEventType.SECURITY_VIOLATION,
            {
                "violation_type": violation_type,
                "details": details
            },
            user_id=user_id,
            ip_address=ip_address,
            severity="CRITICAL"
        )
        
    def log_file_operation(self,
                          operation: str,
                          file_path: str,
                          user_id: str,
                          success: bool,
                          metadata: Optional[Dict[str, Any]] = None):
        """Log file operation"""
        event_map = {
            "upload": AuditEventType.FILE_UPLOADED,
            "validate": AuditEventType.FILE_VALIDATED,
            "quarantine": AuditEventType.FILE_QUARANTINED,
            "delete": AuditEventType.FILE_DELETED
        }
        
        event_type = event_map.get(operation, f"file.{operation}")
        
        data = {
            "file_path": str(file_path),
            "operation": operation,
            "success": success
        }
        
        if metadata:
            data["metadata"] = metadata
            
        self.log_event(
            event_type,
            data,
            user_id=user_id,
            severity="INFO" if success else "ERROR"
        )
        
    def log_video_analysis(self,
                          video_path: str,
                          analysis_type: str,
                          results: Dict[str, Any],
                          user_id: str,
                          duration_ms: Optional[int] = None):
        """Log video analysis operation"""
        data = {
            "video_path": str(video_path),
            "analysis_type": analysis_type,
            "results_summary": {
                "patterns_found": results.get("patterns_found", 0),
                "security_validated": results.get("security_validated", False),
                "quality_score": results.get("quality_score", 0)
            }
        }
        
        if duration_ms:
            data["duration_ms"] = duration_ms
            
        self.log_event(
            AuditEventType.VIDEO_ANALYZED,
            data,
            user_id=user_id
        )
        
    def log_adversarial_detection(self,
                                 detected_attacks: List[str],
                                 input_type: str,
                                 sanitized: bool,
                                 user_id: Optional[str] = None):
        """Log adversarial input detection"""
        self.log_event(
            AuditEventType.ADVERSARIAL_INPUT,
            {
                "detected_attacks": detected_attacks,
                "input_type": input_type,
                "sanitized": sanitized
            },
            user_id=user_id,
            severity="WARNING"
        )
        
    def log_error(self,
                  error_type: str,
                  error_message: str,
                  stack_trace: Optional[str] = None,
                  context: Optional[Dict[str, Any]] = None):
        """Log system error"""
        data = {
            "error_type": error_type,
            "error_message": error_message
        }
        
        if stack_trace:
            data["stack_trace"] = stack_trace
        else:
            data["stack_trace"] = traceback.format_exc()
            
        if context:
            data["context"] = context
            
        self.log_event(
            AuditEventType.ERROR_OCCURRED,
            data,
            severity="ERROR"
        )
        
    def search_logs(self,
                    start_time: Optional[datetime] = None,
                    end_time: Optional[datetime] = None,
                    event_types: Optional[List[AuditEventType]] = None,
                    user_id: Optional[str] = None,
                    severity: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Search audit logs.
        
        Args:
            start_time: Start time filter
            end_time: End time filter
            event_types: Event types to include
            user_id: User ID filter
            severity: Severity filter
            
        Returns:
            List of matching audit entries
        """
        results = []
        
        try:
            # Get log files in time range
            log_files = self._get_log_files_in_range(start_time, end_time)
            
            for log_file in log_files:
                with open(log_file, 'r') as f:
                    for line in f:
                        try:
                            entry = json.loads(line.strip())
                            
                            # Apply filters
                            if event_types and entry.get("event_type") not in [e.value for e in event_types]:
                                continue
                                
                            if user_id and entry.get("user_id") != user_id:
                                continue
                                
                            if severity and entry.get("severity") != severity:
                                continue
                                
                            # Check time range
                            entry_time = datetime.fromisoformat(entry["timestamp"])
                            if start_time and entry_time < start_time:
                                continue
                            if end_time and entry_time > end_time:
                                continue
                                
                            results.append(entry)
                            
                        except json.JSONDecodeError:
                            continue
                            
        except Exception as e:
            logger.error(f"Error searching audit logs: {e}")
            
        return results
        
    def _get_current_log_file(self) -> Path:
        """Get current log file path"""
        date_str = datetime.now().strftime("%Y%m%d")
        return self.log_dir / f"audit_{date_str}.log"
        
    def _rotate_log_if_needed(self):
        """Rotate log file if size exceeded"""
        if self.current_log_size > self.max_log_size:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            new_name = self.log_dir / f"audit_{timestamp}_rotated.log"
            
            if self.current_log_file and self.current_log_file.exists():
                self.current_log_file.rename(new_name)
                
            self.current_log_file = None
            self.current_log_size = 0
            
    def _background_writer(self):
        """Background thread to write buffered events"""
        while True:
            try:
                # Wait a bit
                time.sleep(1)
                
                # Get events from buffer
                events_to_write = []
                with self.buffer_lock:
                    while self.event_buffer:
                        events_to_write.append(self.event_buffer.popleft())
                        
                if events_to_write:
                    self._write_events(events_to_write)
                    
                # Clean old logs
                self._clean_old_logs()
                
            except Exception as e:
                logger.error(f"Audit writer error: {e}")
                
    def _write_events(self, events: List[Dict[str, Any]]):
        """Write events to log file"""
        try:
            # Get current log file
            log_file = self._get_current_log_file()
            
            # Check rotation
            self._rotate_log_if_needed()
            
            # Write events
            with open(log_file, 'a') as f:
                for event in events:
                    line = json.dumps(event) + '\n'
                    f.write(line)
                    self.current_log_size += len(line.encode())
                    
            # Update current file reference
            self.current_log_file = log_file
            
        except Exception as e:
            logger.error(f"Failed to write audit events: {e}")
            
    def _clean_old_logs(self):
        """Remove logs older than retention period"""
        try:
            cutoff_time = time.time() - (self.retention_days * 24 * 60 * 60)
            
            for log_file in self.log_dir.glob("audit_*.log"):
                if log_file.stat().st_mtime < cutoff_time:
                    self.file_handler.secure_delete(log_file)
                    
        except Exception as e:
            logger.error(f"Failed to clean old logs: {e}")
            
    def _get_log_files_in_range(self,
                               start_time: Optional[datetime],
                               end_time: Optional[datetime]) -> List[Path]:
        """Get log files within time range"""
        log_files = []
        
        for log_file in sorted(self.log_dir.glob("audit_*.log")):
            # Extract date from filename
            try:
                date_part = log_file.stem.split('_')[1]
                file_date = datetime.strptime(date_part[:8], "%Y%m%d")
                
                if start_time and file_date.date() < start_time.date():
                    continue
                if end_time and file_date.date() > end_time.date():
                    continue
                    
                log_files.append(log_file)
                
            except (IndexError, ValueError):
                continue
                
        return log_files
        
    def get_statistics(self) -> Dict[str, Any]:
        """Get audit log statistics"""
        stats = {
            "total_events": 0,
            "events_by_type": {},
            "events_by_severity": {},
            "log_files": len(list(self.log_dir.glob("audit_*.log"))),
            "total_size_mb": 0
        }
        
        try:
            for log_file in self.log_dir.glob("audit_*.log"):
                stats["total_size_mb"] += log_file.stat().st_size / (1024 * 1024)
                
                with open(log_file, 'r') as f:
                    for line in f:
                        try:
                            entry = json.loads(line.strip())
                            stats["total_events"] += 1
                            
                            # Count by type
                            event_type = entry.get("event_type", "unknown")
                            stats["events_by_type"][event_type] = stats["events_by_type"].get(event_type, 0) + 1
                            
                            # Count by severity
                            severity = entry.get("severity", "INFO")
                            stats["events_by_severity"][severity] = stats["events_by_severity"].get(severity, 0) + 1
                            
                        except json.JSONDecodeError:
                            continue
                            
        except Exception as e:
            logger.error(f"Failed to get statistics: {e}")
            
        return stats

# Global audit logger instance
_audit_logger = None

def get_audit_logger() -> AuditLogger:
    """Get global audit logger instance"""
    global _audit_logger
    if _audit_logger is None:
        _audit_logger = AuditLogger()
    return _audit_logger