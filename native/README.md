# Kludge Knight for the desktop

Keys, lighting and videos on Royal Kludge keyboards, as a normal Linux app: no browser, no website. It uses the same keyboard files and protocol as the web app in this repository.

- **Keys:** click a key on the drawn keyboard and choose what it sends.
- **Lighting:** effects, brightness, speed, colour (RGB models) and the sleep timer.
- **Custom:** effects drawn by the computer (Aurora, Tide, Heartbeat, Rain, Fireflies, Candlelight, Comet), a pattern you paint key by key, and a message that a light spells letter by letter, like a spirit board. Single-colour models only. They run while the computer does and stop at log-out.
- **Video:** plays a video on the keys, with sound. Keys show shades of grey; silhouettes such as Bad Apple work best.
- **Looks:** four themes with sparkles, and keys that light up on screen as you press them. **Calm** stops all movement. The drawn lighting effects only resemble the keyboard's own.
- **Command line:** `kludgeknight list`, `kludgeknight light --effect 3 --brightness 2`, `kludgeknight glow rain --speed 2`, `kludgeknight glow message --text "boo"`, `kludgeknight video clip.mp4`.
- **Phone:** the lighting, custom effects, and videos in `~/Videos/Keyboard`, from [Longarm](https://github.com/Eagle10021/Longarm).

![A message being spelled on the keys](docs/message.webp)

| Keys | Custom effects |
| --- | --- |
| ![Choosing what a key sends](docs/keys.webp) | ![The Aurora effect](docs/custom.webp) |

## Install

Needs Linux, Python 3.10 or newer, PyQt6 with QtQuick, and `ffmpeg` for videos. On Arch: `sudo pacman -S python-pyqt6 qt6-declarative ffmpeg`.

```bash
./install.sh            # again to update; --remove to uninstall
```

It asks for your password once, for a udev rule that lets the logged-in user reach the keyboard's settings interface. On many models that interface also carries key presses when many keys are held at once, so programs you run could read those.

## Good to know

- **USB cable only.** The settings can't be reached over Bluetooth.
- **The keyboard can't be asked what it has.** The app shows what it last sent itself. The first key change replaces the whole keymap, including keys changed with other software; the app asks before that.
- **Animations don't wear a single-colour keyboard.** Videos and custom effects use a live message that the RK68's firmware keeps in memory only, with a brightness of its own for every key. The message for lasting patterns is different: the same firmware writes each one to flash memory. RGB models still get videos that way, because live frames are untested there, so the app asks first.
- **If the lights stay dark:** press a key. After the time under *Lights off*, the keyboard sleeps until a key is pressed, and no light message from the computer wakes it. Choose *Never* to control the lights from a phone (on an RK68 that still means about 18 hours without a key press). Custom effects and videos hold the timer off while they run.
- **Filming the keys:** use `--brightness 1` and a fixed camera exposure of about 1/50 s. Much shorter exposures miss whole rows.
- **Tested on one keyboard**, an RK68 (`258a:008b`): lighting, custom effects and videos. Changing keys is checked against the web app's bytes, but not yet on a keyboard. Colours per key on RGB models are untested.

## Your own picture

`~/.config/kludgeknight/theme.json` can add a picture behind the window. `artFocus` says where its subject is, from 0 (left) to 1 (right). `sprites` are strips of square animation frames that drift by. Colours from `themes.json` can be changed here too.

```json
{"theme": "tide", "art": "~/Pictures/picture.jpg", "artFocus": 0.7, "sprites": []}
```

## Longarm

Add this to `~/.config/longarm/agent.json` and restart the agent. On RGB models, videos appear once one has been allowed in the window.

```json
{"keyboard_command": ["~/.local/bin/kludgeknight", "remote"]}
```

## Tests

```bash
python3 tests/test_protocol.py   # compares the packets with the web app's code; needs Node 22.6 or newer
python3 tests/test_video.py
```

## Credits

Protocol and keyboard files from [Kludge Knight](https://github.com/vinc3m1/kludgeknight) by Vince Mi and [Rangoli](https://github.com/rnayabed/rangoli) by Debayan Sutradhar. GPL-3.0, like the rest of this repository. The desktop app was made with an LLM.
