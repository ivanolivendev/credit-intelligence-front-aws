#!/usr/bin/env python3
"""Offline cloud mechanics tests; no actual AWS APIs are called."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from release import (ReleaseError, AWSFailure, manifest, publish, rollback,
                     INDEX, IMMUTABLE, NO_CACHE, release_key, sha, read_target, smoke)
from guard_plan import review
from unittest.mock import patch

R1 = "a"*40
R2 = "b"*40
R3 = "c"*40
TARGET = {"account_id":"123456789012","region":"us-east-2","bucket":"dedicated-frontend-test",
          "distribution_id":"E123456789EXAMPLE","origin":"https://dexample.cloudfront.net",
          "bucket_regional_domain":"dedicated-frontend-test.s3.us-east-2.amazonaws.com"}

class FakeAWS:
    def __init__(self):
        self.objects = {}
        self.events = []
        self.fail_invalidate = False
    def preflight(self):
        self.events.append("preflight")
    def get(self,key,allow_missing=False):
        if key not in self.objects:
            if allow_missing: return None
            raise AWSFailure("get-object","NoSuchKey")
        return self.objects[key]
    def put(self,key,data,content,cache,rid,*,etag=None,immutable=False):
        self.events.append(key)
        old = self.objects.get(key)
        if old:
            if immutable:
                if old[0] != data or old[1]["ContentType"] != content or old[1]["CacheControl"] != cache:
                    raise ReleaseError("Immutable key collision")
                return old[1]
            if etag != old[1]["ETag"]:
                raise AWSFailure("put-object","PreconditionFailed")
        elif etag:
            raise AWSFailure("put-object","PreconditionFailed")
        info = {"ETag":'"'+sha(data)+'"', "Metadata":{"release-id":rid},
                "CacheControl":cache,"ContentType":content}
        self.objects[key] = (data,info)
        return info
    def invalidate(self):
        self.events.append("invalidate")
        if self.fail_invalidate:
            self.fail_invalidate = False
            raise ReleaseError("simulated invalidation failure")

def no_smoke(t,m): pass

class TestRelease(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = Path(td.name)
        self.aws = FakeAWS()
    def build(self,rid,marker="demo"):
        p = self.root/rid
        p.mkdir(exist_ok=True)
        (p/"main.js").write_text("console.log("+json.dumps(marker)+")")
        (p/"styles.css").write_text("body {}")
        (p/"index.html").write_text(f'<html><head><base href="/"><link rel="stylesheet" href="/releases/{rid}/styles.css"></head><body><script type="module" src="/releases/{rid}/main.js"></script></body></html>')
        return p
    def active(self):
        return self.aws.objects[INDEX][1]["Metadata"]["release-id"]
    def test_01_plan(self):
        p=self.build(R1)
        m=manifest(p,R1)
        self.assertEqual(m["smoke_asset"],"main.js")
        self.assertEqual(len(m["files"]),3)
        self.assertFalse(self.aws.events)
    def test_02_unversioned_index(self):
        p=self.build(R1)
        f=p/"index.html"
        f.write_text(f.read_text().replace("/releases/"+R1+"/main.js","/main.js"))
        with self.assertRaisesRegex(ReleaseError,"release-prefixed"): manifest(p,R1)
    def test_03_wrong_base(self):
        p=self.build(R1); f=p/"index.html"; f.write_text(f.read_text().replace('href="/"','href="/app/"'))
        with self.assertRaisesRegex(ReleaseError,"base href"): manifest(p,R1)
    def test_04_inline_script(self):
        p=self.build(R1); f=p/"index.html"; f.write_text(f.read_text()+"<script>1+1</script>")
        with self.assertRaisesRegex(ReleaseError,"Inline"): manifest(p,R1)
    def test_05_map_rejected(self):
        p=self.build(R1); (p/"main.js.map").write_text("{}")
        with self.assertRaisesRegex(ReleaseError,"Forbidden"): manifest(p,R1)
    def test_06_secret_rejected(self):
        p=self.build(R1); (p/"sample.txt").write_text("-----BEGIN PRIVATE KEY-----")
        with self.assertRaisesRegex(ReleaseError,"Secret-like"): manifest(p,R1)
    def test_07_missing_asset(self):
        p=self.build(R1); (p/"styles.css").unlink()
        with self.assertRaisesRegex(ReleaseError,"missing asset"): manifest(p,R1)
    def test_08_service_worker_rejected(self):
        p=self.build(R1); (p/"ngsw-worker.js").write_text("test")
        with self.assertRaisesRegex(ReleaseError,"Service worker"): manifest(p,R1)
    def test_09_publish_uploads_assets_before_root(self):
        p=self.build(R1); publish(self.aws,TARGET,p,R1,no_smoke)
        self.assertEqual(self.active(),R1)
        self.assertLess(self.aws.events.index(release_key(R1,"main.js")),self.aws.events.index(INDEX))
        self.assertEqual(self.aws.objects[INDEX][1]["CacheControl"],NO_CACHE)
        self.assertEqual(self.aws.objects[release_key(R1,"main.js")][1]["CacheControl"],IMMUTABLE)
    def test_10_keeps_previous_release(self):
        publish(self.aws,TARGET,self.build(R1),R1,no_smoke)
        publish(self.aws,TARGET,self.build(R2),R2,no_smoke)
        self.assertEqual(self.active(),R2)
        self.assertIn(release_key(R1,"main.js"),self.aws.objects)
    def test_11_smoke_failure_rolls_back(self):
        publish(self.aws,TARGET,self.build(R1),R1,no_smoke)
        def flaky(t,m):
            if m["release_id"]==R2: raise ReleaseError("fake smoke failure")
        with self.assertRaisesRegex(ReleaseError,"previous release restored"):
            publish(self.aws,TARGET,self.build(R2),R2,flaky)
        self.assertEqual(self.active(),R1)
        self.assertIn(release_key(R2,"main.js"),self.aws.objects)
    def test_12_first_failure_is_reported_without_delete(self):
        with self.assertRaisesRegex(ReleaseError,"First release"):
            publish(self.aws,TARGET,self.build(R1),R1,lambda *_: (_ for _ in ()).throw(ReleaseError("fake")))
        self.assertEqual(self.active(),R1)
    def test_13_manual_rollback(self):
        publish(self.aws,TARGET,self.build(R1),R1,no_smoke)
        publish(self.aws,TARGET,self.build(R2),R2,no_smoke)
        rollback(self.aws,TARGET,R1,no_smoke)
        self.assertEqual(self.active(),R1)
    def test_14_collision_refused(self):
        publish(self.aws,TARGET,self.build(R1),R1,no_smoke)
        with self.assertRaisesRegex(ReleaseError,"collision"):
            publish(self.aws,TARGET,self.build(R1,"changed"),R1,no_smoke)
    def test_15_unmanaged_root_refused(self):
        self.aws.objects[INDEX]=(b"unmanaged",{"Metadata":{},"ETag":"old"})
        with self.assertRaises(ReleaseError): publish(self.aws,TARGET,self.build(R1),R1,no_smoke)
        self.assertEqual(self.aws.objects[INDEX][0],b"unmanaged")
    def test_16_rollback_integrity(self):
        publish(self.aws,TARGET,self.build(R1),R1,no_smoke)
        publish(self.aws,TARGET,self.build(R2),R2,no_smoke)
        k=release_key(R1,"main.js")
        self.aws.objects[k]=(b"corrupt",self.aws.objects[k][1])
        with self.assertRaisesRegex(ReleaseError,"integrity"): rollback(self.aws,TARGET,R1,no_smoke)
        self.assertEqual(self.active(),R2)
    def test_17_target_refuses_other_host(self):
        p=self.root/"target.json"; p.write_text(json.dumps({**TARGET,"origin":"https://example.org"}))
        with self.assertRaises(ReleaseError): read_target(p)
    def test_18_invalidation_failure_rolls_back(self):
        publish(self.aws,TARGET,self.build(R1),R1,no_smoke)
        self.aws.fail_invalidate=True
        with self.assertRaisesRegex(ReleaseError,"previous release restored"):
            publish(self.aws,TARGET,self.build(R2),R2,no_smoke)
        self.assertEqual(self.active(),R1)
    def test_19_public_smoke(self):
        p=self.build(R1); m=manifest(p,R1)
        def response(url):
            if url.endswith("__ci_missing_asset__.js") or url.startswith("https://"+TARGET["bucket_regional_domain"]):
                return 403,{},b""
            if "/releases/" in url:
                return 200,{"content-type":"application/javascript","cache-control":IMMUTABLE},(p/"main.js").read_bytes()
            return 200,{"content-type":"text/html","cache-control":NO_CACHE,
                        "strict-transport-security":"max-age=1","content-security-policy":"default-src 'none'",
                        "referrer-policy":"no-referrer","x-content-type-options":"nosniff"},(p/"index.html").read_bytes()
        with patch("release.fetch",side_effect=response): smoke(TARGET,m)
    def test_20_smoke_rejects_stale(self):
        m=manifest(self.build(R1),R1)
        with patch("release.fetch",return_value=(200,{},b"old")):
            with self.assertRaisesRegex(ReleaseError,"expected active release"): smoke(TARGET,m)

class TestPlanGuard(unittest.TestCase):
    def res(self,typ="aws_s3_bucket",address=None,actions=None,after=None):
        return {"mode":"managed","type":typ,"address":address or "module.frontend."+typ+".site",
                "change":{"actions":actions or ["create"],"after":after or
                          {"bucket":TARGET["bucket"],"force_destroy":False},"before":None}}
    def plan(self,*r): return {"format_version":"1.2","terraform_version":"1.10.0","resource_changes":list(r)}
    def test_21_valid_plan(self):
        self.assertEqual(len(review(self.plan(self.res()),expected_bucket=TARGET["bucket"])),1)
    def test_22_backend_change(self):
        with self.assertRaisesRegex(ValueError,"outside"):
            review(self.plan(self.res(typ="aws_cognito_user_pool_client")),expected_bucket=TARGET["bucket"])
    def test_23_replacement(self):
        with self.assertRaisesRegex(ValueError,"replacement"):
            review(self.plan(self.res(actions=["delete","create"])),expected_bucket=TARGET["bucket"])
    def test_24_wrong_prefix(self):
        with self.assertRaisesRegex(ValueError,"outside"):
            review(self.plan(self.res(address="module.backend.aws_s3_bucket.site")),expected_bucket=TARGET["bucket"])
    def test_25_wrong_bucket(self):
        with self.assertRaisesRegex(ValueError,"Bucket"):
            review(self.plan(self.res(after={"bucket":"wrong","force_destroy":False})),expected_bucket=TARGET["bucket"])
    def test_26_public_block(self):
        with self.assertRaisesRegex(ValueError,"Public access"):
            review(self.plan(self.res(typ="aws_s3_bucket_public_access_block",after={"block_public_acls":False})),expected_bucket=TARGET["bucket"])
    def test_27_no_versioning(self):
        with self.assertRaisesRegex(ValueError,"versioned"):
            review(self.plan(self.res(typ="aws_s3_bucket_versioning",after={"versioning_configuration":[{"status":"Suspended"}]})),expected_bucket=TARGET["bucket"])
    def test_28_empty_invalid_plan(self):
        with self.assertRaises(ValueError): review({},expected_bucket=TARGET["bucket"])

if __name__=="__main__": unittest.main(verbosity=2)
