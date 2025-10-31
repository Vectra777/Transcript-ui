"""Output view with progress bar and text display."""

import re
from gi.repository import Gtk, GLib

from config.defaults import PROGRESS_BAR_HIDE_DELAY_SECONDS


class OutputView:
    """Manages output TextView and progress bar."""
    
    def __init__(self):
        """Initialize output view components."""
        self.progress_bar = Gtk.ProgressBar()
        self.progress_bar.set_show_text(True)
        self.progress_bar.set_visible(False)
        self._pulse_timeout_id = None
        
        self.scrolled = Gtk.ScrolledWindow()
        self.scrolled.set_vexpand(True)
        self.scrolled.set_hexpand(True)
        
        self.text_view = Gtk.TextView()
        self.text_view.set_editable(False)
        self.text_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.buffer = self.text_view.get_buffer()
        
        self.scrolled.set_child(self.text_view)
    
    def get_progress_bar(self) -> Gtk.ProgressBar:
        """Get the progress bar widget."""
        return self.progress_bar
    
    def get_scrolled_window(self) -> Gtk.ScrolledWindow:
        """Get the scrolled window widget."""
        return self.scrolled
    
    def append_text(self, text: str):
        """Append text to the output buffer and update progress.
        
        Args:
            text: Text to append
        """
        # Check for progress indicators in the output
        self._update_progress_from_text(text)
        
        # Append text to output buffer
        end_iter = self.buffer.get_end_iter()
        self.buffer.insert(end_iter, text)
        
        # Scroll to the end
        mark = self.buffer.create_mark(None, self.buffer.get_end_iter(), False)
        self.text_view.scroll_to_mark(mark, 0.0, True, 0.0, 1.0)
    
    def _update_progress_from_text(self, text: str):
        """Update progress bar based on output text patterns.
        
        Args:
            text: Output text to analyze
        """
        # Look for "Loading model" to show progress bar
        if "Loading" in text and "model" in text.lower():
            self.progress_bar.set_visible(True)
            self.progress_bar.set_text("Loading model...")
            self.progress_bar.pulse()
        
        # Look for "Transcribing" to update progress
        elif "Transcribing" in text:
            self.progress_bar.set_visible(True)
            self.progress_bar.set_text("Transcribing audio...")
            self.progress_bar.set_fraction(0.0)
        
        # Look for timestamp patterns [00:00.000 --> 00:05.000] to estimate progress
        timestamp_match = re.search(r'\[(\d+):(\d+\.\d+)\s*-->\s*(\d+):(\d+\.\d+)\]', text)
        if timestamp_match:
            self.progress_bar.set_visible(True)
            # Extract end timestamp
            end_min = int(timestamp_match.group(3))
            end_sec = float(timestamp_match.group(4))
            total_seconds = end_min * 60 + end_sec
            
            # If we don't know total duration, just pulse
            self.progress_bar.pulse()
            self.progress_bar.set_text(f"Processing: {end_min:02d}:{int(end_sec):02d}")
        
        # Look for completion indicators
        elif "TRANSCRIPTION:" in text or "saved to:" in text.lower():
            self.progress_bar.set_visible(True)
            self.progress_bar.set_fraction(1.0)
            self.progress_bar.set_text("Complete!")
            # Hide progress bar after delay
            GLib.timeout_add_seconds(
                PROGRESS_BAR_HIDE_DELAY_SECONDS,
                lambda: self.progress_bar.set_visible(False)
            )
    
    def clear(self):
        """Clear the output buffer."""
        self.buffer.set_text("")
    
    def hide_progress_bar(self):
        """Hide the progress bar."""
        self._stop_pulsing()
        self.progress_bar.set_visible(False)
    
    def _start_pulsing(self):
        """Start pulsing animation for progress bar."""
        if self._pulse_timeout_id is None:
            def pulse():
                self.progress_bar.pulse()
                return True  # Continue pulsing
            self._pulse_timeout_id = GLib.timeout_add(100, pulse)
    
    def _stop_pulsing(self):
        """Stop pulsing animation for progress bar."""
        if self._pulse_timeout_id is not None:
            GLib.source_remove(self._pulse_timeout_id)
            self._pulse_timeout_id = None
    
    def show_starting(self):
        """Show progress bar in starting state."""
        self.progress_bar.set_visible(True)
        self.progress_bar.set_fraction(0.0)
        self.progress_bar.set_text("Starting...")
        self._start_pulsing()
    
    def show_processing(self, message: str = "Processing..."):
        """Show progress bar in processing state.
        
        Args:
            message: Message to display
        """
        self.progress_bar.set_visible(True)
        self.progress_bar.set_text(message)
        self._start_pulsing()
