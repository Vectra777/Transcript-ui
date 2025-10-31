"""Custom exceptions for the transcript application."""


class TranscriptError(Exception):
    """Base exception for transcript application."""
    pass


class AudioProcessingError(TranscriptError):
    """Error during audio processing."""
    pass


class VideoProcessingError(TranscriptError):
    """Error during video processing."""
    pass


class ModelLoadError(TranscriptError):
    """Error loading Whisper model."""
    pass


class TranscriptionError(TranscriptError):
    """Error during transcription."""
    pass


class AudioCaptureError(TranscriptError):
    """Error during audio capture."""
    pass


class SourceNotFoundError(AudioCaptureError):
    """Audio source not found."""
    pass


class FFmpegNotFoundError(TranscriptError):
    """FFmpeg not found on system."""
    pass


class ConfigError(TranscriptError):
    """Configuration error."""
    pass
