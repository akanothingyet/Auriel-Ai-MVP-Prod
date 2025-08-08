"""
Cross-platform file permissions management.
Handles file permissions in a platform-agnostic way.
"""

import os
import stat
from pathlib import Path
from typing import Optional, Union
from ..platform.detector import PlatformDetector


class PermissionManager:
    """Manages file permissions across platforms."""
    
    def __init__(self):
        """Initialize permission manager."""
        self.detector = PlatformDetector()
    
    def make_executable(self, path: Union[str, Path]) -> None:
        """Make a file executable on the current platform."""
        path = Path(path)
        
        if self.detector.is_windows:
            # Windows doesn't use traditional Unix permissions
            # Files are executable based on extension
            return
        
        # Unix-like systems (macOS, Linux)
        current_permissions = path.stat().st_mode
        path.chmod(current_permissions | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    
    def make_readonly(self, path: Union[str, Path]) -> None:
        """Make a file read-only."""
        path = Path(path)
        
        if self.detector.is_windows:
            # Windows read-only attribute
            import ctypes
            kernel32 = ctypes.windll.kernel32
            attrs = kernel32.GetFileAttributesW(str(path))
            kernel32.SetFileAttributesW(str(path), attrs | 0x1)  # FILE_ATTRIBUTE_READONLY
        else:
            # Unix-like systems
            current_permissions = path.stat().st_mode
            # Remove write permissions for all
            new_permissions = current_permissions & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH)
            path.chmod(new_permissions)
    
    def make_writable(self, path: Union[str, Path]) -> None:
        """Make a file writable."""
        path = Path(path)
        
        if self.detector.is_windows:
            # Remove Windows read-only attribute
            import ctypes
            kernel32 = ctypes.windll.kernel32
            attrs = kernel32.GetFileAttributesW(str(path))
            kernel32.SetFileAttributesW(str(path), attrs & ~0x1)  # Remove FILE_ATTRIBUTE_READONLY
        else:
            # Unix-like systems
            current_permissions = path.stat().st_mode
            # Add write permission for owner
            path.chmod(current_permissions | stat.S_IWUSR)
    
    def set_private(self, path: Union[str, Path]) -> None:
        """Set file permissions to be accessible only by owner."""
        path = Path(path)
        
        if self.detector.is_windows:
            # Windows doesn't have the same permission model
            # This would require ACL manipulation
            return
        
        # Unix-like systems: 600 for files, 700 for directories
        if path.is_dir():
            path.chmod(stat.S_IRUSR | stat.S_IWUSR | stat.S_IXUSR)
        else:
            path.chmod(stat.S_IRUSR | stat.S_IWUSR)
    
    def get_permissions_string(self, path: Union[str, Path]) -> str:
        """Get human-readable permissions string."""
        path = Path(path)
        
        if self.detector.is_windows:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            attrs = kernel32.GetFileAttributesW(str(path))
            
            attributes = []
            if attrs & 0x1:  # FILE_ATTRIBUTE_READONLY
                attributes.append("READONLY")
            if attrs & 0x2:  # FILE_ATTRIBUTE_HIDDEN
                attributes.append("HIDDEN")
            if attrs & 0x4:  # FILE_ATTRIBUTE_SYSTEM
                attributes.append("SYSTEM")
            
            return " ".join(attributes) if attributes else "NORMAL"
        
        # Unix-like systems
        mode = path.stat().st_mode
        permissions = stat.filemode(mode)
        return permissions
    
    def copy_permissions(self, source: Union[str, Path], destination: Union[str, Path]) -> None:
        """Copy permissions from source to destination file."""
        source_path = Path(source)
        dest_path = Path(destination)
        
        if self.detector.is_windows:
            # Copy Windows file attributes
            import ctypes
            kernel32 = ctypes.windll.kernel32
            attrs = kernel32.GetFileAttributesW(str(source_path))
            kernel32.SetFileAttributesW(str(dest_path), attrs)
        else:
            # Copy Unix permissions
            source_stat = source_path.stat()
            dest_path.chmod(source_stat.st_mode)
    
    def is_executable(self, path: Union[str, Path]) -> bool:
        """Check if a file is executable."""
        path = Path(path)
        
        if self.detector.is_windows:
            # Check file extension
            executable_extensions = {'.exe', '.bat', '.cmd', '.com', '.ps1'}
            return path.suffix.lower() in executable_extensions
        
        # Unix-like systems
        return os.access(path, os.X_OK)
    
    def is_writable(self, path: Union[str, Path]) -> bool:
        """Check if a file/directory is writable."""
        path = Path(path)
        return os.access(path, os.W_OK)
    
    def is_readable(self, path: Union[str, Path]) -> bool:
        """Check if a file/directory is readable."""
        path = Path(path)
        return os.access(path, os.R_OK)
    
    def ensure_parent_writable(self, path: Union[str, Path]) -> None:
        """Ensure parent directory is writable for file creation."""
        path = Path(path)
        parent = path.parent
        
        if not parent.exists():
            parent.mkdir(parents=True, exist_ok=True)
        elif not self.is_writable(parent):
            self.make_writable(parent)