"""The bytes Royal Kludge keyboards expect, from Kludge Knight's TypeScript codecs and Rangoli (both GPL-3.0)."""
REPORT = 0x0A
SIZE = 65           # report number included
KEY_PACKETS = 9
COLOR_PACKETS = 7
LIVE_PACKETS = 3
LIVE_MAX = 250      # the keyboard's own effects use 50 per brightness step
COLOR_START = b"\x03\x7e\x01"


def _split(data, packets, first):
    """Spreads data over packets of 65 bytes; the first one has extra header bytes."""
    out, at = [], 0
    for number in range(1, packets + 1):
        head = bytes((REPORT, packets, number)) + (first if number == 1 else b"")
        room = SIZE - len(head)
        out.append(head + data[at:at + room].ljust(room, b"\0"))
        at += room
    return out


def _capacity(packets, first):
    return packets * (SIZE - 3) - len(first)


def lighting(mode, speed, brightness, color=(255, 255, 255), random=False, sleep=2):
    """speed 1-5, brightness 0-5, sleep 1-5 (5, 10, 20, 30 minutes, never)."""
    red, green, blue = (0, 0, 0) if random else color
    body = bytes((REPORT, 1, 1, 0x02, 0x29, mode, 0, speed, brightness, red, green, blue, int(random), sleep))
    return [body.ljust(SIZE, b"\0")]


def keymap(keys, mappings):
    """The whole keymap: a changed key can't be sent on its own. mappings is {key index: firmware code}."""
    first = b"\x01\xf8"
    data = bytearray(_capacity(KEY_PACKETS, first))
    for key in keys:
        code = mappings.get(key.index, key.fw)
        data[key.index * 4:key.index * 4 + 4] = code.to_bytes(4, "big")
    return _split(bytes(data), KEY_PACKETS, first)


def levels(per_key):
    """
    A lasting pattern for single-colour keyboards: {key index: level}, one byte per key. Not for animations: an RK68
    (258a:008b) writes each one to its flash memory. There, every level above 0 is fully on. Three bytes per key, as on RGB keyboards, light the wrong keys there.
    """
    data = bytearray(_capacity(COLOR_PACKETS, COLOR_START))
    for index, level in per_key.items():
        data[index] = level
    return _split(bytes(data), COLOR_PACKETS, COLOR_START)


def live(per_key):
    """
    One frame for single-colour keyboards: {key index: level up to LIVE_MAX}. Each key gets its own brightness, and
    nothing is saved: the RK68's firmware (258a:008b) keeps these in memory only. After about 2 s without a frame it
    goes back to its own lighting. levels() and colors() are written to its flash memory every time.
    """
    data = bytearray(_capacity(LIVE_PACKETS, b"\0"))
    for index, level in per_key.items():
        data[index] = min(LIVE_MAX, level)
    return _split(bytes(data), LIVE_PACKETS, b"\0")


def colors(per_key):
    """For RGB keyboards: {key index: (red, green, blue)}."""
    first = COLOR_START
    data = bytearray(_capacity(COLOR_PACKETS, first))
    for index, color in per_key.items():
        data[index * 3:index * 3 + 3] = bytes(color)
    return _split(bytes(data), COLOR_PACKETS, first)
