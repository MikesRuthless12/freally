"""Tests for copier.py's MIDI and WAV readers, without Blender.

copier.py imports bpy at the top and is handed to users as one script, so
these tests lift just its reader functions out of the file (ast) and run
them with numpy and struct. Needs numpy: run with Blender's Python,
"<Blender>/4.5/python/bin/python.exe" -m unittest discover -s blender/tests
"""

import ast
import os
import struct
import tempfile
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
COPIER = os.path.join(os.path.dirname(HERE), "copier.py")

# The functions (and constants) the readers are made of.
WANTED = {"read_midi", "_parse_midi", "read_audio", "synth_midi", "MAX_SYNTH_SEC"}


def load_readers():
    with open(COPIER, encoding="utf-8") as f:
        tree = ast.parse(f.read(), COPIER)
    keep = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in WANTED:
            keep.append(node)
        elif isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id in WANTED for t in node.targets
        ):
            keep.append(node)
    module = ast.Module(body=keep, type_ignores=[])
    space = {"np": np, "struct": struct}
    exec(compile(module, COPIER, "exec"), space)
    return space


R = load_readers()


def write(data, suffix):
    fd, path = tempfile.mkstemp(suffix=suffix)
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    return path


def midi(events, div=480, track_len=None):
    """A one-track Standard MIDI File around raw `events` bytes."""
    head = b"MThd" + struct.pack(">IHHH", 6, 0, 1, div)
    n = len(events) if track_len is None else track_len
    return head + b"MTrk" + struct.pack(">I", n) + events


NOTE = b"\x00\x90\x3c\x40" + b"\x60\x80\x3c\x00"  # middle C, a beat long
END = b"\x00\xff\x2f\x00"


class MidiReader(unittest.TestCase):
    """Gemini's review, S-3 (2026-12-01): a crafted or damaged MIDI file
    crashed the render with an IndexError or a zero division, or (time
    signature) built a huge number; each is now a plain ValueError, or the
    bad field is ignored where a default does as well."""

    def read(self, data):
        path = write(data, ".mid")
        try:
            return R["read_midi"](path)
        finally:
            os.remove(path)

    def test_a_good_file_reads(self):
        m = self.read(midi(NOTE + END))
        self.assertEqual(len(m["notes"]), 1)
        self.assertEqual(m["bpm"], 120.0)

    def test_a_file_cut_short_is_a_value_error(self):
        with self.assertRaises(ValueError):
            self.read(midi(NOTE + END)[:-6])

    def test_a_track_longer_than_the_file_is_a_value_error(self):
        with self.assertRaises(ValueError):
            self.read(midi(NOTE + END, track_len=1_000_000))

    def test_a_zero_or_smpte_division_is_a_value_error(self):
        for div in (0, 0xE728):
            with self.subTest(div=div), self.assertRaises(ValueError):
                self.read(midi(NOTE + END, div=div))

    def test_an_endless_number_is_a_value_error(self):
        with self.assertRaises(ValueError):
            self.read(midi(b"\xff\xff\xff\xff\xff\x7f" + NOTE + END))

    def test_a_zero_tempo_is_ignored(self):
        m = self.read(midi(b"\x00\xff\x51\x03\x00\x00\x00" + NOTE + END))
        self.assertEqual(m["bpm"], 120.0)

    def test_an_impossible_time_signature_is_ignored(self):
        for body in (b"\x04\xff\x18\x08", b"\x00\x02\x18\x08"):
            with self.subTest(body=body):
                m = self.read(midi(b"\x00\xff\x58\x04" + body + NOTE + END))
                self.assertEqual(m["timesig"], (4, 4))


class MidiSynth(unittest.TestCase):
    def test_a_clip_too_long_to_render_is_a_value_error(self):
        # One note a billion beats in: the buffer was sized from it.
        with self.assertRaises(ValueError):
            R["synth_midi"]([(1e9, 1.0, 60, 100, 0)], 120.0)

    def test_a_short_clip_renders(self):
        audio, rate = R["synth_midi"]([(0.0, 1.0, 60, 100, 0)], 120.0)
        self.assertGreater(len(audio), rate // 2)


class WavReader(unittest.TestCase):
    def read(self, data):
        path = write(data, ".wav")
        try:
            return R["read_audio"](path)
        finally:
            os.remove(path)

    @staticmethod
    def wav(channels, rate=22050, frames=b"\x00\x00" * 8, fmt_len=16):
        fmt = struct.pack("<HHIIHH", 1, channels, rate, rate * 2, 2, 16)[:fmt_len]
        body = b"WAVE" + b"fmt " + struct.pack("<I", len(fmt)) + fmt
        body += b"data" + struct.pack("<I", len(frames)) + frames
        return b"RIFF" + struct.pack("<I", len(body)) + body

    def test_a_good_file_reads(self):
        audio, rate, info = self.read(self.wav(1))
        self.assertEqual((len(audio), rate), (8, 22050))

    def test_no_channels_or_rate_is_a_value_error(self):
        for wav in (self.wav(0), self.wav(1, rate=0)):
            with self.subTest(), self.assertRaises(ValueError):
                self.read(wav)

    def test_a_cut_format_chunk_is_a_value_error(self):
        with self.assertRaises(ValueError):
            self.read(self.wav(1, fmt_len=6))


if __name__ == "__main__":
    unittest.main()
