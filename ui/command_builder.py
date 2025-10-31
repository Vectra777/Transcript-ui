"""Command builder for transcript CLI."""

import subprocess
from pathlib import Path
from typing import Dict, Any, Optional, Tuple, List


class CommandBuilder:
    """Builds command-line arguments for transcript script."""
    
    def __init__(self):
        """Initialize command builder."""
        # Find transcript script path
        # Go up from ui/command_builder.py to conv/, then into transcription/
        script_path = Path(__file__).resolve().parent.parent / "transcription" / "transcript.py"
        
        if script_path.exists():
            self.base_cmd = [str(script_path)]
        else:
            self.base_cmd = ["transcript"]
    
    def build_command(
        self,
        values: Dict[str, Any],
        device: Optional[str] = None,
        app_index: Optional[str] = None
    ) -> Tuple[List[str], Optional[str], str]:
        """Build command from control values.
        
        Args:
            values: Dictionary of control values
            device: Optional device name (for source capture)
            app_index: Optional app index (for app capture)
            
        Returns:
            Tuple of (command_list, app_index_for_stdin, capture_mode)
            where capture_mode is '', 'source', or 'app'
        """
        cmd = self.base_cmd.copy()
        capture_mode = ''
        
        # If an audio file is provided and capture is not selected, pass it as positional arg
        if values['audio_file'] and not values['capture']:
            cmd.append(values['audio_file'])
        
        # Add model
        if values['model']:
            cmd += ["-m", values['model']]
        
        # Add language
        if values['language']:
            cmd += ["-l", values['language']]
        
        # Add output
        if values['output']:
            cmd += ["-o", values['output']]
        
        # Handle capture mode
        if values['capture']:
            if app_index is not None:
                # Use --capture-app for application capture
                cmd += ["--capture-app"]
                capture_mode = 'app'
            else:
                # Use regular --capture for source capture
                cmd += ["--capture"]
                capture_mode = 'source'
                if device:
                    cmd += ["--device", device]
            
            # Add model-device
            if values['model_device']:
                cmd += ["--model-device", values['model_device']]
            
            # Add duration
            if values['duration']:
                cmd += ["--duration", values['duration']]
            
            # Add stream
            if values['stream']:
                cmd += ["--stream"]
            
            # Add chunk duration
            if values['chunk']:
                cmd += ["--chunk-duration", values['chunk']]
            
            # Add stop key
            if values['stop_key']:
                cmd += ["-k", values['stop_key']]
        else:
            # Non-capture mode: pass pulse device if provided
            if values['device']:
                cmd += ["--device", values['device']]
            
            # If user provided a model-device even in non-capture mode, include it
            if values['model_device']:
                cmd += ["--model-device", values['model_device']]
        
        return cmd, app_index, capture_mode
    
    @staticmethod
    def list_sources() -> Tuple[List[Tuple[str, str]], List[Tuple[str, str]]]:
        """List available audio sources and applications.
        
        Returns:
            Tuple of (sources, app_sources) where each is a list of (index, name) tuples
        """
        # Go up from ui/command_builder.py to conv/, then into transcription/
        script_path = Path(__file__).resolve().parent.parent / "transcription" / "transcript.py"
        
        if script_path.exists():
            base_cmd = [str(script_path)]
        else:
            base_cmd = ["transcript"]
        
        sources = []
        app_sources = []
        
        try:
            # List hardware sources
            result = subprocess.run(
                base_cmd + ["--list"],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result.returncode == 0:
                seen_names = set()
                for line in result.stdout.splitlines():
                    line = line.strip()
                    if line.startswith("[") and "]" in line:
                        try:
                            idx_end = line.index("]")
                            idx = line[1:idx_end].strip()
                            name = line[idx_end+1:].strip()
                            if name not in seen_names:
                                sources.append((idx, name))
                                seen_names.add(name)
                        except Exception:
                            pass
            
            # List applications
            result_app = subprocess.run(
                base_cmd + ["--list-apps"],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result_app.returncode == 0:
                app_seen = set()
                for line in result_app.stdout.splitlines():
                    line = line.strip()
                    if line.startswith("[") and "]" in line:
                        try:
                            idx_end = line.index("]")
                            idx = line[1:idx_end].strip()
                            name = line[idx_end+1:].strip()
                            if name not in app_seen and name not in seen_names:
                                app_sources.append((idx, name))
                                app_seen.add(name)
                        except Exception:
                            pass
        
        except Exception as e:
            print(f"Error listing sources: {e}")
        
        return sources, app_sources
