"""Lighting effects drawn by the computer. Each gives every key a level from 0 to 1."""
import math
import random
import time

from . import live, store
from .device import KeyboardError

FPS = 30
CHECK_S = 0.25      # how often the running effect looks for changed settings
FIRST_ID = 100      # Longarm sees them after the keyboard's own effects
PAINT = "paint"


class Spots:
    """Keys as (index, x, y): x and y in key widths, from the top left."""

    def __init__(self, keyboard):
        left, top, right, bottom = keyboard.bounds
        unit = (bottom - top) / 5
        self.keys = [(k.index, ((k.rect[0] + k.rect[2]) / 2 - left) / unit, ((k.rect[1] + k.rect[3]) / 2 - top) / unit)
                     for k in keyboard.keys]
        self.width, self.height = (right - left) / unit, 5
        self.memory = {}


def _hump(distance, width):
    return math.exp(-(distance / width) ** 2)


def aurora(s, t):
    return {i: (0.5 + 0.28 * math.sin(x * 0.55 - t * 0.9 + 1.3 * math.sin(y * 0.7 + t * 0.35))
                + 0.22 * math.sin(x * 0.23 + y * 0.6 + t * 0.6)) ** 1.8 for i, x, y in s.keys}


def heartbeat(s, t):
    beat = t * 0.95 % 1
    out = {}
    for i, x, y in s.keys:
        away = math.hypot(x - s.width / 2, (y - 2.5) * 1.4) / s.width
        late = beat - away * 0.35
        out[i] = min(1, 0.05 + _hump(late - 0.12, 0.06) + 0.7 * _hump(late - 0.36, 0.08)) * (1 - 0.55 * away)
    return out


def rain(s, t):
    drops = s.memory.setdefault("drops", [])
    while len(drops) < 9:
        drops.append([random.random() * s.width, t + random.random() * 1.6, 3 + random.random() * 3])
    drops[:] = [d for d in drops if (t - d[1]) * d[2] < s.height + 3]
    out = dict.fromkeys((i for i, _, _ in s.keys), 0.03)
    for i, x, y in s.keys:
        for left, start, speed in drops:
            behind = (t - start) * speed - y
            if abs(x - left) < 0.7 and behind > -0.5:
                out[i] = max(out[i], math.exp(-max(0, behind) * 1.1))
    return out


def fireflies(s, t):
    flies = s.memory.setdefault("flies", [[random.random() * 6.28 for _ in range(5)] for _ in range(6)])
    out = dict.fromkeys((i for i, _, _ in s.keys), 0.0)
    for a, b, c, d, e in flies:
        fx = s.width * (0.5 + 0.48 * math.sin(t * 0.31 + a + math.sin(t * 0.17 + b)))
        fy = 2.5 + 2.2 * math.sin(t * 0.43 + c + math.sin(t * 0.23 + d))
        shine = max(0, math.sin(t * 1.4 + e)) ** 0.7
        for i, x, y in s.keys:
            out[i] = min(1, out[i] + shine * _hump(math.hypot(x - fx, y - fy), 0.85))
    return out


def candle(s, t):
    flicker = 0.75 + 0.14 * math.sin(t * 7.3) * math.sin(t * 3.1) + 0.11 * math.sin(t * 12.7 + 2 * math.sin(t * 1.9))
    out = {}
    for i, x, y in s.keys:
        lick = 0.5 + 0.5 * math.sin(x * 1.7 + t * 4.1 + math.sin(x * 0.6 - t * 2.3) * 2)
        out[i] = max(0, min(1, flicker * ((y / s.height) ** 1.1 * (0.65 + 0.5 * lick))))
    return out


def comet(s, t):
    turn = t * 1.1
    hx, hy = s.width * (0.5 + 0.47 * math.sin(turn)), 2.5 + 2 * math.sin(turn * 2)
    trail = s.memory.setdefault("trail", {})
    passed = max(0, t - s.memory.get("at", t))
    s.memory["at"] = t
    for i, x, y in s.keys:
        trail[i] = max(trail.get(i, 0) * math.exp(-passed * 2.2), _hump(math.hypot(x - hx, y - hy), 0.8))
    return dict(trail)


