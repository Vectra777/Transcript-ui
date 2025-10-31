"""Default configuration values for the transcription application."""

# Model settings
DEFAULT_MODEL = "base"
AVAILABLE_MODELS = ["tiny", "base", "small", "medium", "large", "turbo"]
DEFAULT_DEVICE = "cuda"
AVAILABLE_DEVICES = ["cpu", "cuda"]

# Audio settings
DEFAULT_CHUNK_DURATION = 5.0
DEFAULT_STOP_KEY = "ENTER"

# File filters
AUDIO_EXTENSIONS = ["*.wav", "*.mp3", "*.flac", "*.m4a", "*.aac", "*.ogg", "*.oga", "*.opus"]
VIDEO_EXTENSIONS = ["*.mp4", "*.avi", "*.mkv", "*.mov", "*.webm", "*.flv", "*.wmv", "*.m4v", "*.mpg", "*.mpeg"]
AUDIO_MIME_TYPES = ["audio/*"]
VIDEO_MIME_TYPES = ["video/*"]

# UI settings
WINDOW_DEFAULT_WIDTH = 900
WINDOW_DEFAULT_HEIGHT = 480
WINDOW_TITLE = "Transcript UI"
APPLICATION_ID = "com.conv.fr"
APPLICATION_NAME = "My Gtk Application"

# Progress bar settings
PROGRESS_BAR_HIDE_DELAY_SECONDS = 3

# Process settings
PROCESS_CLEAR_DELAY_MS = 500
READ_BUFFER_SIZE = 4096
