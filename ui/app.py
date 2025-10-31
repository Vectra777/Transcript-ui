"""GTK Application for transcript UI."""

import gi
gi.require_version("Gtk", "4.0")

from gi.repository import Gtk, GLib, Gdk

from config.defaults import APPLICATION_ID, APPLICATION_NAME
from ui.main_window import MainWindow

# Try to import Adwaita for better theme support
try:
    gi.require_version("Adw", "1")
    from gi.repository import Adw
    HAS_ADWAITA = True
except (ValueError, ImportError):
    HAS_ADWAITA = False


class TranscriptApplication(Gtk.Application):
    """Main GTK Application."""
    
    def __init__(self):
        """Initialize application."""
        super().__init__(application_id=APPLICATION_ID)
        GLib.set_application_name(APPLICATION_NAME)
        
        # Setup theme preference to follow system
        self._setup_theme()
        
        # Install CSS for borderless button
        self._install_css()
    
    def _setup_theme(self):
        """Setup theme to follow system preference (light/dark)."""
        if HAS_ADWAITA:
            # Use Adwaita style manager for automatic light/dark theme
            style_manager = Adw.StyleManager.get_default()
            # DEFAULT means: automatically follow system preference
            style_manager.set_color_scheme(Adw.ColorScheme.DEFAULT)
        else:
            # Fallback: Use system GTK theme settings
            # GTK4 automatically respects system dark mode preference
            pass
    
    def _install_css(self):
        """Install CSS styling."""
        css = b"""
        .borderless-button {
          background-color: transparent;
          border: none;
          box-shadow: none;
          padding: 4px;
        }
        .borderless-button:hover,
        .borderless-button:active {
          background-color: transparent;
        }
        """
        
        provider = Gtk.CssProvider()
        provider.load_from_data(css)
        display = Gdk.Display.get_default()
        Gtk.StyleContext.add_provider_for_display(
            display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )
    
    def do_activate(self):
        """Activate the application."""
        # Create and show main window
        main_window = MainWindow(self)
        main_window.show()


def run():
    """Run the application."""
    app = TranscriptApplication()
    app.run()


if __name__ == "__main__":
    run()
