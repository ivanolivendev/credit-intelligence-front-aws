#!/usr/bin/env python3
"""Read-only CORS probe for exact configured origins. No login, CPF, PDF, token or signed URL."""
import argparse
import json
from pathlib import Path
import re
import sys
from urllib import request, error
from release import NoRedirect, ReleaseError, require

URL = re.compile(r"^https://[A-Za-z0-9.-]+(?::[0-9]+)?$")
def origin(x):
    require(isinstance(x,str) and URL.fullmatch(x), "HTTPS origin only, no path/query/credentials.")
    return x

def probe(url, site, method, headers):
    req=request.Request(url,method="OPTIONS",headers={"Origin":site,
        "Access-Control-Request-Method":method,
        "Access-Control-Request-Headers":", ".join(headers)})
    try:
        with request.build_opener(NoRedirect).open(req,timeout=20) as r:
            status=r.status; h=dict((k.lower(),v) for k,v in r.headers.items())
    except error.HTTPError as e:
        status=e.code; h=dict((k.lower(),v) for k,v in e.headers.items())
    except (OSError,error.URLError):
        raise ReleaseError("CORS probe network failure.")
    return status,h

def tokens(s):
    return {x.strip().lower() for x in s.split(",") if x.strip()}

def check_positive(status,h,site,method,headers):
    require(200<=status<300 and h.get("access-control-allow-origin")==site,
            "Expected successful preflight with exact origin.")
    require(method.lower() in tokens(h.get("access-control-allow-methods","")),
            "Requested method not allowed.")
    allowed=tokens(h.get("access-control-allow-headers",""))
    require(set(x.lower() for x in headers)<=allowed,"Required explicit CORS headers missing.")

def check_negative(status,h,foreign):
    require(h.get("access-control-allow-origin") not in (foreign,"*"),"Unexpected foreign CORS origin allowed.")
    require(not 300<=status<400,"Unexpected preflight redirect.")

def check(config, probe_fn=probe):
    site=origin(config["site_origin"])
    api=origin(config["api_origin"])
    upload=origin(config["upload_origin"])
    # The S3 endpoint must be an exact virtual-hosted-style endpoint; never use presigned URL.
    require(re.fullmatch(r"https://[a-z0-9.-]+\.s3(?:[.-][a-z0-9-]+)?\.amazonaws\.com",upload),
            "Verify actual upload bucket region/virtual-host origin; adapt for path style if needed.")
    foreign="https://credit-intelligence-disallowed.invalid"
    cases=[
        ("api-list",api+"/proposals","GET",["authorization","x-correlation-id"]),
        ("api-create",api+"/proposals/uploads","POST",["authorization","content-type","x-correlation-id"]),
        ("s3-upload",upload+"/__ci_preflight_probe_no_write__.pdf","PUT",["content-type"]),
    ]
    outcomes=[]
    for label,url,method,headers in cases:
        s,h=probe_fn(url,site,method,headers)
        check_positive(s,h,site,method,headers)
        s2,h2=probe_fn(url,foreign,method,headers)
        check_negative(s2,h2,foreign)
        outcomes.append({"case":label,"positive_http":s,"negative_http":s2,"status":"PASS"})
    return outcomes

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",required=True,type=Path)
    p.add_argument("--authorized-read",action="store_true")
    a=p.parse_args()
    try:
        require(a.authorized_read,"Read-only real network probe requires authorized environment.")
        config=json.loads(a.config.read_text(encoding="utf-8"))
        print(json.dumps({"mode":"real-preflight-only","checks":check(config),
              "note":"CORS OPTIONS success does not prove PKCE, authenticated requests or actual upload."},indent=2))
    except (ReleaseError,OSError,ValueError,KeyError,TypeError) as e:
        print("BLOCKED: "+(str(e) if isinstance(e,ReleaseError) else type(e).__name__),file=sys.stderr)
        return 1
    return 0

if __name__=="__main__": sys.exit(main())
