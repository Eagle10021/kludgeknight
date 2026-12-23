"""The window: keys, lighting and videos."""
import pathlib
import signal
import sys

from PyQt6.QtCore import (QEvent, QFileSystemWatcher, QObject, QProcess, QTimer, QUrl, pyqtProperty, pyqtSignal, pyqtSlot)
from PyQt6.QtGui import QGuiApplication, QIcon
from PyQt6.QtQml import QQmlApplicationEngine
from PyQt6.QtQuickControls2 import QQuickStyle

from . import actions, config, device, effects, live, look, remote, store, video
from .device import KeyboardError

HERE = pathlib.Path(__file__).resolve().parent
DEMO_PID = 0x8B  # shown while no keyboard is plugged in
SCAN_MS = 2000
PREVIEW_MS = 50
SHORT = {"Delete": "Del", "Page Up": "PgUp", "Page Down": "PgDn", "Down": "↓", "Up": "↑", "Left": "←", "Right": "→",
         "Left Ctrl": "Ctrl", "Right Ctrl": "Ctrl", "Left Alt": "Alt", "Right Alt": "Alt", "Left Win": "Win",
         "Right Win": "Win", "Left Shift": "Shift", "Right Shift": "Shift", "Insert": "Ins", "Print Screen": "PrtSc",
         "Scroll Lock": "ScrLk", "Num Lock": "NumLk", "Volume Up": "Vol +", "Volume Down": "Vol −"}
# Linux key numbers in keyboard order, with the Windows key codes that the keyboard files use
ROWS = ((1, "1B 31 32 33 34 35 36 37 38 39 30 BD BB 08 09 51 57 45 52 54 59 55 49 4F 50 DB DD 0D A2 41 53 44 46 47 48 4A 4B "
            "4C BA DE C0 A0 DC 5A 58 43 56 42 4E 4D BC BE BF A1 6A A4 20 14 70 71 72 73 74 75 76 77 78 79 90 91 67 68 69 "
            "6D 64 65 66 6B 61 62 63 60 6E"), (86, "E2 7A 7B"), (96, "FD A3 6F 2C A5"),
        (102, "24 26 21 25 27 23 28 22 2D 2E"), (125, "5B 5C 5D"))
VK_OF_KEY = {first + i: int(vk, 16) for first, row in ROWS for i, vk in enumerate(row.split())}


