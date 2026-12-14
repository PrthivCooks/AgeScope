import json
from dataclasses import replace
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from host.analysis import analyze
from host.trace import read_capture, TraceError

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "examples/handshake.fixture.txt"


class TransactionTest(unittest.TestCase):
    def setUp(self):
        self.capture = read_capture(FIXTURE)

    def report(self, marks=None, budget=5000):
        capture = self.capture if marks is None else replace(self.capture, marks=marks)
        return analyze(capture, budget)

    def test_reuse_across_32bit_rollover_and_cores(self):
        report = self.report()
        self.assertEqual(report["summary"]["hidden"], 2)
        first, second = report["rows"]
        self.assertEqual(first["age_us"], 0x1990)
        self.assertEqual(first["rpc_us"], 0x220)
        self.assertEqual(first["sample"], second["sample"])
        self.assertEqual(first["evidence"]["receive"][0]["cpu"], 1)
        self.assertEqual(sum(first["phases_us"]), first["age_us"])
        self.assertLess(first["age_us"], second["age_us"])

    def test_boundary_inclusive_and_fractional_frequency(self):
        self.assertEqual(self.report(budget=0x1990)["rows"][0]["verdict"], "Fresh")
        c = replace(self.capture, frequency=2_400_001)
        r = analyze(c, 2726)["rows"][0]
        self.assertEqual(r["verdict"], "Stale" if 0x1990*1000000>2726*c.frequency else "Fresh")
        self.assertAlmostEqual(r["age_us"], 0x1990*1000000/c.frequency)

    def test_missing_sample_leaves_only_baseline(self):
        rep = self.report([m for m in self.capture.marks if m.stage != "sample"])
        self.assertEqual(rep["summary"]["unknown"], 2)
        self.assertEqual(rep["rows"][0]["rpc_verdict"], "Fresh")
        self.assertEqual(rep["gate"], "INCOMPLETE")

    def test_phase_loss_preserves_endpoint_measurement(self):
        rep = self.report([m for m in self.capture.marks if m.stage != "receive"])
        self.assertEqual(rep["rows"][0]["verdict"], "Stale")
        self.assertIsNone(rep["rows"][0]["phases_us"])
        self.assertEqual(rep["gate"], "INCOMPLETE")

    def test_use_loss_abstains(self):
        rep = self.report([m for m in self.capture.marks if m.stage != "use"])
        self.assertEqual(rep["summary"]["unknown"], 2)

    def test_fully_missing_requests_counted(self):
        rep = self.report([m for m in self.capture.marks if m.stage in ("plan","end")])
        self.assertEqual(rep["summary"]["requests"], 2)
        self.assertEqual(rep["summary"]["unknown"], 2)

    def test_conflicting_sample_rejected(self):
        rep = self.report([replace(m,sample=3) if m.stage=="use" else m for m in self.capture.marks])
        self.assertEqual(rep["summary"]["unknown"], 2)

    def test_duplicate_origin_ambiguous_for_all_consumers(self):
        marks = self.capture.marks + [self.capture.marks[1]]
        self.assertEqual(self.report(marks)["summary"]["unknown"], 2)

    def test_reversed_phase_times(self):
        marks = [replace(m,tick=m.tick-1500) if m.stage=="reply" else m for m in self.capture.marks]
        self.assertEqual(self.report(marks)["summary"]["unknown"], 2)

    def test_shuffled_emission_file_order_keeps_temporal_join(self):
        self.assertEqual(self.report(self.capture.marks[::-1])["rows"], self.report()["rows"])

    def test_distinct_stream_id_namespaces(self):
        marks = self.capture.marks + [replace(m,stream=2,tick=m.tick+5) for m in self.capture.marks]
        rep = self.report(marks)
        self.assertEqual(rep["summary"]["hidden"], 4)
        self.assertEqual(len({(r["stream"],r["request"]) for r in rep["rows"]}),4)

    def test_plan_conflicts_and_bounds(self):
        base=self.capture.marks
        invalid=[base[1:], base+[base[0]], base+[base[-1]], base[:-1]+[replace(base[-1],number=4)],
                 [replace(m,number=3) if m.stage=="reply" else m for m in base],
                 [replace(m,tick=0) if m.stage=="use" else m for m in base]]
        for marks in invalid:
            with self.subTest(marks=marks), self.assertRaises(TraceError):
                self.report(marks)
        self.assertEqual(self.report(base[:-1])["gate"],"INCOMPLETE")

    def test_invalid_budget(self):
        for b in (0,-1,10**12+1):
            with self.assertRaises(TraceError): self.report(budget=b)


