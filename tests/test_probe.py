import unittest
from pathlib import Path
from host.trace import read_capture


class WireProbe(unittest.TestCase):
    def test_documented_wire_shape_above_32_bits(self):
        fixture = Path(__file__).resolve().parents[1] / "examples/probe.fixture.txt"
        capture = read_capture(fixture)
        self.assertEqual(capture.frequency, 24_000_000)
        self.assertEqual(capture.marks[0].tick, 0x100001234)
        self.assertEqual(capture.marks[0].stage, "sample")
        self.assertIn("Synthetic", capture.source)
