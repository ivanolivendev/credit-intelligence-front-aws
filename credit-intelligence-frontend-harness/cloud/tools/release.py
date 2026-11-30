#!/usr/bin/env python3
"""Immutable static release tool. Plan works offline; publish/rollback require explicit authorization and AWS CLI v2."""
import argparse
import base64
import hashlib
from html.parser import HTMLParser
import json
import mimetypes
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
from urllib import request, error

SHA = re.compile(r"^[0-9a-f]{40}(?:[0-9a-f]{24})?$")
FILE = re.compile(r"^[A-Za-z0-9_.@-]+(?:/[A-Za-z0-9_.@-]+)*$")
BUCKET = re.compile(r"^[a-z0-9][a-z0-9-]{1,61}[a-z0-9]$")
CF_DOMAIN = re.compile(r"^https://[a-z0-9-]+\.cloudfront\.net$")
DIST = re.compile(r"^[A-Z0-9]{8,32}$")
REGION = re.compile(r"^[a-z]{2}(?:-[a-z0-9]+)+-\d+$")
MAX_FILE = 50 * 1024 * 1024
MAX_TOTAL = 250 * 1024 * 1024
SITE = "site/"
INDEX = SITE + "index.html"
IMMUTABLE = "public,max-age=31536000,immutable"
NO_CACHE = "no-store, max-age=0"
SMOKE_ROUTES = ["/", "/login", "/auth/callback", "/proposals"]
SAFE_SUFFIXES = {".html", ".js", ".mjs", ".css", ".json", ".svg", ".png", ".jpg", ".jpeg",
                 ".webp", ".avif", ".gif", ".ico", ".woff", ".woff2", ".ttf", ".otf", ".txt",
                 ".webmanifest", ".wasm", ".xml"}
SECRET_MARKERS = re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|(?:AKIA|ASIA)[A-Z0-9]{16}|eyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+")
class ReleaseError(Exception):
    pass
class AWSFailure(ReleaseError):
    def __init__(self, command, code):
        super().__init__(f"AWS {command} failed ({code}); inspect sanitized diagnostic.")
        self.code = code

def require(ok, msg):
    if not ok:
        raise ReleaseError(msg)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def content_type(name):
    ext = Path(name).suffix.lower()
    return {".js":"application/javascript", ".mjs":"application/javascript", ".json":"application/json",
            ".webmanifest":"application/manifest+json", ".wasm":"application/wasm",
            ".woff2":"font/woff2", ".woff":"font/woff", ".html":"text/html; charset=utf-8"}.get(ext,
            mimetypes.guess_type(name)[0] or "application/octet-stream")

def valid_release_id(value):
    require(isinstance(value, str) and SHA.fullmatch(value), "Use exact lowercase Git commit SHA as release ID.")
    return value

class IndexParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.base = []
        self.assets = []
        self.scripts = []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "base":
            self.base.append(a.get("href"))
        if tag == "script":
            src = a.get("src")
            if a.get("type") not in ("application/ld+json", "application/json"):
                require(src, "Inline executable script not allowed by CSP.")
                self.scripts.append(src)
            if src:
                self.assets.append(src)
        if tag == "link" and any(x in a.get("rel", "").lower().split() for x in
                                ("stylesheet", "modulepreload", "preload", "prefetch", "icon", "manifest", "apple-touch-icon")):
            self.assets.append(a.get("href"))
        if tag in ("img", "source", "audio", "video") and a.get("src"):
            self.assets.append(a["src"])
        require(not any(k.startswith("on") for k in a), "Inline event handlers not allowed by CSP.")

def validate_index(data, rid, files):
    parser = IndexParser()
    parser.feed(data.decode("utf-8"))
    require(parser.base == ["/"], "SPA build must have exactly base href=/ (navigation at root).")
    require(bool(parser.scripts), "Missing executable external script reference.")
    prefix = "/releases/" + rid + "/"
    for url in parser.assets:
        require(isinstance(url, str) and url.startswith(prefix), "Index asset must be release-prefixed; no external or unversioned assets.")
        path = url[len(prefix):]
        require(path in files, "Index references missing asset.")
    return parser.scripts[0][len(prefix):]

