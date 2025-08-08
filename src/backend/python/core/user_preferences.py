"""
User preferences management system for Auriel AI.
Handles user-specific settings with secure storage and validation.
"""

import json
import os
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

from .logging import get_logger
from .security.input_validator import InputValidator

logger = get_logger(__name__)


class PreferenceCategory(Enum):
    """Categories for organizing user preferences."""

    GENERAL = "general"
    VIDEO_PROCESSING = "video_processing"
    INTERFACE = "interface"
    PERFORMANCE = "performance"
    SOCIAL_MEDIA = "social_media"
    NOTIFICATIONS = "notifications"
    PRIVACY = "privacy"
    ADVANCED = "advanced"


@dataclass
class PreferenceSchema:
    """Schema for a preference item."""

    key: str
    category: PreferenceCategory
    name: str
    description: str
    type: str  # 'string', 'number', 'boolean', 'list', 'dict'
    default: Any
    options: Optional[List[Any]] = None
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    validation_regex: Optional[str] = None


class UserPreferences:
    """Manages user preferences with validation and persistence."""

    # Define preference schemas
    PREFERENCE_SCHEMAS = [
        # General preferences
        PreferenceSchema(
            key="theme",
            category=PreferenceCategory.GENERAL,
            name="Application Theme",
            description="Color theme for the application",
            type="string",
            default="light",
            options=["light", "dark", "auto"],
        ),
        PreferenceSchema(
            key="language",
            category=PreferenceCategory.GENERAL,
            name="Language",
            description="Application language",
            type="string",
            default="en",
            options=["en", "es", "fr", "de", "ja", "zh"],
        ),
        # Video processing preferences
        PreferenceSchema(
            key="default_video_quality",
            category=PreferenceCategory.VIDEO_PROCESSING,
            name="Default Video Quality",
            description="Default quality for processed videos",
            type="string",
            default="1080p",
            options=["720p", "1080p", "4K"],
        ),
        PreferenceSchema(
            key="auto_subtitle_generation",
            category=PreferenceCategory.VIDEO_PROCESSING,
            name="Auto Generate Subtitles",
            description="Automatically generate subtitles for videos",
            type="boolean",
            default=True,
        ),
        PreferenceSchema(
            key="subtitle_language",
            category=PreferenceCategory.VIDEO_PROCESSING,
            name="Subtitle Language",
            description="Default language for subtitle generation",
            type="string",
            default="auto",
            options=["auto", "en", "es", "fr", "de", "ja", "zh"],
        ),
        PreferenceSchema(
            key="max_concurrent_videos",
            category=PreferenceCategory.VIDEO_PROCESSING,
            name="Max Concurrent Videos",
            description="Maximum number of videos to process simultaneously",
            type="number",
            default=3,
            min_value=1,
            max_value=10,
        ),
        # Interface preferences
        PreferenceSchema(
            key="show_advanced_options",
            category=PreferenceCategory.INTERFACE,
            name="Show Advanced Options",
            description="Display advanced processing options",
            type="boolean",
            default=False,
        ),
        PreferenceSchema(
            key="auto_save_interval",
            category=PreferenceCategory.INTERFACE,
            name="Auto-save Interval",
            description="Minutes between auto-saves (0 to disable)",
            type="number",
            default=5,
            min_value=0,
            max_value=60,
        ),
        # Performance preferences
        PreferenceSchema(
            key="enable_gpu_acceleration",
            category=PreferenceCategory.PERFORMANCE,
            name="Enable GPU Acceleration",
            description="Use GPU for video processing when available",
            type="boolean",
            default=True,
        ),
        PreferenceSchema(
            key="memory_limit_gb",
            category=PreferenceCategory.PERFORMANCE,
            name="Memory Limit (GB)",
            description="Maximum memory usage for processing",
            type="number",
            default=8,
            min_value=2,
            max_value=128,
        ),
        # Privacy preferences
        PreferenceSchema(
            key="analytics_enabled",
            category=PreferenceCategory.PRIVACY,
            name="Enable Analytics",
            description="Share anonymous usage data to improve the app",
            type="boolean",
            default=False,
        ),
        PreferenceSchema(
            key="clear_temp_on_exit",
            category=PreferenceCategory.PRIVACY,
            name="Clear Temp Files on Exit",
            description="Remove temporary files when closing the app",
            type="boolean",
            default=True,
        ),
    ]

    def __init__(self, preferences_dir: Optional[str] = None):
        """Initialize user preferences manager.

        Args:
            preferences_dir: Directory to store preferences
        """
        self.preferences_dir = Path(preferences_dir) if preferences_dir else Path.home() / ".auriel_ai"
        self.preferences_file = self.preferences_dir / "preferences.json"
        self.validator = InputValidator()
        self._preferences: Dict[str, Any] = {}
        self._schemas_by_key: Dict[str, PreferenceSchema] = {schema.key: schema for schema in self.PREFERENCE_SCHEMAS}

        # Ensure preferences directory exists
        self.preferences_dir.mkdir(parents=True, exist_ok=True)

        # Load existing preferences
        self._load_preferences()

    def _load_preferences(self):
        """Load preferences from disk."""
        if self.preferences_file.exists():
            try:
                with open(self.preferences_file, "r") as f:
                    loaded_prefs = json.load(f)

                # Validate and merge with defaults
                self._preferences = self._merge_with_defaults(loaded_prefs)
                logger.info("Loaded user preferences")
            except Exception as e:
                logger.error(f"Error loading preferences: {e}")
                self._preferences = self._get_defaults()
        else:
            self._preferences = self._get_defaults()
            self._save_preferences()

    def _get_defaults(self) -> Dict[str, Any]:
        """Get default preferences."""
        defaults = {"version": "1.0", "last_updated": datetime.now().isoformat()}

        for schema in self.PREFERENCE_SCHEMAS:
            defaults[schema.key] = schema.default

        return defaults

    def _merge_with_defaults(self, loaded: Dict[str, Any]) -> Dict[str, Any]:
        """Merge loaded preferences with defaults."""
        merged = self._get_defaults()

        # Only keep valid preferences from loaded data
        for key, value in loaded.items():
            if key in self._schemas_by_key:
                if self._validate_preference(key, value):
                    merged[key] = value
            elif key in ["version", "last_updated"]:
                merged[key] = value

        return merged

    def _validate_preference(self, key: str, value: Any) -> bool:
        """Validate a preference value against its schema."""
        if key not in self._schemas_by_key:
            return False

        schema = self._schemas_by_key[key]

        # Type validation
        if schema.type == "string" and not isinstance(value, str):
            return False
        elif schema.type == "number" and not isinstance(value, (int, float)):
            return False
        elif schema.type == "boolean" and not isinstance(value, bool):
            return False
        elif schema.type == "list" and not isinstance(value, list):
            return False
        elif schema.type == "dict" and not isinstance(value, dict):
            return False

        # Options validation
        if schema.options and value not in schema.options:
            return False

        # Range validation
        if schema.type == "number":
            if schema.min_value is not None and value < schema.min_value:
                return False
            if schema.max_value is not None and value > schema.max_value:
                return False

        return True

    def _save_preferences(self):
        """Save preferences to disk."""
        try:
            # Update timestamp
            self._preferences["last_updated"] = datetime.now().isoformat()

            # Ensure directory exists
            self.preferences_dir.mkdir(parents=True, exist_ok=True)

            # Save with proper permissions
            with open(self.preferences_file, "w") as f:
                json.dump(self._preferences, f, indent=2)

            # Set file permissions (user read/write only)
            os.chmod(self.preferences_file, 0o600)

            logger.debug("Saved user preferences")
        except Exception as e:
            logger.error(f"Error saving preferences: {e}")

    def get(self, key: str, default: Any = None) -> Any:
        """Get a preference value.

        Args:
            key: Preference key
            default: Default value if not found

        Returns:
            Preference value
        """
        return self._preferences.get(key, default)

    def set(self, key: str, value: Any) -> bool:
        """Set a preference value.

        Args:
            key: Preference key
            value: Value to set

        Returns:
            True if successful
        """
        if not self._validate_preference(key, value):
            logger.error(f"Invalid preference value for {key}: {value}")
            return False

        self._preferences[key] = value
        self._save_preferences()
        logger.debug(f"Set preference {key} = {value}")
        return True

    def reset(self, key: Optional[str] = None):
        """Reset preferences to defaults.

        Args:
            key: Specific preference to reset, or None for all
        """
        if key:
            if key in self._schemas_by_key:
                self._preferences[key] = self._schemas_by_key[key].default
                logger.info(f"Reset preference {key} to default")
        else:
            self._preferences = self._get_defaults()
            logger.info("Reset all preferences to defaults")

        self._save_preferences()

    def get_all(self) -> Dict[str, Any]:
        """Get all preferences."""
        return self._preferences.copy()

    def get_by_category(self, category: PreferenceCategory) -> Dict[str, Any]:
        """Get preferences by category.

        Args:
            category: Preference category

        Returns:
            Dictionary of preferences in the category
        """
        result = {}
        for schema in self.PREFERENCE_SCHEMAS:
            if schema.category == category:
                result[schema.key] = self._preferences.get(schema.key, schema.default)
        return result

    def get_schemas(self) -> List[PreferenceSchema]:
        """Get all preference schemas."""
        return self.PREFERENCE_SCHEMAS.copy()

    def get_schema(self, key: str) -> Optional[PreferenceSchema]:
        """Get schema for a specific preference."""
        return self._schemas_by_key.get(key)

    def export_preferences(self, export_path: str):
        """Export preferences to a file.

        Args:
            export_path: Path to export preferences to
        """
        try:
            with open(export_path, "w") as f:
                json.dump(self._preferences, f, indent=2)
            logger.info(f"Exported preferences to {export_path}")
        except Exception as e:
            logger.error(f"Error exporting preferences: {e}")

    def import_preferences(self, import_path: str) -> bool:
        """Import preferences from a file.

        Args:
            import_path: Path to import preferences from

        Returns:
            True if successful
        """
        try:
            with open(import_path, "r") as f:
                imported = json.load(f)

            # Validate and merge
            self._preferences = self._merge_with_defaults(imported)
            self._save_preferences()

            logger.info(f"Imported preferences from {import_path}")
            return True
        except Exception as e:
            logger.error(f"Error importing preferences: {e}")
            return False


# Global instance
_user_preferences = None


def get_user_preferences() -> UserPreferences:
    """Get the global user preferences instance."""
    global _user_preferences
    if _user_preferences is None:
        _user_preferences = UserPreferences()
    return _user_preferences


# Example usage
if __name__ == "__main__":
    # Get preferences manager
    prefs = UserPreferences()

    # Get preferences
    print(f"Theme: {prefs.get('theme')}")
    print(f"GPU enabled: {prefs.get('enable_gpu_acceleration')}")

    # Set preference
    prefs.set("theme", "dark")
    print(f"Theme after change: {prefs.get('theme')}")

    # Get preferences by category
    video_prefs = prefs.get_by_category(PreferenceCategory.VIDEO_PROCESSING)
    print(f"\nVideo processing preferences: {video_prefs}")

    # Get schema
    schema = prefs.get_schema("max_concurrent_videos")
    if schema:
        print(f"\nSchema for {schema.key}: {schema.description}")
        print(f"  Type: {schema.type}, Default: {schema.default}")
        print(f"  Range: {schema.min_value} - {schema.max_value}")