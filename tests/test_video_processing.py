"""Tests for video processing module."""

import unittest
import tempfile
import os
from pathlib import Path

# Import from parent directory
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from transcription.video_processing import extract_audio_from_video
from utils import is_video_file, check_command_available


class TestVideoProcessing(unittest.TestCase):
    """Test video processing functions."""
    
    def test_ffmpeg_available(self):
        """Test that ffmpeg is available."""
        self.assertTrue(
            check_command_available('ffmpeg'),
            "ffmpeg is required for video processing"
        )
    
    def test_extract_audio_nonexistent_file(self):
        """Test extraction from non-existent file returns None."""
        result = extract_audio_from_video("nonexistent_file.mp4")
        self.assertIsNone(result)
    
    def test_is_video_file_detection(self):
        """Test video file detection by extension."""
        video_files = [
            "test.mp4", "test.avi", "test.mkv", "test.mov",
            "test.webm", "test.flv", "test.wmv"
        ]
        for vf in video_files:
            self.assertTrue(is_video_file(vf), f"{vf} should be detected as video")
        
        non_video_files = ["test.mp3", "test.wav", "test.txt", "test.py"]
        for nf in non_video_files:
            self.assertFalse(is_video_file(nf), f"{nf} should not be detected as video")


if __name__ == '__main__':
    unittest.main()
