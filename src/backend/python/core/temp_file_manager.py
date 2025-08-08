"""
Temporary file management system for Auriel AI.
Handles creation, tracking, and cleanup of temporary files.
"""

import os
import shutil
import tempfile
import threading
import time
from datetime import timedelta
from pathlib import Path
from typing import Dict, Optional, Set

from .logging import get_logger
from .security.secure_file_handler import SecureFileHandler

logger = get_logger(__name__)


class TempFileManager:
    """Manages temporary files with automatic cleanup and security."""

    def __init__(self, base_temp_dir: Optional[str] = None, cleanup_interval_hours: int = 24):
        """Initialize the temporary file manager.

        Args:
            base_temp_dir: Base directory for temp files (defaults to system temp)
            cleanup_interval_hours: Hours between automatic cleanup runs
        """
        self.base_temp_dir = Path(base_temp_dir) if base_temp_dir else Path(tempfile.gettempdir()) / "auriel_ai"
        self.cleanup_interval = timedelta(hours=cleanup_interval_hours)
        self.tracked_files: Set[Path] = set()
        self.tracked_dirs: Set[Path] = set()
        self._lock = threading.Lock()
        self._cleanup_thread = None
        self._stop_cleanup = threading.Event()
        self.secure_handler = SecureFileHandler()

        # Create base temp directory
        self.base_temp_dir.mkdir(parents=True, exist_ok=True)

        # Start cleanup thread
        self._start_cleanup_thread()

    def create_temp_file(
        self, prefix: str = "auriel_", suffix: str = "", subdir: Optional[str] = None, delete: bool = True
    ) -> Path:
        """Create a tracked temporary file.

        Args:
            prefix: Prefix for the temp file name
            suffix: Suffix for the temp file name
            subdir: Subdirectory within base temp dir
            delete: Whether to delete on cleanup

        Returns:
            Path to the created temp file
        """
        # Create subdirectory if specified
        if subdir:
            temp_dir = self.base_temp_dir / subdir
            temp_dir.mkdir(parents=True, exist_ok=True)
        else:
            temp_dir = self.base_temp_dir

        # Create temp file
        fd, temp_path = tempfile.mkstemp(prefix=prefix, suffix=suffix, dir=str(temp_dir))
        os.close(fd)  # Close the file descriptor

        temp_file = Path(temp_path)

        # Track the file
        if delete:
            with self._lock:
                self.tracked_files.add(temp_file)

        logger.debug(f"Created temp file: {temp_file}")
        return temp_file

    def create_temp_dir(self, prefix: str = "auriel_dir_", subdir: Optional[str] = None, delete: bool = True) -> Path:
        """Create a tracked temporary directory.

        Args:
            prefix: Prefix for the temp dir name
            subdir: Subdirectory within base temp dir
            delete: Whether to delete on cleanup

        Returns:
            Path to the created temp directory
        """
        # Create subdirectory if specified
        if subdir:
            parent_dir = self.base_temp_dir / subdir
            parent_dir.mkdir(parents=True, exist_ok=True)
        else:
            parent_dir = self.base_temp_dir

        # Create temp directory
        temp_dir = tempfile.mkdtemp(prefix=prefix, dir=str(parent_dir))
        temp_path = Path(temp_dir)

        # Track the directory
        if delete:
            with self._lock:
                self.tracked_dirs.add(temp_path)

        logger.debug(f"Created temp directory: {temp_path}")
        return temp_path

    def cleanup_old_files(self, max_age_hours: int = 48):
        """Clean up files older than specified hours.

        Args:
            max_age_hours: Maximum age in hours before deletion
        """
        logger.info(f"Cleaning up temp files older than {max_age_hours} hours")

        current_time = time.time()
        max_age_seconds = max_age_hours * 3600

        # Clean up tracked files
        with self._lock:
            files_to_remove = set()

            for file_path in self.tracked_files:
                try:
                    if file_path.exists():
                        file_age = current_time - file_path.stat().st_mtime
                        if file_age > max_age_seconds:
                            self.secure_handler.secure_delete(str(file_path))
                            files_to_remove.add(file_path)
                            logger.debug(f"Deleted old temp file: {file_path}")
                    else:
                        files_to_remove.add(file_path)
                except Exception as e:
                    logger.error(f"Error cleaning up file {file_path}: {e}")

            self.tracked_files -= files_to_remove

        # Clean up tracked directories
        with self._lock:
            dirs_to_remove = set()

            for dir_path in self.tracked_dirs:
                try:
                    if dir_path.exists():
                        dir_age = current_time - dir_path.stat().st_mtime
                        if dir_age > max_age_seconds:
                            shutil.rmtree(str(dir_path), ignore_errors=True)
                            dirs_to_remove.add(dir_path)
                            logger.debug(f"Deleted old temp directory: {dir_path}")
                    else:
                        dirs_to_remove.add(dir_path)
                except Exception as e:
                    logger.error(f"Error cleaning up directory {dir_path}: {e}")

            self.tracked_dirs -= dirs_to_remove

        # Clean up untracked files in base temp dir
        self._cleanup_untracked_files(max_age_seconds)

    def _cleanup_untracked_files(self, max_age_seconds: float):
        """Clean up untracked files in the base temp directory."""
        try:
            for item in self.base_temp_dir.iterdir():
                try:
                    item_age = time.time() - item.stat().st_mtime
                    if item_age > max_age_seconds:
                        if item.is_file():
                            item.unlink()
                            logger.debug(f"Deleted untracked temp file: {item}")
                        elif item.is_dir():
                            shutil.rmtree(str(item), ignore_errors=True)
                            logger.debug(f"Deleted untracked temp directory: {item}")
                except Exception as e:
                    logger.error(f"Error cleaning up untracked item {item}: {e}")
        except Exception as e:
            logger.error(f"Error scanning temp directory: {e}")

    def cleanup_all(self):
        """Clean up all tracked temporary files and directories."""
        logger.info("Cleaning up all tracked temp files")

        with self._lock:
            # Delete all tracked files
            for file_path in list(self.tracked_files):
                try:
                    if file_path.exists():
                        self.secure_handler.secure_delete(str(file_path))
                        logger.debug(f"Deleted temp file: {file_path}")
                except Exception as e:
                    logger.error(f"Error deleting file {file_path}: {e}")

            self.tracked_files.clear()

            # Delete all tracked directories
            for dir_path in list(self.tracked_dirs):
                try:
                    if dir_path.exists():
                        shutil.rmtree(str(dir_path), ignore_errors=True)
                        logger.debug(f"Deleted temp directory: {dir_path}")
                except Exception as e:
                    logger.error(f"Error deleting directory {dir_path}: {e}")

            self.tracked_dirs.clear()

    def _cleanup_thread_worker(self):
        """Worker thread for periodic cleanup."""
        while not self._stop_cleanup.is_set():
            try:
                # Wait for the cleanup interval or stop signal
                if self._stop_cleanup.wait(self.cleanup_interval.total_seconds()):
                    break

                # Perform cleanup
                self.cleanup_old_files()

            except Exception as e:
                logger.error(f"Error in cleanup thread: {e}")

    def _start_cleanup_thread(self):
        """Start the background cleanup thread."""
        if self._cleanup_thread is None or not self._cleanup_thread.is_alive():
            self._cleanup_thread = threading.Thread(
                target=self._cleanup_thread_worker, daemon=True, name="TempFileCleanup"
            )
            self._cleanup_thread.start()
            logger.info("Started temp file cleanup thread")

    def stop_cleanup_thread(self):
        """Stop the background cleanup thread."""
        if self._cleanup_thread and self._cleanup_thread.is_alive():
            self._stop_cleanup.set()
            self._cleanup_thread.join(timeout=5)
            logger.info("Stopped temp file cleanup thread")

    def get_temp_usage(self) -> Dict[str, int]:
        """Get current temporary file usage statistics.

        Returns:
            Dictionary with usage statistics
        """
        total_size = 0
        file_count = 0
        dir_count = 0

        try:
            for item in self.base_temp_dir.rglob("*"):
                if item.is_file():
                    total_size += item.stat().st_size
                    file_count += 1
                elif item.is_dir():
                    dir_count += 1
        except Exception as e:
            logger.error(f"Error calculating temp usage: {e}")

        return {
            "total_size_bytes": total_size,
            "total_size_mb": total_size / (1024 * 1024),
            "file_count": file_count,
            "dir_count": dir_count,
            "tracked_files": len(self.tracked_files),
            "tracked_dirs": len(self.tracked_dirs),
        }

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - cleanup all tracked files."""
        self.cleanup_all()
        self.stop_cleanup_thread()


# Global instance for easy access
_temp_manager = None


def get_temp_manager() -> TempFileManager:
    """Get the global temp file manager instance."""
    global _temp_manager
    if _temp_manager is None:
        _temp_manager = TempFileManager()
    return _temp_manager


# Example usage
if __name__ == "__main__":
    # Create temp manager
    manager = TempFileManager()

    # Create some temp files
    temp_file1 = manager.create_temp_file(prefix="test_", suffix=".txt")
    temp_file2 = manager.create_temp_file(prefix="video_", suffix=".mp4", subdir="videos")

    # Create temp directory
    temp_dir = manager.create_temp_dir(prefix="processing_")

    # Write some data
    temp_file1.write_text("Test data")

    # Get usage stats
    stats = manager.get_temp_usage()
    print(f"Temp usage: {stats}")

    # Cleanup old files
    manager.cleanup_old_files(max_age_hours=0)  # Clean up immediately for testing

    # Stop cleanup thread
    manager.stop_cleanup_thread()