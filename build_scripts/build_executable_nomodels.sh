#!/bin/bash
# No-models build script - Models download on first run (~500MB build)

# Activate virtual environment if it exists
if [ -d "env" ]; then
    source env/bin/activate
fi

# Clean previous builds
rm -rf build/ dist/

# Run PyInstaller - NO MODELS VERSION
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
    --hidden-import=torch \
    --hidden-import=numpy \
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
echo "=== NO-MODELS BUILD COMPLETE ==="
echo "Application folder: dist/TranscriptUI/"
echo "Run with: ./dist/TranscriptUI/TranscriptUI"
echo ""
echo "Size: ~500MB (models NOT included)"
echo ""
echo "IMPORTANT: Models will download automatically on first use"
echo "  - tiny: ~75 MB"
echo "  - base: ~150 MB (default)"
echo "  - small: ~500 MB"
echo "  - medium: ~1.5 GB"
echo "  - large: ~3 GB"
echo ""
echo "REQUIREMENTS ON TARGET SYSTEM:"
echo "- GTK4: sudo apt install libgtk-4-1 gir1.2-gtk-4.0 python3-gi"
echo "- FFmpeg: sudo apt install ffmpeg"
echo "- Internet connection for first-time model download"
