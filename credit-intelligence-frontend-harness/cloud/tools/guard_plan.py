#!/usr/bin/env python3
"""Guard an isolated frontend Terraform plan JSON before review/apply; no cloud calls."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

# Restrict to managed objects in this module. Never use this for backend config.
ALLOWED = {
    "aws_s3_bucket", "aws_s3_bucket_public_access_block", "aws_s3_bucket_ownership_controls",
    "aws_s3_bucket_versioning", "aws_s3_bucket_server_side_encryption_configuration", "aws_s3_bucket_policy",
    "aws_cloudfront_origin_access_control", "aws_cloudfront_function", "aws_cloudfront_cache_policy",
    "aws_cloudfront_response_headers_policy", "aws_cloudfront_distribution",
    "aws_iam_role", "aws_iam_role_policy"
}

def review(plan, prefix="module.frontend.", expected_bucket=None):
    if not isinstance(plan.get("format_version"), str) or not plan["format_version"].startswith("1.") or not isinstance(plan.get("resource_changes"), list):
        raise ValueError("Expected Terraform plan JSON from terraform show -json.")
    if not isinstance(prefix, str) or not prefix.startswith("module.") or not prefix.endswith("."):
        raise ValueError("Provide an explicit frontend module address prefix.")
    if plan.get("errored") or plan.get("applyable") is False and any(
        c.get("change", {}).get("actions") not in (["no-op"], ["read"]) for c in plan.get("resource_changes", [])
    ):
        raise ValueError("Plan errored/non-applyable.")
    changes = []
    for res in plan.get("resource_changes", []):
        act = res.get("change", {}).get("actions", [])
        if act in (["no-op"], ["read"]):
            continue
        addr, typ = res.get("address", ""), res.get("type", "")
        if act not in (["create"], ["update"]):
            raise ValueError("Deletion, replacement or other unsupported action blocked: " + addr)
        if res.get("mode") != "managed" or typ not in ALLOWED or not addr.startswith(prefix):
            raise ValueError("Change outside isolated frontend module: " + addr)
        after = res["change"].get("after") or {}
        before = res["change"].get("before") or {}
        if typ == "aws_s3_bucket":
            if not expected_bucket or after.get("bucket") != expected_bucket or (before and before.get("bucket") != expected_bucket):
                raise ValueError("Bucket does not match authorized dedicated frontend bucket.")
            if after.get("force_destroy") is not False:
                raise ValueError("force_destroy must be false.")
        if typ == "aws_s3_bucket_public_access_block":
            if not all(after.get(k) is True for k in ("block_public_acls", "block_public_policy", "ignore_public_acls", "restrict_public_buckets")):
                raise ValueError("Public access block cannot be weakened.")
        if typ == "aws_s3_bucket_versioning":
            if (after.get("versioning_configuration") or [{}])[0].get("status") != "Enabled":
                raise ValueError("Frontend bucket must be versioned.")
        if typ == "aws_cloudfront_distribution" and after.get("enabled") is not True:
            raise ValueError("Distribution disabled.")
        changes.append({"address": addr, "actions": act})
    if expected_bucket is None:
        raise ValueError("Explicit authorized frontend bucket required.")
    return changes

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan_json", type=Path)
    p.add_argument("--module-prefix", default="module.frontend.")
    p.add_argument("--bucket", required=True)
    a = p.parse_args()
    try:
        raw = a.plan_json.read_bytes()
        changes = review(json.loads(raw), a.module_prefix, a.bucket)
        # Never display resource attributes, plan state, or credentials.
        print(json.dumps({"status": "SCOPE_CHECK_PASSED", "plan_json_sha256": hashlib.sha256(raw).hexdigest(), "changes": changes,
                          "note": "Scope check only: inspect policies/costs and authorize exact saved binary plan before apply."}, indent=2))
    except (ValueError, OSError, KeyError, TypeError) as e:
        print("BLOCKED: " + (str(e) if isinstance(e, ValueError) else type(e).__name__), file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
