#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
audit/generate_study_manifest.py — Cryptographic SHA-256 Reproducibility Manifest
for OP-2026-10 (T-030 / T-199).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

STUDY_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = STUDY_DIR.parents[1]
OUT_MANIFEST = STUDY_DIR / "publication" / "manifest.json"

PATTERNS = [
    "STUDY.md",
    "config/*.yaml",
    "docs/*.md",
    "kb/*.yaml",
    "kb/*.md",
    "kb/*.json",
    "scripts/*.py",
    "tests/*.py",
    "audit/*.py",
    "audit/*.md",
    "salidas/*.json",
    "salidas/*.csv",
    "publication/references.bib",
    "publication/metrics_macros.tex",
    "publication/figures/*.pdf",
    "publication/figures/*.png",
    "publication/paper_*.tex",
    "publication/paper_*.pdf",
    "publication/build_release.py",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while chunk := fh.read(65536):
            h.update(chunk)
    return h.hexdigest()


def get_git_head() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True).strip()
    except Exception:
        return "unknown"


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate or verify SHA-256 manifest for OP-2026-10.")
    ap.add_argument("--verify", action="store_true", help="Verify existing manifest.json against disk.")
    args = ap.parse_args()

    if args.verify:
        manifest = json.loads(OUT_MANIFEST.read_text(encoding="utf-8"))
        ok = 0
        errors = []
        for rel, meta in manifest["files"].items():
            fp = STUDY_DIR / rel
            if not fp.exists():
                errors.append(f"MISSING: {rel}")
                continue
            digest = sha256_file(fp)
            if digest != meta["sha256"]:
                errors.append(f"SHA256 MISMATCH: {rel}")
            else:
                ok += 1
        if errors:
            for e in errors:
                print(f"[FAIL] {e}")
            return 1
        print(f"[OK] Manifest verified: {ok}/{len(manifest['files'])} SHA-256 hashes match 100%.")
        return 0

    found = set()
    for pat in PATTERNS:
        for p in STUDY_DIR.glob(pat):
            if p.is_file():
                found.add(p)

    files_dict = {}
    for fp in sorted(found, key=lambda x: x.relative_to(STUDY_DIR).as_posix()):
        rel = fp.relative_to(STUDY_DIR).as_posix()
        files_dict[rel] = {
            "sha256": sha256_file(fp),
            "size_bytes": fp.stat().st_size,
        }

    payload = {
        "study_id": "OP-2026-10",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "git_head": get_git_head(),
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "file_count": len(files_dict),
        "files": files_dict,
    }
    OUT_MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    OUT_MANIFEST.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"[OK] Generated {OUT_MANIFEST} with {len(files_dict)} SHA-256 entries.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
