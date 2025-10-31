#!/usr/bin/env python3
import argparse
import subprocess
import tempfile
import os
import sys
import shutil
import time

import numpy as np
import threading
import termios
import tty
import select

import whisper
from difflib import SequenceMatcher
import textwrap


def _supports_color():
    return sys.stdout.isatty()


def _color(text, code):
    if _supports_color():
        return f"\x1b[{code}m" + text + "\x1b[0m"
    return text


def info(msg):
    print(_color("[INFO] ", "1;34") + str(msg))


def warn(msg):
    print(_color("[WARN] ", "1;33") + str(msg))


def err(msg):
    print(_color("[ERROR] ", "1;31") + str(msg))


epilog = textwrap.dedent('''
Examples:
    # List pulse sources
    python3 main.py --list

    # Stream from a running app, 3s chunks, stop with 'q'
    python3 main.py --capture --stream --chunk-duration 3 --stop-key q --output out.txt

    # Record to a file until 'q' pressed, then transcribe
    python3 main.py --capture --stop-key q --output out.txt

    # Transcribe an existing audio file
    python3 main.py audio.mp3
''')

parser = argparse.ArgumentParser(
        description="Transcribe audio files or capture/stream system audio using ffmpeg + Whisper.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=epilog,
)

# If --capture is used we will list/select a PulseAudio/PipeWire source (monitor) and record via ffmpeg
parser.add_argument("audio_file", nargs="?", type=str, default=None, help="Path to the audio file to transcribe.")
parser.add_argument("-m", "--model", type=str, default="base", help="Whisper model to use for transcription")
parser.add_argument("-l", "--language", type=str, default=None, help="Language of the audio file")
parser.add_argument("-o", "--output", type=str, default=None, help="Path to save the transcription output")
parser.add_argument("--list", action="store_true", help="List available audio sources and exit")
parser.add_argument("--capture", action="store_true", help="Capture audio from a running app (PulseAudio/PipeWire monitor source)")
parser.add_argument("--device", type=str, default=None, help="PulseAudio source name to capture (if omitted you'll be prompted)")
parser.add_argument("--duration", type=float, default=None, help="Seconds to record when using --capture (omit when using --stop-key)")
parser.add_argument("--stream", action="store_true", help="Stream and transcribe while recording (chunked, near-real-time)")
parser.add_argument("--chunk-duration", type=float, default=5.0, help="Chunk size in seconds for streaming transcription (default: 5s)")
parser.add_argument("-k","--stop-key", type=str, default="ENTER", help="Press this key to stop recording (default: Enter). Use a single character like 'q' for a custom key.")
parser.add_argument("--model-device", type=str, default="cuda", help="Device to load the model on: 'cpu' or 'cuda' (default: cuda)")


def list_pulse_sources():
    """Return a list of (index, name, desc) for pactl sources."""
    try:
        out = subprocess.check_output(["pactl", "list", "short", "sources"], text=True)
    except FileNotFoundError:
        print("`pactl` not found. PulseAudio/PipeWire control tool is required to list sources.")
        return []
    lines = [l.strip() for l in out.splitlines() if l.strip()]
    sources = []
    for i, line in enumerate(lines):
        # Format: index\tsource_name\tmodule\t... we take the 2nd column
        parts = line.split('\t')
        if len(parts) >= 2:
            name = parts[1]
            desc = name
            sources.append((i, name, desc))
    return sources


def choose_source_interactive(sources):
    print("Available PulseAudio / PipeWire sources:")
    for i, name, desc in sources:
        print(f"[{i}] {name}")
    sel = input("Enter number of the source to capture (or press Enter to pick default): ")
    if sel.strip() == "":
        return sources[0][1]
    try:
        idx = int(sel)
        return sources[idx][1]
    except Exception:
        print("Invalid selection, using first source.")
        return sources[0][1]


