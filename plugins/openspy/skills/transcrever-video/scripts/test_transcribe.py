"""Run: python3 -m unittest scripts/test_transcribe.py (no model, no network)."""
import os
import sys
import unittest
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(__file__))
from transcribe import build_transcript, timed_text  # noqa: E402


class TranscribeShapeTest(unittest.TestCase):
    def test_segments_become_the_saved_shape_and_timed_text(self):
        segments = [
            SimpleNamespace(start=0.0, end=2.4, text=" Olá, tudo bem?"),
            SimpleNamespace(start=2.4, end=3.0, text="  "),
            SimpleNamespace(start=65.2, end=70.0, text="Veja isto."),
        ]
        transcript = build_transcript(segments, "pt", "faster-whisper-tiny", "https://x/v.mp4", "123")
        self.assertEqual(transcript["kind"], "transcript")
        self.assertEqual(transcript["source"], "skill")
        self.assertEqual(transcript["adId"], "123")
        self.assertEqual(transcript["text"], "Olá, tudo bem? Veja isto.")
        self.assertEqual(len(transcript["segments"]), 2)
        self.assertEqual(timed_text(transcript), "[0:00] Olá, tudo bem?\n[1:05] Veja isto.")


if __name__ == "__main__":
    unittest.main()
