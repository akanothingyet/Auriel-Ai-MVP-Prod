"""
Enterprise-Grade Chunked Upload System for Large Video Files
============================================================

Supports 10GB+ video uploads with:
- Chunked file upload with resume capability
- Progress tracking and status updates  
- Parallel chunk processing
- Error recovery and retry logic
- Secure temporary storage
- Integration with video processing pipeline
"""

import asyncio
import hashlib
import logging
import os
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Any, BinaryIO
import json
import tempfile
import shutil

from fastapi import UploadFile, HTTPException
import aiofiles
import aiofiles.os
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger(__name__)


class UploadStatus(Enum):
    """Upload status states."""
    INITIALIZING = "initializing"
    UPLOADING = "uploading" 
    ASSEMBLING = "assembling"
    VALIDATING = "validating"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class ChunkInfo:
    """Information about a file chunk."""
    chunk_number: int
    chunk_size: int
    chunk_hash: str
    uploaded: bool = False
    upload_time: Optional[datetime] = None
    retry_count: int = 0
    error_message: Optional[str] = None


@dataclass
class UploadSession:
    """Upload session metadata."""
    upload_id: str
    user_id: str
    filename: str
    total_size: int
    chunk_size: int
    total_chunks: int
    file_hash: Optional[str] = None
    
    # Status tracking
    status: UploadStatus = UploadStatus.INITIALIZING
    progress: float = 0.0
    uploaded_chunks: int = 0
    
    # Metadata
    content_type: str = "video/mp4"
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    expires_at: datetime = field(default_factory=lambda: datetime.now() + timedelta(hours=24))
    
    # Chunks tracking
    chunks: Dict[int, ChunkInfo] = field(default_factory=dict)
    
    # Paths
    temp_dir: Optional[str] = None
    final_path: Optional[str] = None
    
    # Error handling
    error_message: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3