def manifest(build, rid):
    valid_release_id(rid)
    root = build.resolve()
    require(root.is_dir() and not build.is_symlink(), "Build directory required.")
    files = {}
    total = 0
    for path in sorted(root.rglob("*")):
        require(not path.is_symlink(), "Symlinks not allowed in deploy artifact.")
        if path.is_dir():
            continue
        rel = path.relative_to(root).as_posix()
        require(path.is_file() and FILE.fullmatch(rel) and not any(x.startswith(".") for x in rel.split("/")),
                "Unexpected artifact path.")
        require(path.suffix.lower() in SAFE_SUFFIXES and not rel.lower().endswith(".map"), "Forbidden artifact type (maps, PDFs, secrets, configs with unknown extension).")
        require(not any(x in rel.lower() for x in ("ngsw", "service-worker", "manifest.webmanifest")), "Service worker/PWA must not cache sensitive responses; disable for this profile.")
        size = path.stat().st_size
        total += size
        require(0 < size <= MAX_FILE and total <= MAX_TOTAL, "Artifact exceeds PoC size budget or contains empty file.")
        data = path.read_bytes()
        require(not SECRET_MARKERS.search(data), "Secret-like content detected in artifact; investigate without printing values.")
        files[rel] = {"sha256": sha(data), "bytes": size, "content_type": content_type(rel)}
    require("index.html" in files, "Missing index.html.")
    script = validate_index((root/"index.html").read_bytes(), rid, files)
    return {"schema": 1, "release_id": rid, "files": files, "total_bytes": total, "smoke_asset": script}

def read_target(path):
    x = json.loads(path.read_text(encoding="utf-8"))
    require(re.fullmatch(r"\d{12}", x.get("account_id", "")), "Invalid target account.")
    require(REGION.fullmatch(x.get("region", "")), "Invalid target region.")
    require(BUCKET.fullmatch(x.get("bucket", "")), "Invalid dedicated frontend bucket.")
    require(DIST.fullmatch(x.get("distribution_id", "")), "Invalid CloudFront distribution ID.")
    require(CF_DOMAIN.fullmatch(x.get("origin", "")), "Expected exact CloudFront HTTPS default origin.")
    expect = x["bucket"] + ".s3." + x["region"] + ".amazonaws.com"
    require(x.get("bucket_regional_domain") == expect, "Bucket regional endpoint does not match target.")
    return x

def load_manifest(data, rid):
    x = json.loads(data)
    require(x.get("schema") == 1 and x.get("release_id") == rid, "Manifest release mismatch.")
    files = x.get("files", {})
    require(isinstance(files, dict) and "index.html" in files and x.get("smoke_asset") in files, "Incomplete manifest.")
    for name, desc in files.items():
        require(FILE.fullmatch(name) and not any(p.startswith(".") for p in name.split("/")), "Unsafe manifest path.")
        require(re.fullmatch("[0-9a-f]{64}", desc.get("sha256", "")) and isinstance(desc.get("bytes"), int) and
                0 < desc["bytes"] <= MAX_FILE, "Invalid manifest entry.")
    require(sum(v["bytes"] for v in files.values()) <= MAX_TOTAL, "Manifest size exceeds budget.")
    return x

