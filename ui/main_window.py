"""Main application window for transcript UI."""

from gi.repository import Gtk, GLib

from config.defaults import WINDOW_DEFAULT_WIDTH, WINDOW_DEFAULT_HEIGHT, WINDOW_TITLE
from config.settings import get_settings
from ui.controls import ControlsGrid
from ui.output_view import OutputView
from ui.process_manager import ProcessManager
from ui.file_chooser import FileChooserDialog
from ui.source_picker import SourcePickerDialog
from ui.command_builder import CommandBuilder


class MainWindow:
    """Main application window."""
    
    def __init__(self, app: Gtk.Application):
        """Initialize main window.
        
        Args:
            app: GTK Application instance
        """
        self.app = app
        self.settings = get_settings()
        
        # Create window
        self.window = Gtk.ApplicationWindow(application=app, title=WINDOW_TITLE)
        self.window.set_default_size(WINDOW_DEFAULT_WIDTH, WINDOW_DEFAULT_HEIGHT)
        
        # Create main container
        self.box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.box.set_margin_top(6)
        self.box.set_margin_bottom(6)
        self.box.set_margin_start(6)
        self.box.set_margin_end(6)
        self.window.set_child(self.box)
        
        # Create components
        self.controls = ControlsGrid()
        self.output_view = OutputView()
        self.process_manager = ProcessManager(self.output_view.append_text)
        self.command_builder = CommandBuilder()
        
        # Setup UI
        self._setup_ui()
        self._connect_signals()
    
    def _setup_ui(self):
        """Setup UI components."""
        # Add controls grid
        self.box.append(self.controls.get_grid())
        
        # Launch button
        self.btn_launch = Gtk.Button(label="Launch Transcript")
        self.btn_launch.get_style_context().add_class("borderless-button")
        self.box.append(self.btn_launch)
        
        # Button container for stop buttons
        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        
        # Stop button (hidden by default) - sends stop key
        self.btn_stop = Gtk.Button(label="Stop Capture")
        self.btn_stop.set_visible(False)
        btn_box.append(self.btn_stop)
        
        # Force stop button (hidden by default) - terminates process
        self.btn_force_stop = Gtk.Button(label="Force Stop Process")
        self.btn_force_stop.set_visible(False)
        self.btn_force_stop.get_style_context().add_class("destructive-action")
        btn_box.append(self.btn_force_stop)
        
        self.box.append(btn_box)
        
        # Progress bar and output view
        self.box.append(self.output_view.get_progress_bar())
        self.box.append(self.output_view.get_scrolled_window())
    
    def _connect_signals(self):
        """Connect signal handlers."""
        self.controls.btn_browse.connect("clicked", self._on_browse_clicked)
        self.btn_launch.connect("clicked", self._on_launch_clicked)
        self.btn_stop.connect("clicked", self._on_stop_clicked)
        self.btn_force_stop.connect("clicked", self._on_force_stop_clicked)
        self.controls.check_capture.connect("toggled", self._on_capture_toggled)
        
        # Initialize widget sensitivities
        self._on_capture_toggled(self.controls.check_capture)
    
    def show(self):
        """Show the window."""
        self.window.present()
    
    def _on_browse_clicked(self, button):
        """Handle browse button click."""
        self.output_view.append_text("[UI] Browse clicked\n")
        
        FileChooserDialog.show_audio_video_chooser(
            self.window,
            lambda path: self.controls.entry_audio_file.set_text(path)
        )
    
    def _on_capture_toggled(self, checkbutton):
        """Handle capture checkbox toggle."""
        active = bool(checkbutton.get_active())
        self.controls.update_capture_sensitivity(active)
    
    def _on_stop_clicked(self, button):
        """Handle stop button click."""
        values = self.controls.get_values()
        success = self.process_manager.send_stop_signal(values['stop_key'])
        
        if success:
            # Hide the stop button
            self.btn_stop.set_visible(False)
            self.btn_force_stop.set_visible(False)
            
            # Clear the active process reference after a short delay
            GLib.timeout_add(500, lambda: self.process_manager.clear_process() or False)
    
    def _on_force_stop_clicked(self, button):
        """Handle force stop button click - terminates the process immediately."""
        success = self.process_manager.force_stop()
        
        if success:
            self.output_view.append_text("[UI] Process forcefully terminated\n")
            # Hide both stop buttons
            self.btn_stop.set_visible(False)
            self.btn_force_stop.set_visible(False)
            
            # Hide progress bar
            GLib.timeout_add(500, lambda: self.output_view.hide_progress_bar() or False)
    
    def _on_launch_clicked(self, button):
        """Handle launch button click."""
        # Check if process is already running
        if self.process_manager.is_running():
            dialog = Gtk.MessageDialog(
                transient_for=self.window,
                flags=0,
                message_type=Gtk.MessageType.INFO,
                buttons=Gtk.ButtonsType.OK,
                text="A transcript process is already running.",
            )
            dialog.connect("response", lambda d, r: d.destroy())
            dialog.show()
            return
        
        # Show immediate feedback
        self.output_view.show_starting()
        self.output_view.append_text("[UI] Launching transcript...\n")
        
        # Get control values
        values = self.controls.get_values()
        
        # Save settings
        self.controls.save_settings()
        
        # Handle capture mode
        device = None
        app_index = None
        
        if values['capture'] and not values['device']:
            # Need to select source or app
            self.output_view.show_processing("Listing audio sources...")
            sources, app_sources = CommandBuilder.list_sources()
            
            if not sources and not app_sources:
                self.output_view.hide_progress_bar()
                dialog = Gtk.MessageDialog(
                    transient_for=self.window,
                    flags=0,
                    message_type=Gtk.MessageType.ERROR,
                    buttons=Gtk.ButtonsType.CLOSE,
                    text="No PulseAudio sources found. Make sure PulseAudio or PipeWire is running.",
                )
                dialog.connect("response", lambda d, r: d.destroy())
                dialog.show()
                return
            
            # Show source picker
            self.output_view.show_processing("Waiting for source selection...")
            choice = SourcePickerDialog.show(self.window, sources, app_sources)
            
            if choice is None:
                # User cancelled
                self.output_view.hide_progress_bar()
                self.output_view.append_text("[UI] Source selection cancelled\n")
                return
            
            selection_type, value = choice
            if selection_type == 'source':
                device = value
                self.output_view.append_text(f"[UI] Selected source: {device}\n")
            elif selection_type == 'app':
                app_index = value
                self.output_view.append_text(f"[UI] Selected app index: {app_index}\n")
        elif values['capture']:
            device = values['device']
        
        # Build command
        self.output_view.show_processing("Building command...")
        cmd, app_index_stdin, capture_mode = self.command_builder.build_command(
            values, device, app_index
        )
        
        self.output_view.append_text(f"[UI] Command: {' '.join(cmd)}\n")
        
        # Start process
        self.output_view.show_processing("Starting process...")
        success = self.process_manager.start_process(cmd, app_index_stdin)
        
        if success:
            self.output_view.append_text("[UI] Process started successfully\n")
            self.output_view.show_processing("Running...")
            
            # Show stop buttons if in capture mode or any process is running
            if capture_mode:
                self.btn_stop.set_visible(True)
            # Always show force stop for any transcription process
            self.btn_force_stop.set_visible(True)
            
            # Setup process completion callback
            def check_process_ended():
                if self.process_manager.active_proc and self.process_manager.active_proc.poll() is not None:
                    self.btn_stop.set_visible(False)
                    self.btn_force_stop.set_visible(False)
                    GLib.timeout_add_seconds(3, lambda: self.output_view.hide_progress_bar() or False)
                    return False
                return True
            
            GLib.timeout_add(500, check_process_ended)
        else:
            self.output_view.hide_progress_bar()
            self.output_view.append_text("[UI] Failed to start process\n")
            dialog = Gtk.MessageDialog(
                transient_for=self.window,
                flags=0,
                message_type=Gtk.MessageType.ERROR,
                buttons=Gtk.ButtonsType.CLOSE,
                text=f"Failed to launch transcript: {cmd[0]}",
            )
            dialog.connect("response", lambda d, r: d.destroy())
            dialog.show()
