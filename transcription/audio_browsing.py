import subprocess


def list_application_sinks():
    """
    """
    try:
        output = subprocess.check_output(['pactl', 'list', 'sink-inputs'], text=True)
        apps = []
        
        current_app = {}
        for line in output.split('\n'):
            line = line.strip()
            
            # New sink input entry
            if line.startswith('Sink Input #'):
                if current_app:
                    apps.append(current_app)
                current_app = {'index': line.split('#')[1]}
            
            # Application name
            elif line.startswith('application.name ='):
                name = line.split('=', 1)[1].strip().strip('"')
                current_app['app_name'] = name
            
            # Application process binary
            elif line.startswith('application.process.binary ='):
                binary = line.split('=', 1)[1].strip().strip('"')
                current_app['app_binary'] = binary
            
            # Sink (which output device it's using)
            elif line.startswith('Sink:'):
                current_app['sink'] = line.split(':', 1)[1].strip()
            
            # State
            elif line.startswith('State:'):
                current_app['state'] = line.split(':', 1)[1].strip()
        
        # Add last app
        if current_app:
            apps.append(current_app)
        
        return apps
    
    except FileNotFoundError:
        print("Error: 'pactl' command not found. Please install PulseAudio or PipeWire.")
        return []
    except subprocess.CalledProcessError as e:
        print(f"Error running pactl: {e}")
        return []


def print_available_apps():
    """
    Print all currently playing applications with indices.
    Returns the list of applications.
    """
    print("\n=== Currently Playing Applications ===\n")
    
    apps = list_application_sinks()
    
    if not apps:
        print("No applications currently playing audio.")
        print("Please start playing audio in an application (Firefox, game, music player, etc.)")
        return []
    
    for i, app in enumerate(apps):
        print(f"[{i}] {app.get('app_name', 'Unknown Application')}")
        print(f"    Binary: {app.get('app_binary', 'unknown')}")
        print(f"    State: {app.get('state', 'RUNNING')}")
        print()
    
    return apps


def get_sink_monitor_for_app(app_sink):
    """
    Get the monitor source name for the sink that an app is using.
    
    Args:
        app_sink: The sink number/name the app is playing to
    
    Returns:
        Monitor source name, or None if not found
    """
    try:
        # Get list of sinks
        output = subprocess.check_output(['pactl', 'list', 'sinks'], text=True)
        
        current_sink = {}
        for line in output.split('\n'):
            line = line.strip()
            
            if line.startswith('Sink #'):
                if current_sink:
                    # Check if this is the sink we're looking for
                    if current_sink.get('number') == app_sink or current_sink.get('name') == app_sink:
                        return current_sink.get('monitor_source')
                current_sink = {'number': line.split('#')[1]}
            
            elif line.startswith('Name:'):
                current_sink['name'] = line.split(':', 1)[1].strip()
            
            elif line.startswith('Monitor Source:'):
                current_sink['monitor_source'] = line.split(':', 1)[1].strip()
        
        # Check last sink
        if current_sink:
            if current_sink.get('number') == app_sink or current_sink.get('name') == app_sink:
                return current_sink.get('monitor_source')
        
        return None
        
    except (FileNotFoundError, subprocess.CalledProcessError):
        return None


def record_from_app(app_sink, app_name="Unknown", duration=10, output_file=None):
    """
    Record audio from a specific application using FFmpeg.
    
    Args:
        app_sink: The sink that the application is playing to
        app_name: Application name for display
        duration: Duration in seconds to record
        output_file: Output file path (default: auto-generated)
    """
    # Get the monitor source for this sink
    monitor_source = get_sink_monitor_for_app(app_sink)
    
    if not monitor_source:
        print(f"Error: Could not find monitor source for sink {app_sink}")
        return False
    
    if not output_file:
        safe_name = app_name.replace(' ', '_').replace('/', '_').replace(':', '_')
        output_file = f"recording_{safe_name}.wav"
    
    print(f"\n{'='*60}")
    print(f"Recording from: {app_name}")
    print(f"Monitor source: {monitor_source}")
    print(f"Duration: {duration} seconds")
    print(f"Output: {output_file}")
    print(f"{'='*60}\n")
    
    try:
        cmd = [
            'ffmpeg',
            '-f', 'pulse',
            '-i', monitor_source,
            '-t', str(duration),
            '-y',
            output_file
        ]
        
        subprocess.run(cmd, check=True)
        
        print(f"\n✓ Successfully recorded audio to {output_file}")
        return True
        
    except FileNotFoundError:
        print("Error: FFmpeg not found. Please install FFmpeg.")
        return False
    except subprocess.CalledProcessError as e:
        print(f"Error during recording: {e}")
        return False
    except KeyboardInterrupt:
        print(f"\nRecording stopped by user. Audio saved to {output_file}")
        return True



if __name__ == "__main__":
    import sys
    
    # Print available applications
    apps = print_available_apps()
    
    if not apps:
        print("\nPlease start playing audio in an application and try again.")
        sys.exit(1)
    
    # If index provided as command line argument
    if len(sys.argv) > 1:
        try:
            index = int(sys.argv[1])
            duration = int(sys.argv[2]) if len(sys.argv) > 2 else 10
            output_file = sys.argv[3] if len(sys.argv) > 3 else None
            
            if 0 <= index < len(apps):
                app = apps[index]
                app_sink = app.get('sink', '').strip()
                app_name = app.get('app_name', 'Unknown')
                print(f"\nSelected: {app_name}")
                record_from_app(app_sink, app_name, duration, output_file)
            else:
                print(f"\nError: Invalid index. Please choose 0-{len(apps)-1}")
                sys.exit(1)
        except ValueError:
            print("\nUsage: python3 audio_browsing.py [index] [duration] [output_file]")
            print("Example: python3 audio_browsing.py 0 10 my_recording.wav")
            sys.exit(1)
    else:
        # Interactive mode
        print(f"\n{'='*60}")
        try:
            choice = input(f"Choose an app to record from [0-{len(apps)-1}]: ").strip()
            index = int(choice)
            
            if 0 <= index < len(apps):
                duration_input = input("Duration in seconds (default 10): ").strip()
                duration = int(duration_input) if duration_input else 10
                
                app = apps[index]
                app_sink = app.get('sink', '').strip()
                app_name = app.get('app_name', 'Unknown')
                print(f"\nSelected: {app_name}")
                record_from_app(app_sink, app_name, duration)
            else:
                print(f"Error: Invalid index. Please choose 0-{len(apps)-1}")
                sys.exit(1)
                
        except ValueError:
            print("Error: Please enter a valid number")
            sys.exit(1)
        except KeyboardInterrupt:
            print("\n\nCancelled by user")
            sys.exit(0)

