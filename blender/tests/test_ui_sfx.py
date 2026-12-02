"""Tests for blender/ui_sfx.py (plain Python, no Blender needed).

Run:  python -m unittest discover -s blender/tests     (from Freally/)
"""

import copy
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.dirname(HERE))

import ui_sfx  # noqa: E402

MOTION = os.path.join(ROOT, "ui-kit", "src", "fx", "motion.json")


def table_with_sound(name):
    """The real motion table, its first move's sound renamed to `name`."""
    with open(MOTION, encoding="utf-8") as f:
        table = json.load(f)
    table = copy.deepcopy(table)
    first = next(iter(table["moves"]))
    table["moves"][first]["sound"] = name
    fd, path = tempfile.mkstemp(suffix=".json")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(table, f)
    return path


class SoundNames(unittest.TestCase):
    """Gemini's review, S-2 (2026-12-01): each sound's file name came from
    the motion table as written, so a crafted table passed with --motion
    could name a file outside --out ("../../x.wav", an absolute path) and
    overwrite it. A sound name must be a plain .wav file name."""

    def test_a_name_that_leaves_the_folder_is_refused(self):
        for name in [
            "../escape.wav",
            "../../x.wav",
            "/tmp/x.wav",
            "sub/x.wav",
            "sub\\x.wav",
            "C:\\x.wav",
            "C:x.wav",
            "..",
            "",
            "x.txt",
        ]:
            with self.subTest(name=name):
                path = table_with_sound(name)
                try:
                    with self.assertRaises(SystemExit):
                        ui_sfx.render(path)
                finally:
                    os.remove(path)

    def test_the_real_table_still_renders(self):
        files = ui_sfx.render(MOTION)
        self.assertTrue(files)
        for name in files:
            self.assertEqual(os.path.basename(name), name)


if __name__ == "__main__":
    unittest.main()
