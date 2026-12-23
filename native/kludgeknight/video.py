"""Plays a video on the keys: every key shows how bright the picture is behind it. ffmpeg reads the video."""
import os
import pathlib
import shutil
import signal
import subprocess
import time

from . import actions, protocol, store
from .device import KeyboardError

FPS = 15            # a frame takes about 34 ms to send, so 25 is the limit
MAX_FPS = 25
WIDTH = 160         # the video is scaled to this before the keys are measured
FITS = ("stretch", "fill", "fit")
WEAR = ("The keyboard may save every frame in its flash memory, which wears out after many thousands of writes. "
        "Whether it does isn't known. A song's length is a few thousand frames.")
TYPES = {".mp4", ".mkv", ".webm", ".mov", ".avi", ".gif", ".m4v"}
STATE = pathlib.Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp")) / f"kludgeknight-{os.getuid()}.playing"


def folder():
    base = pathlib.Path.home() / "Videos"
    return base / "Keyboard"


def library():
    """Videos in ~/Videos/Keyboard: the ones that Longarm offers."""
    try:
        return sorted((p for p in folder().iterdir() if p.suffix.lower() in TYPES and not p.name.startswith(".")),
                      key=lambda p: p.name.lower())
    except OSError:
        return []


def playing():
    """(process id, path) of the running player, or None."""
    try:
        pid, path = STATE.read_text().split("\n", 1)
        command = pathlib.Path(f"/proc/{int(pid)}/cmdline").read_bytes()
    except (OSError, ValueError):
        return None
    return (int(pid), path) if b"kludgeknight" in command else None


def stop(wait_s=2):
    """Ends the running player, which puts the lighting back."""
    current = playing()
    if not current:
        return False
    try:
        os.kill(current[0], signal.SIGTERM)
        until = time.monotonic() + wait_s
        while playing() and time.monotonic() < until:
            time.sleep(0.05)
    except ProcessLookupError:
        pass
    return True


class Sampler:
    """Turns frames of a video into one level (0-255) per key."""

    def __init__(self, keyboard, path, fps=FPS, fit="stretch"):
        if not shutil.which("ffmpeg"):
            raise KeyboardError("Videos need ffmpeg")
        left, top, right, bottom = keyboard.bounds
        scale = WIDTH / (right - left)
        self.height = max(2, round((bottom - top) * scale))
        self.fps = fps
        self.areas = []
        for key in keyboard.keys:
            x1, y1 = int((key.rect[0] - left) * scale), int((key.rect[1] - top) * scale)
            x2, y2 = max(x1 + 1, int((key.rect[2] - left) * scale)), max(y1 + 1, int((key.rect[3] - top) * scale))
            x2, y2 = min(x2, WIDTH), min(y2, self.height)
            self.areas.append((key.index, [slice(y * WIDTH + x1, y * WIDTH + x2) for y in range(y1, y2, 2)]))
        size = f"{WIDTH}:{self.height}"
        shape = {"stretch": f"scale={size}",
                 "fill": f"scale={size}:force_original_aspect_ratio=increase,crop={size}",
                 "fit": f"scale={size}:force_original_aspect_ratio=decrease,pad={size}:-1:-1"}[fit]
        self.process = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-nostdin", "-i", str(path), "-an", "-vf", f"fps={fps},{shape}",
             "-pix_fmt", "gray", "-f", "rawvideo", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)

    def __iter__(self):
        size = WIDTH * self.height
        while len(frame := self.process.stdout.read(size)) == size:
            yield {index: _mean(frame, rows) for index, rows in self.areas}

    def close(self):
        self.process.kill()
        self.process.wait()


def _mean(frame, rows):
    return sum(sum(frame[row]) for row in rows) // sum(row.stop - row.start for row in rows)


def play(device, path, fps=FPS, fit="stretch", contrast=True, invert=False, sound=True, loop=False, show=None,
         brightness=5):
    """
    Plays until the end or until stop(). With contrast, every key is fully on or off, which suits silhouettes.
    show gets each frame as {key index: level}. A device of None only shows. Returns (frames sent, frames skipped).
    """
    path = pathlib.Path(path)
    if not path.is_file():
        raise KeyboardError(f"There is no video at {path}")
    keyboard = device.keyboard if hasattr(device, "keyboard") else device
    real = hasattr(device, "open")
    if real and keyboard.custom_mode is None:
        raise KeyboardError(f"{keyboard.name} can't light its keys one by one")
    if real and not store.load(keyboard.pid)["video_accepted"]:
        raise KeyboardError(f"{WEAR} To play anyway, add --accept-wear once.")
    contrast = contrast or not keyboard.rgb  # single-colour keys are only on or off
    stop()

    def ended(*_):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, ended)
    if real:
        STATE.write_text(f"{os.getpid()}\n{path}")
    counts = {"sent": 0, "skipped": 0}
    stopped = False
    connection = device.open() if real else None
    try:
        if real:
            on = {**(store.load(keyboard.pid)["lighting"] or store.LIGHTING), "mode": keyboard.custom_mode.index,
                  "brightness": brightness, "sleep": 5}
            connection.send(actions.packets(on))
        while True:
            before = counts["sent"]
            _play_once(connection, keyboard, path, fps, fit, contrast, invert, sound, show, counts)
            if not loop or counts["sent"] == before:
                break
    except KeyboardInterrupt:
        stopped = True
    finally:
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        if real:
            try:
                connection.send(actions.packets(store.load(keyboard.pid)["lighting"] or store.LIGHTING))
            finally:
                os.close(connection.fd)
                STATE.unlink(missing_ok=True)
    if not counts["sent"] and not stopped:
        raise KeyboardError(f"{path.name} couldn't be read as a video")
    return counts["sent"], counts["skipped"]


def _frame(keyboard, levels):
    if keyboard.rgb:
        return protocol.colors({i: (v, v, v) for i, v in levels.items()})
    return protocol.levels(levels)


def _play_once(connection, keyboard, path, fps, fit, contrast, invert, sound, show, counts):
    sampler = Sampler(keyboard, path, fps, fit)
    speaker = None
    last = None
    try:
        for number, levels in enumerate(sampler):
            if number == 0:
                if sound and shutil.which("ffplay"):
                    speaker = subprocess.Popen(["ffplay", "-v", "quiet", "-nodisp", "-autoexit", "-vn", str(path)],
                                               stdin=subprocess.DEVNULL)
                started = time.monotonic()
            due = started + number / fps
            late = time.monotonic() - due
            if late > 1 / fps:
                counts["skipped"] += 1  # behind: leave this frame out so the picture stays with the sound
                continue
            if late < 0:
                time.sleep(-late)
            if invert:
                levels = {i: 255 - v for i, v in levels.items()}
            if contrast:
                levels = {i: 255 if v > 127 else 0 for i, v in levels.items()}
            counts["sent"] += 1
            if levels != last:
                if connection:
                    connection.send(_frame(keyboard, levels))
                if show:
                    show(levels)
                last = levels
    finally:
        sampler.close()
        if speaker:
            speaker.terminate()
            speaker.wait()
