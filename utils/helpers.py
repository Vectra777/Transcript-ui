"""Utility helper functions."""

import os
import shutil
from typing import Optional


def check_command_available(command: str) -> bool:
    """Check if a command is available in PATH.
    
    Args:
        command: Command name to check
        
    Returns:
        True if command is available, False otherwise
    """
    return shutil.which(command) is not None


def get_file_extension(filepath: str) -> str:
    """Get file extension from filepath.
    
    Args:
        filepath: Path to file
        
    Returns:
        File extension including dot (e.g., '.mp4')
    """
    return os.path.splitext(filepath)[1].lower()


def is_video_file(filepath: str) -> bool:
    """Check if file is a video file based on extension.
    
    Args:
        filepath: Path to file
        
    Returns:
        True if video file, False otherwise
    """
    video_extensions = [
        '.mp4', '.avi', '.mkv', '.mov', '.webm',
        '.flv', '.wmv', '.m4v', '.mpg', '.mpeg'
    ]
    return get_file_extension(filepath) in video_extensions


def is_audio_file(filepath: str) -> bool:
    """Check if file is an audio file based on extension.
    
    Args:
        filepath: Path to file
        
    Returns:
        True if audio file, False otherwise
    """
    audio_extensions = [
        '.wav', '.mp3', '.flac', '.m4a', '.aac',
        '.ogg', '.oga', '.opus'
    ]
    return get_file_extension(filepath) in audio_extensions


def format_duration(seconds: float) -> str:
    """Format duration in seconds to MM:SS format.
    
    Args:
        seconds: Duration in seconds
        
    Returns:
        Formatted duration string (MM:SS)
    """
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{minutes:02d}:{secs:02d}"


def ensure_directory_exists(directory: str) -> bool:
    """Ensure a directory exists, creating it if necessary.
    
    Args:
        directory: Path to directory
        
    Returns:
        True if directory exists or was created, False on error
    """
    try:
        os.makedirs(directory, exist_ok=True)
        return True
    except Exception:
        return False
