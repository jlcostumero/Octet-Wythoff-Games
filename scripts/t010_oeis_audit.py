#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
t010_oeis_audit.py — Exact Integer Sequence Extraction & OEIS Audit (via VPN 127.0.0.1:8888)
for OP-2026-10: Step-Bounded Odd-Pile Diagonal Nim.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from core.oeis_checker import query_oeis

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def odd_part(n: int) -> int:
    return n // (n & -n)


def compute_3d_bounded_diag(s: int, L: int):
    """Exact int-bitmask Sprague-Grundy solver on [0, L]^3 exploiting S_3 symmetry."""
    G = [[[0] * (L + 1) for _ in range(L + 1)] for _ in range(L + 1)]
    M = s + 1
    first_g_defect = None  # (layer, (i,j,k), g_actual, g_nim)
    first_p_defect = None  # (layer, (i,j,k), g_actual, g_nim)
    for i in range(L + 1):
        for j in range(i, L + 1):
            for k in range(j, L + 1):
                seen = 0
                for r in range(1, min(s, i) + 1):
                    seen |= 1 << G[i - r][j][k]
                for r in range(1, min(s, j) + 1):
                    seen |= 1 << G[i][j - r][k]
                for r in range(1, min(s, k) + 1):
                    seen |= 1 << G[i][j][k - r]
                for r in range(1, min(s, i) + 1):
                    seen |= 1 << G[i - r][j - r][k - r]
                g = ((~seen) & (seen + 1)).bit_length() - 1
                G[i][j][k] = G[i][k][j] = G[j][i][k] = G[j][k][i] = G[k][i][j] = G[k][j][i] = g
                gnim = (i % M) ^ (j % M) ^ (k % M)
                layer = i + j + k
                if g != gnim:
                    cand = (layer, (i, j, k), g, gnim)
                    if first_g_defect is None or cand[:2] < first_g_defect[:2]:
                        first_g_defect = cand
                if (g == 0) != (gnim == 0):
                    cand = (layer, (i, j, k), g, gnim)
                    if first_p_defect is None or cand[:2] < first_p_defect[:2]:
                        first_p_defect = cand
    return G, first_g_defect, first_p_defect


def main() -> int:
    study_dir = Path(__file__).resolve().parents[1]
    kb_dir = study_dir / "kb"
    kb_dir.mkdir(parents=True, exist_ok=True)

    # 1. Analytical sequences from Theorem 1
    p_preserving_M_with_1 = [m for m in range(1, 130) if odd_part(m) in (1, 3, 5, 7)]
    p_preserving_M = [m for m in range(2, 130) if odd_part(m) in (1, 3, 5, 7)]
    p_preserving_s = [s for s in range(1, 130) if odd_part(s + 1) in (1, 3, 5, 7)]
    p_collapsing_s = [s for s in range(1, 60) if odd_part(s + 1) >= 9]

    # 2. Classical XOR-zero cube counts |{(a,b,c) in [0, M-1]^3 : a^b^c = 0}|
    xor_zero_counts = []
    for M in range(1, 22):
        cnt = 0
        for a in range(M):
            for b in range(M):
                if (a ^ b) < M:
                    cnt += 1
        xor_zero_counts.append(cnt)

    # 3. Empirical exact defect sequences for non-Mersenne s up to s = 24
    non_mersenne_g_layers = []
    non_mersenne_g_vals = []
    non_mersenne_s_list = []
    collapsing_p_layers = []
    collapsing_s_list = []

    for s in range(2, 25):
        if (s & (s + 1)) == 0:
            continue  # Mersenne s = 2^j - 1
        L = max(32, 2 * s + 6)
        _, fgd, fpd = compute_3d_bounded_diag(s, L)
        assert fgd is not None, f"Expected G-defect at non-Mersenne s={s}"
        non_mersenne_s_list.append(s)
        non_mersenne_g_layers.append(fgd[0])
        non_mersenne_g_vals.append(fgd[2])
        if odd_part(s + 1) >= 9:
            assert fpd is not None, f"Expected P-defect at s={s}"
            collapsing_s_list.append(s)
            collapsing_p_layers.append(fpd[0])

    # 4. s=2 specific sequences on [0, 36]^3
    G2, _, _ = compute_3d_bounded_diag(2, 36)
    g2_diag = [G2[m][m][m] for m in range(25)]
    g2_defect_by_layer = []
    p2_count_by_layer = []
    for n in range(25):
        d_cnt = 0
        p_cnt = 0
        for i in range(min(n, 36) + 1):
            for j in range(min(n - i, 36) + 1):
                k = n - i - j
                if k <= 36:
                    if G2[i][j][k] == 0:
                        p_cnt += 1
                    if G2[i][j][k] != ((i % 3) ^ (j % 3) ^ (k % 3)):
                        d_cnt += 1
        g2_defect_by_layer.append(d_cnt)
        p2_count_by_layer.append(p_cnt)

    candidates = [
        ("p_preserving_moduli_from_1", "Integers M >= 1 with odd(M) in {1,3,5,7} (M = s+1 P-preserving moduli incl. M=1)", p_preserving_M_with_1[:16]),
        ("p_preserving_moduli_M", "Moduli M = s+1 >= 2 preserving 3-pile s-step Nim P-positions", p_preserving_M[:16]),
        ("p_preserving_steps_s", "Step bounds s >= 1 preserving odd-pile s-step Nim P-positions", p_preserving_s[:16]),
        ("p_collapsing_steps_s", "Step bounds s >= 1 breaking odd-pile s-step Nim P-positions (odd(s+1) >= 9)", p_collapsing_s[:16]),
        ("xor_zero_triples_mod_M", "Count of XOR-zero triples in {0..M-1}^3 (M >= 1)", xor_zero_counts[:15]),
        ("first_G_defect_layer_non_mersenne", f"Minimal L1 layer of first G-defect for non-Mersenne s={non_mersenne_s_list[:14]}", non_mersenne_g_layers[:14]),
        ("first_G_defect_value_non_mersenne", f"Grundy value at first G-defect for non-Mersenne s={non_mersenne_s_list[:14]}", non_mersenne_g_vals[:14]),
        ("first_P_collapse_layer", f"Minimal L1 layer of first P-collapse for s={collapsing_s_list[:10]}", collapsing_p_layers[:10]),
        ("s2_layer_P_counts", "Number of P-positions on layer i+j+k=n for s=2 (equals Q_2 layer count)", p2_count_by_layer[:16]),
        ("s2_layer_G_defect_counts", "Number of nodes on layer i+j+k=n where G_{B,2} != G_{Nim,2} (n=6..21)", g2_defect_by_layer[6:22]),
        ("s2_main_diagonal_G", "Main diagonal Sprague-Grundy sequence G_{B,2}(m,m,m) for m=0..20", g2_diag[:21]),
    ]

    audit_results = []
    for cid, desc, seq in candidates:
        time.sleep(0.4)
        res = query_oeis(seq, max_terms=min(12, len(seq)))
        entry = {
            "id": cid,
            "description": desc,
            "terms": seq,
            "oeis_query": res["query"],
            "oeis_hit_count": res["count"],
            "oeis_matches": res["matches"],
        }
        audit_results.append(entry)
        hit_str = ", ".join(f"{m['id']} ({m['name'][:55]})" for m in res["matches"][:3]) if res["matches"] else "NO MATCH (0 hits)"
        print(f"[{cid}]\n  terms: {seq[:14]}\n  OEIS ({res['count']}): {hit_str}\n")

    (kb_dir / "oeis_audit.json").write_text(json.dumps(audit_results, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
