#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
t020_full_compute.py — Full Exact Integer Computation (Protocol E1, T-020) for OP-2026-10.

Computes 100% exact arbitrary-precision `int` Sprague-Grundy tables on the frozen grids:
  1. d = 3 deep grid [0, 120]^3 for s in {1..16, 20} (1,771,561 nodes per s)
     + Theorem 3 exact check on 100% of [0, 120]^3 for s = 2
     + M4 periodicity diagnostics on [2s, 120]^3 for s in {2, 4, 5, 6, 8, 9, 11, 13}
     + 2D slice snapshots (k = 18, 30) saved for --plot-only figure regeneration
  2. d = 3 first-defect catalog for all non-Mersenne 2 <= s <= 36 on [0, 2s+6]^3
  3. d = 5 extended validation on [0, 7]^5 for s in {1..9}
  4. Exhaustive parity/Kummer/modular audits up to s = 256

Outputs:
  - salidas/full_compute_data.json
  - salidas/d3_L120_summary.csv
  - salidas/defect_catalog_d3.csv
  - salidas/periodicity_diagnostics_d3.csv
  - salidas/summary_metrics.json (SSOT for engine/build_math_macros.py)
"""
from __future__ import annotations

import csv
import json
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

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
    max_binomial_v2,
    nim_grundy_value,
    odd_part,
    solve_bounded_diagonal_nim_3d,
    solve_bounded_diagonal_nim_nd,
    v2_valuation,
)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def detect_1d_eventual_period(seq: List[int], max_p: int = 36) -> Tuple[Optional[int], Optional[int]]:
    """
    Find the smallest period P in [1, max_p] and earliest transient start t0
    such that seq[t + P] == seq[t] for all t0 <= t < len(seq) - P, requiring at
    least 2 full repeating cycles for confirmation.
    """
    n = len(seq)
    for P in range(1, max_p + 1):
        if 2 * P >= n:
            continue
        # Find earliest t0 where periodicity holds to the end
        t = n - 1 - P
        while t >= 0 and seq[t] == seq[t + P]:
            t -= 1
        t0 = t + 1
        if n - t0 >= 2 * P:
            return P, t0
    return None, None


def compute_periodicity_diagnostics(G: List[List[List[int]]], s: int, L: int) -> dict:
    """Measure M4: 1D line periodicity vs. joint 3D axial and diagonal shift mismatches on [2s, L]^3."""
    M = s + 1
    m0 = min(2 * s, L - 2 * M)

    # 1. Axial shifts (T, 0, 0) for T = mult * M, mult = 1..6
    axial_mismatches = {}
    for mult in range(1, 7):
        T = mult * M
        if m0 + T > L:
            continue
        total = 0
        diffs = 0
        for i in range(m0, L + 1 - T):
            for j in range(m0, L + 1):
                row_a = G[i][j]
                row_b = G[i + T][j]
                total += (L + 1 - m0)
                for k in range(m0, L + 1):
                    if row_a[k] != row_b[k]:
                        diffs += 1
        axial_mismatches[str(T)] = {
            "mult": mult,
            "diffs": diffs,
            "total": total,
            "rate": round(diffs / total, 6) if total else 0.0,
        }

    # 2. Diagonal shift (M, M, M) on [m0, L - M]^3
    diag_total = 0
    diag_diffs = 0
    if m0 + M <= L:
        for i in range(m0, L + 1 - M):
            for j in range(m0, L + 1 - M):
                row_a = G[i][j]
                row_b = G[i + M][j + M]
                diag_total += (L + 1 - M - m0)
                for k in range(m0, L + 1 - M):
                    if row_a[k] != row_b[k + M]:
                        diag_diffs += 1
    diag_rate = round(diag_diffs / diag_total, 6) if diag_total else 0.0

    # 3. 1D line periodicity along x_1 for fixed (j, k) pairs
    fixed_pairs = [(0, 0), (1, 2), (2, 5), (5, 10), (10, 20), (15, 25)]
    line_periods = []
    for j, k in fixed_pairs:
        if j <= L and k <= L:
            line = [G[i][j][k] for i in range(L + 1)]
            per, t0 = detect_1d_eventual_period(line, max_p=min(3 * M, 48))
            line_periods.append({"j": j, "k": k, "period": per, "transient_t0": t0})

    return {
        "s": s,
        "M": M,
        "m0": m0,
        "L": L,
        "diagonal_shift_M_diffs": diag_diffs,
        "diagonal_shift_M_total": diag_total,
        "diagonal_shift_M_rate": diag_rate,
        "axial_shifts": axial_mismatches,
        "line_periods_1d": line_periods,
    }


def main() -> int:
    t_start = time.perf_counter()
    salidas = (STUDY_DIR / "data" if (STUDY_DIR / "data").exists() else STUDY_DIR / "salidas")
    salidas.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # Block 1: d = 3 deep grid [0, 120]^3 for s in {1..16, 20}
    # ------------------------------------------------------------------
    d3_L = 120
    d3_steps = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 20]
    periodicity_steps = {2, 4, 5, 6, 8, 9, 11, 13}
    slice_save_steps = {2, 4, 6, 8, 9}

    d3_deep_results = []
    periodicity_results = []
    saved_slices: Dict[str, dict] = {}
    theorem3_L120_mismatches = -1

    print(f"=== T-020 BLOCK 1: d=3 on [0, {d3_L}]^3 ({(d3_L+1)**3:,} nodes/step) ===")
    for s in d3_steps:
        ts = time.perf_counter()
        M = s + 1
        k = odd_part(M)
        j = v2_valuation(M)
        need_grid = (s in periodicity_steps) or (s in slice_save_steps) or (s == 2)
        G, sm = solve_bounded_diagonal_nim_3d(s, d3_L, return_grid=need_grid)

        if s == 2:
            assert G is not None
            mism = 0
            for i in range(d3_L + 1):
                for jj in range(d3_L + 1):
                    row = G[i][jj]
                    for kk in range(d3_L + 1):
                        if row[kk] != closed_form_g_d3_s2(i, jj, kk):
                            mism += 1
            theorem3_L120_mismatches = mism
            assert mism == 0, f"Theorem 3 mismatch at L=120: {mism}"

        # Assert Theorems 1 & 2
        if is_g_preserving_step(s):
            assert sm.g_mismatch_count == 0 and sm.p_mismatch_count == 0
        else:
            assert sm.g_mismatch_count > 0
        if is_p_preserving_step(s):
            assert sm.p_mismatch_count == 0
        else:
            assert sm.p_mismatch_count > 0

        if s in periodicity_steps:
            assert G is not None
            pdiag = compute_periodicity_diagnostics(G, s, d3_L)
            periodicity_results.append(pdiag)

        if s in slice_save_steps:
            assert G is not None
            # Save compact slices for --plot-only figure generation
            sub_N = 60
            k_slice = 18 if s == 2 else 30
            slice_g = [[G[i][jj][k_slice] for jj in range(sub_N + 1)] for i in range(sub_N + 1)]
            slice_dg = [
                [1 if G[i][jj][k_slice] != nim_grundy_value((i, jj, k_slice), s) else 0 for jj in range(sub_N + 1)]
                for i in range(sub_N + 1)
            ]
            slice_dp = [
                [1 if (G[i][jj][k_slice] == 0) != (nim_grundy_value((i, jj, k_slice), s) == 0) else 0 for jj in range(sub_N + 1)]
                for i in range(sub_N + 1)
            ]
            saved_slices[str(s)] = {
                "k_fixed": k_slice,
                "max_ij": sub_N,
                "G": slice_g,
                "delta_G": slice_dg,
                "delta_P": slice_dp,
            }
            if s == 2:
                # Save 1D lines for Fig 2(b)
                saved_slices["2"]["lines_1d"] = {
                    f"j{jj}_k{kk}": [G[i][jj][kk] for i in range(49)]
                    for (jj, kk) in ((7, 11), (13, 20), (19, 25))
                }

        rec = {
            "s": s,
            "M": M,
            "odd_part_k": k,
            "v2_j": j,
            "regime": "I" if k == 1 else ("II" if k in (3, 5, 7) else "III"),
            "p_preserved_theory": is_p_preserving_step(s),
            "g_preserved_theory": is_g_preserving_step(s),
            "total_nodes": sm.total_nodes,
            "p_count": sm.p_count,
            "g_mismatch_count": sm.g_mismatch_count,
            "p_mismatch_count": sm.p_mismatch_count,
            "rho_G": round(sm.g_mismatch_count / sm.total_nodes, 6),
            "rho_P": round(sm.p_mismatch_count / sm.total_nodes, 6),
            "max_g": sm.max_g,
            "first_g_defect": list(sm.first_g_defect) if sm.first_g_defect else None,
            "first_p_defect": list(sm.first_p_defect) if sm.first_p_defect else None,
        }
        d3_deep_results.append(rec)
        dt = time.perf_counter() - ts
        print(
            f"  s={s:2d} (M={M:2d}={k}*2^{j}, Reg {rec['regime']:3s}): "
            f"rho_G={rec['rho_G']:.4f}, rho_P={rec['rho_P']:.4f}, maxG={sm.max_g:2d} [{dt:.2f}s]"
        )

    # ------------------------------------------------------------------
    # Block 2: d = 3 first-defect catalog for ALL non-Mersenne 2 <= s <= 36
    # ------------------------------------------------------------------
    print("\n=== T-020 BLOCK 2: d=3 First-Defect Catalog (non-Mersenne 2 <= s <= 36) ===")
    catalog_by_s = {r["s"]: r for r in d3_deep_results}
    defect_catalog = []
    for s in range(2, 37):
        if is_g_preserving_step(s):
            continue
        M = s + 1
        k = odd_part(M)
        j = v2_valuation(M)
        if s in catalog_by_s:
            r = catalog_by_s[s]
            fgd = r["first_g_defect"]
            fpd = r["first_p_defect"]
            box_used = d3_L
        else:
            box_used = 2 * s + 6
            _, sm = solve_bounded_diagonal_nim_3d(s, box_used, return_grid=False)
            assert sm.first_g_defect is not None
            if not is_p_preserving_step(s):
                assert sm.first_p_defect is not None
            else:
                assert sm.p_mismatch_count == 0
            fgd = list(sm.first_g_defect)
            fpd = list(sm.first_p_defect) if sm.first_p_defect else None

        # Theoretical witness layer bounds from Theorems 1 & 2
        thm2_witness_layer = 3 * M  # 2^j(k + (k+1) + (k-1)) = 3*k*2^j = 3*M
        thm1_witness_layer = None
        if k >= 9:
            # (2^j(k+3), 2^j(k+4), 7*2^j) -> 2^j(2k+14)
            thm1_witness_layer = (2 * k + 14) << j

        entry = {
            "s": s,
            "M": M,
            "odd_part_k": k,
            "v2_j": j,
            "regime": "II" if k in (3, 5, 7) else "III",
            "box_L": box_used,
            "first_g_layer": fgd[0],
            "first_g_coords": list(fgd[1]),
            "first_g_actual": fgd[2],
            "first_g_nim": fgd[3],
            "thm2_witness_layer": thm2_witness_layer,
            "first_p_layer": fpd[0] if fpd else None,
            "first_p_coords": list(fpd[1]) if fpd else None,
            "first_p_actual": fpd[2] if fpd else None,
            "thm1_witness_layer": thm1_witness_layer,
        }
        defect_catalog.append(entry)
        p_str = (
            f"L{entry['first_p_layer']} {tuple(entry['first_p_coords'])} G={entry['first_p_actual']}"
            if fpd
            else "NONE"
        )
        print(
            f"  s={s:2d} (k={k:2d}, j={j}): 1stG=L{entry['first_g_layer']:2d} {tuple(entry['first_g_coords'])} "
            f"G={entry['first_g_actual']:2d}(vs {entry['first_g_nim']:2d}) | 1stP={p_str}"
        )

    # ------------------------------------------------------------------
    # Block 3: d = 5 extended validation on [0, 7]^5 for s in {1..9}
    # ------------------------------------------------------------------
    print("\n=== T-020 BLOCK 3: d=5 on [0, 7]^5 for s in {1..9} ===")
    d5_results = []
    for s in range(1, 10):
        _, sm = solve_bounded_diagonal_nim_nd(5, s, 7)
        if is_g_preserving_step(s):
            assert sm.g_mismatch_count == 0 and sm.p_mismatch_count == 0
        if is_p_preserving_step(s):
            assert sm.p_mismatch_count == 0
        rec = {
            "s": s,
            "M": s + 1,
            "odd_part_k": odd_part(s + 1),
            "box_L": 7,
            "total_nodes": sm.total_nodes,
            "canonical_nodes": sm.canonical_nodes,
            "g_mismatch_count": sm.g_mismatch_count,
            "p_mismatch_count": sm.p_mismatch_count,
            "max_g": sm.max_g,
            "first_g_defect": list(sm.first_g_defect) if sm.first_g_defect else None,
        }
        d5_results.append(rec)
        print(f"  d=5, s={s}: g_mism={sm.g_mismatch_count:5d}, p_mism={sm.p_mismatch_count}, maxG={sm.max_g}")

    # ------------------------------------------------------------------
    # Block 4: Exhaustive parity/Kummer/modular checks up to s = 256
    # ------------------------------------------------------------------
    parity_audit = {}
    for k in (1, 3, 5, 7):
        odd_sets, pcols = find_parity_support_collisions(k)
        d7cols = find_modular_p_collisions(k, d=7)
        assert len(pcols) == 0 and len(d7cols) == 0
        parity_audit[str(k)] = {
            "odd_xor0_supports": len(odd_sets),
            "d7_collisions": len(d7cols),
        }

    kummer_matches = 0
    for s in range(1, 257):
        k = odd_part(s + 1)
        assert max_binomial_v2(s) == k.bit_length() - 1
        assert (max_binomial_v2(s) < 3) == is_p_preserving_step(s)
        kummer_matches += 1

    # Write CSV tables
    with open(salidas / "d3_L120_summary.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["s", "M", "odd_part_k", "v2_j", "regime", "total_nodes", "p_count",
                    "g_mismatch_count", "p_mismatch_count", "rho_G", "rho_P", "max_g"])
        for r in d3_deep_results:
            w.writerow([r["s"], r["M"], r["odd_part_k"], r["v2_j"], r["regime"], r["total_nodes"],
                        r["p_count"], r["g_mismatch_count"], r["p_mismatch_count"],
                        r["rho_G"], r["rho_P"], r["max_g"]])

    with open(salidas / "defect_catalog_d3.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["s", "M", "odd_part_k", "v2_j", "regime", "first_g_layer", "first_g_coords",
                    "first_g_actual", "first_g_nim", "thm2_witness_layer",
                    "first_p_layer", "first_p_coords", "first_p_actual", "thm1_witness_layer"])
        for e in defect_catalog:
            w.writerow([e["s"], e["M"], e["odd_part_k"], e["v2_j"], e["regime"], e["first_g_layer"],
                        str(tuple(e["first_g_coords"])), e["first_g_actual"], e["first_g_nim"],
                        e["thm2_witness_layer"], e["first_p_layer"],
                        str(tuple(e["first_p_coords"])) if e["first_p_coords"] else "",
                        e["first_p_actual"] if e["first_p_actual"] is not None else "",
                        e["thm1_witness_layer"] if e["thm1_witness_layer"] is not None else ""])

    with open(salidas / "periodicity_diagnostics_d3.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["s", "M", "m0", "L", "diag_shift_M_rate", "axial_shift_1M_rate",
                    "axial_shift_2M_rate", "axial_shift_3M_rate", "line_j5_k10_period", "line_j10_k20_period"])
        for p in periodicity_results:
            M = p["M"]
            ax = p["axial_shifts"]
            lmap = {(x["j"], x["k"]): x["period"] for x in p["line_periods_1d"]}
            w.writerow([
                p["s"], M, p["m0"], p["L"], p["diagonal_shift_M_rate"],
                ax.get(str(M), {}).get("rate", ""),
                ax.get(str(2 * M), {}).get("rate", ""),
                ax.get(str(3 * M), {}).get("rate", ""),
                lmap.get((5, 10), ""),
                lmap.get((10, 20), ""),
            ])

    elapsed = round(time.perf_counter() - t_start, 2)
    full_data = {
        "study_id": "OP-2026-10",
        "phase": "T-020_full_compute",
        "elapsed_seconds": elapsed,
        "d3_deep_L": d3_L,
        "theorem3_d3_s2_L120_mismatches": theorem3_L120_mismatches,
        "parity_audit_d7": parity_audit,
        "kummer_verified_max_s": kummer_matches,
        "d3_deep_results": d3_deep_results,
        "defect_catalog_d3": defect_catalog,
        "periodicity_diagnostics_d3": periodicity_results,
        "d5_L7_results": d5_results,
        "slices_for_plotting": saved_slices,
    }
    (salidas / "full_compute_data.json").write_text(json.dumps(full_data, indent=2), encoding="utf-8")

    # Build flat/nested SSOT summary_metrics.json for engine/build_math_macros.py
    d3_map = {r["s"]: r for r in d3_deep_results}
    pdiag_map = {p["s"]: p for p in periodicity_results}
    d5_map = {r["s"]: r for r in d5_results}

    summary_metrics = {
        "Grid": {
            "DThreeBoxL": d3_L,
            "DThreeTotalNodes": (d3_L + 1) ** 3,
            "DThreeCanonicalNodes": (d3_L + 1) * (d3_L + 2) * (d3_L + 3) // 6,
            "DThreeCatalogMaxS": 36,
            "DThreeCatalogNonMersenneCount": len(defect_catalog),
            "DFiveBoxL": 7,
            "DFiveTotalNodes": 8 ** 5,
            "KummerMaxS": kummer_matches,
            "ElapsedSec": elapsed,
        },
        "ThmOne": {
            "DSevenCollisions": 0,
            "KSevenOddSupports": parity_audit["7"]["odd_xor0_supports"],
            "FirstCollapseS": 8,
            "FirstCollapseLayer": d3_map[8]["first_p_defect"][0],
            "FirstCollapseGVal": d3_map[8]["first_p_defect"][2],
        },
        "ThmThree": {
            "STwoMismatches": theorem3_L120_mismatches,
            "STwoMaxG": d3_map[2]["max_g"],
            "STwoRhoG": f"{d3_map[2]['rho_G']:.4f}",
            "STwoDiagShiftDiffs": pdiag_map[2]["diagonal_shift_M_diffs"],
            "STwoAxialShiftThreeRate": f"{pdiag_map[2]['axial_shifts']['3']['rate']:.4f}",
        },
        "DThree": {
            "STwoRhoG": f"{d3_map[2]['rho_G']:.4f}",
            "SFourRhoG": f"{d3_map[4]['rho_G']:.4f}",
            "SFiveRhoG": f"{d3_map[5]['rho_G']:.4f}",
            "SSixRhoG": f"{d3_map[6]['rho_G']:.4f}",
            "SEightRhoG": f"{d3_map[8]['rho_G']:.4f}",
            "SEightRhoP": f"{d3_map[8]['rho_P']:.4f}",
            "SNineRhoG": f"{d3_map[9]['rho_G']:.4f}",
            "STenRhoG": f"{d3_map[10]['rho_G']:.4f}",
            "STenRhoP": f"{d3_map[10]['rho_P']:.4f}",
            "SElevenRhoG": f"{d3_map[11]['rho_G']:.4f}",
            "STwelveRhoG": f"{d3_map[12]['rho_G']:.4f}",
            "STwelveRhoP": f"{d3_map[12]['rho_P']:.4f}",
            "SThirteenRhoG": f"{d3_map[13]['rho_G']:.4f}",
            "SFourteenRhoG": f"{d3_map[14]['rho_G']:.4f}",
            "SFourteenRhoP": f"{d3_map[14]['rho_P']:.4f}",
            "SSixteenRhoG": f"{d3_map[16]['rho_G']:.4f}",
            "SSixteenRhoP": f"{d3_map[16]['rho_P']:.4f}",
            "STwentyRhoG": f"{d3_map[20]['rho_G']:.4f}",
            "STwentyRhoP": f"{d3_map[20]['rho_P']:.4f}",
            "SEightMaxG": d3_map[8]["max_g"],
            "STwentyMaxG": d3_map[20]["max_g"],
            "SEightFirstGVal": d3_map[8]["first_g_defect"][2],
            "SSixteenFirstGVal": d3_map[16]["first_g_defect"][2],
            "STwentyFirstGVal": d3_map[20]["first_g_defect"][2],
        },
        "Period": {
            "SFourDiagRate": f"{pdiag_map[4]['diagonal_shift_M_rate']:.4f}",
            "SFiveDiagRate": f"{pdiag_map[5]['diagonal_shift_M_rate']:.4f}",
            "SSixDiagRate": f"{pdiag_map[6]['diagonal_shift_M_rate']:.4f}",
            "SEightDiagRate": f"{pdiag_map[8]['diagonal_shift_M_rate']:.4f}",
            "SNineDiagRate": f"{pdiag_map[9]['diagonal_shift_M_rate']:.4f}",
            "SFourAxialOneRate": f"{pdiag_map[4]['axial_shifts']['5']['rate']:.4f}",
            "SSixAxialOneRate": f"{pdiag_map[6]['axial_shifts']['7']['rate']:.4f}",
            "SEightAxialOneRate": f"{pdiag_map[8]['axial_shifts']['9']['rate']:.4f}",
        },
        "DFive": {
            "STwoGMism": d5_map[2]["g_mismatch_count"],
            "SFourGMism": d5_map[4]["g_mismatch_count"],
            "SFiveGMism": d5_map[5]["g_mismatch_count"],
            "SSixGMism": d5_map[6]["g_mismatch_count"],
        },
    }
    (salidas / "summary_metrics.json").write_text(json.dumps(summary_metrics, indent=2), encoding="utf-8")
    print(f"\nT-020 full compute PASS in {elapsed:.2f}s -> salidas/full_compute_data.json & salidas/summary_metrics.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
