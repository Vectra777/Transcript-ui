"""File chooser dialog for selecting audio/video files."""

from gi.repository import Gtk
from typing import Optional, Callable

from config.defaults import (
    AUDIO_EXTENSIONS, VIDEO_EXTENSIONS, 
    AUDIO_MIME_TYPES, VIDEO_MIME_TYPES
)


class FileChooserDialog:
    """Manages file selection dialogs."""
    
    @staticmethod
    def show_audio_video_chooser(
        parent_window: Gtk.Window,
        on_file_selected: Callable[[str], None]
    ):
        """Show a file chooser dialog for audio and video files.
        
        Args:
            parent_window: Parent window for the dialog
            on_file_selected: Callback function that receives the selected file path
        """
        dialog = Gtk.FileChooserDialog(
            title="Select audio or video file",
            transient_for=parent_window,
            modal=True,
            action=Gtk.FileChooserAction.OPEN
        )
        dialog.add_buttons("Cancel", Gtk.ResponseType.CANCEL, "Open", Gtk.ResponseType.ACCEPT)
        
        # Add a combined audio + video filter first (will be default)
        filter_media = Gtk.FileFilter()
        filter_media.set_name("Audio & Video files")
        try:
            for mime in AUDIO_MIME_TYPES + VIDEO_MIME_TYPES:
                filter_media.add_mime_type(mime)
        except Exception:
            pass
        for p in AUDIO_EXTENSIONS + VIDEO_EXTENSIONS:
            try:
                filter_media.add_pattern(p)
            except Exception:
                pass
        dialog.add_filter(filter_media)
        
        # Add an audio file filter
        filter_audio = Gtk.FileFilter()
        filter_audio.set_name("Audio files")
        try:
            for mime in AUDIO_MIME_TYPES:
                filter_audio.add_mime_type(mime)
        except Exception:
            pass
        for p in AUDIO_EXTENSIONS:
            try:
                filter_audio.add_pattern(p)
            except Exception:
                pass
        dialog.add_filter(filter_audio)
        
        # Add a video file filter
        filter_video = Gtk.FileFilter()
        filter_video.set_name("Video files")
        try:
            for mime in VIDEO_MIME_TYPES:
                filter_video.add_mime_type(mime)
        except Exception:
            pass
        for p in VIDEO_EXTENSIONS:
            try:
                filter_video.add_pattern(p)
            except Exception:
                pass
        dialog.add_filter(filter_video)
        
        # Add an 'All files' filter as an option
        filter_all = Gtk.FileFilter()
        filter_all.set_name("All files")
        try:
            filter_all.add_pattern("*")
        except Exception:
            pass
        dialog.add_filter(filter_all)
        
        # Set the combined filter as default
        dialog.set_filter(filter_media)
        
        def _on_response(dlg, response):
            if response == Gtk.ResponseType.ACCEPT:
                try:
                    gfile = dlg.get_file()
                    path = None
                    if gfile is not None:
                        try:
                            path = gfile.get_path()
                        except Exception:
                            path = gfile.get_uri()
                    if path:
                        on_file_selected(path)
                except Exception:
                    pass
            dlg.destroy()
        
        dialog.connect("response", _on_response)
        dialog.show()
