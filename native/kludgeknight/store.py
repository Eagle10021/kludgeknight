"""What was last sent to each keyboard. It can't be read back from the keyboard, so it is kept here."""
import json
import os
import pathlib
import tempfile

FILE = pathlib.Path(os.environ.get("XDG_CONFIG_HOME", pathlib.Path.home() / ".config")) / "kludgeknight/keyboards.json"
LIGHTING = {"mode": 1, "speed": 3, "brightness": 5, "color": "ffffff", "random": False, "sleep": 2}
GLOW = {"name": "aurora", "speed": 3, "brightness": 5, "paint": {}, "text": "hello"}  # the custom effect


def _read():
    try:
        data = json.loads(FILE.read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def load(pid):
    """{"mappings": {key index: firmware code}, "lighting": dict or None when never set here, "keys_sent": bool,
    "video_accepted": bool, "glow": dict}"""
    saved = _read().get(f"{pid:04x}", {})
    lighting = saved.get("lighting")
    glow = {**GLOW, **saved.get("glow", {})}
    glow["paint"] = {int(k): v for k, v in glow["paint"].items()}
    return {"mappings": {int(k): v for k, v in saved.get("mappings", {}).items()},
            "lighting": {**LIGHTING, **lighting} if lighting else None, "keys_sent": bool(saved.get("keys_sent")),
            "video_accepted": bool(saved.get("video_accepted")), "glow": glow}


def save(pid, **changes):
    data = _read()
    data[f"{pid:04x}"] = {**data.get(f"{pid:04x}", {}), **changes}
    FILE.parent.mkdir(parents=True, exist_ok=True)
    fd, partial = tempfile.mkstemp(dir=FILE.parent)
    with os.fdopen(fd, "w") as f:
        json.dump(data, f, indent=1)
    os.replace(partial, FILE)
