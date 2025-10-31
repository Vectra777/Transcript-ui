"""Tests for command builder."""

import unittest
from pathlib import Path

# Import from parent directory
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ui.command_builder import CommandBuilder


class TestCommandBuilder(unittest.TestCase):
    """Test command builder functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.builder = CommandBuilder()
    
    def test_basic_audio_file_command(self):
        """Test building command for basic audio file transcription."""
        values = {
            'audio_file': 'test.wav',
            'model': 'base',
            'language': 'en',
            'output': 'output.txt',
            'duration': '',
            'chunk': '5.0',
            'stop_key': 'ENTER',
            'capture': False,
            'stream': False,
            'device': '',
            'model_device': 'cuda',
        }
        
        cmd, app_index, capture_mode = self.builder.build_command(values)
        
        self.assertIn('test.wav', cmd)
        self.assertIn('-m', cmd)
        self.assertIn('base', cmd)
        self.assertIn('-l', cmd)
        self.assertIn('en', cmd)
        self.assertIn('-o', cmd)
        self.assertIn('output.txt', cmd)
        self.assertIsNone(app_index)
        self.assertEqual(capture_mode, '')
    
    def test_capture_source_command(self):
        """Test building command for source capture."""
        values = {
            'audio_file': '',
            'model': 'small',
            'language': '',
            'output': '',
            'duration': '10',
            'chunk': '5.0',
            'stop_key': 'q',
            'capture': True,
            'stream': False,
            'device': '',
            'model_device': 'cpu',
        }
        
        device = 'alsa_output.monitor'
        cmd, app_index, capture_mode = self.builder.build_command(values, device=device)
        
        self.assertIn('--capture', cmd)
        self.assertIn('--device', cmd)
        self.assertIn('alsa_output.monitor', cmd)
        self.assertIn('--duration', cmd)
        self.assertIn('10', cmd)
        self.assertIn('--model-device', cmd)
        self.assertIn('cpu', cmd)
        self.assertIsNone(app_index)
        self.assertEqual(capture_mode, 'source')
    
    def test_capture_app_command(self):
        """Test building command for app capture."""
        values = {
            'audio_file': '',
            'model': 'tiny',
            'language': 'fr',
            'output': '',
            'duration': '',
            'chunk': '5.0',
            'stop_key': 'ENTER',
            'capture': True,
            'stream': True,
            'device': '',
            'model_device': 'cuda',
        }
        
        app_index = '2'
        cmd, returned_app_index, capture_mode = self.builder.build_command(
            values, app_index=app_index
        )
        
        self.assertIn('--capture-app', cmd)
        self.assertIn('--stream', cmd)
        self.assertEqual(returned_app_index, '2')
        self.assertEqual(capture_mode, 'app')


if __name__ == '__main__':
    unittest.main()
