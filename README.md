<div align="center">

# Kludge Knight

**Your Royal Kludge keyboard has more to say than its built-in effects let it.**

<img src="native/docs/hero.webp" width="900" alt="A drawn RK68 whose keys light up one by one to spell KLUDGE KNIGHT, then ripple">

Remap keys, change the lighting, play videos on the keys and spell out messages, from a native Linux app.<br>
No browser, no account, no Windows.

[Install](#install) · [Command line](native/README.md#command-line) · [Good to know](native/README.md#good-to-know) · [Web app](WEB.md)

</div>

## Light effects the keyboard never came with

A single-colour RK68 comes with 20 built-in effects, and that's normally all you get. This app sets the brightness of each key separately, about 30 times a second, so it can draw its own.

| Aurora | Rain |
| :---: | :---: |
| <img src="native/docs/aurora.webp" alt="Slow bands of light drifting over the keys"> | <img src="native/docs/rain.webp" alt="Drops of light falling down the keys"> |
| **Heartbeat** | **Fireflies** |
| <img src="native/docs/heartbeat.webp" alt="Two beats of light spreading from the middle"> | <img src="native/docs/fireflies.webp" alt="Small lights wandering and fading"> |

There's also Tide, Candlelight, Comet, a pattern you paint key by key, and **Message**, where a light moves across the keyboard and spells whatever you type.

<sub>These pictures are drawn from the app's own effect code. On the keyboard, you get the colour of its LEDs.</sub>

## What else it does

- **Remap keys.** Click a key, then pick what it sends.
- **Play videos on the keys**, with sound. Silhouettes such as Bad Apple work best, because a keyboard is a very small screen.
- **Set the built-in lighting:** effect, brightness, speed, sleep timer, and colour on RGB models.
- **Control it from your phone** with [Longarm](https://github.com/Eagle10021/Longarm), including a live view of the keys.
- **Script it.** `kludgeknight glow message --text "tea is ready"` does what you'd hope.

| Remap keys | Custom effects |
| :---: | :---: |
| ![The window with the R key selected and a list of what it can send](native/docs/keys.webp) | ![The window with the Aurora effect running](native/docs/custom.webp) |

## Install

You need Linux, Python 3.10 or newer, PyQt6 with QtQuick, and `ffmpeg` for videos. On Arch:

```bash
sudo pacman -S python-pyqt6 qt6-declarative ffmpeg
```

Then:

```bash
git clone https://github.com/Eagle10021/kludgeknight.git
cd kludgeknight/native
./install.sh
```

It asks for your password once, to let your user change the keyboard without root. Plug the keyboard in with its **USB cable** and open **Kludge Knight** from the menu.

## Will it work with my keyboard?

| | RK68, single colour | Other single-colour models | RGB models |
| --- | --- | --- | --- |
| Built-in lighting | Tested | Should work | Should work |
| Custom effects and messages | Tested | Untested | Not available |
| Videos | Tested | Untested | Untested, and may wear out the keyboard's memory, so the app asks first |
| Changing keys | Not tried on a keyboard yet | Not tried on a keyboard yet | Not tried on a keyboard yet |

The app has been tested on one keyboard: an RK68 Bluetooth Dual Mode (`258a:008b`). Key changes are checked byte for byte against the web app. Layouts come from Royal Kludge's own software and cover [well over 100 models](WEB.md#which-keyboards-are-supported).

## The web app

This is a fork of [Kludge Knight by Vince Mi](https://github.com/vinc3m1/kludgeknight), which remaps keys and sets lighting in Chrome, Edge or Opera, on any system. Use it at [kludgeknight.com](https://www.kludgeknight.com/), or read [its guide](WEB.md).

## Credits

The keyboard protocol and layouts come from [Kludge Knight](https://github.com/vinc3m1/kludgeknight) by Vince Mi and [Rangoli](https://github.com/rnayabed/rangoli) by Debayan Sutradhar. The desktop app was made with an LLM.

Licensed under [GPL-3.0](LICENSE). Unofficial, and not connected to Royal Kludge. Use it at your own risk.
