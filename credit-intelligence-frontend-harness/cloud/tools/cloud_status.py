#!/usr/bin/env python3
"""Mechanical evidence status; not proof of live AWS deployment."""
import argparse
import json
from pathlib import Path
import sys
P=Path(__file__).resolve().parents[2]
ROOT=P.parent
sys.path.insert(0,str(P/"tools"))
from harness import Harness, HarnessError
from release import SHA
IDS=[f"C{i:02d}" for i in range(1,17)]
def matrix_status(root, matrix):
    if not isinstance(matrix,dict) or set(matrix)!=set(IDS):
        raise ValueError("Matrix requires exactly C01–C16.")
    out={}
    releases=set()
    for i in IDS:
        rec=matrix[i]
        st,mode=rec.get("status"),rec.get("mode")
        if st not in ("PASS","FAIL","BLOCKED","NOT_RUN") or mode not in ("real","mock","offline") or not isinstance(rec.get("evidence"),str) or not rec["evidence"].strip():
            raise ValueError("Invalid evidence record: "+i)
        if st=="PASS":
            if int(i[1:])>=9 and mode!="real":
                raise ValueError("Cloud evidence must be real: "+i)
            if int(i[1:])>=12:
                release=rec.get("release_id")
                if not isinstance(release,str) or not SHA.fullmatch(release):
                    raise ValueError("Exact verified release SHA required: "+i)
                releases.add(release)
            paths=rec.get("paths")
            if not isinstance(paths,list) or not paths:
                raise ValueError("Evidence paths missing: "+i)
            for path in paths:
                if not isinstance(path,str):
                    raise ValueError("Invalid evidence path: "+i)
                f=(root/path).resolve()
                if not f.is_relative_to(root.resolve()) or not f.is_file():
                    raise ValueError("Missing evidence path: "+i)
        out[i]=st
    if len(releases)>1:
        raise ValueError("Real release evidence refers to inconsistent active versions.")
    return out
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-full",action="store_true")
    a=parser.parse_args()
    try:
        h=Harness()
        cfg,evidence=h.configuration()
        matrix=json.loads((evidence/"cloud/cloud-matrix.json").read_text(encoding="utf-8"))
        status=matrix_status(ROOT,matrix)
        good=lambda *xs: all(status[x]=="PASS" for x in xs)
        try:
            h.accept()
            local=True
        except (HarnessError, OSError, KeyError, ValueError):
            local=False
        summary={"local_acceptance":local,
                 "PREPARACAO_LOCAL":local and good(*IDS[:8]),
                 "PUBLICACAO_ESTEIRA":good("C09","C10","C11","C12","C16"),
                 "ROLLBACK_COMPROVADO":good("C13"),
                 "INTEGRACAO_NAVEGADOR":good("C11","C14"),
                 "FUNCIONAL_AWS":good("C14","C15"),
                 "ENTREGA_PONTA_A_PONTA":local and good(*IDS),
                 "records":status,
                 "note":"Mechanical evidence checks only; verify actual reports."}
        print(json.dumps(summary,ensure_ascii=False,indent=2))
        return 1 if a.require_full and not summary["ENTREGA_PONTA_A_PONTA"] else 0
    except (OSError,ValueError,TypeError,KeyError,AttributeError,HarnessError) as e:
        print("BLOCKED: invalid/missing configuration or evidence: "+str(e),file=sys.stderr)
        return 1
if __name__=="__main__": sys.exit(main())
