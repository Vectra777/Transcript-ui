"""Tests for configuration management."""

import unittest
import tempfile
import os
from pathlib import Path

# Import from parent directory
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config.settings import Settings
from config.defaults import DEFAULT_MODEL, DEFAULT_DEVICE


class TestSettings(unittest.TestCase):
    """Test settings management."""
    
    def setUp(self):
        """Create temporary settings file for testing."""
        self.temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
        self.temp_file.close()
        self.settings = Settings(self.temp_file.name)
    
    def tearDown(self):
        """Clean up temporary file."""
        if os.path.exists(self.temp_file.name):
            os.unlink(self.temp_file.name)
    
    def test_default_values(self):
        """Test that default values are returned when not set."""
        self.assertEqual(self.settings.get_last_model(), DEFAULT_MODEL)
        self.assertEqual(self.settings.get_last_device(), DEFAULT_DEVICE)
    
    def test_save_and_load(self):
        """Test saving and loading settings."""
        self.settings.set_last_model("large")
        self.settings.set_last_device("cpu")
        self.settings.set_last_language("en")
        
        # Create new settings instance with same file
        settings2 = Settings(self.temp_file.name)
        
        self.assertEqual(settings2.get_last_model(), "large")
        self.assertEqual(settings2.get_last_device(), "cpu")
        self.assertEqual(settings2.get_last_language(), "en")
    
    def test_get_set_custom_key(self):
        """Test getting and setting custom keys."""
        self.settings.set("custom_key", "custom_value")
        self.assertEqual(self.settings.get("custom_key"), "custom_value")
        self.assertEqual(self.settings.get("nonexistent", "default"), "default")


if __name__ == '__main__':
    unittest.main()
