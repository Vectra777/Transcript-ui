"""Tests for utility functions."""

import unittest
from pathlib import Path

# Import from parent directory
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from utils import (
    is_video_file, is_audio_file, get_file_extension,
    format_duration, check_command_available
)


class TestHelpers(unittest.TestCase):
    """Test utility helper functions."""
    
    def test_get_file_extension(self):
        """Test file extension extraction."""
        self.assertEqual(get_file_extension("test.mp4"), ".mp4")
        self.assertEqual(get_file_extension("test.MP4"), ".mp4")  # Case insensitive
        self.assertEqual(get_file_extension("path/to/file.wav"), ".wav")
        self.assertEqual(get_file_extension("noextension"), "")
    
    def test_is_video_file(self):
        """Test video file detection."""
        self.assertTrue(is_video_file("movie.mp4"))
        self.assertTrue(is_video_file("video.mkv"))
        self.assertTrue(is_video_file("clip.avi"))
        self.assertFalse(is_video_file("audio.mp3"))
        self.assertFalse(is_video_file("document.pdf"))
    
    def test_is_audio_file(self):
        """Test audio file detection."""
        self.assertTrue(is_audio_file("song.mp3"))
        self.assertTrue(is_audio_file("track.wav"))
        self.assertTrue(is_audio_file("audio.flac"))
        self.assertFalse(is_audio_file("video.mp4"))
        self.assertFalse(is_audio_file("document.txt"))
    
    def test_format_duration(self):
        """Test duration formatting."""
        self.assertEqual(format_duration(0), "00:00")
        self.assertEqual(format_duration(59), "00:59")
        self.assertEqual(format_duration(60), "01:00")
        self.assertEqual(format_duration(125), "02:05")
        self.assertEqual(format_duration(3661), "61:01")
    
    def test_check_command_available(self):
        """Test command availability checking."""
        # These should always be available on Linux
        self.assertTrue(check_command_available("ls"))
        self.assertTrue(check_command_available("cat"))
        # This should not exist
        self.assertFalse(check_command_available("nonexistent_command_xyz123"))


if __name__ == '__main__':
    unittest.main()
