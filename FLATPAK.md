# Quick Start - Flatpak Build

## Prerequisites
```bash
sudo apt install flatpak flatpak-builder
```

## Build & Install
```bash
./build-flatpak.sh
```

## Run
```bash
flatpak run com.conv.transcript
```

## Uninstall
```bash
flatpak uninstall --user com.conv.transcript
```

## Notes
- First build downloads dependencies (~2GB)
- Subsequent builds are faster
- App data stored in `~/.var/app/com.conv.transcript/`