class Backend(QObject):
    changed = pyqtSignal()
    keyboardChanged = pyqtSignal()
    levelsChanged = pyqtSignal()
    glowChanged = pyqtSignal()
    message = pyqtSignal(str)
    lookChanged = pyqtSignal()
    pressed = pyqtSignal(int)  # a key was pressed on any keyboard while the window has the focus

    def __init__(self):
        super().__init__()
        self._device = None
        self._keyboard = config.load(DEMO_PID)
        self._saved = store.load(self._keyboard.pid)
        self._levels = {}
        self._player = None
        self._playing = ""
        self._waiting = {}
        self._glow = ""
        self._drawer = None
        self._draw_timer = QTimer(self, interval=PREVIEW_MS)  # draws the running custom effect on the window's keys
        self._draw_timer.timeout.connect(self._draw)
        self._later = QTimer(self, singleShot=True, interval=90)  # a slider sends its newest value, not every one
        self._later.timeout.connect(self._send_lighting)
        self._watcher = QFileSystemWatcher(self)
        self._watcher.directoryChanged.connect(self._reload)  # Longarm or the command line may change things too
        store.FILE.parent.mkdir(parents=True, exist_ok=True)
        self._watcher.addPath(str(store.FILE.parent))
        self._scan_timer = QTimer(self, interval=SCAN_MS)
        self._scan_timer.timeout.connect(self._scan)
        self._scan_timer.start()
        self._scan()

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Type.KeyPress and not event.isAutoRepeat():
            vk = VK_OF_KEY.get(event.nativeScanCode() - 8)  # Wayland and X11 count from 8
            for key in self._keyboard.keys:
                if key.vk == vk:
                    self.pressed.emit(key.index)
        return False

    @pyqtProperty("QVariantMap", notify=lookChanged)
    def look(self):
        return look.load()

    @pyqtProperty("QVariantList", constant=True)
    def themes(self):
        return [{"id": name, "title": t["title"], "accent": t["accent"], "cap": t["cap"]} for name, t in look.THEMES.items()]

    @pyqtSlot(str)
    def pickTheme(self, name):
        look.change(theme=name)
        self.lookChanged.emit()

    @pyqtSlot(bool)
    def setCalm(self, calm):
        look.change(calm=calm)
        self.lookChanged.emit()

    def _scan(self):
        if self._device:
            self._set_glow(effects.current() or "")
        found = device.find()
        new = found[0] if found else None
        old = self._device
        if (new and new.node) == (old and old.node) and (new and new.writable) == (old and self._writable):
            return
        self._device, self._writable = new, bool(new and new.writable)
        if new:
            self._keyboard = new.keyboard
            self._saved = store.load(new.keyboard.pid)
        self._set_glow(effects.current() or "" if new else "")
        self.keyboardChanged.emit()
        self.changed.emit()

    def _reload(self):
        self._saved = store.load(self._keyboard.pid)
        self.changed.emit()

    def _try(self, action):
        """Runs action(device). Tells the user what went wrong, if anything did."""
        if not self._device:
            self.message.emit("Plug the keyboard in with its USB cable first")
            return False
        try:
            action(self._device)
        except KeyboardError as e:
            self.message.emit(str(e))
            return False
        finally:
            self._reload()
        return True

    @pyqtProperty(str, notify=keyboardChanged)
    def name(self):
        return self._keyboard.name

    @pyqtProperty(bool, notify=keyboardChanged)
    def connected(self):
        return self._device is not None

    @pyqtProperty(bool, notify=keyboardChanged)
    def allowed(self):
        return self._device is None or self._writable

    @pyqtProperty("QVariantList", notify=keyboardChanged)
    def keys(self):
        left, top, _, _ = self._keyboard.bounds
        return [{"index": k.index, "x": k.rect[0] - left, "y": k.rect[1] - top, "w": k.rect[2] - k.rect[0],
                 "h": k.rect[3] - k.rect[1], "label": SHORT.get(k.label, k.label), "name": k.label}
                for k in self._keyboard.keys]

    @pyqtProperty("QVariantMap", notify=keyboardChanged)
    def size(self):
        left, top, right, bottom = self._keyboard.bounds
        return {"w": right - left, "h": bottom - top}

    @pyqtProperty("QVariantList", notify=keyboardChanged)
    def effects(self):
        return [{"id": m.index, "name": m.name, "speed": m.speed, "brightness": m.brightness, "color": m.color}
                for m in self._keyboard.modes]

    @pyqtProperty(bool, notify=keyboardChanged)
    def canPlay(self):
        return live.supported(self._keyboard) or self._keyboard.custom_mode is not None

    @pyqtProperty(bool, notify=keyboardChanged)
    def rgb(self):
        return self._keyboard.rgb

    @pyqtProperty(bool, notify=changed)
    def videoAccepted(self):
        return video.allowed(self._keyboard)

    @pyqtProperty(str, constant=True)
    def wear(self):
        return video.WEAR

    @pyqtSlot()
    def acceptVideo(self):
        store.save(self._keyboard.pid, video_accepted=True)
        self._reload()

    @pyqtProperty("QVariantMap", notify=changed)
    def mappings(self):
        """{key index: label} of the changed keys."""
        return {str(i): SHORT.get(config.label(fw), config.label(fw)) for i, fw in self._saved["mappings"].items()}

    @pyqtProperty(bool, notify=changed)
    def keysSent(self):
        return self._saved["keys_sent"]

    @pyqtProperty("QVariantMap", notify=changed)
    def lighting(self):
        return {**(self._saved["lighting"] or store.LIGHTING), "known": self._saved["lighting"] is not None}

    @pyqtProperty("QVariantList", constant=True)
    def codes(self):
        """[{category, codes: [{fw, label}]}] in the order of the key table."""
        groups, seen = {}, set()
        for code in config.KEYCODES:
            if code["fw"] not in seen and "nknown" not in code["label"] and "?" not in code["label"].replace("/ ?", ""):
                seen.add(code["fw"])
                groups.setdefault(code["category"], []).append({"fw": code["fw"], "label": code["label"], "short": SHORT.get(code["label"], code["label"])})
        return [{"category": name, "codes": codes} for name, codes in groups.items()]

    @pyqtProperty("QVariantMap", notify=levelsChanged)
    def levels(self):
        return self._levels

    @pyqtProperty(str, notify=levelsChanged)
    def playing(self):
        return self._playing

    @pyqtSlot(int, int)
    def mapKey(self, index, fw):
        if self._try(lambda d: actions.set_keys(d, {**self._saved["mappings"], index: fw})):
            self.message.emit("Saved to the keyboard")

    @pyqtSlot(int)
    def clearKey(self, index):
        rest = {i: fw for i, fw in self._saved["mappings"].items() if i != index}
        if self._try(lambda d: actions.set_keys(d, rest)):
            self.message.emit("Back to its own key")

    @pyqtSlot()
    def clearKeys(self):
        if self._try(lambda d: actions.set_keys(d, {})):
            self.message.emit("Every key is back to its own")

    @pyqtSlot("QVariantMap")
    def light(self, changes):
        self._waiting.update({k: int(v) if isinstance(v, float) else v for k, v in changes.items()})
        self._later.start()

    def _send_lighting(self):
        changes, self._waiting = self._waiting, {}
        self.stop()
        live.stop()
        self._set_glow("")
        self._try(lambda d: actions.set_lighting(d, **changes))

    @pyqtProperty(bool, notify=keyboardChanged)
    def canGlow(self):
        return live.supported(self._keyboard)

    @pyqtProperty("QVariantList", constant=True)
    def customEffects(self):
        return [{"id": name, "name": title} for name, (title, _) in effects.EFFECTS.items()]

    @pyqtProperty(str, notify=glowChanged)
    def glow(self):
        """The custom effect that is running, or empty."""
        return self._glow

    @pyqtProperty("QVariantMap", notify=changed)
    def glowSettings(self):
        return {k: self._saved["glow"][k] for k in ("name", "speed", "brightness")}

    @pyqtSlot("QVariantMap")
    def setGlow(self, changes):
        """Name, speed or brightness of the custom effect. A name starts it: on the window only without a keyboard."""
        changes = {k: int(v) if isinstance(v, float) else v for k, v in changes.items()}
        self.stop()
        try:
            effects.save(self._keyboard, **changes)
            if self._device and "name" in changes:
                remote.start_effect()
        except KeyboardError as e:
            self.message.emit(str(e))
            return
        self._reload()
        if "name" in changes:
            self._set_glow(changes["name"])

    @pyqtSlot(int)
    def paint(self, index):
        """The next of four levels for a key: off, dim, half, full."""
        paint = dict(self._saved["glow"]["paint"])
        paint[index] = {0: 85, 85: 170, 170: 255}.get(paint.get(index, 0), 0)
        effects.save(self._keyboard, paint=paint)
        self._reload()

    @pyqtSlot()
    def clearPaint(self):
        effects.save(self._keyboard, paint={})
        self._reload()

    @pyqtSlot()
    def stopGlow(self):
        if effects.current() is not None:
            live.stop()
        self._set_glow("")

    def _set_glow(self, name):
        if name == self._glow:
            return
        self._glow = name
        if name:
            self._drawer = effects.Drawer(self._keyboard)
            self._draw_timer.start()
        else:
            self._draw_timer.stop()
            self._levels = {}
            self.levelsChanged.emit()
        self.glowChanged.emit()

    def _draw(self):
        if look.load()["calm"] and self._glow != effects.PAINT:
            return
        own = self._saved["glow"]
        self._levels = {str(i): v / 255 * own["brightness"] / 5
                        for i, v in self._drawer.draw(self._glow, own["speed"], own["paint"]).items()}
        self.levelsChanged.emit()

    @pyqtSlot(str, bool, "QVariantMap")
    def play(self, url, on_keyboard, options):
        path = QUrl(url).toLocalFile() if url.startswith("file:") else url
        if on_keyboard and not self._device:
            self.message.emit("Plug the keyboard in with its USB cable first")
            return
        self.stop()
        self._set_glow("")
        args = ["-m", "kludgeknight", "video", path, "--frames", "--fit", options.get("fit", "stretch")]
        args += [flag for flag in ("contrast", "invert", "mute", "loop") if options.get(flag) for flag in ("--" + flag,)]
        if not on_keyboard:
            args += ["--preview", f"{self._keyboard.pid:x}"]
        player = QProcess(self)
        player.setWorkingDirectory(str(HERE.parent))
        player.readyReadStandardOutput.connect(lambda: self._show_frame(player))
        player.finished.connect(lambda *_: self._ended(player))
        self._player, self._playing = player, pathlib.Path(path).name
        player.start(sys.executable, args)
        self.levelsChanged.emit()

    def _show_frame(self, player):
        lines = bytes(player.readAllStandardOutput()).decode().split("\n")
        if player is self._player and len(lines) > 1 and lines[-2]:
            self._levels = {i: int(v) / 255 for i, v in (pair.split(":") for pair in lines[-2].split())}
            self.levelsChanged.emit()

    def _ended(self, player):
        if player.exitCode():
            self.message.emit(bytes(player.readAllStandardError()).decode().strip().split("\n")[-1])
        if player is self._player:
            self._player, self._playing, self._levels = None, "", {}
            self.levelsChanged.emit()
        player.deleteLater()

    @pyqtSlot()
    def stop(self):
        if self._player:
            self._player.terminate()  # it puts the lighting back before it ends
            self._player.waitForFinished(3000)

    @pyqtSlot(result=str)
    def videoFolder(self):
        video.folder().mkdir(parents=True, exist_ok=True)
        return QUrl.fromLocalFile(str(video.folder())).toString()


def main():
    QQuickStyle.setStyle("Basic")
    app = QGuiApplication(sys.argv[:1])
    app.setApplicationName("Kludge Knight")
    app.setDesktopFileName("kludgeknight")
    app.setWindowIcon(QIcon.fromTheme("input-keyboard"))
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    backend = Backend()
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("kk", backend)
    engine.load(QUrl.fromLocalFile(str(HERE / "qml/Main.qml")))
    if not engine.rootObjects():
        return 1
    engine.rootObjects()[0].installEventFilter(backend)
    app.aboutToQuit.connect(backend.stop)
    return app.exec()
