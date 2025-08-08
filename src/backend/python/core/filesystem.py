"""
Filesystem Utilities
====================

Cross-platform filesystem utilities for AI systems.
"""

import os
import shutil
import logging
from pathlib import Path
from typing import List, Optional, Union

logger = logging.getLogger(__name__)


class FileSystem:
    """Cross-platform filesystem utilities."""
    
    @staticmethod
    def create_directory(path: Union[str, Path]) -> bool:
        """
        Create directory if it doesn't exist.
        
        Args:
            path: Directory path to create
            
        Returns:
            True if successful, False otherwise
        """
        try:
            Path(path).mkdir(parents=True, exist_ok=True)
            return True
        except Exception as e:
            logger.error(f"Error creating directory {path}: {e}")
            return False
    
    @staticmethod
    def file_exists(path: Union[str, Path]) -> bool:
        """
        Check if file exists.
        
        Args:
            path: File path to check
            
        Returns:
            True if file exists, False otherwise
        """
        return Path(path).exists()
    
    @staticmethod
    def get_file_size(path: Union[str, Path]) -> int:
        """
        Get file size in bytes.
        
        Args:
            path: File path
            
        Returns:
            File size in bytes, -1 if error
        """
        try:
            return Path(path).stat().st_size
        except Exception as e:
            logger.error(f"Error getting file size for {path}: {e}")
            return -1
    
    @staticmethod
    def copy_file(src: Union[str, Path], dst: Union[str, Path]) -> bool:
        """
        Copy file from source to destination.
        
        Args:
            src: Source file path
            dst: Destination file path
            
        Returns:
            True if successful, False otherwise
        """
        try:
            shutil.copy2(src, dst)
            return True
        except Exception as e:
            logger.error(f"Error copying file from {src} to {dst}: {e}")
            return False
    
    @staticmethod
    def move_file(src: Union[str, Path], dst: Union[str, Path]) -> bool:
        """
        Move file from source to destination.
        
        Args:
            src: Source file path
            dst: Destination file path
            
        Returns:
            True if successful, False otherwise
        """
        try:
            shutil.move(src, dst)
            return True
        except Exception as e:
            logger.error(f"Error moving file from {src} to {dst}: {e}")
            return False
    
    @staticmethod
    def delete_file(path: Union[str, Path]) -> bool:
        """
        Delete file.
        
        Args:
            path: File path to delete
            
        Returns:
            True if successful, False otherwise
        """
        try:
            Path(path).unlink()
            return True
        except Exception as e:
            logger.error(f"Error deleting file {path}: {e}")
            return False
    
    @staticmethod
    def list_files(directory: Union[str, Path], pattern: str = "*") -> List[Path]:
        """
        List files in directory matching pattern.
        
        Args:
            directory: Directory to search
            pattern: File pattern to match
            
        Returns:
            List of matching file paths
        """
        try:
            dir_path = Path(directory)
            return list(dir_path.glob(pattern))
        except Exception as e:
            logger.error(f"Error listing files in {directory}: {e}")
            return []
    
    @staticmethod
    def get_temp_path() -> Path:
        """
        Get temporary directory path.
        
        Returns:
            Path to temporary directory
        """
        import tempfile
        return Path(tempfile.gettempdir())


# Global instance
filesystem = FileSystem()