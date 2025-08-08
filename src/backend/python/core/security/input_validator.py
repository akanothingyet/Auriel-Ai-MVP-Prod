"""Input validation and sanitization utilities."""

import logging
import re
from pathlib import Path
from typing import Any, List, Optional

logger = logging.getLogger(__name__)


class InputValidator:
    """Validates and sanitizes user inputs."""

    # Regex patterns for validation
    FILENAME_PATTERN = re.compile(r"^[a-zA-Z0-9_\-\.]+$")
    EMAIL_PATTERN = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")
    URL_PATTERN = re.compile(
        r"^https?://"  # http:// or https://
        r"(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|"  # domain...
        r"localhost|"  # localhost...
        r"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})"  # ...or ip
        r"(?::\d+)?"  # optional port
        r"(?:/?|[/?]\S+)$",
        re.IGNORECASE,
    )

    @staticmethod
    def validate_filename(filename: str, allowed_extensions: Optional[List[str]] = None) -> bool:
        """Validate filename for security.

        Args:
            filename: Filename to validate
            allowed_extensions: List of allowed file extensions

        Returns:
            True if valid, False otherwise
        """
        if not filename or len(filename) > 255:
            return False

        # Check for path traversal attempts
        if any(char in filename for char in ["..", "/", "\\", "\x00"]):
            logger.warning(f"Path traversal attempt detected: {filename}")
            return False

        # Check filename pattern
        if not InputValidator.FILENAME_PATTERN.match(filename):
            return False

        # Check extension if specified
        if allowed_extensions:
            ext = Path(filename).suffix.lower()
            if ext not in allowed_extensions:
                return False

        return True

    @staticmethod
    def sanitize_path(path: str, base_path: str) -> Optional[str]:
        """Sanitize file path to prevent directory traversal.

        Args:
            path: Path to sanitize
            base_path: Base directory that path must be within

        Returns:
            Sanitized absolute path or None if invalid
        """
        try:
            # Resolve to absolute path
            abs_path = Path(path).resolve()
            abs_base = Path(base_path).resolve()

            # Check if path is within base directory
            if not str(abs_path).startswith(str(abs_base)):
                logger.warning(f"Path escape attempt: {path}")
                return None

            return str(abs_path)
        except Exception as e:
            logger.error(f"Error sanitizing path: {e}")
            return None

    @staticmethod
    def validate_email(email: str) -> bool:
        """Validate email address format.

        Args:
            email: Email address to validate

        Returns:
            True if valid, False otherwise
        """
        if not email or len(email) > 254:
            return False

        return bool(InputValidator.EMAIL_PATTERN.match(email))

    @staticmethod
    def validate_url(url: str, allowed_schemes: Optional[List[str]] = None) -> bool:
        """Validate URL format and scheme.

        Args:
            url: URL to validate
            allowed_schemes: List of allowed URL schemes (default: ['http', 'https'])

        Returns:
            True if valid, False otherwise
        """
        if not url or len(url) > 2048:
            return False

        if allowed_schemes is None:
            allowed_schemes = ["http", "https"]

        # Check basic URL format
        if not InputValidator.URL_PATTERN.match(url):
            return False

        # Check scheme
        scheme = url.split("://")[0].lower()
        if scheme not in allowed_schemes:
            return False

        return True

    @staticmethod
    def sanitize_string(text: str, max_length: int = 1000) -> str:
        """Sanitize string input by removing dangerous characters.

        Args:
            text: Text to sanitize
            max_length: Maximum allowed length

        Returns:
            Sanitized text
        """
        if not text:
            return ""

        # Truncate to max length
        text = text[:max_length]

        # Remove null bytes
        text = text.replace("\x00", "")

        # Remove control characters except newline and tab
        text = "".join(char for char in text if ord(char) >= 32 or char in "\n\t")

        return text.strip()

    @staticmethod
    def validate_json_size(json_data: Any, max_size_mb: float = 10.0) -> bool:
        """Validate JSON data size to prevent DoS.

        Args:
            json_data: JSON data to validate
            max_size_mb: Maximum size in megabytes

        Returns:
            True if within size limit, False otherwise
        """
        try:
            import json

            json_str = json.dumps(json_data)
            size_mb = len(json_str.encode("utf-8")) / (1024 * 1024)

            if size_mb > max_size_mb:
                logger.warning(f"JSON data too large: {size_mb:.2f}MB > {max_size_mb}MB")
                return False

            return True
        except Exception as e:
            logger.error(f"Error validating JSON size: {e}")
            return False