class AWS:
    def __init__(self, target):
        self.target = target
        self.bucket = target["bucket"]
        self.dist = target["distribution_id"]
        self.executable = shutil.which("aws")
        require(self.executable, "AWS CLI v2 not available.")
    def call(self, service, command, *args):
        env = dict(os.environ, AWS_PAGER="", AWS_CLI_AUTO_PROMPT="off", AWS_MAX_ATTEMPTS="2", AWS_RETRY_MODE="standard")
        argv = [self.executable, service, command, *args, "--region", self.target["region"],
                "--output", "json", "--no-cli-pager", "--cli-connect-timeout", "15", "--cli-read-timeout", "60"]
        try:
            r = subprocess.run(argv, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=180)
        except (OSError, subprocess.TimeoutExpired):
            raise AWSFailure(command, "timeout/launcher")
        if r.returncode:
            msg = r.stderr.decode(errors="replace")
            match = re.search(r"\(([A-Za-z0-9]+)\) when calling", msg)
            raise AWSFailure(command, match.group(1) if match else "nonzero")
        try:
            return json.loads(r.stdout) if r.stdout.strip() else {}
        except ValueError:
            raise AWSFailure(command, "unexpected response")
    def preflight(self):
        identity = self.call("sts", "get-caller-identity")
        require(identity.get("Account") == self.target["account_id"], "AWS account mismatch.")
        version = self.call("s3api", "get-bucket-versioning", "--bucket", self.bucket)
        require(version.get("Status") == "Enabled", "Versioning not enabled.")
        public = self.call("s3api", "get-public-access-block", "--bucket", self.bucket).get("PublicAccessBlockConfiguration", {})
        require(all(public.get(k) is True for k in ("BlockPublicAcls", "IgnorePublicAcls", "BlockPublicPolicy", "RestrictPublicBuckets")),
                "Bucket not fully private.")
        region = self.call("s3api", "get-bucket-location", "--bucket", self.bucket).get("LocationConstraint") or "us-east-1"
        require(region == self.target["region"], "Bucket region mismatch.")
        d = self.call("cloudfront", "get-distribution", "--id", self.dist)["Distribution"]
        require(d.get("Status") == "Deployed" and d.get("DomainName") == self.target["origin"].split("://", 1)[1],
                "Distribution not deployed or origin mismatch.")
        cfg = d["DistributionConfig"]
        origins = cfg["Origins"]["Items"]
        require(cfg.get("Enabled") is True and len(origins) == 1 and
                origins[0]["DomainName"] == self.target["bucket_regional_domain"] and
                origins[0].get("OriginPath") == "/site" and origins[0].get("OriginAccessControlId"),
                "Distribution not restricted to expected private frontend origin.")
    def get(self, key, allow_missing=False):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp)/"object"
            try:
                r = self.call("s3api", "get-object", "--bucket", self.bucket, "--key", key, str(p))
            except AWSFailure as e:
                if allow_missing and e.code in ("NoSuchKey", "404", "NotFound"):
                    return None
                raise
            return p.read_bytes(), r
    def put(self, key, data, content, cache, release, *, etag=None, immutable=False):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp)/"object"
            p.write_bytes(data)
            args = ["--bucket", self.bucket, "--key", key, "--body", str(p), "--content-type", content,
                    "--cache-control", cache, "--metadata", "release-id="+release+",sha256="+sha(data),
                    "--checksum-sha256", base64.b64encode(hashlib.sha256(data).digest()).decode()]
            args += ["--if-match", etag] if etag else ["--if-none-match", "*"]
            try:
                return self.call("s3api", "put-object", *args)
            except AWSFailure as e:
                if immutable and e.code in ("PreconditionFailed", "412"):
                    existing = self.get(key)
                    require(existing is not None and existing[0] == data, "Immutable key collision; select a new commit.")
                    require(existing[1].get("ContentType") == content and existing[1].get("CacheControl") == cache,
                            "Immutable object metadata mismatch.")
                    return existing[1]
                raise
    def invalidate(self):
        # One wildcard path for this small demo; cost/traffic approved before publish.
        out = self.call("cloudfront", "create-invalidation", "--distribution-id", self.dist, "--paths", "/*")
        iid = out["Invalidation"]["Id"]
        deadline = time.monotonic() + 600
        while time.monotonic() < deadline:
            state = self.call("cloudfront", "get-invalidation", "--distribution-id", self.dist, "--id", iid)
            if state["Invalidation"]["Status"] == "Completed":
                return
            time.sleep(10)
        raise ReleaseError("CloudFront invalidation deadline exceeded.")

def release_key(rid, name):
    return SITE + "releases/" + rid + "/" + name

def stored_manifest(aws, rid):
    valid_release_id(rid)
    data, _ = aws.get("manifests/"+rid+".json")
    return load_manifest(data, rid)

def stored_index(aws, m):
    data, _ = aws.get(release_key(m["release_id"], "index.html"))
    require(sha(data) == m["files"]["index.html"]["sha256"], "Stored index failed integrity.")
    validate_index(data, m["release_id"], m["files"])
    return data

def verify_release(aws, m):
    for name, info in m["files"].items():
        data, metadata = aws.get(release_key(m["release_id"], name))
        require(len(data) == info["bytes"] and sha(data) == info["sha256"], "Stored release failed integrity.")
        require(metadata.get("ContentType") == info["content_type"] and metadata.get("CacheControl") == IMMUTABLE,
                "Stored release cache/content-type mismatch.")

def snapshot_active(aws):
    old = aws.get(INDEX, allow_missing=True)
    if old is None:
        return None
    data, info = old
    rid = info.get("Metadata", {}).get("release-id")
    valid_release_id(rid)
    previous = stored_manifest(aws, rid)
    require(data == stored_index(aws, previous), "Active index does not match managed release; refusing overwrite.")
    require(info.get("ETag"), "Active index missing concurrency marker.")
    return {"manifest": previous, "data": data, "etag": info["ETag"]}

class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def fetch(url, max_bytes=MAX_FILE):
    opener = request.build_opener(NoRedirect)
    try:
        with opener.open(request.Request(url, headers={"Accept-Encoding":"identity", "Cache-Control":"no-cache"}), timeout=15) as r:
            data = r.read(max_bytes+1)
            require(len(data) <= max_bytes, "Smoke response exceeds size budget.")
            return r.status, dict((k.lower(), v) for k,v in r.headers.items()), data
    except error.HTTPError as e:
        return e.code, {}, b""
    except (OSError, error.URLError):
        raise ReleaseError("Public smoke network/HTTPS failure.")

