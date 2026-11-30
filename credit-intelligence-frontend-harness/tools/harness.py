#!/usr/bin/env python3
"""Local, stdlib-only evidence runner. Never contacts AWS or runs gates implicitly."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parents[1]
TASKS = [f"J{i:02d}" for i in range(10)]
SCENARIOS = [f"T{i:02d}" for i in range(1, 33)]
GATES = ("build", "typecheck", "lint", "unit", "integration",
         "contract", "e2e", "a11y", "security")
REPORTS = ("baseline.md", "traceability.md", "qa.md", "security.md",
           "aws-validation.md", "delivery.md")
OPERATIONS = {("get", "/actuator/health"), ("get", "/proposals"),
              ("post", "/proposals/uploads"), ("get", "/proposals/{proposalId}"),
              *{("post", "/proposals/{proposalId}/" + s)
                for s in ("submit", "bureau", "analyze", "decision", "archive")}}
EXCLUDED = {".git", "node_modules", "dist", "build", ".angular", ".cache",
            "coverage", "playwright-report", "test-results", "__pycache__", ".local",
            ".next", ".vite", ".npm", ".pnpm-store", ".terraform", ".ci-release"}

class HarnessError(Exception):
    pass

def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()

def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise HarnessError(f"JSON ausente ou inválido: {path.name}") from e

def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temp.replace(path)

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def within(root, value):
    p = (root / value).resolve()
    if not p.is_relative_to(root.resolve()):
        raise HarnessError("Caminho fora do repositório permitido.")
    return p

def ops(spec):
    methods = {"get", "post", "put", "patch", "delete", "options", "head", "trace"}
    return {(method, path) for path, body in spec["paths"].items()
            for method in body if method in methods}

def resolve_refs(node, root):
    if isinstance(node, dict):
        ref = node.get("$ref")
        if ref:
            if not ref.startswith("#/"):
                raise HarnessError("Ref externa inesperada no contrato.")
            target = root
            try:
                for part in ref[2:].split("/"):
                    target = target[part.replace("~1", "/").replace("~0", "~")]
            except (KeyError, TypeError) as e:
                raise HarnessError("Ref interna inválida no contrato.") from e
        for v in node.values():
            resolve_refs(v, root)
    elif isinstance(node, list):
        for v in node:
            resolve_refs(v, root)

def derive_browser(spec):
    if ops(spec) != OPERATIONS | {("post", "/proposals")}:
        raise HarnessError("Superfície REST mudou; reauditar antes de prosseguir.")
    if spec["paths"]["/proposals"]["post"].get("deprecated") is not True:
        raise HarnessError("Rota legada não está marcada deprecated.")
    result = json.loads(json.dumps(spec))
    del result["paths"]["/proposals"]["post"]
    result["components"]["schemas"].pop("LegacyCreateProposal", None)
    result["components"]["schemas"].pop("ProposalCreated", None)
    resolve_refs(result, result)
    if ops(result) != OPERATIONS:
        raise HarnessError("Contrato browser incorreto.")
    return result

def git(root, args):
    try:
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True,
                              check=False, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None

def safe_inventory(root):
    dirs = ["src", "apps", "packages", ".github/workflows"]
    markers = ["package.json", "angular.json", "tsconfig.json", "package-lock.json",
               "pnpm-lock.yaml", "yarn.lock", "bun.lock", "vite.config.ts",
               "AGENTS.md", "README.md", "playwright.config.ts", "nx.json"]
    packages = []
    for candidate in [root / "package.json",
                      *root.glob("apps/*/package.json"), *root.glob("packages/*/package.json")]:
        if not candidate.is_file() or not candidate.resolve().is_relative_to(root.resolve()):
            continue
        try:
            x = read_json(candidate)
        except HarnessError:
            continue
        deps = {**x.get("dependencies", {}), **x.get("devDependencies", {})}
        known = ("@angular/core", "typescript", "react", "vue", "next",
                 "lucide-angular", "@playwright/test", "vitest", "jest", "eslint")
        packages.append({"path": str(candidate.relative_to(root)),
                         "scripts": sorted(x.get("scripts", {}).keys()),
                         "tooling": {k: deps[k] for k in known if k in deps}})
    head = git(root, ["rev-parse", "HEAD"])
    changed = git(root, ["status", "--porcelain", "-z"])
    return {"timestamp": now(), "markers": [p for p in markers if (root / p).exists()],
            "directories": [p for p in dirs if (root / p).is_dir()],
            "packages": packages,
            "git_head": head.stdout.decode().strip() if head and head.returncode == 0 else None,
            "git_has_changes": bool(changed.stdout) if changed and changed.returncode == 0 else None,
            "available": {x: bool(shutil.which(x)) for x in
                          ("git", "node", "npm", "pnpm", "yarn", "bun", "python", "python3")}}

def files_for_hash(root, state_dir, evidence_dir):
    result = git(root, ["rev-parse", "--show-toplevel"])
    git_root = Path(os.fsdecode(result.stdout.strip())).resolve() if result and result.returncode == 0 else None
    listing = git(root, ["ls-files", "-z", "--cached", "--others", "--exclude-standard"]) if git_root == root else None
    if listing and listing.returncode == 0:
        paths = {root / os.fsdecode(p) for p in listing.stdout.split(b"\0") if p}
    else:
        paths = set()
        for base, dirs, files in os.walk(root, followlinks=False):
            dirs[:] = [d for d in dirs if d not in EXCLUDED
                       and not (Path(base) / d).is_symlink()]
            paths.update(Path(base) / f for f in files)
    for p in sorted(paths, key=str):
        if (p.is_relative_to(state_dir) or p.is_relative_to(evidence_dir)
                or any(part in EXCLUDED for part in p.relative_to(root).parts)
                or not p.is_file() or p.is_symlink()
                or not p.resolve().is_relative_to(root)):
            continue
        yield p

def fingerprint(root, state_dir, evidence_dir):
    h = hashlib.sha256()
    for p in files_for_hash(root, state_dir, evidence_dir):
        h.update(p.relative_to(root).as_posix().encode("utf-8", errors="surrogateescape"))
        h.update(b"\0" + digest(p).encode() + b"\n")
    return h.hexdigest()

class Harness:
    def __init__(self, package=HERE):
        self.package = package.resolve()
        self.root = self.package.parent
        self.local = self.package / ".local"
        self.checkpoints = self.local / "checkpoints.json"
        self.config_file = self.local / "gates.json"
        self.results = self.local / "gate-results.json"
        self.acceptance = self.local / "acceptance.json"

    def verify(self):
        manifest = read_json(self.package / "reference" / "manifest.json")
        for name, expected in manifest["sha256"].items():
            path = within(self.package, name)
            if not path.is_file() or digest(path) != expected:
                raise HarnessError(f"Fonte de referência alterada/ausente: {name}")
        spec = read_json(self.package / "reference/contracts/openapi.json")
        resolve_refs(spec, spec)
        browser = derive_browser(spec)
        # Verify checked-in derivative as well, not just the original.
        actual = read_json(self.package / "reference/contracts/openapi.browser.json")
        if actual != browser:
            raise HarnessError("Contrato browser não corresponde à derivação da V2.")
        return browser

    def init(self):
        self.verify()
        self.local.mkdir(parents=True, exist_ok=True)
        inv = safe_inventory(self.root)
        write_json(self.local / "inventory.json", inv)
        if not self.checkpoints.exists():
            write_json(self.checkpoints, {t: {"status": "pending"} for t in TASKS})
        if not self.config_file.exists():
            write_json(self.config_file, {"evidence_dir": "docs/frontend-quality", "gates": {}})
        print("Inventário e estado inicial prontos. Configure gates.json com comandos reais.")

    def configuration(self):
        c = read_json(self.config_file)
        try:
            evidence = within(self.root, c["evidence_dir"])
            if evidence in (self.root, self.root / "docs") or evidence.is_relative_to(self.package) or not evidence.is_relative_to(self.root / "docs"):
                raise HarnessError("evidence_dir deve ser uma pasta dedicada sob docs/.")
            gates = c["gates"]
            if not isinstance(gates, dict) or set(gates) != set(GATES):
                raise HarnessError("Configure exatamente os 9 gates obrigatórios.")
            for name, g in gates.items():
                argv = g["argv"]
                if not isinstance(argv, list) or not argv or not all(isinstance(x, str) and x.strip() for x in argv):
                    raise HarnessError(f"argv inválido: {name}")
                cwd = within(self.root, g.get("cwd", "."))
                if not cwd.is_dir():
                    raise HarnessError(f"cwd inexistente: {name}")
                timeout = g.get("timeout_seconds", 600)
                if isinstance(timeout, bool) or not isinstance(timeout, int) or not 1 <= timeout <= 3600:
                    raise HarnessError(f"Timeout inválido: {name}")
        except (KeyError, TypeError) as e:
            raise HarnessError("Configuração de gates inválida.") from e
        return c, evidence

    def state(self):
        state = read_json(self.checkpoints)
        if set(state) != set(TASKS):
            raise HarnessError("Checkpoints inválidos.")
        return state

    def checkpoint(self, task, status, note):
        state = self.state()
        if status != "pending" and not note.strip():
            raise HarnessError("Checkpoint exige nota sanitizada com evidência.")
        if status == "passed":
            missing = [t for t in TASKS[:TASKS.index(task)] if state[t]["status"] != "passed"]
            if missing:
                raise HarnessError("Dependências ainda não aprovadas: " + ", ".join(missing))
        state[task] = {"status": status, "note": note, "timestamp": now()}
        if status != "passed":
            for later in TASKS[TASKS.index(task) + 1:]:
                if state[later]["status"] == "passed":
                    state[later] = {"status": "pending", "note": "Revalidar após tarefa anterior reaberta."}
        self.acceptance.unlink(missing_ok=True)
        write_json(self.checkpoints, state)
        print(f"{task}: {status}")

    def status(self):
        if not self.checkpoints.exists():
            print("Não inicializado. Execute init.")
            return
        for t, s in self.state().items():
            print(f"{t}: {s['status']}")
        if self.results.exists():
            report = read_json(self.results)
            for g, r in report.get("gates", {}).items():
                print(f"gate {g}: {r['status']}")
            try:
                _, evidence = self.configuration()
                fresh = (report.get("complete") and
                         report.get("fingerprint_after") == fingerprint(self.root, self.local, evidence)
                         and report.get("config_sha256") == digest(self.config_file))
                print("Resultados atuais." if fresh else "Resultados incompletos/desatualizados; reexecute gates.")
            except HarnessError:
                print("Configuração ausente/inválida; reconfigure gates.")
        else:
            print("Gates ainda não executados.")

    def run_gates(self):
        self.acceptance.unlink(missing_ok=True)
        self.verify()
        c, evidence = self.configuration()
        config_hash = digest(self.config_file)
        before = fingerprint(self.root, self.local, evidence)
        report = {"started_at": now(), "fingerprint_before": before,
                  "config_sha256": config_hash, "gates": {}, "complete": False}
        write_json(self.results, report)
        for name in GATES:
            g = c["gates"][name]
            argv = list(g["argv"])
            # Resolve launchers such as npm.cmd on Windows without shell=True.
            executable = shutil.which(argv[0])
            if executable:
                argv[0] = executable
            started = time.monotonic()
            print(f"Executando gate {name}...", flush=True)
            try:
                # No logs persisted: direct diagnostic rerun by agent if needed.
                r = subprocess.run(argv, cwd=within(self.root, g.get("cwd", ".")),
                                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL, shell=False,
                                   timeout=g.get("timeout_seconds", 600), check=False)
                entry = {"status": "passed" if r.returncode == 0 else "failed",
                         "exit_code": r.returncode}
            except subprocess.TimeoutExpired:
                entry = {"status": "failed", "reason": "timeout"}
            except OSError:
                entry = {"status": "blocked", "reason": "launcher indisponível"}
            entry["seconds"] = round(time.monotonic() - started, 2)
            report["gates"][name] = entry
            write_json(self.results, report)
            print(f"{name}: {entry['status']}", flush=True)
        after = fingerprint(self.root, self.local, evidence)
        report.update({"finished_at": now(), "fingerprint_after": after, "complete": True})
        write_json(self.results, report)
        if before != after or digest(self.config_file) != config_hash:
            raise HarnessError("Código/config alterado durante gates. Reexecute no estado final.")
        if any(x["status"] != "passed" for x in report["gates"].values()):
            raise HarnessError("Há gates não aprovados. Diagnostique com os comandos individuais e reexecute.")
        print("Todos os 9 comandos de gate retornaram sucesso; revise conteúdo e evidências.")

    def accept(self):
        self.acceptance.unlink(missing_ok=True)
        self.verify()
        _, evidence = self.configuration()
        report = read_json(self.results)
        state = self.state()
        failures = []
        bad_tasks = [t for t in TASKS if state[t]["status"] != "passed" or not state[t].get("note")]
        if bad_tasks:
            failures.append("checkpoints: " + ", ".join(bad_tasks))
        if not report.get("complete") or set(report.get("gates", {})) != set(GATES):
            failures.append("gates incompletos")
        elif any(r.get("status") != "passed" or r.get("exit_code") != 0 for r in report["gates"].values()):
            failures.append("gates não aprovados")
        current = fingerprint(self.root, self.local, evidence)
        if not current == report.get("fingerprint_before") == report.get("fingerprint_after"):
            failures.append("fingerprint desatualizado")
        if digest(self.config_file) != report.get("config_sha256"):
            failures.append("configuração dos gates alterada")
        for name in REPORTS:
            p = evidence / name
            if not p.is_file() or p.is_symlink() or not p.read_text(encoding="utf-8").strip():
                failures.append("evidência ausente: " + name)
        matrix_file = evidence / "matrix.json"
        try:
            matrix = read_json(matrix_file)
            if not isinstance(matrix, dict) or set(matrix) != set(SCENARIOS):
                raise HarnessError("matrix.json exige exatamente T01–T32.")
            for scenario, record in matrix.items():
                if (record.get("status") != "passed" or
                        record.get("mode") not in {"offline", "mock", "manual-local", "real"} or
                        not isinstance(record.get("evidence"), str) or not record["evidence"].strip() or
                        not isinstance(record.get("paths"), list) or not record["paths"]):
                    failures.append(f"cenário sem evidência aprovada: {scenario}")
                    continue
                if any(not isinstance(path, str) or not within(self.root, path).is_file()
                       for path in record["paths"]):
                    failures.append(f"referência de teste/revisão ausente: {scenario}")
        except (HarnessError, TypeError, AttributeError):
            failures.append("matrix.json ausente ou inválida")
        if failures:
            raise HarnessError("Aceite local não concluído: " + "; ".join(failures))
        write_json(self.acceptance, {"timestamp": now(),
                   "scope": "local_gate_and_document_presence_only",
                   "code_fingerprint": current, "config_sha256": digest(self.config_file),
                   "reports": {n: digest(evidence / n) for n in (*REPORTS, "matrix.json")},
                   "aws_integration_proven": False})
        print("ACEITE MECÂNICO LOCAL: PASS. Não é prova de qualidade semântica ou integração AWS.")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    for cmd in ("verify", "init", "status", "run-gates", "accept"):
        sub.add_parser(cmd)
    cp = sub.add_parser("checkpoint")
    cp.add_argument("task", choices=TASKS)
    cp.add_argument("--status", required=True, choices=["pending", "passed", "blocked"])
    cp.add_argument("--note", default="")
    a = p.parse_args()
    h = Harness()
    try:
        if a.command == "verify":
            h.verify()
            print("V2 íntegra; 9 operações browser Java; POST /proposals legado excluído.")
        elif a.command == "checkpoint":
            h.checkpoint(a.task, a.status, a.note)
        else:
            getattr(h, a.command.replace("-", "_"))()
    except (HarnessError, OSError, KeyError, ValueError, TypeError) as e:
        print(f"FALHA: {e if isinstance(e, HarnessError) else type(e).__name__}", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