class ParserAndCliTest(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp=Path(temp.name)
        self.path=self.tmp / "input.txt"
        self.text=FIXTURE.read_text()

    def run_cli(self,*args):
        return subprocess.run([sys.executable,"-m","host",self.path,"--budget-us","5000",*args],
                              cwd=ROOT,capture_output=True,text=True,timeout=10)

    def test_bad_inputs(self):
        variants = [
            self.text.replace("8.0.0","7.1"), self.text.replace("QNX\n","Linux\n"),
            self.text.replace("1000000\n","0\n"), self.text.replace("1000000\n","wat\n"),
            self.text.replace("a:0x00000000","t:0x"),
            self.text.replace("AGE1 plan 1 2","AGE1 plan 1 200000"),
            self.text.replace("AGE1 use","AGE1 burn"),
            self.text.replace("AGE1 use 1 1 1","AGE1 use 1 abc 1"),
            self.text.replace("AGE1 use 1 1 1","AGE1 use 1 1"),
            self.text.replace('0x00000001000018a0','0x000000000000ffff00'),
            "TRACE_SYSNAME:: QNX\n", self.text+"TRACE_CYCLES_PER_SEC:: 7\n"
        ]
        for i,s in enumerate(variants):
            self.path.write_text(s)
            with self.subTest(i=i), self.assertRaises(TraceError): read_capture(self.path)

    def test_unrelated_kernel_events_ignored_and_hash_retained(self):
        self.path.write_text(self.text+'a:0x00000001000018a0 CPU:01 THREAD :THRUNNING pid:17 tid:1\n')
        c=read_capture(self.path)
        self.assertEqual(len(c.marks),len(read_capture(FIXTURE).marks))
        self.assertNotEqual(c.digest,read_capture(FIXTURE).digest)

    def test_source_provenance_and_hex_code(self):
        self.path.write_text(self.text.split("\n",1)[1].replace("EVENT:731","EVENT:0x2db"))
        self.assertEqual(read_capture(self.path).source,"QNX trace export (header-reported)")

    def test_cli_exit_and_atomic_exports(self):
        self.path.write_text(self.text)
        dest=self.tmp/"decisions.json"
        html=self.tmp/"offline.html"
        p=self.run_cli("--gate","--json",dest,"--html",html,"--explain","1/1")
        self.assertEqual(p.returncode,1,p.stderr)
        self.assertIn("source line",p.stdout)
        self.assertIn("Synthetic",p.stdout)
        self.assertIn("Synthetic QNX-format fixture",html.read_text())
        self.assertEqual(json.loads(dest.read_text())["summary"]["hidden"],2)
        self.assertEqual(self.run_cli("--budget-us","100000","--gate").returncode,0)
        self.path.write_text("\n".join(self.text.splitlines()[:-1]))
        self.assertEqual(self.run_cli("--gate").returncode,3)
        self.assertEqual(self.run_cli("--explain","1/99").returncode,2)
        self.assertEqual(self.run_cli("--json",self.path).returncode,2)
        original=dest.read_bytes()
        self.path.write_text("broken")
        self.assertEqual(self.run_cli("--json",dest).returncode,2)
        self.assertEqual(dest.read_bytes(),original)

    def test_real_host_workload(self):
        oracle=self.tmp/"oracle.csv"
        with self.path.open("w") as out:
            p=subprocess.run([ROOT/"build/age-workload","12","11","7000",oracle],stdout=out,timeout=10)
        self.assertEqual(p.returncode,0)
        report=analyze(read_capture(self.path),5000)
        self.assertEqual(report["source"],"Measured Linux workload")
        self.assertEqual(report["summary"]["incomplete"],0)
        self.assertEqual(len(report["rows"]),12)
        self.assertEqual(len(oracle.read_text().splitlines()),13)

    def test_workload_argument_and_output_errors(self):
        for args in ([],["0","1","1",self.tmp/"x"],["1","3","1",self.tmp]):
            p=subprocess.run([ROOT/"build/age-workload",*args],capture_output=True,timeout=5)
            self.assertNotEqual(p.returncode,0)