def smoke(target, m):
    for route in SMOKE_ROUTES:
        status, headers, data = fetch(target["origin"] + route)
        require(status == 200 and sha(data) == m["files"]["index.html"]["sha256"],
                "Public smoke did not return expected active release.")
        require("text/html" in headers.get("content-type", "").lower() and "no-store" in headers.get("cache-control", "").lower(),
                "Index media/cache policy invalid.")
        require(headers.get("strict-transport-security") and headers.get("content-security-policy") and
                headers.get("referrer-policy") == "no-referrer" and headers.get("x-content-type-options") == "nosniff",
                "Security headers invalid/missing.")
    url = target["origin"] + "/releases/" + m["release_id"] + "/" + m["smoke_asset"]
    s,h,data = fetch(url)
    require(s == 200 and sha(data) == m["files"][m["smoke_asset"]]["sha256"] and
            "immutable" in h.get("cache-control","").lower() and "javascript" in h.get("content-type","").lower(),
            "Versioned asset smoke failed.")
    s,_,_ = fetch(target["origin"]+"/releases/"+m["release_id"]+"/__ci_missing_asset__.js")
    require(s in (403,404), "Missing asset incorrectly masks error.")
    s,_,_ = fetch("https://"+target["bucket_regional_domain"]+"/site/index.html")
    require(s in (403,404), "S3 object not demonstrably private.")
    print("Public static smoke passed. OAuth/CORS/business integration not proven.")

def switch(aws, m, index, old):
    return aws.put(INDEX, index, content_type("index.html"), NO_CACHE, m["release_id"],
                   etag=old["etag"] if old else None)

def activate(aws, target, m, index, old, smoke_fn=smoke):
    # Root index is the only mutable pointer. No asset deletion.
    result = switch(aws, m, index, old)
    try:
        aws.invalidate()
        smoke_fn(target, m)
    except (ReleaseError, AWSFailure) as exc:
        if not old:
            raise ReleaseError("First release smoke failed; no previous managed release available. No deletion performed.") from exc
        require(result.get("ETag"), "Activation failed; cannot safely roll back without concurrency marker.")
        aws.put(INDEX, old["data"], content_type("index.html"), NO_CACHE,
                old["manifest"]["release_id"], etag=result["ETag"])
        aws.invalidate()
        smoke_fn(target, old["manifest"])
        raise ReleaseError("Release failed; previous release restored and public smoke passed.") from exc

def publish(aws, target, build, rid, smoke_fn=smoke):
    m = manifest(build, rid)
    aws.preflight()
    old = snapshot_active(aws)
    for name, info in m["files"].items():
        data = (build/name).read_bytes()
        require(sha(data) == info["sha256"], "Artifact changed during publishing.")
        aws.put(release_key(rid,name), data, info["content_type"], IMMUTABLE, rid, immutable=True)
    packed = json.dumps(m, sort_keys=True, separators=(",",":")).encode()
    aws.put("manifests/"+rid+".json", packed, "application/json", NO_CACHE, rid, immutable=True)
    verify_release(aws, m)
    activate(aws, target, m, stored_index(aws, m), old, smoke_fn)
    return m

def rollback(aws, target, rid, smoke_fn=smoke):
    aws.preflight()
    old = snapshot_active(aws)
    require(old is not None, "No active managed release.")
    m = stored_manifest(aws, rid)
    verify_release(aws, m)
    activate(aws, target, m, stored_index(aws,m), old, smoke_fn)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    s = p.add_subparsers(dest="command", required=True)
    for name in ("plan","publish","rollback","smoke"):
        sub = s.add_parser(name)
        sub.add_argument("--release-id", required=True)
        if name in ("plan","publish"):
            sub.add_argument("--build-dir", required=True, type=Path)
        if name != "plan":
            sub.add_argument("--target", required=True, type=Path)
        if name in ("publish","rollback"):
            sub.add_argument("--authorized", action="store_true", help="Only after explicit scope/account/cost authorization.")
    a = p.parse_args()
    try:
        rid = valid_release_id(a.release_id)
        if a.command == "plan":
            m = manifest(a.build_dir, rid)
            print(json.dumps({"status":"OFFLINE_PLAN", "release_id":rid,"files":len(m["files"]),
                              "total_bytes":m["total_bytes"],"index_sha256":m["files"]["index.html"]["sha256"]}, indent=2))
            return 0
        target = read_target(a.target)
        if a.command in ("publish","rollback"):
            require(a.authorized, "Cloud mutation requires explicit authorization; no AWS call made.")
        aws = AWS(target)
        if a.command == "publish":
            publish(aws, target, a.build_dir, rid)
        elif a.command == "rollback":
            rollback(aws, target, rid)
        else:
            aws.preflight()
            smoke(target,stored_manifest(aws,rid))
        print(a.command+" completed for "+rid)
        return 0
    except (ReleaseError, OSError, ValueError, TypeError, KeyError):
        e = sys.exc_info()[1]
        print("FAILED: " + (str(e) if isinstance(e, ReleaseError) else type(e).__name__), file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
