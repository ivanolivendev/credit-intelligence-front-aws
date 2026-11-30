#!/usr/bin/env python3
"""Self-tests of harness mechanics, not tests of the target frontend."""
import contextlib
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from harness import (Harness, HarnessError, HERE, GATES, TASKS, REPORTS,
                     OPERATIONS, SCENARIOS, ops, read_json, derive_browser, write_json)

class TestHarness(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.package = self.root / "credit-intelligence-frontend-harness"
        shutil.copytree(HERE / "reference", self.package / "reference")
        self.h = Harness(self.package)
        self.buf = io.StringIO()
        cm = contextlib.redirect_stdout(self.buf)
        cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)
        self.code = self.root / "app.ts"
        self.code.write_text("export const value = 1;\n")
        self.h.init()

    def config(self, failing=None, timed_out=None):
        commands = {}
        for index, gate in enumerate(GATES):
            if gate == failing:
                cmd = "raise SystemExit(2)"
            elif gate == timed_out:
                cmd = "import time; time.sleep(3)"
            else:
                cmd = f"raise SystemExit({index}-{index})"
            commands[gate] = {"argv": [sys.executable, "-c", cmd],
                              "cwd": ".", "timeout_seconds": 1 if gate == timed_out else 15}
        write_json(self.h.config_file, {"evidence_dir": "docs/frontend-quality", "gates": commands})

    def checkpoints(self):
        for task in TASKS:
            self.h.checkpoint(task, "passed", "self-test synthetic evidence only")

    def reports(self):
        folder = self.root / "docs/frontend-quality"
        folder.mkdir(parents=True, exist_ok=True)
        for name in REPORTS:
            (folder / name).write_text("self-test fixture only\n")
        write_json(folder / "matrix.json", {t: {"status": "passed", "mode": "offline",
                   "paths": ["app.ts"], "evidence": "isolated self-test fixture"}
                   for t in SCENARIOS})

    def ready(self):
        self.config()
        self.checkpoints()
        self.reports()
        self.h.run_gates()

    def test_01_browser_contract(self):
        self.assertEqual(ops(self.h.verify()), OPERATIONS)
        self.assertNotIn(("post", "/proposals"), ops(self.h.verify()))
        self.assertIn(("get", "/proposals"), ops(self.h.verify()))

    def test_02_reference_tampering(self):
        p = self.package / "reference/contracts/openapi.json"
        p.write_text(p.read_text() + " ")
        with self.assertRaisesRegex(HarnessError, "alterada"):
            self.h.verify()

    def test_03_unknown_endpoint(self):
        spec = read_json(self.package / "reference/contracts/openapi.json")
        spec["paths"]["/invented"] = {"get": {}}
        with self.assertRaisesRegex(HarnessError, "mudou"):
            derive_browser(spec)

    def test_04_init_preserves_checkpoints(self):
        self.h.checkpoint("J00", "passed", "fixture")
        self.h.init()
        self.assertEqual(self.h.state()["J00"]["status"], "passed")

    def test_05_sequence(self):
        with self.assertRaisesRegex(HarnessError, "Dependências"):
            self.h.checkpoint("J02", "passed", "fixture")

    def test_06_reopen_invalidates_later(self):
        self.checkpoints()
        self.h.checkpoint("J05", "blocked", "fixture")
        self.assertEqual(self.h.state()["J04"]["status"], "passed")
        self.assertEqual(self.h.state()["J06"]["status"], "pending")

    def test_07_no_empty_note(self):
        with self.assertRaisesRegex(HarnessError, "nota"):
            self.h.checkpoint("J00", "passed", "")

    def test_08_missing_gates(self):
        with self.assertRaisesRegex(HarnessError, "9 gates"):
            self.h.run_gates()

    def test_09_nonzero_gate(self):
        self.config(failing="unit")
        with self.assertRaisesRegex(HarnessError, "não aprovados"):
            self.h.run_gates()
        r = read_json(self.h.results)
        self.assertEqual(r["gates"]["unit"]["exit_code"], 2)
        self.assertEqual(r["gates"]["e2e"]["status"], "passed")

    def test_10_timeout(self):
        self.config(timed_out="e2e")
        with self.assertRaises(HarnessError):
            self.h.run_gates()
        self.assertEqual(read_json(self.h.results)["gates"]["e2e"]["reason"], "timeout")

    def test_11_mechanical_acceptance(self):
        self.ready()
        self.h.accept()
        self.assertFalse(read_json(self.h.acceptance)["aws_integration_proven"])

    def test_12_stale_code_rejected(self):
        self.ready()
        self.h.accept()
        self.code.write_text("export const value = 2;\n")
        with self.assertRaisesRegex(HarnessError, "fingerprint"):
            self.h.accept()
        self.assertFalse(self.h.acceptance.exists())

    def test_13_changed_config(self):
        self.ready()
        cfg = read_json(self.h.config_file)
        cfg["gates"]["build"]["timeout_seconds"] += 1
        write_json(self.h.config_file, cfg)
        with self.assertRaisesRegex(HarnessError, "configuração"):
            self.h.accept()

    def test_14_missing_report(self):
        self.ready()
        (self.root / "docs/frontend-quality/qa.md").unlink()
        with self.assertRaisesRegex(HarnessError, "qa.md"):
            self.h.accept()

    def test_15_unfinished_checkpoint(self):
        self.ready()
        self.h.checkpoint("J09", "pending", "")
        with self.assertRaisesRegex(HarnessError, "J09"):
            self.h.accept()

    def test_16_path_escape_rejected(self):
        self.config()
        cfg = read_json(self.h.config_file)
        cfg["gates"]["unit"]["cwd"] = ".."
        write_json(self.h.config_file, cfg)
        with self.assertRaisesRegex(HarnessError, "fora"):
            self.h.run_gates()

    def test_17_code_changed_during_gates(self):
        self.config()
        cfg = read_json(self.h.config_file)
        cfg["gates"]["build"]["argv"] = [sys.executable, "-c",
            "from pathlib import Path; Path('app.ts').write_text('changed')"]
        write_json(self.h.config_file, cfg)
        with self.assertRaisesRegex(HarnessError, "alterado durante"):
            self.h.run_gates()

    def test_18_evidence_not_code_fingerprint(self):
        self.ready()
        (self.root / "docs/frontend-quality/qa.md").write_text("updated evidence")
        self.h.accept()

    def test_19_matrix_unproven_rejected(self):
        self.ready()
        matrix = self.root / "docs/frontend-quality/matrix.json"
        r = read_json(matrix)
        r["T24"]["status"] = "blocked"
        write_json(matrix, r)
        with self.assertRaisesRegex(HarnessError, "T24"):
            self.h.accept()

    def test_20_matrix_missing_test_path(self):
        self.ready()
        matrix = self.root / "docs/frontend-quality/matrix.json"
        r = read_json(matrix)
        r["T01"]["paths"] = ["missing.test.ts"]
        write_json(matrix, r)
        with self.assertRaisesRegex(HarnessError, "T01"):
            self.h.accept()

if __name__ == "__main__":
    unittest.main(verbosity=2)
