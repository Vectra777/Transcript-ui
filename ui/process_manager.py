"""Subprocess process management for transcription."""

import os
import fcntl
import subprocess
from typing import Optional, Callable
from gi.repository import GLib


class ProcessManager:
    """Manages subprocess execution with non-blocking I/O."""
    
    def __init__(self, output_callback: Callable[[str], None]):
        """Initialize process manager.
        
        Args:
            output_callback: Function to call with output text
        """
        self.output_callback = output_callback
        self.active_proc: Optional[subprocess.Popen] = None
        self.active_io_channel: Optional[GLib.IOChannel] = None
    
    def is_running(self) -> bool:
        """Check if a process is currently running."""
        return self.active_proc is not None
    
    def start_process(self, cmd: list, app_index: Optional[str] = None) -> bool:
        """Start a subprocess with non-blocking I/O.
        
        Args:
            cmd: Command and arguments to execute
            app_index: Optional app index to send to stdin
            
        Returns:
            True if process started successfully, False otherwise
        """
        if self.is_running():
            return False
        
        try:
            # Start the process with pipes for stdout/stderr AND stdin
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                stdin=subprocess.PIPE,
                bufsize=0,
            )
            
            # If using --capture-app, send the app index to stdin
            if app_index is not None:
                try:
                    proc.stdin.write(f"{app_index}\n".encode('utf-8'))
                    proc.stdin.flush()
                except Exception as e:
                    self.output_callback(f"[UI] Error sending app index to stdin: {e}\n")
            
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
                GLib.idle_add(self.output_callback, text)
                
                # If process ended and there's no more data, stop watching
                if proc.poll() is not None:
                    return False
                
                return True
            
            # Keep references so they don't get GC'd
            self.active_proc = proc
            self.active_io_channel = io_channel
            
            GLib.io_add_watch(io_channel, GLib.IO_IN | GLib.IO_HUP | GLib.IO_ERR, _on_io)
            
            return True
            
        except Exception as e:
            self.output_callback(f"[UI] Failed to start process: {e}\n")
            return False
    
    def send_stop_signal(self, stop_key: str = "ENTER") -> bool:
        """Send stop signal to the running process.
        
        Args:
            stop_key: Key to send (ENTER or single character)
            
        Returns:
            True if signal sent successfully, False otherwise
        """
        if not self.is_running():
            return False
        
        try:
            # Determine what to send based on stop key setting
            if stop_key == "ENTER" or stop_key == "":
                key_to_send = "\n"
            else:
                # Send the first character
                key_to_send = stop_key[0] if stop_key else "\n"
            
            # Write to the process stdin
            if self.active_proc.stdin:
                self.active_proc.stdin.write(key_to_send.encode())
                self.active_proc.stdin.flush()
                self.output_callback(f"\n[UI] Sent stop signal ('{stop_key}') to process\n")
                return True
            
        except Exception as e:
            self.output_callback(f"\n[UI] Failed to send stop signal: {e}\n")
        
        return False
    
    def force_stop(self) -> bool:
        """Force stop the running process by terminating it.
        
        Returns:
            True if process was terminated, False otherwise
        """
        if not self.is_running():
            return False
        
        try:
            # Try to terminate gracefully first
            self.active_proc.terminate()
            
            # Give it a moment to terminate
            import time
            time.sleep(0.5)
            
            # If still running, force kill
            if self.active_proc.poll() is None:
                self.active_proc.kill()
            
            self.clear_process()
            return True
            
        except Exception as e:
            self.output_callback(f"\n[UI] Failed to force stop process: {e}\n")
            return False
    
    def clear_process(self):
        """Clear the active process references."""
        self.active_proc = None
        self.active_io_channel = None
