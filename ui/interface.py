import gi
import sys
import os
import fcntl
import subprocess
from pathlib import Path

gi.require_version("Gtk", "4.0")

from gi.repository import Gtk, GLib, Gdk, Gio


class MyApplication(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="com.conv.fr")
        GLib.set_application_name('My Gtk Application')

        # Install CSS to make the launch button appear borderless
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
        window = Gtk.ApplicationWindow(application=self, title="Transcript UI")
        window.set_default_size(900, 480)

        # Simple container
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.set_margin_top(6)
        box.set_margin_bottom(6)
        box.set_margin_start(6)
        box.set_margin_end(6)
        window.set_child(box)

        # Options grid for passing arguments to `transcript`
        grid = Gtk.Grid(column_spacing=6, row_spacing=6)

        # Row 0: audio file (positional) and model
        grid.attach(Gtk.Label(label="Audio file:"), 0, 0, 1, 1)
        audio_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        self.entry_audio_file = Gtk.Entry()
        self.entry_audio_file.set_hexpand(True)
        audio_box.append(self.entry_audio_file)
        # Browse button with icon
        self.btn_browse = Gtk.Button()
        img = Gtk.Image.new_from_icon_name("document-open-symbolic")
        self.btn_browse.set_child(img)
        self.btn_browse.connect("clicked", self._on_browse_clicked, window)
        audio_box.append(self.btn_browse)
        grid.attach(audio_box, 1, 0, 1, 1)

        grid.attach(Gtk.Label(label="Model:"), 2, 0, 1, 1)
        # Model selector (drop-down)
        self.combo_model = Gtk.ComboBoxText()
        for m in ("tiny", "base", "small", "medium", "large", "turbo"):
            self.combo_model.append_text(m)
        self.combo_model.set_active(1)  # default to "base"
        grid.attach(self.combo_model, 3, 0, 1, 1)

        # Row 1: language and output
        grid.attach(Gtk.Label(label="Language:"), 0, 1, 1, 1)
        self.entry_language = Gtk.Entry()
        grid.attach(self.entry_language, 1, 1, 1, 1)

        grid.attach(Gtk.Label(label="Output:"), 2, 1, 1, 1)
        self.entry_output = Gtk.Entry()
        grid.attach(self.entry_output, 3, 1, 1, 1)

        # Row 2: capture, stream, device
        self.check_capture = Gtk.CheckButton(label="Capture")
        grid.attach(self.check_capture, 0, 2, 1, 1)

        self.check_stream = Gtk.CheckButton(label="Stream")
        grid.attach(self.check_stream, 1, 2, 1, 1)

        grid.attach(Gtk.Label(label="Device:"), 2, 2, 1, 1)
        # Two widgets will occupy the device cell: an entry for pulse device names
        # and a combo used when capture is enabled (cpu / cuda). We'll switch visibility.
        self.entry_device = Gtk.Entry()
        self.entry_device.set_placeholder_text("pulse device name (optional)")
        grid.attach(self.entry_device, 3, 2, 1, 1)

        self.combo_device = Gtk.ComboBoxText()
        self.combo_device.append_text("cpu")
        self.combo_device.append_text("cuda")
        self.combo_device.set_active(1)
        # Show cpu/cuda dropdown on the main page per request
        self.combo_device.set_visible(True)
        self.combo_device.set_sensitive(True)
        grid.attach(self.combo_device, 3, 2, 1, 1)

        # Row 3: duration, chunk-duration, stop-key
        grid.attach(Gtk.Label(label="Duration(s):"), 0, 3, 1, 1)
        self.entry_duration = Gtk.Entry()
        grid.attach(self.entry_duration, 1, 3, 1, 1)

        grid.attach(Gtk.Label(label="Chunk(s):"), 2, 3, 1, 1)
        self.entry_chunk_duration = Gtk.Entry()
        self.entry_chunk_duration.set_text("5.0")
        grid.attach(self.entry_chunk_duration, 3, 3, 1, 1)

        grid.attach(Gtk.Label(label="Stop key:"), 0, 4, 1, 1)
        self.entry_stop_key = Gtk.Entry()
        self.entry_stop_key.set_text("ENTER")
        grid.attach(self.entry_stop_key, 1, 4, 1, 1)

        box.append(grid)

        # Connect capture toggled handler to update widget sensitivity
        self.check_capture.connect("toggled", self._on_capture_toggled)

        # Borderless button that launches `transcript`
        button = Gtk.Button(label="Launch Transcript")
        button.get_style_context().add_class("borderless-button")
        button.connect("clicked", self._on_launch_clicked, window)
        box.append(button)

        # Stop button (hidden by default, shown when capture is running)
        self.btn_stop = Gtk.Button(label="Stop Capture")
        self.btn_stop.connect("clicked", self._on_stop_clicked)
        self.btn_stop.set_visible(False)
        box.append(self.btn_stop)

        # TextView to show stdout/stderr from the launched process
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_vexpand(True)
        scrolled.set_hexpand(True)

        self.output_view = Gtk.TextView()
        self.output_view.set_editable(False)
        self.output_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.output_buffer = self.output_view.get_buffer()

        scrolled.set_child(self.output_view)
        box.append(scrolled)

        # Keep references to active process/channel so callbacks can access them
        self._active_proc = None
        self._active_io_channel = None

        # Initialize sensitivities: when not capturing, certain controls should be disabled
        self._on_capture_toggled(self.check_capture)

        window.present()

    def _on_launch_clicked(self, button, window):
        """Attempt to launch the `transcript` script and stream its stdout/stderr into the TextView.

        Strategy:
        - Prefer a `transcript` file located at the project root (two levels up from this file).
        - Fall back to invoking `transcript` from PATH.
        - Use a subprocess with stdout/stderr piped, and a GLib IO watch to read output without blocking.
        """
        # project root is two levels up from ui/interface.py
        script_path = Path(__file__).resolve().parents[1] / "transcription" / "transcript.py"

        if script_path.exists() and os.access(script_path, os.X_OK):
            cmd = [str(script_path)]
        else:
            cmd = ["transcript"]

        # Build CLI args from UI fields
        try:
            audio_file = self.entry_audio_file.get_text().strip()
            model = self.combo_model.get_active_text().strip() if self.combo_model.get_active_text() else ""
            language = self.entry_language.get_text().strip()
            output = self.entry_output.get_text().strip()
            duration = self.entry_duration.get_text().strip()
            chunk = self.entry_chunk_duration.get_text().strip()
            stop_key = self.entry_stop_key.get_text().strip()
            capture = bool(self.check_capture.get_active())
            stream = bool(self.check_stream.get_active())
            # device value depends on capture: if capture enabled use model-device combo, else use pulse device entry
            if capture:
                device_combo_text = self.combo_device.get_active_text()
                model_device = device_combo_text.strip() if device_combo_text else "cuda"
                pulse_device = ""
            else:
                model_device = ""
                pulse_device = self.entry_device.get_text().strip()
        except Exception:
            # If any UI fields are missing for some reason, fall back to defaults
            audio_file = model = language = output = pulse_device = model_device = duration = chunk = stop_key = ""
            capture = stream = False

        # If an audio file is provided and capture is not selected, pass it as the positional argument
        if audio_file and not capture:
            cmd.append(audio_file)

        if model:
            cmd += ["-m", model]
        if language:
            cmd += ["-l", language]
        if output:
            cmd += ["-o", output]
        if capture:
            # If capture enabled but no pulse device specified, list sources and prompt user
            if not pulse_device:
                # Run transcript --list to get available sources
                list_cmd = [cmd[0], "--list"]
                try:
                    result = subprocess.run(list_cmd, capture_output=True, text=True, timeout=5)
                    if result.returncode == 0:
                        # Parse the output: lines like "[0] source_name"
                        sources = []
                        for line in result.stdout.splitlines():
                            line = line.strip()
                            if line.startswith("[") and "]" in line:
                                try:
                                    idx_end = line.index("]")
                                    idx = line[1:idx_end].strip()
                                    name = line[idx_end+1:].strip()
                                    sources.append((idx, name))
                                except Exception:
                                    pass
                        
                        if sources:
                            # Show a dialog to pick a source
                            choice = self._show_source_picker(window, sources)
                            if choice is not None:
                                pulse_device = choice
                            else:
                                # User cancelled
                                self._append_output("[UI] Source selection cancelled\n")
                                return
                        else:
                            dialog = Gtk.MessageDialog(
                                transient_for=window,
                                flags=0,
                                message_type=Gtk.MessageType.ERROR,
                                buttons=Gtk.ButtonsType.CLOSE,
                                text="No PulseAudio sources found. Make sure PulseAudio or PipeWire is running.",
                            )
                            dialog.connect("response", lambda d, r: d.destroy())
                            dialog.show()
                            return
                    else:
                        dialog = Gtk.MessageDialog(
                            transient_for=window,
                            flags=0,
                            message_type=Gtk.MessageType.ERROR,
                            buttons=Gtk.ButtonsType.CLOSE,
                            text=f"Failed to list sources: {result.stderr}",
                        )
                        dialog.connect("response", lambda d, r: d.destroy())
                        dialog.show()
                        return
                except Exception as e:
                    dialog = Gtk.MessageDialog(
                        transient_for=window,
                        flags=0,
                        message_type=Gtk.MessageType.ERROR,
                        buttons=Gtk.ButtonsType.CLOSE,
                        text=f"Failed to list sources: {e}",
                    )
                    dialog.connect("response", lambda d, r: d.destroy())
                    dialog.show()
                    return

            cmd += ["--capture"]
            # Now we have pulse_device set (either from UI or from picker)
            if pulse_device:
                cmd += ["--device", pulse_device]
            # Also pass model-device as an explicit flag so transcript can use it (if supported)
            if model_device:
                cmd += ["--model-device", model_device]
            if duration:
                cmd += ["--duration", duration]
            if stream:
                cmd += ["--stream"]
            if chunk:
                cmd += ["--chunk-duration", chunk]
            if stop_key:
                cmd += ["-k", stop_key]
        else:
            # Non-capture mode: pass pulse device if provided
            if pulse_device:
                cmd += ["--device", pulse_device]
            # If user provided a model-device even in non-capture mode, still include it
            if model_device:
                cmd += ["--model-device", model_device]

        # If there's already an active process, inform the user
        if getattr(self, "_active_proc", None) is not None:
            dialog = Gtk.MessageDialog(
                transient_for=window,
                flags=0,
                message_type=Gtk.MessageType.INFO,
                buttons=Gtk.ButtonsType.OK,
                text="A transcript process is already running.",
            )
            dialog.run()
            dialog.destroy()
            return

        try:
            # Start the process with pipes for stdout/stderr AND stdin
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                stdin=subprocess.PIPE,
                bufsize=0,
            )

            # Make the fd non-blocking so reads won't hang
            fd = proc.stdout.fileno()
            flags = fcntl.fcntl(fd, fcntl.F_GETFL)
            fcntl.fcntl(fd, fcntl.F_SETFL, flags | os.O_NONBLOCK)

            # Create a GLib IOChannel for the fd and watch for readable data
            io_channel = GLib.IOChannel.unix_new(fd)

            def _on_io(channel, condition):
                try:
                    # Try to read whatever is available
                    data = os.read(fd, 4096)
                except BlockingIOError:
                    return True
                except Exception:
                    return False

                if not data:
                    # EOF
                    return False

                try:
                    text = data.decode("utf-8", errors="replace")
                except Exception:
                    text = str(data)

                # Append on the main thread
                GLib.idle_add(self._append_output, text)

                # If process ended and there's no more data, stop watching
                if proc.poll() is not None:
                    # Hide stop button when process ends
                    GLib.idle_add(self.btn_stop.set_visible, False)
                    return False

                return True

            # Keep references so they don't get GC'd
            self._active_proc = proc
            self._active_io_channel = io_channel

            # Show stop button if in capture mode
            if capture:
                self.btn_stop.set_visible(True)

            GLib.io_add_watch(io_channel, GLib.IO_IN | GLib.IO_HUP | GLib.IO_ERR, _on_io)

        except FileNotFoundError:
            dialog = Gtk.MessageDialog(
                transient_for=window,
                flags=0,
                message_type=Gtk.MessageType.ERROR,
                buttons=Gtk.ButtonsType.CLOSE,
                text=f"transcript not found: {cmd[0]}",
            )
            dialog.run()
            dialog.destroy()
        except Exception as e:
            dialog = Gtk.MessageDialog(
                transient_for=window,
                flags=0,
                message_type=Gtk.MessageType.ERROR,
                buttons=Gtk.ButtonsType.CLOSE,
                text=f"Failed to launch transcript: {e}",
            )
            dialog.run()
            dialog.destroy()

    def _on_stop_clicked(self, button):
        """Send the stop key to the running transcript process to stop capture."""
        if self._active_proc is None:
            return
        
        try:
            # Get the configured stop key
            stop_key = self.entry_stop_key.get_text().strip()
            
            # Determine what to send based on stop key setting
            if stop_key == "ENTER" or stop_key == "":
                key_to_send = "\n"
            else:
                # Send the first character
                key_to_send = stop_key[0] if stop_key else "\n"
            
            # Write to the process stdin
            if self._active_proc.stdin:
                self._active_proc.stdin.write(key_to_send.encode())
                self._active_proc.stdin.flush()
                self._append_output(f"\n[UI] Sent stop signal ('{stop_key}') to process\n")
            
            # Hide the stop button
            self.btn_stop.set_visible(False)
            
            # Clear the active process reference after a short delay
            def clear_proc():
                self._active_proc = None
                self._active_io_channel = None
                return False
            GLib.timeout_add(500, clear_proc)
            
        except Exception as e:
            self._append_output(f"\n[UI] Failed to send stop signal: {e}\n")

    def _append_output(self, text):
        """Append text to the output TextView and scroll to the end."""
        end_iter = self.output_buffer.get_end_iter()
        self.output_buffer.insert(end_iter, text)
        # Scroll to the end
        mark = self.output_buffer.create_mark(None, self.output_buffer.get_end_iter(), False)
        self.output_view.scroll_to_mark(mark, 0.0, True, 0.0, 1.0)

    def _on_capture_toggled(self, checkbutton):
        """Update widget sensitivities and visibility based on capture checkbox state."""
        active = bool(checkbutton.get_active())

        # When capture is enabled, disable audio file entry and browse
        self.entry_audio_file.set_sensitive(not active)
        self.btn_browse.set_sensitive(not active)

        # Enable/disable stream related controls
        self.entry_duration.set_sensitive(active)
        self.entry_chunk_duration.set_sensitive(active)
        self.entry_stop_key.set_sensitive(active)
        self.check_stream.set_sensitive(active)

        # Swap device widgets: hide pulse device entry when capture active; keep combo visible on main page
        self.entry_device.set_visible(not active)
        self.entry_device.set_sensitive(not active)
        # keep cpu/cuda combo visible on main page; keep it enabled
        self.combo_device.set_visible(True)
        self.combo_device.set_sensitive(True)

        # If capture enabled, clear audio file path
        if active:
            try:
                self.entry_audio_file.set_text("")
            except Exception:
                pass

    def _on_browse_clicked(self, button, window):
        """Open a FileChooserDialog filtered to audio files and set the entry when chosen."""
        try:
            self._append_output("[UI] Browse clicked\n")
        except Exception:
            print("[UI] Browse clicked")

        # Use a FileChooserDialog (GTK4) and handle response via the 'response' signal
        dialog = Gtk.FileChooserDialog(title="Select audio file", transient_for=window, modal=True, action=Gtk.FileChooserAction.OPEN)
        dialog.add_buttons("Cancel", Gtk.ResponseType.CANCEL, "Open", Gtk.ResponseType.ACCEPT)

        # Add an audio file filter (mime + common extensions)
        filter_audio = Gtk.FileFilter()
        filter_audio.set_name("Audio files")
        try:
            filter_audio.add_mime_type("audio/*")
        except Exception:
            pass
        for p in ("*.wav", "*.mp3", "*.flac", "*.m4a", "*.aac", "*.ogg", "*.oga", "*.opus"):
            try:
                filter_audio.add_pattern(p)
            except Exception:
                pass
        dialog.add_filter(filter_audio)

        # Add an 'All files' filter as an option
        allf = Gtk.FileFilter()
        allf.set_name("All files")
        try:
            allf.add_pattern("*")
        except Exception:
            pass
        dialog.add_filter(allf)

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
                        self.entry_audio_file.set_text(path)
                except Exception:
                    pass
            dlg.destroy()

        dialog.connect("response", _on_response)
        dialog.show()

    def _show_source_picker(self, window, sources):
        """Show a dialog with a list of sources and return the selected source name, or None if cancelled."""
        dialog = Gtk.Dialog(title="Select Audio Source", transient_for=window, modal=True)
        dialog.add_buttons("Cancel", Gtk.ResponseType.CANCEL, "Select", Gtk.ResponseType.OK)
        dialog.set_default_size(400, 300)

        box = dialog.get_content_area()
        box.set_spacing(6)
        box.set_margin_top(6)
        box.set_margin_bottom(6)
        box.set_margin_start(6)
        box.set_margin_end(6)

        label = Gtk.Label(label="Select a PulseAudio/PipeWire source:")
        box.append(label)

        # Create a ListBox to show sources
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_vexpand(True)
        scrolled.set_hexpand(True)

        listbox = Gtk.ListBox()
        listbox.set_selection_mode(Gtk.SelectionMode.SINGLE)
        scrolled.set_child(listbox)

        # Populate with sources
        for idx, name in sources:
            row = Gtk.ListBoxRow()
            lbl = Gtk.Label(label=f"[{idx}] {name}", xalign=0)
            lbl.set_margin_top(4)
            lbl.set_margin_bottom(4)
            lbl.set_margin_start(8)
            lbl.set_margin_end(8)
            row.set_child(lbl)
            row.source_name = name  # Store the source name in the row
            listbox.append(row)

        # Select the first item by default
        if sources:
            listbox.select_row(listbox.get_row_at_index(0))

        box.append(scrolled)

        selected_source = None

        def _on_dialog_response(dlg, response):
            nonlocal selected_source
            if response == Gtk.ResponseType.OK:
                row = listbox.get_selected_row()
                if row:
                    selected_source = row.source_name
            dlg.destroy()

        dialog.connect("response", _on_dialog_response)
        dialog.show()
        
        # Run a nested event loop to wait for the dialog response (synchronous-like behavior)
        # GTK4 doesn't have dialog.run(), so we use a simple wait pattern
        # We'll use a GLib main loop iteration approach
        loop = GLib.MainLoop()
        
        def _on_close(d, r):
            nonlocal selected_source
            if r == Gtk.ResponseType.OK:
                row = listbox.get_selected_row()
                if row:
                    selected_source = row.source_name
            loop.quit()

        dialog.connect("response", _on_close)
        loop.run()

        return selected_source