def record_from_source(source_name: str, duration: float) -> str:
    """Use ffmpeg to record the given PulseAudio source to a temporary WAV file.

    Returns the path to the temporary file (caller should remove it).
    """
    ffmpeg_path = shutil.which("ffmpeg")
    if not ffmpeg_path:
        raise RuntimeError("ffmpeg not found in PATH. Install ffmpeg to use --capture.")

    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")
    tmp_path = tmp.name
    tmp.close()

    cmd = [
        ffmpeg_path,
        "-f",
        "pulse",
        "-i",
        source_name,
        "-ar",
        "16000",
        "-ac",
        "1",
        "-y",
        tmp_path,
    ]

    # If duration is provided, add -t <duration> so ffmpeg exits automatically.
    if duration is not None:
        cmd.insert(-2, str(duration))
        cmd.insert(-2, "-t")

    info(f"Recording from {source_name} to {tmp_path}")
    info("ffmpeg command: " + " ".join(cmd))

    # Start ffmpeg. Caller may kill the process when stop_event is set.
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    return proc, tmp_path


def stream_and_transcribe_from_source(source_name: str, model, chunk_duration: float, language: str = None, stop_event: threading.Event = None):
    """Spawn ffmpeg to stream PCM s16le@16k mono to stdout and transcribe chunk-by-chunk.

    This performs non-overlapping chunked transcription. Latency ~= chunk_duration + model time.
    """
    ffmpeg_path = shutil.which("ffmpeg")
    if not ffmpeg_path:
        raise RuntimeError("ffmpeg not found in PATH. Install ffmpeg to use --stream.")

    sample_rate = 16000
    bytes_per_sample = 2  # s16le
    chunk_bytes = int(sample_rate * chunk_duration * bytes_per_sample)

    cmd = [
        ffmpeg_path,
        "-f",
        "pulse",
        "-i",
        source_name,
        "-ar",
        str(sample_rate),
        "-ac",
        "1",
        "-f",
        "s16le",
        "pipe:1",
    ]

    info(f"Starting stream from {source_name} — chunk {chunk_duration}s ({chunk_bytes} bytes)")
    info("ffmpeg command: " + " ".join(cmd))
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    try:
        chunk_index = 0
        while True:
            if stop_event and stop_event.is_set():
                break
            data = proc.stdout.read(chunk_bytes)
            if not data:
                break
            # If we got less than requested, still process what we have
            if len(data) == 0:
                break

            # Convert int16 bytes to float32 in [-1, 1]
            try:
                audio = np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0
            except Exception as e:
                print("Failed to convert audio chunk:", e)
                break

            # Pad/trim to model requirements
            audio = whisper.pad_or_trim(audio)

            # Use the high-level transcribe which handles decoding and segmentation for the chunk
            try:
                if language:
                    res = model.transcribe(audio, language=language)
                else:
                    res = model.transcribe(audio)
            except Exception as e:
                print("Transcription error:", e)
                break

            text = res.get("text") if isinstance(res, dict) else getattr(res, "text", None)
            if text:
                info(f"[chunk {chunk_index}] {text.strip()}")
            else:
                warn(f"[chunk {chunk_index}] <no text>")

            chunk_index += 1
    finally:
        try:
            proc.kill()
        except Exception:
            pass
        

def _start_stop_watcher(stop_key: str) -> threading.Event:
    """Start a background thread that sets an Event when stop_key is pressed.

    Uses raw mode on a tty to capture single keypresses without Enter. Falls back to line input if stdin is not a tty.
    """
    stop_event = threading.Event()

    def watcher():
        fd = sys.stdin.fileno()
        if not os.isatty(fd):
            # Not a tty; fall back to line-based input (press Enter)
            while not stop_event.is_set():
                try:
                    line = sys.stdin.readline()
                except Exception:
                    break
                if not line:
                    break
                if stop_key == "ENTER":
                    # empty line (just Enter) -> stop
                    if line.strip() == "":
                        stop_event.set()
                        break
                else:
                    if stop_key and stop_key in line:
                        stop_event.set()
                        break
            return

        old_settings = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            while not stop_event.is_set():
                r, _, _ = select.select([fd], [], [], 0.1)
                if r:
                    ch = os.read(fd, 1).decode(errors="ignore")
                    if stop_key == "ENTER":
                        if ch in ("\r", "\n"):
                            stop_event.set()
                            break
                    else:
                        if stop_key and ch == stop_key:
                            stop_event.set()
                            break
        finally:
            try:
                termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
            except Exception:
                pass

    t = threading.Thread(target=watcher, daemon=True)
    t.start()
    return stop_event


