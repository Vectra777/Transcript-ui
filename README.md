# Transcript

Audio and video transcription using OpenAI Whisper.

## Features

- Transcribe audio files (WAV, MP3, FLAC, etc.)
- Transcribe video files (MP4, MKV, AVI, etc.)
- Capture live audio from system sources
- Record from specific applications
- GPU acceleration support

## Installation

### From Source
```bash
python3 -m venv env
source env/bin/activate
pip install -r requirements.txt
python3 main.py
```

### Flatpak (Recommended)
```bash
flatpak-builder --user --install build com.conv.transcript.json
flatpak run com.conv.transcript
```

## Usage

**GUI:** Run `python3 main.py` or launch from applications menu (Flatpak).

**CLI:** 
```bash
# Transcribe a file
./transcription/transcript.py audio.mp3 -m base -l en -o output.txt

# Capture from audio source
./transcription/transcript.py --capture --device "source-name"

# Capture from application
./transcription/transcript.py --capture-app
```

## Requirements

- Python 3.10+
- GTK 4
- FFmpeg
- CUDA (optional, for GPU acceleration)

## License

MIT
