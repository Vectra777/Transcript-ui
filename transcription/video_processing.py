import subprocess
import tempfile
import os
import shutil


def extract_audio_from_video(input_video_path, output_format="wav"):
    """
    Extracts audio from a video file using ffmpeg and saves it to a temporary file.
    
    Args:
        input_video_path: Path to the input video file
        output_format: Audio format (default: "wav" for best compatibility with Whisper)
                      Options: "wav", "mp3", "flac", "m4a"
    
    Returns:
        str: Path to the temporary audio file, or None if extraction failed
        
    Note: Caller is responsible for deleting the temporary file when done.
    """
    # Check if ffmpeg is available
    if not shutil.which("ffmpeg"):
        print("Error: ffmpeg not found. Please install ffmpeg.")
        return None
    
    # Check if input file exists
    if not os.path.exists(input_video_path):
        print(f"Error: Input video file not found: {input_video_path}")
        return None
    
    # Create temporary file with appropriate extension
    temp_file = tempfile.NamedTemporaryFile(suffix=f".{output_format}", delete=False)
    output_audio_path = temp_file.name
    temp_file.close()
    
    # Build ffmpeg command
    # For WAV: use 16kHz mono for Whisper compatibility
    if output_format == "wav":
        command = [
            "ffmpeg",
            "-i", input_video_path,
            "-vn",  # No video
            "-acodec", "pcm_s16le",  # PCM 16-bit little-endian
            "-ar", "16000",  # 16kHz sample rate (Whisper's native rate)
            "-ac", "1",  # Mono
            "-y",  # Overwrite output file
            output_audio_path
        ]
    else:
        # For other formats, use high quality settings
        command = [
            "ffmpeg",
            "-i", input_video_path,
            "-vn",  # No video
            "-acodec", "libmp3lame" if output_format == "mp3" else "copy",
            "-q:a", "0",  # Highest quality
            "-y",  # Overwrite output file
            output_audio_path
        ]
    
    try:
        print(f"Extracting audio from video: {input_video_path}")
        result = subprocess.run(
            command,
            check=True,
            capture_output=True,
            text=True
        )
        print(f"Successfully extracted audio to: {output_audio_path}")
        return output_audio_path
        
    except subprocess.CalledProcessError as e:
        print(f"Error extracting audio with ffmpeg: {e}")
        print(f"stderr: {e.stderr}")
        # Clean up the temporary file if extraction failed
        if os.path.exists(output_audio_path):
            os.unlink(output_audio_path)
        return None


def extract_audio_ffmpeg(input_video_path):
    """
    Legacy function name for backwards compatibility.
    Extracts audio from a video file and saves it as a WAV.
    """
    return extract_audio_from_video(input_video_path, output_format="wav")