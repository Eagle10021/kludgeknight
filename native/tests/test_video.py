"""Plays a made-up video without a keyboard. Needs ffmpeg."""
import pathlib
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from kludgeknight import config, effects, protocol, video  # noqa: E402


class Video(unittest.TestCase):
    def test_left_half_white(self):
        keyboard = config.load(0x8B)
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "half.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=black:s=320x240:d=0.4:r=10", "-vf",
                            "drawbox=0:0:160:240:white:fill", str(path)], check=True)
            frames = []
            video.play(keyboard, path, fps=10, sound=False, show=frames.append)
        lit = {k.label for k in keyboard.keys if frames[0][k.index] == 255}
        self.assertTrue({"Esc", "A", "Left Ctrl"} <= lit)
        self.assertFalse({"Backspace", "Enter", "Right"} & lit)
        self.assertEqual(len(frames), 1)  # the same picture isn't sent twice

    def test_live_frame(self):
        packets = protocol.live({0: 7, 60: 8, 61: 9, 123: 10, 125: 255})
        self.assertEqual([(p[:3].hex(), len(p)) for p in packets], [("0a0301", 65), ("0a0302", 65), ("0a0303", 65)])
        self.assertEqual((packets[0][3], packets[0][4], packets[0][64]), (0, 7, 8))
        self.assertEqual((packets[1][3], packets[2][3], packets[2][5]), (9, 10, protocol.LIVE_MAX))

    def test_effects_stay_in_range(self):
        keyboard = config.load(0x8B)
        for name in effects.EFFECTS:
            drawer, seen = effects.Drawer(keyboard), set()
            for _ in range(150):
                drawer.at -= 0.1
                levels = drawer.draw(name, 3, {1: 85}, "Boo!")
                self.assertEqual(set(levels), {k.index for k in keyboard.keys})
                seen |= set(levels.values())
            self.assertTrue(0 <= min(seen) and max(seen) <= 255)
            self.assertTrue(name == effects.PAINT or max(seen) > 150 and len(seen) > 40, name)

    def test_message(self):
        keyboard = config.load(0x8B)
        label = {k.index: k.label for k in keyboard.keys}
        self.assertEqual([label[i] for i in effects.spell(keyboard, " H\u00e9  l!? \U0001f47b")],
                         ["H", "E", "Space", "L", "1", "/ ?", "Space"])
        drawer, read, lit = effects.Drawer(keyboard), [], None
        drawer.draw("message", 3, {}, "hello you")
        for _ in range(int(9 * effects.LETTER_S / 0.02) - 2):
            drawer.at -= 0.02
            full = [i for i, v in drawer.draw("message", 3, {}, "hello you").items() if v == 255]
            if full and full != lit:
                self.assertEqual(len(full), 1)
                read.append(label[full[0]])
            lit = full
        self.assertEqual(read, ["H", "E", "L", "L", "O", "Space", "Y", "O", "U"])

    def test_single_colour_uses_one_byte_per_key(self):
        packets = protocol.levels({1: 255, 86: 255})
        self.assertEqual(len(packets), 7)
        self.assertEqual((packets[0][6 + 1], packets[1][3 + 86 - 59]), (255, 255))
        self.assertEqual(sum(map(sum, packets)) - sum(7 + 10 + n for n in range(1, 8)) - 3 - 0x7E - 1, 510)


if __name__ == "__main__":
    unittest.main()
