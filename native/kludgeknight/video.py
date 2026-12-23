"""Plays a video on the keys: every key shows how bright the picture is behind it. ffmpeg reads the video."""
import pathlib
import shutil
import subprocess
import time

from . import live, store
from .device import KeyboardError

FPS = 25
MAX_FPS = 60        # a live frame takes about 13 ms to send; on RGB keyboards it is 34 ms, and late ones are left out
WIDTH = 160         # the video is scaled to this before the keys are measured
FITS = ("stretch", "fill", "fit")
WEAR = ("Colour keyboards probably save every frame in their flash memory, which wears out after many thousands of "
        "writes: a single-colour RK68 does so with this kind of message. A song's length is a few thousand frames.")
TYPES = {".mp4", ".mkv", ".webm", ".mov", ".avi", ".gif", ".m4v"}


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
    """(process id, path) of the running video, or None."""
    now = live.running()
    return now if now and not now[1].startswith("glow:") else None


stop = live.stop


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


def allowed(keyboard):
    """Single-colour keyboards take frames without saving them. For others the user has to accept WEAR first."""
    return live.supported(keyboard) or keyboard.custom_mode is not None and store.load(keyboard.pid)["video_accepted"]


def play(device, path, fps=FPS, fit="stretch", contrast=False, invert=False, sound=True, loop=False, show=None,
         brightness=5):
    """
    Plays until the end or until stop(). With contrast, every key is fully on or off, which suits silhouettes.
    show gets each frame as {key index: level}. A keyboard in place of a device only shows. Returns (frames sent,
    frames skipped).
    """
    path = pathlib.Path(path)
    if not path.is_file():
        raise KeyboardError(f"There is no video at {path}")
    real = hasattr(device, "open")
    keyboard = device.keyboard if real else device
    if real and not live.supported(keyboard) and keyboard.custom_mode is None:
        raise KeyboardError(f"{keyboard.name} can't light its keys one by one")
    if real and not allowed(keyboard):
        raise KeyboardError(f"{WEAR} To play anyway, add --accept-wear once.")
    counts = {"sent": 0, "skipped": 0}
    with live.Session(device if real else None, str(path), brightness) as session:
        while True:
            before = counts["sent"]
            _play_once(session, keyboard, path, fps, fit, contrast, invert, sound, show, counts)
            if not loop or counts["sent"] == before:
                break
    if not counts["sent"] and not session.stopped:
        raise KeyboardError(f"{path.name} couldn't be read as a video")
    return counts["sent"], counts["skipped"]


def _play_once(session, keyboard, path, fps, fit, contrast, invert, sound, show, counts):
    sampler = Sampler(keyboard, path, fps, fit)
    speaker = None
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
            if session.show(levels) and show:
                show(levels)
    finally:
        sampler.close()
        if speaker:
            speaker.terminate()
            speaker.wait()
