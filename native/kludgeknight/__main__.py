"""Kludge Knight on the command line. Without a command it opens the window."""
import argparse
import sys

from . import __version__, actions, config, device, effects, live, store, video
from .device import KeyboardError


def parser():
    p = argparse.ArgumentParser(prog="kludgeknight", description=__doc__)
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="command")
    sub.add_parser("list", help="keyboards plugged in, and their lighting effects")
    light = sub.add_parser("light", help="change the lighting")
    light.add_argument("--effect", type=int, dest="mode", help="number from the list")
    light.add_argument("--brightness", type=int, help="0-5")
    light.add_argument("--speed", type=int, help="1-5")
    light.add_argument("--color", help="such as ff8800, on RGB keyboards")
    light.add_argument("--sleep", type=int, help="1-5: 5, 10, 20, 30 minutes, never")
    play = sub.add_parser("video", help="play a video on the keys")
    play.add_argument("path", nargs="?", help="leave out with --stop")
    play.add_argument("--stop", action="store_true", help="stop the video that is playing")
    play.add_argument("--fps", type=int, default=video.FPS, help=f"1-{video.MAX_FPS}, default {video.FPS}")
    play.add_argument("--fit", choices=video.FITS, default="stretch")
    play.add_argument("--brightness", type=int, choices=range(1, 6), default=5, help="1-5; low is sharper on camera")
    play.add_argument("--contrast", action="store_true", help="keys only on or off")
    play.add_argument("--invert", action="store_true")
    play.add_argument("--mute", action="store_true")
    play.add_argument("--loop", action="store_true")
    play.add_argument("--accept-wear", action="store_true", help="RGB keyboards: play although it may wear out their memory")
    play.add_argument("--preview", metavar="PID", help="don't use the keyboard; with --frames, for the window")
    play.add_argument("--frames", action="store_true", help="print every frame's levels")
    glow = sub.add_parser("glow", help="show a custom effect until stopped")
    glow.add_argument("name", nargs="?", choices=effects.EFFECTS, help="leave out for the last one")
    glow.add_argument("--speed", type=int, help="1-5")
    glow.add_argument("--brightness", type=int, help="0-5")
    glow.add_argument("--text", help=f"what the message effect spells, up to {effects.MESSAGE_MAX} characters")
    glow.add_argument("--stop", action="store_true")
    remote = sub.add_parser("remote", help="state as JSON, for Longarm")
    remote.add_argument("change", nargs="?")
    return p


def run(args):
    if args.command == "list":
        for found in device.find():
            print(f"{found.keyboard.name} ({found.node}{'' if found.writable else ', no permission: run install.sh'})")
            for mode in found.keyboard.modes:
                print(f"  {mode.index:2} {mode.name}")
    elif args.command == "light":
        changes = {k: v for k in ("mode", "brightness", "speed", "color", "sleep") if (v := getattr(args, k)) is not None}
        live.stop()
        actions.set_lighting(device.first(), **changes)
    elif args.stop:
        live.stop()
    elif args.command == "glow":
        found = device.first()
        changes = {k: v for k in ("name", "speed", "brightness", "text") if (v := getattr(args, k)) is not None}
        if changes:
            effects.save(found.keyboard, **changes)
        effects.run(found)
    else:
        if not args.path:
            raise KeyboardError("Which video?")
        if not 1 <= args.fps <= video.MAX_FPS:
            raise KeyboardError(f"--fps goes from 1 to {video.MAX_FPS}")
        target = config.load(int(args.preview, 16)) if args.preview else device.first()
        if args.accept_wear and not args.preview:
            store.save(target.keyboard.pid, video_accepted=True)
        show = (lambda levels: print(" ".join(f"{i}:{v}" for i, v in levels.items()), flush=True)) if args.frames else None
        sent, skipped = video.play(target, args.path, args.fps, args.fit, args.contrast, args.invert, not args.mute,
                                   args.loop, show, args.brightness)
        print(f"{sent} frames, {skipped} left out", file=sys.stderr)


def main():
    args = parser().parse_args()
    if args.command == "remote":
        from . import remote
        return remote.main(args.change)
    if args.command is None:
        from . import gui
        return gui.main()
    try:
        run(args)
    except KeyboardError as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
