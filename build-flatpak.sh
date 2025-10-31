#!/bin/bash
# Build Flatpak for Transcript application

set -e

echo "Building Transcript Flatpak..."

# Install flatpak-builder if not available
if ! command -v flatpak-builder &> /dev/null; then
    echo "Error: flatpak-builder is not installed."
    echo "Install it with: sudo apt install flatpak-builder"
    exit 1
fi

# Add Flathub repository if not added
flatpak remote-add --user --if-not-exists flathub https://flathub.org/repo/flathub.flatpakrepo

# Install required runtimes
echo "Installing GNOME Platform runtime..."
flatpak install --user -y flathub org.gnome.Platform//47 org.gnome.Sdk//47

# Build and install
echo "Building application..."
flatpak-builder --user --install --force-clean build com.conv.transcript.json

echo ""
echo "✓ Build complete!"
echo ""
echo "Run with: flatpak run com.conv.transcript"
