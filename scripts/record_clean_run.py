#!/usr/bin/env python
"""Record a clean-environment reproduction run (E6).

Run this in a FRESH clone and FRESH virtual environment:

    python -m venv .venv
    .venv\\Scripts\\activate            (Windows)   or   source .venv/bin/activate
    pip install -r requirements.txt
    python scripts/record_clean_run.py          # quick run
    python scripts/record_clean_run.py --full   # full saved-experiment run

It runs each pipeline stage separately and writes
results/E6_reproducibility/run_<UTC timestamp>/record.json and record.md with
software versions, the git commit, SHA-256 hashes of data/derived inputs, and
pass/fail plus runtime for every stage.
"""
import argparse
import datetime as dt
import hashlib
import json
import pathlib
import platform
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
STAGES = ["model", "forward", "inverse", "control"]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run(cmd):
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--full", action="store_true", help="run without --quick")
    ap.add_argument("--stages", nargs="+", default=STAGES)
    args = ap.parse_args()

    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = ROOT / "results" / "E6_reproducibility" / f"run_{stamp}"
    out.mkdir(parents=True, exist_ok=True)

    commit = run(["git", "rev-parse", "HEAD"]).stdout.strip()
    dirty = bool(run(["git", "status", "--porcelain"]).stdout.strip())
    freeze = run([sys.executable, "-m", "pip", "freeze"]).stdout.splitlines()

    inputs = {}
    derived = ROOT / "data" / "derived"
    if derived.is_dir():
        for p in sorted(derived.rglob("*")):
            if p.is_file() and p.name != ".gitkeep":
                inputs[p.relative_to(ROOT).as_posix()] = sha256(p)

    stages = []
    for stage in args.stages:
        cmd = [sys.executable, "run_pipeline.py", "--stages", stage]
        if not args.full:
            cmd.append("--quick")
        t0 = time.time()
        res = run(cmd)
        stages.append({
            "stage": stage,
            "command": " ".join(cmd[1:]),
            "returncode": res.returncode,
            "passed": res.returncode == 0,
            "seconds": round(time.time() - t0, 1),
            "stdout_tail": res.stdout.splitlines()[-15:],
            "stderr_tail": res.stderr.splitlines()[-15:],
        })
        print(f"[{stage}] {'PASS' if res.returncode == 0 else 'FAIL'} ({stages[-1]['seconds']} s)")

    record = {
        "timestamp_utc": stamp,
        "mode": "full" if args.full else "quick",
        "git_commit": commit,
        "working_tree_dirty": dirty,
        "python": sys.version,
        "platform": platform.platform(),
        "packages": freeze,
        "input_sha256": inputs,
        "stages": stages,
        "all_passed": all(s["passed"] for s in stages),
    }
    (out / "record.json").write_text(json.dumps(record, indent=2), encoding="utf-8")

    lines = [
        f"# E6 reproduction record ({stamp})", "",
        f"- Mode: {record['mode']}",
        f"- Commit: `{commit}` (dirty working tree: {dirty})",
        f"- Python: {sys.version.split()[0]} on {platform.platform()}",
        f"- Overall: **{'PASS' if record['all_passed'] else 'FAIL'}**", "",
        "| Stage | Result | Seconds |", "| --- | --- | --- |",
    ]
    for s in stages:
        lines.append(f"| {s['stage']} | {'PASS' if s['passed'] else 'FAIL'} | {s['seconds']} |")
    lines += ["", f"Input files hashed: {len(inputs)} (see record.json). "
              "Exact package versions are in record.json under `packages`."]
    (out / "record.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {out}")
    sys.exit(0 if record["all_passed"] else 1)


if __name__ == "__main__":
    main()
