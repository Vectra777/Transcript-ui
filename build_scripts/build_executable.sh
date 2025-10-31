#!/bin/bash
# Build script for creating a standalone executable of the Transcript UI

# Activate virtual environment if it exists
if [ -d "env" ]; then
    source env/bin/activate
fi

# Clean previous builds
rm -rf build/ dist/

# Run PyInstaller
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
    --hidden-import=numpy \
    --noconfirm \
    ui/interface.py

echo "Build complete! Application folder is in dist/TranscriptUI/"
echo "Run with: ./dist/TranscriptUI/TranscriptUI"
