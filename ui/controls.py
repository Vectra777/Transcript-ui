"""Input controls grid for transcript options."""

from gi.repository import Gtk
from typing import Dict, Any

from config.defaults import (
    AVAILABLE_MODELS, DEFAULT_MODEL, AVAILABLE_DEVICES, DEFAULT_DEVICE,
    DEFAULT_CHUNK_DURATION, DEFAULT_STOP_KEY
)
from config.settings import get_settings


class ControlsGrid:
    """Manages input controls for transcription options."""
    
    def __init__(self):
        """Initialize controls grid."""
        self.settings = get_settings()
        
        self.grid = Gtk.Grid(column_spacing=6, row_spacing=6)
        
        # Create all control widgets
        self._create_audio_file_controls()
        self._create_model_controls()
        self._create_language_output_controls()
        self._create_capture_stream_device_controls()
        self._create_duration_controls()
        
        # Load saved settings
        self._load_settings()
    
    def get_grid(self) -> Gtk.Grid:
        """Get the grid widget."""
        return self.grid
    
    def _create_audio_file_controls(self):
        """Create audio file input and browse button (Row 0, left)."""
        self.grid.attach(Gtk.Label(label="Audio file:"), 0, 0, 1, 1)
        
        audio_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        self.entry_audio_file = Gtk.Entry()
        self.entry_audio_file.set_hexpand(True)
        audio_box.append(self.entry_audio_file)
        
        self.btn_browse = Gtk.Button()
        img = Gtk.Image.new_from_icon_name("document-open-symbolic")
        self.btn_browse.set_child(img)
        audio_box.append(self.btn_browse)
        
        self.grid.attach(audio_box, 1, 0, 1, 1)
    
    def _create_model_controls(self):
        """Create model selector (Row 0, right)."""
        self.grid.attach(Gtk.Label(label="Model:"), 2, 0, 1, 1)
        
        self.combo_model = Gtk.ComboBoxText()
        for m in AVAILABLE_MODELS:
            self.combo_model.append_text(m)
        # Set default, will be overridden by settings
        self.combo_model.set_active(AVAILABLE_MODELS.index(DEFAULT_MODEL))
        
        self.grid.attach(self.combo_model, 3, 0, 1, 1)
    
    def _create_language_output_controls(self):
        """Create language and output controls (Row 1)."""
        self.grid.attach(Gtk.Label(label="Language:"), 0, 1, 1, 1)
        self.entry_language = Gtk.Entry()
        self.grid.attach(self.entry_language, 1, 1, 1, 1)
        
        self.grid.attach(Gtk.Label(label="Output:"), 2, 1, 1, 1)
        self.entry_output = Gtk.Entry()
        self.grid.attach(self.entry_output, 3, 1, 1, 1)
    
    def _create_capture_stream_device_controls(self):
        """Create capture, stream, and device controls (Row 2)."""
        self.check_capture = Gtk.CheckButton(label="Capture")
        self.grid.attach(self.check_capture, 0, 2, 1, 1)
        
        self.check_stream = Gtk.CheckButton(label="Stream")
        self.grid.attach(self.check_stream, 1, 2, 1, 1)
        
        self.grid.attach(Gtk.Label(label="Device:"), 2, 2, 1, 1)
        
        # Pulse device entry (hidden when capture enabled)
        self.entry_device = Gtk.Entry()
        self.grid.attach(self.entry_device, 3, 2, 1, 1)
        
        # CPU/CUDA combo (visible on main page)
        self.combo_device = Gtk.ComboBoxText()
        for d in AVAILABLE_DEVICES:
            self.combo_device.append_text(d)
        self.combo_device.set_active(AVAILABLE_DEVICES.index(DEFAULT_DEVICE))
        self.combo_device.set_visible(True)
        self.combo_device.set_sensitive(True)
        self.grid.attach(self.combo_device, 3, 2, 1, 1)
    
    def _create_duration_controls(self):
        """Create duration, chunk, and stop key controls (Rows 3-4)."""
        self.grid.attach(Gtk.Label(label="Duration(s):"), 0, 3, 1, 1)
        self.entry_duration = Gtk.Entry()
        self.grid.attach(self.entry_duration, 1, 3, 1, 1)
        
        self.grid.attach(Gtk.Label(label="Chunk(s):"), 2, 3, 1, 1)
        self.entry_chunk_duration = Gtk.Entry()
        self.entry_chunk_duration.set_text(str(DEFAULT_CHUNK_DURATION))
        self.grid.attach(self.entry_chunk_duration, 3, 3, 1, 1)
        
        self.grid.attach(Gtk.Label(label="Stop key:"), 0, 4, 1, 1)
        self.entry_stop_key = Gtk.Entry()
        self.entry_stop_key.set_text(DEFAULT_STOP_KEY)
        self.grid.attach(self.entry_stop_key, 1, 4, 1, 1)
    
    def _load_settings(self):
        """Load saved settings into controls."""
        last_model = self.settings.get_last_model()
        if last_model in AVAILABLE_MODELS:
            self.combo_model.set_active(AVAILABLE_MODELS.index(last_model))
        
        last_device = self.settings.get_last_device()
        if last_device in AVAILABLE_DEVICES:
            self.combo_device.set_active(AVAILABLE_DEVICES.index(last_device))
        
        last_language = self.settings.get_last_language()
        if last_language:
            self.entry_language.set_text(last_language)
    
    def save_settings(self):
        """Save current control values to settings."""
        model = self.combo_model.get_active_text()
        if model:
            self.settings.set_last_model(model.strip())
        
        device = self.combo_device.get_active_text()
        if device:
            self.settings.set_last_device(device.strip())
        
        language = self.entry_language.get_text().strip()
        if language:
            self.settings.set_last_language(language)
    
    def get_values(self) -> Dict[str, Any]:
        """Get current values from all controls.
        
        Returns:
            Dictionary of control values
        """
        import os
        
        # Get output path and expand to home directory if just a filename
        output = self.entry_output.get_text().strip()
        if output and not os.path.isabs(output):
            # If it's just a filename (no path), save to home directory
            output = os.path.join(os.path.expanduser("~"), output)
        
        return {
            'audio_file': self.entry_audio_file.get_text().strip(),
            'model': self.combo_model.get_active_text().strip() if self.combo_model.get_active_text() else "",
            'language': self.entry_language.get_text().strip(),
            'output': output,
            'duration': self.entry_duration.get_text().strip(),
            'chunk': self.entry_chunk_duration.get_text().strip(),
            'stop_key': self.entry_stop_key.get_text().strip(),
            'capture': bool(self.check_capture.get_active()),
            'stream': bool(self.check_stream.get_active()),
            'device': self.entry_device.get_text().strip(),
            'model_device': self.combo_device.get_active_text().strip() if self.combo_device.get_active_text() else "cuda",
        }
    
    def update_capture_sensitivity(self, capture_enabled: bool):
        """Update widget sensitivity based on capture state.
        
        Args:
            capture_enabled: Whether capture mode is enabled
        """
        # When capture is enabled, disable audio file entry and browse
        self.entry_audio_file.set_sensitive(not capture_enabled)
        self.btn_browse.set_sensitive(not capture_enabled)
        
        # Enable/disable stream related controls
        self.entry_duration.set_sensitive(capture_enabled)
        self.entry_chunk_duration.set_sensitive(capture_enabled)
        self.entry_stop_key.set_sensitive(capture_enabled)
        self.check_stream.set_sensitive(capture_enabled)
        
        # Swap device widgets visibility
        self.entry_device.set_visible(not capture_enabled)
        self.entry_device.set_sensitive(not capture_enabled)
        self.combo_device.set_visible(True)
        self.combo_device.set_sensitive(True)
        
        # If capture enabled, clear audio file path
        if capture_enabled:
            self.entry_audio_file.set_text("")
