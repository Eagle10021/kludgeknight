# Kludge Knight for Linux: the manual

[← What it is and how to install it](../README.md)

## The window

| Page | What it's for |
| --- | --- |
| **Keys** | Click a key and choose what it sends. |
| **Lighting** | The keyboard's own effects: brightness, speed, sleep timer, and colour on RGB models. |
| **Custom** | Effects drawn by the computer, a pattern you paint key by key, and messages. Single-colour models only. |
| **Video** | Plays a video on the keys in shades of grey, with sound. |

Custom effects keep going when the window is closed, and stop when you log out. Click a running effect again to go back to the keyboard's own lighting.

There are four colour themes. **Calm** stops all movement in the window. The Lighting page only imitates the keyboard's effects, so they'll look a little different on the real keys.

![A message being spelled on the keys](docs/message.webp)

## Command line

```bash
kludgeknight list                                # the keyboard and its effects
kludgeknight light --effect 3 --brightness 2     # a built-in effect
kludgeknight glow rain --speed 2                 # a custom effect
kludgeknight glow message --text "boo"           # spell something
kludgeknight glow --stop
kludgeknight video clip.mp4 --loop
kludgeknight video --stop
```

Add `--help` to any of them for the rest.

## Good to know

**Use the USB cable.** Settings can't be changed over Bluetooth.

**The app can't see what's already on the keyboard.** Royal Kludge keyboards don't report their settings, so the app shows what it last sent. Your first key change replaces the whole keymap, including anything set with other software. The app asks before it does that.

**If the lights stay dark, press a key.** After the time under *Lights off*, the keyboard sleeps until a key is pressed, and the computer can't wake it. To control the lights from a phone, choose *Never* (on an RK68, that's really about 18 hours). Custom effects and videos keep the lights awake while they run.

**Effects and videos don't wear out a single-colour keyboard.** They use a live mode that the RK68 keeps in memory only. The other way of setting per-key light writes to the keyboard's flash memory every time. RGB models still get videos that way because live mode is untested on them, so the app asks first.

**The permission reaches a bit further than lighting.** The installer adds a udev rule that lets the logged-in user reach the keyboard's settings interface. On many models, that interface also carries key presses when many keys are held at once, so programs you run could read those.

**Filming the keys?** Use `--brightness 1` and a fixed exposure of about 1/50 s. Much shorter exposures miss whole rows.

## Your own background

Put a picture behind the window with `~/.config/kludgeknight/theme.json`:

```json
{"theme": "tide", "art": "~/Pictures/picture.jpg", "artFocus": 0.7, "sprites": []}
```

`artFocus` is where the subject sits, from 0 (left) to 1 (right). `sprites` are strips of square animation frames that drift by. The colours in `themes.json` can be changed here too.

## Phone control

[Longarm](https://github.com/Eagle10021/Longarm) can change the lighting, start custom effects, spell messages and play the videos in `~/Videos/Keyboard`. Add this to `~/.config/longarm/agent.json`, then restart the agent:

```json
{"keyboard_command": ["~/.local/bin/kludgeknight", "remote"]}
```

On RGB models, videos appear there once you've allowed one in the window.

## Update or remove

Run `./install.sh` again to update, with the window closed. `./install.sh --remove` uninstalls everything except your settings in `~/.config/kludgeknight`.

## Tests

```bash
python3 tests/test_protocol.py   # compares the packets with the web app's code; needs Node 22.6 or newer
python3 tests/test_video.py
```
