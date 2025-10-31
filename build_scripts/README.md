# PyInstaller Build Scripts for Transcript UI

This directory contains scripts to build standalone executables of the Transcript UI application using PyInstaller.

## Build Variants

### 1. Full Build (`build_executable.sh`)
**Size: ~3-4GB** | **Portability: Complete** | **Setup Required: None**

The complete build with all dependencies bundled.

```bash
./build_scripts/build_executable.sh
```

**Includes:**
- All Whisper models
- PyTorch (GPU support)
- TensorFlow
- All dependencies

**Use when:** Maximum portability is needed, target system has no Python/dependencies installed.

---

### 2. Lightweight Build (`build_executable_light.sh`) ⭐ Recommended
**Size: ~1-2GB** | **Portability: Partial** | **Setup Required: pip install whisper torch**

Optimized build excluding unnecessary packages.

```bash
./build_scripts/build_executable_light.sh
```

**Excludes:**
- TensorFlow (not needed for Whisper)
- pandas, matplotlib, scipy
- sklearn, jupyter, notebook

**Reduces size by: ~60-70%**

**Use when:** Best balance between size and portability. Target system has Python and can run `pip install openai-whisper torch`.

---

### 3. No-Models Build (`build_executable_nomodels.sh`)
**Size: ~2.5GB** | **Portability: Partial** | **Setup Required: Models download on first run**

Build without bundled Whisper models - they download automatically on first use.

```bash
./build_scripts/build_executable_nomodels.sh
```

**Reduces size by: ~500MB**

**Use when:** You want to let users choose which models to download, or to reduce initial download size.

---

## Quick Start

1. **Choose a build variant** (lightweight recommended)
2. **Run the build script:**
   ```bash
   cd /home/vectra/code/code/script/conv
   ./build_scripts/build_executable_light.sh
   ```
3. **Find the executable:**
   ```bash
   ./dist/TranscriptUI/TranscriptUI
   ```

## Testing the Executable

```bash
# Run the built executable
./dist/TranscriptUI/TranscriptUI

# Check the build size
du -sh dist/TranscriptUI/

# Package for distribution
tar czf TranscriptUI.tar.gz dist/TranscriptUI/
```

## Manual Build (Alternative)

If you prefer to run PyInstaller manually:

```bash
# Activate virtual environment
source env/bin/activate

# Build with PyInstaller
pyinstaller --name="TranscriptUI" \
    --windowed \
    --onedir \
    --add-data="transcription/transcript.py:transcription" \
    --hidden-import=gi \
    --hidden-import=gi.repository.Gtk \
    --hidden-import=gi.repository.GLib \
    --hidden-import=gi.repository.Gdk \
    --hidden-import=gi.repository.Gio \
    --hidden-import=whisper \
    --collect-all whisper \
    --collect-all torch \
    --exclude-module tensorflow \
    --exclude-module pandas \
    --exclude-module matplotlib \
    ui/interface.py
```

## System Requirements

### Build System Requirements
- Python 3.8+
- Virtual environment with dependencies installed
- PyInstaller installed
- Sufficient disk space (~10GB recommended)

### Runtime Requirements (for built executable)
- **Linux** with GTK4 libraries
- **FFmpeg** for audio processing
- **PulseAudio/PipeWire** for audio capture
- **CUDA** (optional, for GPU acceleration)
- **Python + pip** (for lightweight builds only)

## Installing Runtime Dependencies

### On Ubuntu/Debian:
```bash
sudo apt install libgtk-4-1 gir1.2-gtk-4.0 ffmpeg pulseaudio
```

### On Fedora:
```bash
sudo dnf install gtk4 ffmpeg pulseaudio
```

## Size Reduction Strategies

### Why is the executable so large?
The full build bundles:
- **PyTorch:** ~2GB (GPU version)
- **TensorFlow:** ~1GB (often unnecessary)
- **Whisper models:** ~500MB
- **NumPy, SciPy, etc:** ~500MB

### Optimization Options

| Strategy | Size Reduction | Trade-off |
|----------|----------------|-----------|
| Use lightweight build | **60-70%** | Target needs pip dependencies |
| CPU-only PyTorch | **50%** | No GPU support |
| Remove bundled models | **500MB** | Downloads on first run |
| Minimal bundle + installer | **90%** | Requires full pip install |

### Additional Manual Optimizations

#### 1. CPU-Only PyTorch
If GPU isn't needed, install CPU-only PyTorch (much smaller):

```bash
# On target system:
pip install torch --index-url https://download.pytorch.org/whl/cpu
```

**Reduces PyTorch from ~2GB to ~500MB**

#### 2. Remove Model Bundling
Edit any build script and remove the line:
```bash
--collect-all whisper \
```

Models will download automatically on first use.

#### 3. Use `--onefile` for Small Builds
For builds under 1GB, you can use `--onefile` instead of `--onedir`:
```bash
# Replace in build script:
--onedir  # with
--onefile
```

**Note:** The 4GB limit prevents using `--onefile` for full builds.

## Comparison Table

| Build Type | Size | Portability | Best For |
|------------|------|-------------|----------|
| **Full** | 3-4GB | ✅ Complete | Air-gapped systems, no dependencies |
| **Lightweight** ⭐ | 1-2GB | ⚠️ Partial | Most use cases, reasonable size |
| **No-Models** | 2.5GB | ⚠️ Partial | Let users choose models |
| **CPU-Only** | ~1GB | ⚠️ Partial | No GPU needed |
| **Minimal** | ~50MB | ❌ Low | Full Python environment available |

## Troubleshooting

### Import Errors
Add missing modules to `--hidden-import` in the build script:
```bash
--hidden-import=module_name \
```

### Missing GTK Libraries (Runtime)
Install GTK4 on the target system (see Runtime Requirements above).

### Executable Won't Start
Run without `--windowed` to see console output:
```bash
# Edit build script, remove the --windowed flag
--windowed  # Remove this line
```

### Size Still Too Large
1. Use the lightweight build
2. Consider CPU-only PyTorch
3. Don't bundle models (`--collect-all whisper`)
4. Use external dependencies approach (create installer script)

## Distribution

### Creating a Portable Package
```bash
# After building
cd dist
tar czf TranscriptUI-linux-x64.tar.gz TranscriptUI/

# With checksum
sha256sum TranscriptUI-linux-x64.tar.gz > TranscriptUI-linux-x64.tar.gz.sha256
```

### With Installer Script (for lightweight builds)
Create `install.sh`:
```bash
#!/bin/bash
echo "Installing dependencies..."
pip install openai-whisper torch

echo "Launching Transcript UI..."
./TranscriptUI/TranscriptUI
```

Include this with your tar.gz for easy setup.

## Additional Resources

- **PyInstaller Documentation:** https://pyinstaller.org/
- **GTK4 Documentation:** https://docs.gtk.org/gtk4/
- **OpenAI Whisper:** https://github.com/openai/whisper
