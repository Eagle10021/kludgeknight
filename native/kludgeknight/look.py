"""How the window looks: a theme from themes.json, with the user's own changes from ~/.config/kludgeknight/theme.json."""
import json
import pathlib

from . import store

HERE = pathlib.Path(__file__).resolve().parent
THEMES = json.loads((HERE / "themes.json").read_text())
FILE = store.FILE.parent / "theme.json"
# Optional in theme.json, besides "theme" and any colour: a picture behind the window, where its subject is (0-1 of its
# width), and a strip of square animation frames that drifts across instead of some of the sparkles
EXTRAS = {"art": "", "artFocus": 0.5, "sprites": [], "calm": False}


def _own():
    try:
        own = json.loads(FILE.read_text())
        return own if isinstance(own, dict) else {}
    except (OSError, ValueError):
        return {}


def _url(path):
    path = pathlib.Path(path).expanduser()
    return path.as_uri() if path.is_file() else ""


def load():
    own = _own()
    name = own.get("theme") if own.get("theme") in THEMES else "rose"
    look = {**EXTRAS, **THEMES[name], **{k: v for k, v in own.items() if k in EXTRAS or k in THEMES[name]}, "theme": name}
    look["art"] = _url(look["art"]) if look["art"] else ""
    look["sprites"] = [url for url in map(_url, look["sprites"]) if url]
    return look


def change(**values):
    """Keeps the picture; picking a theme drops colours that were set by hand."""
    own = _own()
    if "theme" in values:
        own = {k: v for k, v in own.items() if k in EXTRAS}
    FILE.parent.mkdir(parents=True, exist_ok=True)
    FILE.write_text(json.dumps({**own, **values}, indent=1))