def tide(s, t):
    out = {}
    for i, x, y in s.keys:
        shore = s.width * (0.5 + 0.42 * math.sin(t * 0.8)) + 0.8 * math.sin(y * 1.3 + t * 1.7)
        foam = _hump(x - shore, 0.8)
        water = 0.28 + 0.12 * math.sin(x * 1.1 - t * 2 + y) if x < shore else 0.02
        out[i] = min(1, max(foam, water))
    return out


EFFECTS = {"aurora": ("Aurora", aurora), "tide": ("Tide", tide), "heartbeat": ("Heartbeat", heartbeat),
           "rain": ("Rain", rain), "fireflies": ("Fireflies", fireflies), "candle": ("Candlelight", candle),
           "comet": ("Comet", comet), PAINT: ("Painted", None)}
IDS = {name: FIRST_ID + n for n, name in enumerate(EFFECTS)}


class Drawer:
    """Keeps an effect's place while its speed or brightness changes."""

    def __init__(self, keyboard):
        self.keyboard = keyboard
        self.spots, self.name = None, None
        self.t, self.at = 0.0, time.monotonic()

    def draw(self, name, speed, paint):
        """{key index: 0-255}"""
        if name != self.name:
            self.name, self.spots, self.t = name, Spots(self.keyboard), 0.0
        now = time.monotonic()
        self.t += min(0.2, now - self.at) * (0.25 + speed * 0.25)  # 3 is normal speed
        self.at = now
        if name == PAINT:
            return {k.index: paint.get(k.index, 0) for k in self.keyboard.keys}
        return {i: round(255 * max(0, min(1, v))) for i, v in EFFECTS[name][1](self.spots, self.t).items()}


def save(keyboard, **changes):
    """Any of name, speed (1-5), brightness (0-5), paint ({key index: 0-255}). A running effect follows."""
    if not live.supported(keyboard):
        raise KeyboardError(f"{keyboard.name} can't show custom effects")
    new = {**store.load(keyboard.pid)["glow"], **changes}
    if new["name"] not in EFFECTS:
        raise KeyboardError("There is no such effect")
    for key, low in (("speed", 1), ("brightness", 0)):
        if isinstance(new[key], bool) or not isinstance(new[key], int) or not low <= new[key] <= 5:
            raise KeyboardError(f"{key.capitalize()} goes from {low} to 5")
    known = {k.index for k in keyboard.keys}
    new["paint"] = {str(i): max(0, min(255, int(v))) for i, v in new["paint"].items() if int(i) in known and v}
    store.save(keyboard.pid, glow=new)


def paint_next(keyboard, index):
    """The next of four levels for a key: off, dim, half, full."""
    paint = dict(store.load(keyboard.pid)["glow"]["paint"])
    paint[index] = {0: 85, 85: 170, 170: 255}.get(paint.get(index, 0), 0)
    save(keyboard, paint=paint)


def current():
    """Name of the running effect, or None."""
    now = live.running()
    return now[1][5:] if now and now[1].startswith("glow:") else None


def run(device):
    """Shows the saved effect until stopped."""
    keyboard = device.keyboard
    drawer, checked, settings = Drawer(keyboard), 0.0, None
    with live.Session(device, "glow:") as session:
        while True:
            started = time.monotonic()
            if started - checked > CHECK_S:
                checked, new = started, store.load(keyboard.pid)["glow"]
                if new != settings:
                    if not settings or new["name"] != settings["name"]:
                        live.STATE.write_text(live.STATE.read_text().split("\n")[0] + "\nglow:" + new["name"])
                    if session.brightness != new["brightness"]:
                        session.brightness, session.last = new["brightness"], None
                    settings = new
            session.show(drawer.draw(settings["name"], settings["speed"], settings["paint"]))
            time.sleep(max(0.004, 1 / FPS - (time.monotonic() - started)))
