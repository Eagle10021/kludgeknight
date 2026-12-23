"""Finds Royal Kludge keyboards among the hidraw devices and sends feature reports to them. USB cable only."""
import errno
import fcntl
import os
import pathlib
import time

from . import config

VENDOR = 0x258A
HIDRAW = pathlib.Path("/sys/class/hidraw")
SETTINGS_START = bytes.fromhex("05010980")  # the settings interface starts with a System Control collection
SETTINGS_REPORT = b"\x85\x0a"
PAUSE_S = 0.002     # without a pause the keyboard stops answering for a while
RETRY_S = 0.1
TRIES = 3


class KeyboardError(Exception):
    """Shown to the user as it is."""


def _feature_request(length):
    return 0xC0000000 | length << 16 | ord("H") << 8 | 0x06  # HIDIOCSFEATURE


class Device:
    def __init__(self, node, keyboard):
        self.node, self.keyboard = node, keyboard

    @property
    def writable(self):
        return os.access(self.node, os.W_OK)

    def open(self):
        try:
            return Connection(os.open(self.node, os.O_RDWR | os.O_CLOEXEC))
        except PermissionError:
            raise KeyboardError("This user may not change the keyboard yet: run install.sh to add the udev rule") from None
        except OSError:
            raise KeyboardError("The keyboard was unplugged") from None

    def send(self, packets):
        with self.open() as connection:
            connection.send(packets)


class Connection:
    def __init__(self, fd):
        self.fd = fd

    def __enter__(self):
        return self

    def __exit__(self, *_):
        os.close(self.fd)

    def send(self, packets, pause=PAUSE_S):
        fcntl.flock(self.fd, fcntl.LOCK_EX)  # so that two programs can't mix their packets
        try:
            for tries_left in reversed(range(TRIES)):
                try:
                    return self._send(packets, pause)
                except TimeoutError:  # too busy: the packets belong together, so all are sent again
                    if not tries_left:
                        raise
                    time.sleep(RETRY_S)
        except OSError as e:
            gone = e.errno in (errno.ENODEV, errno.EIO, errno.EPIPE)
            raise KeyboardError("The keyboard was unplugged" if gone else f"The keyboard refused this: {e}") from None
        finally:
            fcntl.flock(self.fd, fcntl.LOCK_UN)

    def _send(self, packets, pause):
        for packet in packets:
            fcntl.ioctl(self.fd, _feature_request(len(packet)), packet)
            time.sleep(pause)


def find():
    """Every known keyboard that is plugged in."""
    found = []
    for entry in sorted(HIDRAW.glob("hidraw*")):
        try:
            uevent = (entry / "device/uevent").read_text()
            bus, vendor, pid = uevent.split("HID_ID=")[1].split()[0].split(":")
            descriptor = (entry / "device/report_descriptor").read_bytes()
        except (OSError, IndexError, ValueError):
            continue
        if int(bus, 16) != 3 or int(vendor, 16) != VENDOR:
            continue
        if not descriptor.startswith(SETTINGS_START) or SETTINGS_REPORT not in descriptor:
            continue
        keyboard = config.load(int(pid, 16))
        if keyboard:
            found.append(Device(f"/dev/{entry.name}", keyboard))
    return found


def first():
    devices = find()
    if not devices:
        raise KeyboardError("No Royal Kludge keyboard is plugged in by USB")
    return devices[0]
