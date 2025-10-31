"""Configuration management with user settings persistence."""

import json
import os
from pathlib import Path
from typing import Any, Optional

from config.defaults import *


class Settings:
    """Manages application settings with persistence."""
    
    def __init__(self, settings_file: Optional[str] = None):
        """Initialize settings manager.
        
        Args:
            settings_file: Path to settings file. If None, uses default location.
        """
        if settings_file is None:
            config_dir = Path.home() / ".config" / "transcript"
            config_dir.mkdir(parents=True, exist_ok=True)
            settings_file = config_dir / "settings.json"
        
        self.settings_file = Path(settings_file)
        self._settings = {}
        self.load()
    
    def load(self):
        """Load settings from file."""
        if self.settings_file.exists():
            try:
                with open(self.settings_file, 'r') as f:
                    self._settings = json.load(f)
            except Exception as e:
                print(f"Warning: Failed to load settings: {e}")
                self._settings = {}
        else:
            self._settings = {}
    
    def save(self):
        """Save settings to file."""
        try:
            with open(self.settings_file, 'w') as f:
                json.dump(self._settings, f, indent=2)
        except Exception as e:
            print(f"Warning: Failed to save settings: {e}")
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get a setting value.
        
        Args:
            key: Setting key
            default: Default value if key not found
            
        Returns:
            Setting value or default
        """
        return self._settings.get(key, default)
    
    def set(self, key: str, value: Any):
        """Set a setting value.
        
        Args:
            key: Setting key
            value: Setting value
        """
        self._settings[key] = value
        self.save()
    
    # Convenience methods for common settings
    def get_last_model(self) -> str:
        """Get the last used model."""
        return self.get("last_model", DEFAULT_MODEL)
    
    def set_last_model(self, model: str):
        """Set the last used model."""
        self.set("last_model", model)
    
    def get_last_device(self) -> str:
        """Get the last used device."""
        return self.get("last_device", DEFAULT_DEVICE)
    
    def set_last_device(self, device: str):
        """Set the last used device."""
        self.set("last_device", device)
    
    def get_last_language(self) -> str:
        """Get the last used language."""
        return self.get("last_language", "")
    
    def set_last_language(self, language: str):
        """Set the last used language."""
        self.set("last_language", language)
    
    def get_last_directory(self) -> str:
        """Get the last browsed directory."""
        return self.get("last_directory", str(Path.home()))
    
    def set_last_directory(self, directory: str):
        """Set the last browsed directory."""
        self.set("last_directory", directory)


# Global settings instance
_settings = None

def get_settings() -> Settings:
    """Get the global settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
