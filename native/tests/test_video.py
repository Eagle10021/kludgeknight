"""Plays a made-up video without a keyboard. Needs ffmpeg."""
import pathlib
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from kludgeknight import config, protocol, video  # noqa: E402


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

    def test_single_colour_uses_one_byte_per_key(self):
        packets = protocol.levels({1: 255, 86: 255})
        self.assertEqual(len(packets), 7)
        self.assertEqual((packets[0][6 + 1], packets[1][3 + 86 - 59]), (255, 255))
        self.assertEqual(sum(map(sum, packets)) - sum(7 + 10 + n for n in range(1, 8)) - 3 - 0x7E - 1, 510)


if __name__ == "__main__":
    unittest.main()
