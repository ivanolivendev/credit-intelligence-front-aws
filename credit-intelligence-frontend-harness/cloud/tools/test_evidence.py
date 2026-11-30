#!/usr/bin/env python3
import tempfile
import unittest
from pathlib import Path
from cloud_status import matrix_status, IDS
from preflight_integration import check, ReleaseError
class TestEvidence(unittest.TestCase):
    def test_mock_cannot_pass_live_gate(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/"proof.md").write_text("synthetic test")
            matrix={i:{"status":"PASS","mode":"offline","paths":["proof.md"],"evidence":"fixture"} for i in IDS}
            with self.assertRaisesRegex(ValueError,"must be real"): matrix_status(p,matrix)
    def test_blocked_cloud_is_honest(self):
        matrix={i:{"status":"BLOCKED","mode":"offline","evidence":"fixture blocked"} for i in IDS}
        self.assertEqual(matrix_status(Path.cwd(),matrix)["C15"],"BLOCKED")
    def test_missing_evidence(self):
        matrix={i:{"status":"PASS","mode":"real" if int(i[1:])>=9 else "offline",
                "paths":["nonexistent.proof"],"evidence":"fixture"} for i in IDS}
        with self.assertRaisesRegex(ValueError,"Missing evidence"): matrix_status(Path.cwd(),matrix)
    def test_inconsistent_live_releases(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); (root/"proof.md").write_text("test fixture")
            matrix={i:{"status":"PASS","mode":"real" if int(i[1:])>=9 else "offline",
              "paths":["proof.md"],"evidence":"fixture", "release_id":"a"*40} for i in IDS}
            matrix["C14"]["release_id"]="b"*40
            with self.assertRaisesRegex(ValueError,"inconsistent"): matrix_status(root,matrix)
    def test_foreign_origin(self):
        config={"site_origin":"https://dtest.cloudfront.net","api_origin":"https://api.example.org",
                "upload_origin":"https://synthetic-bucket.s3.us-east-2.amazonaws.com"}
        def fake(url,site,method,headers):
            return 200,{"access-control-allow-origin":site,"access-control-allow-methods":method,
                        "access-control-allow-headers":", ".join(headers)}
        with self.assertRaisesRegex(ReleaseError,"foreign"): check(config,fake)
    def test_realistic_read_only_cases(self):
        config={"site_origin":"https://dtest.cloudfront.net","api_origin":"https://api.example.org",
                "upload_origin":"https://synthetic-bucket.s3.us-east-2.amazonaws.com"}
        def fake(url,site,method,headers):
            if site!=config["site_origin"]: return 403,{}
            return 204,{"access-control-allow-origin":site,"access-control-allow-methods":method,
                        "access-control-allow-headers":", ".join(headers)}
        self.assertEqual(len(check(config,fake)),3)
    def test_reject_presigned_url(self):
        config={"site_origin":"https://dtest.cloudfront.net","api_origin":"https://api.example.org",
                "upload_origin":"https://synthetic-bucket.s3.us-east-2.amazonaws.com/abc?fake=1"}
        with self.assertRaisesRegex(ReleaseError,"origin only"): check(config,lambda *a: None)
if __name__=="__main__": unittest.main(verbosity=2)
