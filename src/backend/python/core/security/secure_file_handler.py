"""Secure file handling utilities."""

import hashlib
import logging
import os
import shutil
import tempfile
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class SecureFileHandler:
    """Handles file operations securely."""

    # Maximum file sizes (in MB)
    MAX_VIDEO_SIZE_MB = 5000  # 5GB
    MAX_IMAGE_SIZE_MB = 50
    MAX_DOCUMENT_SIZE_MB = 100

    # Allowed MIME types
    ALLOWED_VIDEO_TYPES = {
        "video/mp4",
        "video/mpeg",
        "video/quicktime",
        "video/x-msvideo",
        "video/x-ms-wmv",
        "video/webm",
    }
    ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp", "image/bmp"}

    @staticmethod
    def calculate_file_hash(file_path: str, algorithm: str = "sha256") -> Optional[str]:
        """Calculate cryptographic hash of a file.

        Args:
            file_path: Path to file
            algorithm: Hash algorithm to use

        Returns:
            Hex digest of file hash or None on error
        """
        try:
            hash_func = hashlib.new(algorithm)
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_func.update(chunk)
            return hash_func.hexdigest()
        except Exception as e:
            logger.error(f"Error calculating file hash: {e}")
            return None

    @staticmethod
    def secure_move(src_path: str, dst_path: str, overwrite: bool = False) -> bool:
        """Securely move a file with validation.

        Args:
            src_path: Source file path
            dst_path: Destination file path
            overwrite: Whether to overwrite existing file

        Returns:
            True if successful, False otherwise
        """
        try:
            src = Path(src_path).resolve()
            dst = Path(dst_path).resolve()

            # Validate source exists
            if not src.exists():
                logger.error(f"Source file does not exist: {src}")
                return False

            # Check destination
            if dst.exists() and not overwrite:
                logger.error(f"Destination already exists: {dst}")
                return False

            # Create destination directory if needed
            dst.parent.mkdir(parents=True, exist_ok=True)

            # Move file
            shutil.move(str(src), str(dst))

            # Set secure permissions (owner read/write only)
            os.chmod(dst, 0o600)

            logger.info(f"Securely moved file from {src} to {dst}")
            return True

        except Exception as e:
            logger.error(f"Error moving file: {e}")
            return False

    @staticmethod
    def create_secure_temp_file(suffix: str = "", prefix: str = "auriel_") -> str:
        """Create a secure temporary file.

        Args:
            suffix: File suffix
            prefix: File prefix

        Returns:
            Path to temporary file
        """
        fd, path = tempfile.mkstemp(suffix=suffix, prefix=prefix)
        os.close(fd)

        # Set secure permissions
        os.chmod(path, 0o600)

        return path

    @staticmethod
    def validate_file_size(file_path: str, max_size_mb: float) -> bool:
        """Validate file size is within limits.

        Args:
            file_path: Path to file
            max_size_mb: Maximum size in megabytes

        Returns:
            True if within limits, False otherwise
        """
        try:
            size_mb = os.path.getsize(file_path) / (1024 * 1024)
            if size_mb > max_size_mb:
                logger.warning(f"File too large: {size_mb:.2f}MB > {max_size_mb}MB")
                return False
            return True
        except Exception as e:
            logger.error(f"Error checking file size: {e}")
            return False

    @staticmethod
    def secure_delete(file_path: str, overwrite_passes: int = 3) -> bool:
        """Securely delete a file by overwriting before removal.

        Args:
            file_path: Path to file to delete
            overwrite_passes: Number of overwrite passes

        Returns:
            True if successful, False otherwise
        """
        try:
            path = Path(file_path)
            if not path.exists():
                return True

            if not path.is_file():
                logger.error(f"Not a file: {file_path}")
                return False

            file_size = path.stat().st_size

            # Overwrite file contents
            with open(file_path, "ba+", buffering=0) as f:
                for _ in range(overwrite_passes):
                    f.seek(0)
                    f.write(os.urandom(file_size))
                    f.flush()
                    os.fsync(f.fileno())

            # Remove the file
            os.remove(file_path)
            logger.info(f"Securely deleted file: {file_path}")
            return True

        except Exception as e:
            logger.error(f"Error securely deleting file: {e}")
            return False

    @staticmethod
    def check_file_integrity(file_path: str, expected_hash: str, algorithm: str = "sha256") -> bool:
        """Verify file integrity using hash.

        Args:
            file_path: Path to file
            expected_hash: Expected hash value
            algorithm: Hash algorithm used

        Returns:
            True if integrity check passes, False otherwise
        """
        actual_hash = SecureFileHandler.calculate_file_hash(file_path, algorithm)
        if actual_hash is None:
            return False

        if actual_hash != expected_hash:
            logger.warning(f"File integrity check failed for {file_path}")
            return False

        return True