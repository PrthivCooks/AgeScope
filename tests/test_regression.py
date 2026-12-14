import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from xml.etree import ElementTree as ET

from host.analysis import analyze
from host.inspect_qnx import inspect
from host.regress import compare, junit, limits
from host.trace import QNX_EVENT, THREAD_EVENT, TraceError, read_capture


class UpgradeTests(unittest.TestCase):
    def setUp(self):
        self.base=read_capture(Path("examples/client-states.fixture.txt"))
        self.budget=json.loads(Path("examples/contract.json").read_text())

    def test_published_qnx_capture(self):
        r=inspect(Path("examples/kevlint/target-excerpt.txt"))
        self.assertEqual((r["release"],r["thread_records"],r["distinct_threads"]),("8.0.0",25,13))
        self.assertEqual(r["states"]["THSEND_NOTIFY"],1)
        with self.assertRaisesRegex(TraceError,"no AgeScope"):
            read_capture("examples/kevlint/target-excerpt.txt")

    def test_official_example_lexemes(self):
        # Minimal factual records from SDP 8.0 Utilities Reference and SAT tutorial.
        thread=THREAD_EVENT.match("t:0x1310f052 CPU:00 THREAD  :THRUNNING     pid:1 tid:1")
        self.assertEqual(thread.groups(),("1310f052","00","THRUNNING","1","1"))
        user=QNX_EVENT.fullmatch('t:0x25499451 CPU:00 USREVENT:EVENT:555 STR:"Hello world"')
        self.assertEqual(user.groups(),("25499451","00","555","Hello world"))

    def test_user_string_with_wide_data_words(self):
        raw=Path("examples/client-states.fixture.txt").read_text()
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"wide"
            path.write_text(raw.replace('STR:"AGE1 send 1 1 1"', 'STR:"AGE1 send 1 1 1", d0:0x31454741 d1:0x6e657320'))
            self.assertEqual(analyze(read_capture(path),5000)["summary"]["hidden"],1)

    def test_ci_outcomes(self):
        for path,expected in [("ci-candidate.trace","PASS"),("ci-regression.trace","FAIL")]:
            r=compare(self.base,read_capture(Path("examples")/path),self.budget)
            self.assertEqual(r["verdict"],expected)
            self.assertEqual(ET.fromstring(junit(r)).get("failures"),str(int(expected=="FAIL")))
        c=replace(self.base,frequency=self.base.frequency+1)
        r=compare(self.base,c,self.budget)
        self.assertEqual(r["verdict"],"UNKNOWN")
        self.assertEqual(ET.fromstring(junit(r)).get("errors"),"1")

    def test_stream_budget_and_reordering(self):
        double=replace(self.base,marks=self.base.marks+[replace(m,stream=2) for m in self.base.marks])
        r=analyze(double,9999,{1:2000,2:20000})
        self.assertEqual([v["verdict"] for v in r["rows"]],["Stale","Fresh"])
        path=Path("results/concurrency/load-0-run-0-reordered.trace")
        self.assertTrue(all(r["file_order_differs"] for r in analyze(read_capture(path),1000)["rows"]))

    def test_optional_phase_accounting(self):
        c=read_capture("results/concurrency/load-0-run-0-clean.trace")
        for r in analyze(c,1000)["rows"]:
            self.assertAlmostEqual(sum(r["intervals_us"].values()),r["age_us"])
            self.assertEqual(r["rpc_us"],r["intervals_us"]["IPC call"])

    def test_bad_contract_and_mixed_domain(self):
        for b in (0,True,"5"):
            with self.assertRaises(ValueError): limits({"streams":{"1":b},"max_increase_us":2})
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"mixed"
            p.write_text(Path("results/seed-11.trace").read_text()+"TRACE_SYSNAME:: QNX\n")
            with self.assertRaises(TraceError): read_capture(p)
