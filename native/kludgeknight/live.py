"""One program at a time lights the keys frame by frame. The keyboard's own lighting comes back when it ends."""
import os
import pathlib
import signal
import time

from . import actions, protocol, store
from .device import KeyboardError

STATE = pathlib.Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp")) / f"kludgeknight-{os.getuid()}.playing"
MIRROR = STATE.with_suffix(".levels")  # the newest frame for Longarm: two hexadecimal digits per key, in the keyboard's order
RESEND_S = 0.5      # the keyboard goes back to its own lighting about 2 s after the last frame


def running():
    """(process id, what it plays) of the running player, or None."""
    try:
        pid, what = STATE.read_text().split("\n", 1)
        command = pathlib.Path(f"/proc/{int(pid)}/cmdline").read_bytes()
    except (OSError, ValueError):
        return None
    return (int(pid), what) if b"kludgeknight" in command else None


def stop(wait_s=2):
    """Ends the running player, which puts the lighting back."""
    current = running()
    if not current:
        return False
    try:
        os.kill(current[0], signal.SIGTERM)
        until = time.monotonic() + wait_s
        while running() and time.monotonic() < until:
            time.sleep(0.05)
    except ProcessLookupError:
        pass
    return True


def supported(keyboard):
    """Live frames are only known to work on single-colour keyboards."""
    return not keyboard.rgb


class Session:
    """Lights the keys until the block ends or stop() is called. Without a device nothing is sent."""

    def __init__(self, device, what, brightness=5):
        self.device, self.what, self.brightness = device, what, brightness
        self.connection = None
        self.last, self.sent_at = None, 0.0
        self.stopped = False
        self.mirror = None

    def __enter__(self):
        def ended(*_):
            raise KeyboardInterrupt

        if self.device:
            stop()
        signal.signal(signal.SIGTERM, ended)
        if self.device:
            self.connection = self.device.open()
            STATE.write_text(f"{os.getpid()}\n{self.what}")
            self.mirror = os.open(MIRROR, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            keyboard = self.device.keyboard
            # The keyboard's lights-off timer only counts key presses, and frames don't wake it, so it is off meanwhile
            on = {**(store.load(keyboard.pid)["lighting"] or store.LIGHTING), "sleep": 5}
            if not supported(keyboard):
                on.update(mode=keyboard.custom_mode.index, brightness=max(1, self.brightness))
            self.connection.send(actions.packets(on))
        return self

    def show(self, levels):
        """{key index: level from 0 to 255}. Returns whether the picture is a new one."""
        new = levels != self.last
        live = self.connection and supported(self.device.keyboard)
        if self.connection and (new or live and time.monotonic() - self.sent_at > RESEND_S):
            if live:
                packets = protocol.live({i: glow(v, self.brightness) for i, v in levels.items()})
            else:
                packets = protocol.colors({i: (v, v, v) for i, v in levels.items()})
            self.connection.send(packets)
            self.sent_at = time.monotonic()
            shown = bytes(levels.get(k.index, 0) * self.brightness // 5 for k in self.device.keyboard.keys)
            os.pwrite(self.mirror, shown.hex().encode(), 0)  # in place, so a reader never finds half a file
        self.last = levels
        return new

    def __exit__(self, kind, error, trace):
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        self.stopped = kind is KeyboardInterrupt
        if self.connection:
            try:
                saved = store.load(self.device.keyboard.pid)["lighting"] or store.LIGHTING
                self.connection.send(actions.packets(saved))
            except KeyboardError:
                if not error:
                    raise
            finally:
                os.close(self.connection.fd)
                os.close(self.mirror)
                MIRROR.unlink(missing_ok=True)
                STATE.unlink(missing_ok=True)
        return self.stopped


def glow(level, brightness=5):
    """What the keyboard needs for a level that looks like 0-255: squared, because eyes notice dim steps more."""
    return round((level / 255) ** 2 * protocol.LIVE_MAX * brightness / 5)