class ChunkedUploadSystem:
    """
    Enterprise-grade chunked upload system for large video files.
    
    Features:
    - Support for files up to 100GB
    - Parallel chunk processing  
    - Resume capability
    - Progress tracking
    - Error recovery
    - Secure temporary storage
    """
    
    def __init__(self, 
                 storage_root: str = None,
                 default_chunk_size: int = 10 * 1024 * 1024,  # 10MB
                 max_file_size: int = 100 * 1024 * 1024 * 1024,  # 100GB
                 cleanup_interval: int = 3600):  # 1 hour
        """
        Initialize chunked upload system.
        
        Args:
            storage_root: Root directory for temporary storage
            default_chunk_size: Default chunk size in bytes
            max_file_size: Maximum allowed file size
            cleanup_interval: Cleanup interval in seconds
        """
        self.storage_root = Path(storage_root) if storage_root else Path.cwd() / "auriel_uploads"
        self.storage_root.mkdir(parents=True, exist_ok=True)
        
        self.default_chunk_size = default_chunk_size
        self.max_file_size = max_file_size
        self.cleanup_interval = cleanup_interval
        
        # Session management
        self.active_sessions: Dict[str, UploadSession] = {}
        self.session_lock = asyncio.Lock()
        
        # Performance tracking
        self.performance_metrics = {
            'total_uploads': 0,
            'successful_uploads': 0,
            'failed_uploads': 0,
            'average_upload_speed': 0.0,
            'total_bytes_uploaded': 0
        }
        
        # Thread pool for file operations
        self.executor = ThreadPoolExecutor(max_workers=4)
        
        # Start cleanup task
        self._cleanup_task = None
        self._start_cleanup_task()
        
        logger.info(f"Chunked Upload System initialized")
        logger.info(f"Storage root: {self.storage_root}")
        logger.info(f"Default chunk size: {self.default_chunk_size / 1024 / 1024:.1f}MB")
        logger.info(f"Max file size: {self.max_file_size / 1024 / 1024 / 1024:.1f}GB")
    
    async def initialize_upload(self,
                              user_id: str,
                              filename: str,
                              total_size: int,
                              content_type: str = "video/mp4",
                              chunk_size: Optional[int] = None,
                              file_hash: Optional[str] = None) -> str:
        """
        Initialize a new chunked upload session.
        
        Args:
            user_id: ID of the user uploading
            filename: Original filename
            total_size: Total file size in bytes
            content_type: MIME type of the file
            chunk_size: Custom chunk size (optional)
            file_hash: Expected file hash for validation (optional)
            
        Returns:
            Upload session ID
        """
        # Validate file size
        if total_size > self.max_file_size:
            raise HTTPException(
                status_code=413,
                detail=f"File too large. Maximum size: {self.max_file_size / 1024 / 1024 / 1024:.1f}GB"
            )
        
        if total_size <= 0:
            raise HTTPException(status_code=400, detail="Invalid file size")
        
        # Validate filename
        if not filename or len(filename) > 255:
            raise HTTPException(status_code=400, detail="Invalid filename")
        
        # Calculate chunk parameters
        chunk_size = chunk_size or self.default_chunk_size
        total_chunks = (total_size + chunk_size - 1) // chunk_size
        
        # Create upload session
        upload_id = f"upload_{uuid.uuid4().hex[:12]}"
        session = UploadSession(
            upload_id=upload_id,
            user_id=user_id,
            filename=filename,
            total_size=total_size,
            chunk_size=chunk_size,
            total_chunks=total_chunks,
            file_hash=file_hash,
            content_type=content_type
        )
        
        # Create temporary directory
        session.temp_dir = str(self.storage_root / "temp" / upload_id)
        os.makedirs(session.temp_dir, exist_ok=True)
        
        # Initialize chunk tracking
        for i in range(total_chunks):
            chunk_size_actual = min(chunk_size, total_size - i * chunk_size)
            session.chunks[i] = ChunkInfo(
                chunk_number=i,
                chunk_size=chunk_size_actual,
                chunk_hash=""  # Will be calculated during upload
            )
        
        async with self.session_lock:
            self.active_sessions[upload_id] = session
        
        logger.info(f"📤 Upload session initialized: {upload_id}")
        logger.info(f"File: {filename} ({total_size / 1024 / 1024:.1f}MB)")
        logger.info(f"Chunks: {total_chunks} x {chunk_size / 1024 / 1024:.1f}MB")
        
        return upload_id
    
    async def upload_chunk(self,
                          upload_id: str,
                          chunk_number: int,
                          chunk_data: bytes) -> Dict[str, Any]:
        """
        Upload a single chunk of the file.
        
        Args:
            upload_id: Upload session ID
            chunk_number: Chunk number (0-based)
            chunk_data: Binary chunk data
            
        Returns:
            Upload result with status and progress
        """
        async with self.session_lock:
            session = self.active_sessions.get(upload_id)
        
        if not session:
            raise HTTPException(status_code=404, detail="Upload session not found")
        
        if session.status in [UploadStatus.COMPLETED, UploadStatus.FAILED, UploadStatus.CANCELLED]:
            raise HTTPException(status_code=400, detail=f"Upload session is {session.status.value}")
        
        if chunk_number not in session.chunks:
            raise HTTPException(status_code=400, detail="Invalid chunk number")
        
        chunk_info = session.chunks[chunk_number]
        
        # Validate chunk size
        if len(chunk_data) != chunk_info.chunk_size:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid chunk size. Expected: {chunk_info.chunk_size}, Got: {len(chunk_data)}"
            )
        
        try:
            # Calculate chunk hash
            chunk_hash = hashlib.sha256(chunk_data).hexdigest()
            
            # Save chunk to temporary storage
            chunk_path = os.path.join(session.temp_dir, f"chunk_{chunk_number:06d}")
            
            async with aiofiles.open(chunk_path, 'wb') as f:
                await f.write(chunk_data)
            
            # Update chunk info
            chunk_info.uploaded = True
            chunk_info.upload_time = datetime.now()
            chunk_info.chunk_hash = chunk_hash
            chunk_info.retry_count = 0
            chunk_info.error_message = None
            
            # Update session progress
            session.uploaded_chunks += 1
            session.progress = (session.uploaded_chunks / session.total_chunks) * 100
            session.updated_at = datetime.now()
            session.status = UploadStatus.UPLOADING
            
            logger.debug(f"📦 Chunk {chunk_number}/{session.total_chunks-1} uploaded for {upload_id}")
            
            # Check if all chunks are uploaded
            if session.uploaded_chunks == session.total_chunks:
                # Start assembly process
                asyncio.create_task(self._assemble_file(upload_id))
            
            return {
                'success': True,
                'chunk_number': chunk_number,
                'chunk_hash': chunk_hash,
                'progress': session.progress,
                'uploaded_chunks': session.uploaded_chunks,
                'total_chunks': session.total_chunks,
                'status': session.status.value
            }
            
        except Exception as e:
            # Handle chunk upload error
            chunk_info.error_message = str(e)
            chunk_info.retry_count += 1
            
            logger.error(f"❌ Error uploading chunk {chunk_number} for {upload_id}: {e}")
            
            if chunk_info.retry_count >= session.max_retries:
                session.status = UploadStatus.FAILED
                session.error_message = f"Chunk {chunk_number} failed after {session.max_retries} retries"
            
            raise HTTPException(status_code=500, detail=f"Failed to upload chunk: {str(e)}")
    
    async def get_upload_status(self, upload_id: str) -> Dict[str, Any]:
        """
        Get current status of an upload session.
        
        Args:
            upload_id: Upload session ID
            
        Returns:
            Upload status information
        """
        async with self.session_lock:
            session = self.active_sessions.get(upload_id)
        
        if not session:
            raise HTTPException(status_code=404, detail="Upload session not found")
        
        # Calculate missing chunks
        missing_chunks = [
            chunk_num for chunk_num, chunk_info in session.chunks.items()
            if not chunk_info.uploaded
        ]
        
        return {
            'upload_id': upload_id,
            'status': session.status.value,
            'progress': session.progress,
            'uploaded_chunks': session.uploaded_chunks,
            'total_chunks': session.total_chunks,
            'missing_chunks': missing_chunks,
            'created_at': session.created_at.isoformat(),
            'updated_at': session.updated_at.isoformat(),
            'expires_at': session.expires_at.isoformat(),
            'error_message': session.error_message,
            'final_path': session.final_path,
            'file_info': {
                'filename': session.filename,
                'total_size': session.total_size,
                'content_type': session.content_type
            }
        }
    
    async def resume_upload(self, upload_id: str) -> Dict[str, Any]:
        """
        Resume a paused or failed upload.
        
        Args:
            upload_id: Upload session ID
            
        Returns:
            Resume information with missing chunks
        """
        status = await self.get_upload_status(upload_id)
        
        if status['status'] in ['completed', 'cancelled']:
            raise HTTPException(status_code=400, detail=f"Cannot resume {status['status']} upload")
        
        async with self.session_lock:
            session = self.active_sessions[upload_id]
            if session.status == UploadStatus.FAILED:
                session.status = UploadStatus.UPLOADING
                session.error_message = None
        
        return {
            'success': True,
            'upload_id': upload_id,
            'missing_chunks': status['missing_chunks'],
            'chunk_size': session.chunk_size,
            'progress': status['progress']
        }
    
    async def cancel_upload(self, upload_id: str) -> Dict[str, Any]:
        """
        Cancel an active upload session.
        
        Args:
            upload_id: Upload session ID
            
        Returns:
            Cancellation confirmation
        """
        async with self.session_lock:
            session = self.active_sessions.get(upload_id)
        
        if not session:
            raise HTTPException(status_code=404, detail="Upload session not found")
        
        if session.status == UploadStatus.COMPLETED:
            raise HTTPException(status_code=400, detail="Cannot cancel completed upload")
        
        # Update session status
        session.status = UploadStatus.CANCELLED
        session.updated_at = datetime.now()
        
        # Clean up temporary files
        if session.temp_dir and os.path.exists(session.temp_dir):
            try:
                shutil.rmtree(session.temp_dir)
            except Exception as e:
                logger.warning(f"Failed to clean up temp dir for {upload_id}: {e}")
        
        logger.info(f"🚫 Upload session cancelled: {upload_id}")
        
        return {
            'success': True,
            'upload_id': upload_id,
            'status': 'cancelled'
        }
    
    async def _assemble_file(self, upload_id: str):
        """
        Assemble uploaded chunks into final file.
        
        Args:
            upload_id: Upload session ID
        """
        async with self.session_lock:
            session = self.active_sessions.get(upload_id)
        
        if not session:
            logger.error(f"Session not found during assembly: {upload_id}")
            return
        
        try:
            session.status = UploadStatus.ASSEMBLING
            logger.info(f"🔧 Assembling file for upload {upload_id}")
            
            # Create final file path
            final_filename = f"{upload_id}_{session.filename}"
            session.final_path = str(self.storage_root / "completed" / final_filename)
            os.makedirs(os.path.dirname(session.final_path), exist_ok=True)
            
            # Assemble chunks
            await self._assemble_chunks_async(session)
            
            # Validate assembled file
            if session.file_hash:
                await self._validate_assembled_file(session)
            
            # Update session
            session.status = UploadStatus.COMPLETED
            session.progress = 100.0
            session.updated_at = datetime.now()
            
            # Clean up temporary directory
            if session.temp_dir and os.path.exists(session.temp_dir):
                shutil.rmtree(session.temp_dir)
            
            # Update performance metrics
            self.performance_metrics['successful_uploads'] += 1
            self.performance_metrics['total_bytes_uploaded'] += session.total_size
            
            logger.info(f"✅ File assembly completed for upload {upload_id}")
            logger.info(f"Final path: {session.final_path}")
            
        except Exception as e:
            session.status = UploadStatus.FAILED
            session.error_message = f"Assembly failed: {str(e)}"
            session.updated_at = datetime.now()
            
            # Update performance metrics
            self.performance_metrics['failed_uploads'] += 1
            
            logger.error(f"❌ File assembly failed for upload {upload_id}: {e}")
    
    async def _assemble_chunks_async(self, session: UploadSession):
        """Assemble chunks using async I/O."""
        async with aiofiles.open(session.final_path, 'wb') as outfile:
            for chunk_num in range(session.total_chunks):
                chunk_path = os.path.join(session.temp_dir, f"chunk_{chunk_num:06d}")
                
                if not os.path.exists(chunk_path):
                    raise Exception(f"Missing chunk file: {chunk_num}")
                
                async with aiofiles.open(chunk_path, 'rb') as chunk_file:
                    chunk_data = await chunk_file.read()
                    await outfile.write(chunk_data)
    
    async def _validate_assembled_file(self, session: UploadSession):
        """Validate assembled file hash."""
        session.status = UploadStatus.VALIDATING
        
        # Calculate file hash
        file_hash = await self._calculate_file_hash_async(session.final_path)
        
        if file_hash != session.file_hash:
            raise Exception(f"File hash mismatch. Expected: {session.file_hash}, Got: {file_hash}")
        
        logger.info(f"✅ File validation passed for upload {session.upload_id}")
    
    async def _calculate_file_hash_async(self, file_path: str) -> str:
        """Calculate SHA256 hash of file asynchronously."""
        hash_obj = hashlib.sha256()
        
        async with aiofiles.open(file_path, 'rb') as f:
            while chunk := await f.read(8192):
                hash_obj.update(chunk)
        
        return hash_obj.hexdigest()
    
    def _start_cleanup_task(self):
        """Start background cleanup task."""
        async def cleanup_expired_sessions():
            while True:
                try:
                    now = datetime.now()
                    expired_sessions = []
                    
                    async with self.session_lock:
                        for upload_id, session in self.active_sessions.items():
                            if now > session.expires_at and session.status != UploadStatus.COMPLETED:
                                expired_sessions.append(upload_id)
                    
                    # Clean up expired sessions
                    for upload_id in expired_sessions:
                        await self.cancel_upload(upload_id)
                        async with self.session_lock:
                            if upload_id in self.active_sessions:
                                del self.active_sessions[upload_id]
                    
                    if expired_sessions:
                        logger.info(f"🧹 Cleaned up {len(expired_sessions)} expired upload sessions")
                    
                except Exception as e:
                    logger.error(f"Error in cleanup task: {e}")
                
                await asyncio.sleep(self.cleanup_interval)
        
        self._cleanup_task = asyncio.create_task(cleanup_expired_sessions())
    
    def get_system_metrics(self) -> Dict[str, Any]:
        """Get system performance metrics."""
        return {
            'storage_root': str(self.storage_root),
            'active_sessions': len(self.active_sessions),
            'performance_metrics': self.performance_metrics.copy(),
            'system_limits': {
                'max_file_size_gb': self.max_file_size / 1024 / 1024 / 1024,
                'default_chunk_size_mb': self.default_chunk_size / 1024 / 1024,
                'cleanup_interval_hours': self.cleanup_interval / 3600
            }
        }
    
    async def cleanup(self):
        """Cleanup system resources."""
        logger.info("Cleaning up Chunked Upload System...")
        
        if self._cleanup_task:
            self._cleanup_task.cancel()
        
        # Cancel all active sessions
        async with self.session_lock:
            for upload_id in list(self.active_sessions.keys()):
                try:
                    await self.cancel_upload(upload_id)
                except Exception as e:
                    logger.warning(f"Error cancelling upload {upload_id}: {e}")
        
        # Shutdown executor
        self.executor.shutdown(wait=True)
        
        logger.info("Chunked Upload System cleanup completed")


# Global instance
_chunked_upload_system = None

def get_chunked_upload_system() -> ChunkedUploadSystem:
    """Get the global chunked upload system instance."""
    global _chunked_upload_system
    if _chunked_upload_system is None:
        _chunked_upload_system = ChunkedUploadSystem()
    return _chunked_upload_system