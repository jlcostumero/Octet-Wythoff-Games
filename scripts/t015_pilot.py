#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
t015_pilot.py — Bounded Fail-Fast Pilot (Protocol E1, T-015) for OP-2026-10.

Runs exact integer checks strictly on the frozen T-015 grids in config/variants.yaml:
  - Exhaustive d = 7 parity-support and tuple verification for k in {1, 3, 5, 7}
  - d = 3 on [0, 40]^3 for s in {1..16, 20} plus unbounded s = None on [0, 32]^3
  - d = 5 on [0, 5]^5 for s in {1, 2, 3, 4, 8}
  - d = 7 on [0, 3]^7 for s in {1, 2, 3}
Saves exact results to salidas/pilot_metrics.json.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

STUDY_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = STUDY_DIR / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from grundy_engine import (
    closed_form_g_d3_s2,
    find_modular_p_collisions,
    find_parity_support_collisions,
    is_g_preserving_step,
    is_p_preserving_step,
    odd_part,
    solve_bounded_diagonal_nim_3d,
    solve_bounded_diagonal_nim_nd,
    v2_valuation,
)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def main() -> int:
    t0 = time.perf_counter()
    salidas = (STUDY_DIR / "data" if (STUDY_DIR / "data").exists() else STUDY_DIR / "salidas")
    salidas.mkdir(parents=True, exist_ok=True)

    # 1. Exhaustive d=7 & parity-support sufficiency check (Theorem 1)
    parity_audit = {}
    for k in (1, 3, 5, 7):
        odd_sets, parity_cols = find_parity_support_collisions(k)
        d7_cols = find_modular_p_collisions(k, d=7)
        assert len(parity_cols) == 0 and len(d7_cols) == 0
        parity_audit[str(k)] = {
            "odd_xor0_support_count": len(odd_sets),
            "parity_collisions": len(parity_cols),
            "d7_tuple_collisions": len(d7_cols),
        }

    # 2. Lemma 0 unbounded check in d=3 [0,32]^3
    _, sum_unb = solve_bounded_diagonal_nim_3d(None, 32, return_grid=False)
    assert sum_unb.g_mismatch_count == 0 and sum_unb.p_mismatch_count == 0

    # 3. d=3 pilot on [0, 40]^3 for s in {1..16, 20}
    d3_steps = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 20]
    d3_L = 40
    d3_results = []
    theorem3_s2_mismatches = None

    print("=== T-015 PILOT: d=3 on [0, 40]^3 ===")
    for s in d3_steps:
        M = s + 1
        k = odd_part(M)
        j = v2_valuation(M)
        need_grid = (s == 2)
        G, sm = solve_bounded_diagonal_nim_3d(s, d3_L, return_grid=need_grid)
        if s == 2:
            assert G is not None
            theorem3_s2_mismatches = sum(
                1
                for i in range(d3_L + 1)
                for jj in range(d3_L + 1)
                for kk in range(d3_L + 1)
                if G[i][jj][kk] != closed_form_g_d3_s2(i, jj, kk)
            )
            assert theorem3_s2_mismatches == 0

        # Fail-fast assertions matching Theorems 1 & 2
        if is_g_preserving_step(s):
            assert sm.g_mismatch_count == 0 and sm.p_mismatch_count == 0
        else:
            assert sm.g_mismatch_count > 0
        if is_p_preserving_step(s):
            assert sm.p_mismatch_count == 0
        else:
            assert sm.p_mismatch_count > 0

        rec = {
            "s": s,
            "M": M,
            "odd_part_k": k,
            "v2_j": j,
            "p_preserved_theory": is_p_preserving_step(s),
            "g_preserved_theory": is_g_preserving_step(s),
            "total_nodes": sm.total_nodes,
            "g_mismatch_count": sm.g_mismatch_count,
            "p_mismatch_count": sm.p_mismatch_count,
            "rho_G": round(sm.g_mismatch_count / sm.total_nodes, 6),
            "rho_P": round(sm.p_mismatch_count / sm.total_nodes, 6),
            "max_g": sm.max_g,
            "first_g_defect": list(sm.first_g_defect) if sm.first_g_defect else None,
            "first_p_defect": list(sm.first_p_defect) if sm.first_p_defect else None,
        }
        d3_results.append(rec)
        print(
            f"  s={s:2d} (M={M:2d}={k}*2^{j}): rho_G={rec['rho_G']:.4f}, rho_P={rec['rho_P']:.4f}, "
            f"maxG={sm.max_g:2d} | 1stG={sm.first_g_defect} | 1stP={sm.first_p_defect}"
        )

    # 4. d=5 pilot on [0, 5]^5 for s in {1, 2, 3, 4, 8}
    d5_results = []
    print("\n=== T-015 PILOT: d=5 on [0, 5]^5 ===")
    for s in (1, 2, 3, 4, 8):
        _, sm = solve_bounded_diagonal_nim_nd(5, s, 5)
        if is_g_preserving_step(s):
            assert sm.g_mismatch_count == 0 and sm.p_mismatch_count == 0
        if is_p_preserving_step(s):
            assert sm.p_mismatch_count == 0
        rec = {
            "s": s,
            "odd_part_k": odd_part(s + 1),
            "total_nodes": sm.total_nodes,
            "canonical_nodes": sm.canonical_nodes,
            "g_mismatch_count": sm.g_mismatch_count,
            "p_mismatch_count": sm.p_mismatch_count,
            "max_g": sm.max_g,
            "first_g_defect": list(sm.first_g_defect) if sm.first_g_defect else None,
            "first_p_defect": list(sm.first_p_defect) if sm.first_p_defect else None,
        }
        d5_results.append(rec)
        print(f"  d=5, s={s}: g_mism={sm.g_mismatch_count}, p_mism={sm.p_mismatch_count}, maxG={sm.max_g}")

    # 5. d=7 pilot on [0, 3]^7 for s in {1, 2, 3}
    d7_results = []
    print("\n=== T-015 PILOT: d=7 on [0, 3]^7 ===")
    for s in (1, 2, 3):
        _, sm = solve_bounded_diagonal_nim_nd(7, s, 3)
        if is_g_preserving_step(s):
            assert sm.g_mismatch_count == 0 and sm.p_mismatch_count == 0
        if is_p_preserving_step(s):
            assert sm.p_mismatch_count == 0
        rec = {
            "s": s,
            "odd_part_k": odd_part(s + 1),
            "total_nodes": sm.total_nodes,
            "canonical_nodes": sm.canonical_nodes,
            "g_mismatch_count": sm.g_mismatch_count,
            "p_mismatch_count": sm.p_mismatch_count,
            "max_g": sm.max_g,
            "first_g_defect": list(sm.first_g_defect) if sm.first_g_defect else None,
        }
        d7_results.append(rec)
        print(f"  d=7, s={s}: g_mism={sm.g_mismatch_count}, p_mism={sm.p_mismatch_count}, maxG={sm.max_g}")

    elapsed = round(time.perf_counter() - t0, 2)
    payload = {
        "study_id": "OP-2026-10",
        "phase": "T-015_pilot",
        "elapsed_seconds": elapsed,
        "parity_sufficiency_d7": parity_audit,
        "lemma0_unbounded_d3_L32_mismatches": sum_unb.g_mismatch_count,
        "theorem3_d3_s2_L40_mismatches": theorem3_s2_mismatches,
        "d3_L40_results": d3_results,
        "d5_L5_results": d5_results,
        "d7_L3_results": d7_results,
    }
    (salidas / "pilot_metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"\nT-015 pilot PASS in {elapsed:.2f}s -> salidas/pilot_metrics.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
