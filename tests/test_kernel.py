import tempfile
import unittest
from pathlib import Path
from host.analysis import analyze
from host.trace import read_capture, TraceError


class KernelContextTest(unittest.TestCase):
    fixture = Path(__file__).resolve().parents[1] / "examples/client-states.fixture.txt"

    def test_bound_tid_and_window(self):
        capture=read_capture(self.fixture)
        row=analyze(capture,5000)["rows"][0]
        kernel=row["kernel_context"]
        self.assertEqual((kernel["pid"],kernel["tid"]), (4113,1))
        self.assertEqual(kernel["count"],4)
        self.assertEqual([e["state"] for e in kernel["events"]],["THSEND","THREPLY","THREADY","THRUNNING"])
        self.assertEqual([e["line"] for e in kernel["events"]],[9,10,14,15])
        self.assertEqual(kernel["events"][0]["offset_us"],4)
        self.assertEqual(row["age_us"],6472)

    def test_capture_with_filtered_thread_events(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"filtered"
            path.write_text("\n".join(l for l in self.fixture.read_text().splitlines() if " THREAD " not in l))
            row=analyze(read_capture(path),5000)["rows"][0]
            self.assertEqual(row["kernel_context"]["count"],0)
            self.assertEqual(row["verdict"],"Stale")

    def test_duplicate_binding_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"duplicate"
            raw=self.fixture.read_text()
            path.write_text(raw+raw.splitlines()[5]+"\n")
            with self.assertRaises(TraceError): analyze(read_capture(path),5000)
