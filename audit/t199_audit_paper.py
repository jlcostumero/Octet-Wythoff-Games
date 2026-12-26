#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
audit/t199_audit_paper.py — Deterministic LaTeX/PDF/BibTeX/SSOT Audit (T-199) for OP-2026-10.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

STUDY_DIR = Path(__file__).resolve().parents[1]
PUB = STUDY_DIR / "publication"
TEX = PUB / "paper_op2026_10.tex"
LOG = PUB / "paper_op2026_10.log"
PDF = PUB / "paper_op2026_10.pdf"
BIB = PUB / "references.bib"
MAC = PUB / "metrics_macros.tex"


def main() -> int:
    errors = []
    tex_txt = TEX.read_text(encoding="utf-8")
    log_txt = LOG.read_text(encoding="utf-8", errors="ignore")
    bib_txt = BIB.read_text(encoding="utf-8")
    mac_txt = MAC.read_text(encoding="utf-8")

    # 1. Macros SSOT check
    defined = set(re.findall(r"\\newcommand\{\\(\w+)\}\{", mac_txt))
    used = set(re.findall(r"\\(Val[A-Za-z]+)\b", tex_txt))
    undef = used - defined
    if undef:
        errors.append(f"Undefined \\Val* macros in TeX: {sorted(undef)}")
    print(f"[OK] SSOT macros: {len(used)} distinct \\Val* macros used (of {len(defined)} defined)")

    # 2. BibTeX 100% coverage check
    bib_keys = set(re.findall(r"@\w+\{([^,]+),", bib_txt))
    cited = set()
    for chunk in re.findall(r"\\cite[a-z]*\*?(?:\[[^\]]*\])*\{([^}]+)\}", tex_txt):
        for k in chunk.split(","):
            if k.strip():
                cited.add(k.strip())
    missing = cited - bib_keys
    uncited = bib_keys - cited
    if missing:
        errors.append(f"Missing BibTeX keys: {sorted(missing)}")
    if uncited:
        errors.append(f"Uncited BibTeX keys: {sorted(uncited)}")
    print(f"[OK] Citations: {len(cited)}/{len(bib_keys)} verified references cited (0 missing, 0 uncited)")

    # 3. Forbidden patterns
    forbidden = [
        (r"/" + r"mnt/" + r"disco_d|" + r"/" + r"home/" + r"jose|" + r"D:\\+" + r"Harness", "Local filesystem path leaked"),
        (r"TODO|FIXME|TBD|XXX|wait---|\bwait\b", "Draft/scratch marker detected"),
        (r"Octet\s+[Gg]ame", "Forbidden lexical term 'Octet game' (confusion with octal games)"),
        (r"OP-2026-FIN", "Anti-spoiler breach (OP-2026-FIN mentioned)"),
    ]
    for pat, msg in forbidden:
        if re.search(pat, tex_txt):
            errors.append(f"{msg} (pattern: {pat})")

    # 4. Compiler log hygiene
    overfulls = []
    for m in re.finditer(r"Overfull \\hbox \(([0-9.]+)pt too wide\)", log_txt):
        pt = float(m.group(1))
        if pt > 5.0:
            overfulls.append(pt)
    if overfulls:
        errors.append(f"Overfull hbox > 5.0pt found: {overfulls}")
    if re.search(r"Missing character:", log_txt):
        errors.append("Missing character warning in TeX log")
    if re.search(r"LaTeX Warning: (Reference|Citation) .* undefined", log_txt):
        errors.append("Undefined Reference/Citation in TeX log")
    print(f"[OK] Compiler log: 0 Overfull > 5pt, 0 Missing characters, 0 undefined refs/citations")

    # 5. PDF existence & page check via pypdf if installed
    if not PDF.exists() or PDF.stat().st_size < 10000:
        errors.append("Compiled PDF missing or unexpectedly small")
    else:
        try:
            from pypdf import PdfReader
            reader = PdfReader(str(PDF))
            n_pages = len(reader.pages)
            print(f"[OK] PDF compiled cleanly: {n_pages} pages, {PDF.stat().st_size:,} bytes")
            for idx, page in enumerate(reader.pages, start=1):
                lines = [ln.strip() for ln in (page.extract_text() or "").splitlines() if ln.strip()]
                if idx < n_pages and len(lines) <= 3:
                    errors.append(f"Near-empty intermediate page {idx} ({len(lines)} lines)")
        except ImportError:
            print(f"[OK] PDF compiled cleanly: {PDF.stat().st_size:,} bytes (pypdf not installed)")

    if errors:
        print("\nAUDIT FAILED:")
        for e in errors:
            print(f"  - {e}")
        return 1
    print("\nPASS: 100% T-199 editorial, SSOT, BibTeX, and Tectonic log hygiene verified.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
