"""
Cross-platform file operations.
Provides safe, platform-aware file operations.
"""

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
from .paths import SafePath, PathManager
from .permissions import PermissionManager
from ..platform.detector import PlatformDetector


class FileOperations:
    """Platform-aware file operations."""
    
    def __init__(self):
        """Initialize file operations manager."""
        self.detector = PlatformDetector()
        self.path_manager = PathManager()
        self.permission_manager = PermissionManager()
    
    def safe_write(self, path: Union[str, Path], content: Union[str, bytes], 
                   mode: str = 'w', encoding: str = 'utf-8', atomic: bool = True) -> None:
        """Safely write content to file with optional atomic operation."""
        path = self.path_manager.validate_path(path)
        
        # Ensure parent directory exists and is writable
        self.permission_manager.ensure_parent_writable(path)
        
        if atomic:
            # Write to temporary file first, then rename
            temp_path = path.with_suffix(path.suffix + '.tmp')
            try:
                if isinstance(content, str):
                    temp_path.write_text(content, encoding=encoding)
                else:
                    temp_path.write_bytes(content)
                
                # Copy permissions from original if it exists
                if path.exists():
                    self.permission_manager.copy_permissions(path, temp_path)
                
                # Atomic rename
                temp_path.replace(path)
            except Exception:
                # Clean up temp file on error
                if temp_path.exists():
                    temp_path.unlink()
                raise
        else:
            # Direct write
            if isinstance(content, str):
                path.write_text(content, encoding=encoding)
            else:
                path.write_bytes(content)
    
    def safe_read(self, path: Union[str, Path], mode: str = 'r', 
                  encoding: str = 'utf-8') -> Union[str, bytes]:
        """Safely read content from file."""
        path = self.path_manager.validate_path(path)
        
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")
        
        if not self.permission_manager.is_readable(path):
            raise PermissionError(f"File not readable: {path}")
        
        if 'b' in mode:
            return path.read_bytes()
        else:
            return path.read_text(encoding=encoding)
    
    def safe_copy(self, source: Union[str, Path], destination: Union[str, Path], 
                  preserve_metadata: bool = True) -> SafePath:
        """Safely copy file with optional metadata preservation."""
        source_path = self.path_manager.validate_path(source)
        dest_path = self.path_manager.validate_path(destination)
        
        if not source_path.exists():
            raise FileNotFoundError(f"Source file not found: {source_path}")
        
        # Ensure destination parent exists
        self.permission_manager.ensure_parent_writable(dest_path)
        
        if preserve_metadata:
            shutil.copy2(source_path, dest_path)
        else:
            shutil.copy(source_path, dest_path)
        
        return dest_path
    
    def safe_move(self, source: Union[str, Path], destination: Union[str, Path]) -> SafePath:
        """Safely move file or directory."""
        source_path = self.path_manager.validate_path(source)
        dest_path = self.path_manager.validate_path(destination)
        
        if not source_path.exists():
            raise FileNotFoundError(f"Source not found: {source_path}")
        
        # Ensure destination parent exists
        self.permission_manager.ensure_parent_writable(dest_path)
        
        shutil.move(str(source_path), str(dest_path))
        return dest_path
    
    def safe_delete(self, path: Union[str, Path], recursive: bool = False) -> None:
        """Safely delete file or directory."""
        path = self.path_manager.validate_path(path)
        
        if not path.exists():
            return
        
        if path.is_dir():
            if recursive:
                shutil.rmtree(path)
            else:
                path.rmdir()
        else:
            path.unlink()
    
    def create_directory(self, path: Union[str, Path], parents: bool = True, 
                        exist_ok: bool = True, private: bool = False) -> SafePath:
        """Create directory with proper permissions."""
        path = self.path_manager.validate_path(path)
        path.mkdir(parents=parents, exist_ok=exist_ok)
        
        if private:
            self.permission_manager.set_private(path)
        
        return path
    
    def get_file_hash(self, path: Union[str, Path], algorithm: str = 'sha256') -> str:
        """Calculate file hash."""
        path = self.path_manager.validate_path(path)
        
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")
        
        hash_obj = hashlib.new(algorithm)
        with path.open('rb') as f:
            while chunk := f.read(8192):
                hash_obj.update(chunk)
        
        return hash_obj.hexdigest()
    
    def compare_files(self, path1: Union[str, Path], path2: Union[str, Path]) -> bool:
        """Compare two files for equality."""
        path1 = self.path_manager.validate_path(path1)
        path2 = self.path_manager.validate_path(path2)
        
        if not path1.exists() or not path2.exists():
            return False
        
        # Quick size check
        if path1.stat().st_size != path2.stat().st_size:
            return False
        
        # Compare by hash
        return self.get_file_hash(path1) == self.get_file_hash(path2)
    
    def write_json(self, path: Union[str, Path], data: Any, indent: int = 2, 
                   atomic: bool = True) -> None:
        """Write JSON data to file."""
        content = json.dumps(data, indent=indent)
        self.safe_write(path, content, atomic=atomic)
    
    def read_json(self, path: Union[str, Path]) -> Any:
        """Read JSON data from file."""
        content = self.safe_read(path)
        return json.loads(content)
    
    def create_symlink(self, source: Union[str, Path], link_path: Union[str, Path]) -> SafePath:
        """Create symbolic link (where supported)."""
        source_path = self.path_manager.validate_path(source)
        link = self.path_manager.validate_path(link_path)
        
        if self.detector.is_windows:
            # Windows requires admin rights for symlinks in most cases
            try:
                link.symlink_to(source_path)
            except OSError:
                # Fall back to junction for directories on Windows
                if source_path.is_dir():
                    import subprocess
                    subprocess.run(['cmd', '/c', 'mklink', '/J', str(link), str(source_path)], 
                                 check=True)
                else:
                    raise
        else:
            link.symlink_to(source_path)
        
        return link
    
    def get_disk_usage(self, path: Union[str, Path] = '.') -> Dict[str, int]:
        """Get disk usage statistics for a path."""
        path = self.path_manager.validate_path(path)
        
        if path.is_file():
            path = path.parent
        
        usage = shutil.disk_usage(path)
        return {
            'total': usage.total,
            'used': usage.used,
            'free': usage.free,
            'percent': (usage.used / usage.total) * 100 if usage.total > 0 else 0
        }