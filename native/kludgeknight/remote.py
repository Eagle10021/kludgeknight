"""The command behind Longarm's keyboard card: prints the state as JSON, after making the change given as JSON."""
import json
import os
import subprocess
import sys
import time

from . import actions, device, store, video
from .device import KeyboardError

START_S = 5


def state():
    devices = device.find()
    if not devices:
        return {"connected": False}
    keyboard = devices[0].keyboard
    lighting = store.load(keyboard.pid)["lighting"]
    known = lighting or store.LIGHTING
    now = video.playing()
    return {
        "connected": True, "name": keyboard.name, "writable": devices[0].writable,
        "effects": [{"id": m.index, "name": m.name, "speed": m.speed, "brightness": m.brightness, "color": m.color}
                    for m in keyboard.modes],
        "effect": lighting["mode"] if lighting else None,
        "speed": known["speed"], "brightness": known["brightness"], "color": known["color"], "sleep": known["sleep"],
        "videos": [p.name for p in video.library()] if keyboard.custom_mode and store.load(keyboard.pid)["video_accepted"] else [],
        "playing": os.path.basename(now[1]) if now else None,
    }


def change(body):
    """Any of effect, speed, brightness, color, sleep; or {"play": name in the library}; or {"stop": true}."""
    if body.get("stop"):
        video.stop()
        return
    if "play" in body:
        match = next((p for p in video.library() if p.name == body["play"]), None)
        if not match:
            raise KeyboardError("That video is no longer there")
        device.first()
        video.stop()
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
    video.stop()
    actions.set_lighting(device.first(), **changes)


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
