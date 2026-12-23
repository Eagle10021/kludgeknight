"""Changes to a keyboard, shared by the window, the command line and Longarm. Each is saved once the keyboard took it."""
import re

from . import config, protocol, store
from .device import KeyboardError

SLEEP = {1: "5 min", 2: "10 min", 3: "20 min", 4: "30 min", 5: "Never"}


def _whole(value, low, high, name):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise KeyboardError(f"{name} goes from {low} to {high}")
    return value


def rgb(color):
    return tuple(bytes.fromhex(color))


def packets(lighting):
    return protocol.lighting(lighting["mode"], lighting["speed"], lighting["brightness"], rgb(lighting["color"]),
                             lighting["random"], lighting["sleep"])


def set_lighting(device, **changes):
    """Any of mode, speed, brightness, color, random, sleep."""
    keyboard = device.keyboard
    new = {**(store.load(keyboard.pid)["lighting"] or store.LIGHTING), **changes}
    if keyboard.mode(new["mode"]) is None:
        raise KeyboardError(f"{keyboard.name} has no lighting mode {new['mode']}")
    _whole(new["speed"], 1, 5, "Speed")
    _whole(new["brightness"], 0, 5, "Brightness")
    _whole(new["sleep"], 1, 5, "Sleep")
    if not isinstance(new["color"], str) or not re.fullmatch(r"[0-9a-fA-F]{6}", new["color"]):
        raise KeyboardError("Colours are six hexadecimal digits, such as ff8800")
    new["random"] = bool(new["random"])
    device.send(packets(new))
    store.save(keyboard.pid, lighting=new)
    return new


def set_keys(device, mappings):
    """Sends the whole keymap with these changes from the default: {key index: firmware code}."""
    known = {key.index: key.fw for key in device.keyboard.keys}
    codes = {code["fw"] for code in config.KEYCODES}
    for index, fw in mappings.items():
        if index not in known or fw not in codes:
            raise KeyboardError("Unknown key")
    mappings = {i: fw for i, fw in mappings.items() if fw != known[i]}
    device.send(protocol.keymap(device.keyboard.keys, mappings))
    store.save(device.keyboard.pid, mappings={str(i): fw for i, fw in mappings.items()}, keys_sent=True)
