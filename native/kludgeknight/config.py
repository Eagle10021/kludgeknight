"""Keyboard descriptions from the official software's files (public/rk): keys, their positions, and lighting modes."""
import configparser
import json
import os
import pathlib
import re
from dataclasses import dataclass, field

HERE = pathlib.Path(__file__).resolve().parent
KEYCODES = json.loads((HERE / "keycodes.json").read_text())
BY_VK = {}
for _code in KEYCODES:
    BY_VK.setdefault(_code["vk"], _code)
LABEL_BY_FW = {}
for _code in KEYCODES:
    LABEL_BY_FW.setdefault(_code["fw"], _code["label"])


def data_dir():
    """public/rk of the repository, or the copy that install.sh puts beside the package."""
    for path in (os.environ.get("KLUDGEKNIGHT_DATA"), HERE.parent / "rk", HERE.parent.parent / "public" / "rk"):
        if path and (pathlib.Path(path) / "Dev").is_dir():
            return pathlib.Path(path)
    raise FileNotFoundError("The keyboard files (public/rk) are missing")


# Labels that fit on a drawn key
SHORT = {"Delete": "Del", "Page Up": "PgUp", "Page Down": "PgDn", "Down": "↓", "Up": "↑", "Left": "←", "Right": "→",
         "Left Ctrl": "Ctrl", "Right Ctrl": "Ctrl", "Left Alt": "Alt", "Right Alt": "Alt", "Left Win": "Win",
         "Right Win": "Win", "Left Shift": "Shift", "Right Shift": "Shift", "Insert": "Ins", "Print Screen": "PrtSc",
         "Scroll Lock": "ScrLk", "Num Lock": "NumLk", "Volume Up": "Vol +", "Volume Down": "Vol −"}


@dataclass
class Key:
    index: int      # position in the keyboard's buffers
    vk: int
    fw: int         # what the key sends by default, as a firmware code
    label: str
    rect: tuple     # left, top, right, bottom in the official picture's pixels


@dataclass
class Mode:
    index: int
    name: str
    speed: bool
    brightness: bool
    random: bool
    color: bool


@dataclass
class Keyboard:
    pid: int
    name: str
    rgb: bool
    keys: list = field(default_factory=list)
    modes: list = field(default_factory=list)

    def mode(self, index):
        return next((m for m in self.modes if m.index == index), None)

    @property
    def custom_mode(self):
        """The mode that shows a colour per key, or None."""
        return next((m for m in self.modes if m.name.lower() in ("customize", "self-define")), None)

    @property
    def bounds(self):
        return (min(k.rect[0] for k in self.keys), min(k.rect[1] for k in self.keys),
                max(k.rect[2] for k in self.keys), max(k.rect[3] for k in self.keys))


def read_text(path):
    """These files are UTF-16 or UTF-8, with or without a byte order mark."""
    data = path.read_bytes()
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16", "replace")
    if len(data) > 3 and (data[1] == 0 or data[3] == 0):
        return data.decode("utf-16-le", "replace")
    return data.decode("utf-8-sig", "replace")


def _folder(pid):
    for name in (f"{pid:04X}", f"{pid:04x}"):
        if (data_dir() / "Dev" / name / "KB.ini").is_file():
            return data_dir() / "Dev" / name
    return None


def _name(pid):
    match = re.search(rf"^DevName\d+\s*=\s*{pid:04x}\s*,\s*(.+?)\s*$", read_text(data_dir() / "Cfg.ini"), re.I | re.M)
    return match[1] if match else f"RK {pid:04X}"


def _mode_names(folder, prefix):
    names = {}
    for path in (data_dir() / "Dev/en/led.xml", folder / "en/led.xml"):  # a keyboard's own names win
        if path.is_file():
            found = re.findall(rf"<{prefix}(\d+)>(.*?)</{prefix}\d+>", read_text(path))
            if found:
                names = {int(i): name.replace("_", " ").strip().capitalize() for i, name in found}
    return names


def load(pid):
    """The Keyboard with this USB product id, or None when it isn't known."""
    folder = _folder(pid)
    if folder is None:
        return None
    ini = configparser.ConfigParser(strict=False, interpolation=None, comment_prefixes=(";", "#"),
                                    inline_comment_prefixes=(";",), allow_no_value=True)
    ini.optionxform = str
    ini.read_string(read_text(folder / "KB.ini"))
    options = dict(ini["OPT"]) if ini.has_section("OPT") else {}
    keyboard = Keyboard(pid, _name(pid), options.get("RGBKb") == "1")
    for name, value in ini["KEY"].items() if ini.has_section("KEY") else ():
        key = _key(value) if name.startswith("K") else None
        if key:
            keyboard.keys.append(key)
    prefix = "tc_eft" if "MaxEftKeyIndex" in options else "tc_led_mode" if keyboard.rgb else "tc_led"
    names = _mode_names(folder, prefix)
    for index in range(1, 22):
        flags = [f.strip() for f in (options.get(f"LedOpt{index}") or "").split(",")]
        if len(flags) == 6:
            keyboard.modes.append(Mode(index, names.get(index, f"Mode {index}"), flags[1] == "1", flags[2] == "1",
                                       flags[4] == "1", flags[5] == "1"))
    return keyboard if keyboard.keys else None


def _key(value):
    parts = [p.strip() for p in (value or "").split(",")]
    if len(parts) != 8:
        return None
    vk, fallback = int(parts[5], 16), int(parts[6], 16)
    known = BY_VK.get(vk)
    if not known and not fallback and vk <= 0x05:
        return None  # another numbering, used by A72-style keyboards
    return Key(int(parts[7]), vk, known["fw"] if known else fallback,
               known["label"] if known else f"VK {vk:02X}", tuple(int(p) for p in parts[:4]))


def label(fw):
    return LABEL_BY_FW.get(fw, f"{fw:06X}")
