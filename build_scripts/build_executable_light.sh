#!/bin/bash
# Lightweight build script - requires dependencies on target system

# Activate virtual environment if it exists
if [ -d "env" ]; then
    source env/bin/activate
fi

# Clean previous builds
rm -rf build/ dist/

# Run PyInstaller - LIGHTWEIGHT VERSION
pyinstaller \
    --name="TranscriptUI" \
    --windowed \
    --onedir \
    --add-data="transcription/transcript.py:transcription" \
    --hidden-import=gi \
    --hidden-import=gi.repository.Gtk \
    --hidden-import=gi.repository.GLib \
    --hidden-import=gi.repository.Gdk \
    --hidden-import=gi.repository.Gio \
    --hidden-import=whisper \
    --exclude-module=tensorflow \
    --exclude-module=tensorboard \
    --exclude-module=pandas \
    --exclude-module=matplotlib \
    --exclude-module=scipy \
    --exclude-module=sklearn \
    --exclude-module=IPython \
    --exclude-module=jupyter \
    --exclude-module=notebook \
    --noconfirm \
    ui/interface.py

echo ""
echo "=== LIGHTWEIGHT BUILD COMPLETE ==="
echo "Application folder: dist/TranscriptUI/"
echo "Run with: ./dist/TranscriptUI/TranscriptUI"
echo ""
echo "REQUIREMENTS ON TARGET SYSTEM:"
echo "- Python 3.10+"
echo "- GTK4: sudo apt install libgtk-4-1 gir1.2-gtk-4.0 python3-gi"
echo "- FFmpeg: sudo apt install ffmpeg"
echo "- Whisper & PyTorch must be installed:"
echo "  pip install openai-whisper torch --extra-index-url https://download.pytorch.org/whl/cpu"
