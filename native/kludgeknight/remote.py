"""The command behind Longarm's keyboard card: prints the state as JSON, after making the change given as JSON."""
import json
import os
import pathlib
import subprocess
import sys
import time

from . import actions, config, device, effects, live, store, video
from .device import KeyboardError

START_S = 5


def layout(keyboard):
    """The keys for a drawing, in the order of the live levels: [x, y, width, height, label, index]."""
    left, top, right, bottom = keyboard.bounds
    return {"width": right - left, "height": bottom - top, "keys": [
        [k.rect[0] - left, k.rect[1] - top, k.rect[2] - k.rect[0], k.rect[3] - k.rect[1],
         config.SHORT.get(k.label, k.label), k.index] for k in keyboard.keys]}


def state():
    devices = device.find()
    if not devices:
        return {"connected": False}
    keyboard = devices[0].keyboard
    lighting = store.load(keyboard.pid)["lighting"]
    known = lighting or store.LIGHTING
    now = video.playing()
    glow, own = effects.current(), store.load(keyboard.pid)["glow"]
    custom = [{"id": effects.IDS[name], "name": title, "speed": name != effects.PAINT, "brightness": True, "color": False,
               "custom": True, "paint": name == effects.PAINT, "message": name == effects.MESSAGE}
              for name, (title, _) in effects.EFFECTS.items()] if live.supported(keyboard) else []
    return {
        "connected": True, "name": keyboard.name, "writable": devices[0].writable,
        "effects": [{"id": m.index, "name": m.name, "speed": m.speed, "brightness": m.brightness, "color": m.color}
                    for m in keyboard.modes] + custom,
        "effect": effects.IDS[glow] if glow in effects.IDS else lighting["mode"] if lighting else None,
        "speed": (own if glow else known)["speed"], "brightness": (own if glow else known)["brightness"], "color": known["color"], "sleep": known["sleep"],
        "videos": [p.name for p in video.library()] if video.allowed(keyboard) else [],
        "live": str(live.MIRROR), "layout": layout(keyboard),
        "playing": os.path.basename(now[1]) if now else None,
    }


def start_effect():
    """Shows the saved custom effect in a process of its own, unless one is running, which then follows the settings."""
    if effects.current() is not None:
        return
    live.stop()
    player = subprocess.Popen([sys.executable, "-m", "kludgeknight", "glow"], start_new_session=True,
                              cwd=pathlib.Path(__file__).resolve().parent.parent, stdin=subprocess.DEVNULL,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    until = time.monotonic() + START_S
    while not effects.current():
        if player.poll() is not None or time.monotonic() > until:
            raise KeyboardError("The effect couldn't be started")
        time.sleep(0.05)


def change(body):
    """Any of effect, speed, brightness, color, sleep; or {"play": name in the library}; {"paint": key index};
    {"message": text}, which the keys then spell; or {"stop": true}."""
    if body.get("stop"):
        video.stop()
        return
    if "paint" in body:
        keyboard = device.first().keyboard
        if body["paint"] not in [k.index for k in keyboard.keys]:
            raise KeyboardError("There is no such key")
        effects.paint_next(keyboard, body["paint"])
        return
    if "message" in body:
        effects.save(device.first().keyboard, name=effects.MESSAGE, text=body["message"])
        start_effect()
        return
    if "play" in body:
        match = next((p for p in video.library() if p.name == body["play"]), None)
        if not match:
            raise KeyboardError("That video is no longer there")
        device.first()
        live.stop()
        player = subprocess.Popen([sys.executable, "-m", "kludgeknight", "video", str(match)], start_new_session=True,
                                  stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        until = time.monotonic() + START_S
        while not video.playing():  # so that the answer already says what is playing
            if player.poll() is not None or time.monotonic() > until:
                raise KeyboardError("The video couldn't be played")
            time.sleep(0.05)
        return
    names = {"effect": "mode", "speed": "speed", "brightness": "brightness", "color": "color", "sleep": "sleep"}
    changes = {names[k]: v for k, v in body.items() if k in names}
    if not changes:
        raise KeyboardError("Nothing to change")
    found = device.first()
    custom = next((name for name, number in effects.IDS.items() if number == changes.get("mode")), None)
    if custom or effects.current() and "mode" not in changes and not {"color", "sleep"} & set(changes):
        changes.pop("mode", None)
        effects.save(found.keyboard, **({"name": custom} if custom else {}), **changes)
        start_effect()
        return
    live.stop()
    actions.set_lighting(found, **changes)


def main(text):
    try:
        if text:
            body = json.loads(text)
            if not isinstance(body, dict):
                raise KeyboardError("Expected an object")
            change(body)
        print(json.dumps(state()))
    except (KeyboardError, ValueError) as e:
        print(json.dumps({"error": str(e)}))
        return 1
    return 0