def stream_and_partial_transcribe_from_source(source_name: str, model, chunk_duration: float, language: str = None, output_path: str = None, stop_event: threading.Event = None):
    """Stream audio from source and provide a continuous partial transcript updated on a single console line.

    Uses overlapping windows (hop = chunk_duration/2) to reduce word splits. Each processed chunk produces
    a partial shown on one line; appended output to `output_path` tries to avoid duplicate overlaps.
    """
    ffmpeg_path = shutil.which("ffmpeg")
    if not ffmpeg_path:
        raise RuntimeError("ffmpeg not found in PATH. Install ffmpeg to use --stream.")

    sample_rate = 16000
    bytes_per_sample = 2  # s16le

    chunk_bytes = int(sample_rate * chunk_duration * bytes_per_sample)
    hop_bytes = int(chunk_bytes // 2)

    cmd = [
        ffmpeg_path,
        "-f",
        "pulse",
        "-i",
        source_name,
        "-ar",
        str(sample_rate),
        "-ac",
        "1",
        "-f",
        "s16le",
        "pipe:1",
    ]

    print(f"Starting streaming partial transcription from {source_name} — chunk {chunk_duration}s, hop {chunk_duration/2}s")
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    buf = bytearray()
    prev_print_len = 0
    prev_final = ""
    disp = ""

    try:
        while True:
            if stop_event and stop_event.is_set():
                break
            data = proc.stdout.read(hop_bytes)
            if not data:
                break
            buf.extend(data)

            # Only process when we have at least one chunk
            if len(buf) < chunk_bytes:
                continue

            # Take the last chunk_bytes as the context window
            window = bytes(buf[-chunk_bytes:])

            try:
                audio = np.frombuffer(window, dtype=np.int16).astype(np.float32) / 32768.0
            except Exception as e:
                print("Failed to convert audio chunk:", e)
                break

            audio = whisper.pad_or_trim(audio)

            try:
                if language:
                    res = model.transcribe(audio, language=language)
                else:
                    res = model.transcribe(audio)
            except Exception as e:
                print("Transcription error:", e)
                break

            text = res.get("text") if isinstance(res, dict) else getattr(res, "text", "")
            if text is None:
                text = ""

            text = text.strip()

            # Print partial replacing the same console line (show current hypothesis only)
            disp = text
            # Clear previous content with padding if new is shorter
            pad = " " * max(0, prev_print_len - len(disp))
            print("\r" + disp + pad, end="", flush=True)
            prev_print_len = len(disp)

            # Append new finalized portion to output file using word-overlap detection to avoid duplicates
            if output_path:
                try:
                    # Normalize to words
                    prev_words = prev_final.split()
                    cur_words = text.split()

                    appended = False

                    if prev_words and cur_words:
                        sm = SequenceMatcher(None, prev_words, cur_words)
                        # Look for a matching block that ends at the end of prev_words and starts at the beginning of cur_words
                        for block in reversed(sm.get_matching_blocks()):
                            a, b, size = block.a, block.b, block.size
                            if size <= 0:
                                continue
                            if a + size == len(prev_words) and b == 0:
                                # Found overlap at boundary
                                suffix_words = cur_words[size:]
                                suffix = " ".join(suffix_words).strip()
                                if suffix:
                                    with open(output_path, "a", encoding="utf-8") as f:
                                        f.write(suffix + "\n")
                                # Update prev_final to the current text
                                prev_final = text
                                appended = True
                                break

                    if not appended:
                        # Fallback: if current text contains prev_final, only append the trailing part
                        if prev_final and prev_final in text:
                            idx = text.find(prev_final) + len(prev_final)
                            suffix = text[idx:].strip()
                            if suffix:
                                with open(output_path, "a", encoding="utf-8") as f:
                                    f.write(suffix + "\n")
                        else:
                            # Otherwise append the whole current text (may duplicate in some edge cases)
                            with open(output_path, "a", encoding="utf-8") as f:
                                f.write(text + "\n")
                            prev_final = text
                except Exception as e:
                    print("\nFailed to write to output:", e)

            # Slide the buffer forward by hop_bytes to keep it bounded
            if len(buf) > chunk_bytes * 4:
                # limit buffer to reasonable size
                buf = buf[-chunk_bytes * 2:]

    finally:
        try:
            proc.kill()
        except Exception:
            pass
        # Print newline to finish the partial-line
        print()


def main():
    args = parser.parse_args()

    # If user only asked to list sources, do that and exit
    if args.list:
        sources = list_pulse_sources()
        if not sources:
            print("No sources found or `pactl` unavailable.")
            sys.exit(1)
        for i, name, _ in sources:
            print(f"[{i}] {name}")
        sys.exit(0)

    audio_path = None

    if args.capture:
        sources = list_pulse_sources()
        if not sources:
            print("No PulseAudio sources found. Make sure PulseAudio or PipeWire with Pulse emulation is running.")
            sys.exit(1)

        if args.device:
            source = args.device
        else:
            source = choose_source_interactive(sources)
        # Start a stop watcher if user asked for a stop key
        stop_event = None
        if args.stop_key:
            stop_event = _start_stop_watcher(args.stop_key)

        # If streaming is requested, start the streaming partial-transcribe loop and exit
        if args.stream:
            try:
                info(f"Loading model '{args.model}' (this may take a moment)...")
                model = whisper.load_model(args.model, device=args.model_device)
                info("Model loaded")
            except Exception as e:
                print("Failed to load model:", e)
                sys.exit(1)

            try:
                stream_and_partial_transcribe_from_source(source, model, args.chunk_duration, language=args.language, output_path=args.output, stop_event=stop_event)
            except Exception as e:
                print("Streaming failed:", e)
                sys.exit(1)

            # streaming function runs until stopped; exit after it finishes
            return

        try:
            proc, audio_path = record_from_source(source, args.duration)
        except Exception as e:
            print("Failed to start recording:", e)
            sys.exit(1)

        # If a stop key was given, wait for it and then kill ffmpeg
        if stop_event:
            try:
                while not stop_event.is_set():
                    time.sleep(0.1)
            except KeyboardInterrupt:
                pass
            try:
                proc.kill()
            except Exception:
                pass
        else:
            # Wait for ffmpeg to finish (this happens when duration was specified)
            try:
                proc.wait()
            except Exception:
                pass

    elif args.audio_file:
        audio_path = args.audio_file
    else:
        print("No input provided. Either pass an audio file, or use --capture to record from a running app. Use --list to see sources.")
        sys.exit(1)

    model = whisper.load_model(args.model, device="cuda")

    try:
        audio = whisper.load_audio(audio_path)
        audio = whisper.pad_or_trim(audio)
    finally:
        # Remove temporary recording if we created one
        if args.capture and audio_path and os.path.exists(audio_path):
            try:
                os.unlink(audio_path)
            except Exception:
                pass

    mel = whisper.log_mel_spectrogram(audio, n_mels=model.dims.n_mels).to(model.device)
    _, probs = model.detect_language(mel)
    print(f"Detected language: {max(probs, key=probs.get)}")

    if args.language:
        options = whisper.DecodingOptions(language=args.language)
    else:
        options = whisper.DecodingOptions()

    result = whisper.decode(model, mel, options)

    print(result.text)


if __name__ == "__main__":
    main()
