"""Compares every keyboard's packets with the original TypeScript code. Needs Node 22.6 or newer."""
import json
import pathlib
import random
import subprocess
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from kludgeknight import config, protocol  # noqa: E402


class Packets(unittest.TestCase):
    def test_same_as_the_web_app(self):
        rng = random.Random(1)
        for pid in (0x8B, 0x52, 0x55, 0x49):
            keys = config.load(pid).keys
            chosen = {k.index: rng.choice(config.KEYCODES)["fw"] for k in rng.sample(keys, 12)}
            lit = {k.index: [rng.randrange(256) for _ in range(3)] for k in keys}
            given = {"keys": [[k.index, k.fw] for k in keys], "mappings": list(chosen.items()),
                     "lighting": {"modeIndex": 3, "speed": 4, "brightness": 2, "color": {"r": 1, "g": 2, "b": 3},
                                  "randomColor": False, "sleep": 5},
                     "colors": {i: dict(zip("rgb", c)) for i, c in lit.items()}}
            theirs = json.loads(subprocess.run(
                ["node", "--experimental-strip-types", "--no-warnings", str(pathlib.Path(__file__).with_name("compare.mjs"))],
                input=json.dumps(given), capture_output=True, text=True, check=True).stdout)
            self.assertEqual(theirs["keymap"], [p.hex() for p in protocol.keymap(keys, chosen)])
            self.assertEqual(theirs["lighting"], [p.hex() for p in protocol.lighting(3, 4, 2, (1, 2, 3), False, 5)])
            self.assertEqual(theirs["colors"], [p.hex() for p in protocol.colors(lit)])


if __name__ == "__main__":
    unittest.main()
