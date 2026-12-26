#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
grundy_engine.py — Exact Arbitrary-Precision Integer Sprague-Grundy Engine
for Step-Bounded Odd-Pile Diagonal Nim (OP-2026-10).

All arithmetic uses native Python arbitrary-precision `int` and bitmask `mex`
evaluation (`((~seen) & (seen + 1)).bit_length() - 1`), with zero `float64` or
fixed-width `int64` operations inside the core solver.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import reduce
from itertools import combinations_with_replacement
import math
import operator
from typing import Dict, List, Optional, Sequence, Tuple


def xor_tuple(values: Sequence[int]) -> int:
    """Return the bitwise XOR of a sequence of Python integers."""
    return reduce(operator.xor, (int(v) for v in values), 0)


def v2_valuation(n: int) -> int:
    """Return the 2-adic valuation v_2(n) for an integer n >= 1."""
    n = int(n)
    if n <= 0:
        raise ValueError(f"v2_valuation requires n >= 1, got {n}")
    return (n & -n).bit_length() - 1


def odd_part(n: int) -> int:
    """Return the odd part k = n / 2^{v_2(n)} of an integer n >= 1."""
    n = int(n)
    if n <= 0:
        raise ValueError(f"odd_part requires n >= 1, got {n}")
    return n >> v2_valuation(n)


def is_p_preserving_step(s: int) -> bool:
    """Analytical criterion of Theorem 1: odd(s + 1) in {1, 3, 5, 7}."""
    return odd_part(int(s) + 1) in (1, 3, 5, 7)


def is_g_preserving_step(s: int) -> bool:
    """Analytical criterion of Theorem 2: odd(s + 1) == 1 (Mersenne s = 2^j - 1)."""
    return odd_part(int(s) + 1) == 1


def max_binomial_v2(s: int) -> int:
    """Return max_{0 <= r <= s} v_2(binomial(s, r)) using exact integer binomials."""
    s = int(s)
    best = 0
    for r in range(s + 1):
        c = math.comb(s, r)
        v = v2_valuation(c)
        if v > best:
            best = v
    return best


def nim_grundy_value(coords: Sequence[int], s: Optional[int]) -> int:
    """Exact baseline Sprague-Grundy value of s-step d-pile Nim (or unbounded if s is None)."""
    if s is None:
        return xor_tuple(coords)
    m = int(s) + 1
    return xor_tuple(int(x) % m for x in coords)


def closed_form_g_d3_s2(i: int, j: int, k: int) -> int:
    """
    Exact closed-form Sprague-Grundy value for d = 3, s = 2 (Theorem 3):
      - If {i mod 3, j mod 3, k mod 3} == {0, 1, 2}: 3 + (min(i, j, k) mod 3)
      - Otherwise: (i mod 3) ^ (j mod 3) ^ (k mod 3)
    """
    ri, rj, rk = int(i) % 3, int(j) % 3, int(k) % 3
    if {ri, rj, rk} == {0, 1, 2}:
        return 3 + (min(int(i), int(j), int(k)) % 3)
    return ri ^ rj ^ rk


def find_modular_p_collisions(modulus_m: int, d: int = 3) -> List[Tuple[Tuple[int, ...], int, Tuple[int, ...]]]:
    """
    Exhaustively search sorted d-tuples in {0, ..., M-1}^d for cyclic diagonal XOR-zero
    collisions: xor(a) == 0 and xor((a_i - r) mod M) == 0 for some 1 <= r <= M-1.
    """
    m = int(modulus_m)
    d = int(d)
    collisions: List[Tuple[Tuple[int, ...], int, Tuple[int, ...]]] = []
    for tup in combinations_with_replacement(range(m), d):
        if xor_tuple(tup) == 0:
            for r in range(1, m):
                shifted = tuple((x - r) % m for x in tup)
                if xor_tuple(shifted) == 0:
                    collisions.append((tup, r, shifted))
    return collisions


def find_parity_support_collisions(k: int) -> Tuple[List[Tuple[int, ...]], List[Tuple[Tuple[int, ...], int, Tuple[int, ...]]]]:
    """
    Exhaustively enumerate all odd-cardinality subsets S subseteq {0, ..., k-1} with XOR(S) == 0,
    and verify whether any cyclic shift (S - r) mod k (1 <= r <= k-1) lands in the family.
    Covers sufficiency of Theorem 1 simultaneously for ALL odd d >= 3 when k <= 7.
    """
    k = int(k)
    odd_xor0_sets = set()
    for mask in range(1, 1 << k):
        elems = tuple(x for x in range(k) if (mask >> x) & 1)
        if (len(elems) & 1) == 1 and xor_tuple(elems) == 0:
            odd_xor0_sets.add(elems)

    collisions = []
    for s_set in sorted(odd_xor0_sets):
        for r in range(1, k):
            shifted = tuple(sorted((x - r) % k for x in s_set))
            if shifted in odd_xor0_sets:
                collisions.append((s_set, r, shifted))
    return sorted(odd_xor0_sets), collisions


def theorem1_necessity_witness(d: int, k: int, j: int) -> Tuple[Tuple[int, ...], int, Tuple[int, ...]]:
    """
    Construct and validate the explicit Q_{d,s}-breaking lattice move of Theorem 1
    for odd d >= 3, odd k >= 9, and j >= 0 (where s + 1 = k * 2^j).
    """
    if d < 3 or d % 2 == 0:
        raise ValueError("d must be odd and >= 3")
    if k < 9 or k % 2 == 0:
        raise ValueError("k must be odd and >= 9")
    m = k << j
    s = m - 1
    r = 6 << j
    base_mod = [3 << j, 4 << j, 7 << j] + [0] * (d - 3)
    p = tuple(x + m if x < r else x for x in base_mod)
    q = tuple(x - r for x in p)
    assert 1 <= r <= s
    assert all(x >= 0 for x in q)
    assert nim_grundy_value(p, s) == 0
    assert nim_grundy_value(q, s) == 0
    return p, r, q


def theorem2_necessity_witness(d: int, k: int, j: int) -> Tuple[Tuple[int, ...], int, Tuple[int, ...], int]:
    """
    Construct and validate the explicit G_{d,s}-breaking lattice move of Theorem 2
    for odd d >= 3, odd k >= 3, and j >= 0 (where s + 1 = k * 2^j):
      p = (2^j k, 2^j(k+1), 2^j(k-1), s+1, ..., s+1), r = 2^{j+1}.
    """
    if d < 3 or d % 2 == 0:
        raise ValueError("d must be odd and >= 3")
    if k < 3 or k % 2 == 0:
        raise ValueError("k must be odd and >= 3")
    m = k << j
    s = m - 1
    r = 1 << (j + 1)
    p = tuple([k << j, (k + 1) << j, (k - 1) << j] + [m] * (d - 3))
    q = tuple(x - r for x in p)
    assert 1 <= r <= s
    assert all(x >= 0 for x in q)
    gp = nim_grundy_value(p, s)
    gq = nim_grundy_value(q, s)
    assert gp == m and gq == m
    return p, r, q, gp


@dataclass
class GridSolveSummary:
    d: int
    s: Optional[int]
    box_L: int
    total_nodes: int
    canonical_nodes: int
    p_count: int
    g_mismatch_count: int
    p_mismatch_count: int
    max_g: int
    first_g_defect: Optional[Tuple[int, Tuple[int, ...], int, int]]
    first_p_defect: Optional[Tuple[int, Tuple[int, ...], int, int]]


def _multinomial_orbit_size(sorted_coords: Tuple[int, ...]) -> int:
    """Exact orbit size |S_d . coords| = d! / prod(mult_i!) in integer arithmetic."""
    d = len(sorted_coords)
    num = math.factorial(d)
    run = 1
    for idx in range(1, d):
        if sorted_coords[idx] == sorted_coords[idx - 1]:
            run += 1
        else:
            num //= math.factorial(run)
            run = 1
    num //= math.factorial(run)
    return num


def solve_bounded_diagonal_nim_3d(
    s: Optional[int], box_L: int, return_grid: bool = True
) -> Tuple[Optional[List[List[List[int]]]], GridSolveSummary]:
    """
    Exact S_3-symmetric 3D Sprague-Grundy solver on [0, box_L]^3 using Python `int` bitmasks.
    If s is None, solves the unbounded diagonal game (Variant A / Lemma 0).
    """
    L = int(box_L)
    step_cap = L if s is None else int(s)
    G = [[[0] * (L + 1) for _ in range(L + 1)] for _ in range(L + 1)]

    canonical_nodes = 0
    total_nodes = (L + 1) ** 3
    p_count = 0
    g_mismatch_count = 0
    p_mismatch_count = 0
    max_g = 0
    first_g_defect: Optional[Tuple[int, Tuple[int, ...], int, int]] = None
    first_p_defect: Optional[Tuple[int, Tuple[int, ...], int, int]] = None

    for i in range(L + 1):
        rmax_i = min(step_cap, i)
        for j in range(i, L + 1):
            rmax_j = min(step_cap, j)
            for k in range(j, L + 1):
                canonical_nodes += 1
                rmax_k = min(step_cap, k)
                seen = 0
                for r in range(1, rmax_i + 1):
                    seen |= 1 << G[i - r][j][k]
                for r in range(1, rmax_j + 1):
                    seen |= 1 << G[i][j - r][k]
                for r in range(1, rmax_k + 1):
                    seen |= 1 << G[i][j][k - r]
                for r in range(1, rmax_i + 1):
                    seen |= 1 << G[i - r][j - r][k - r]

                g = ((~seen) & (seen + 1)).bit_length() - 1
                G[i][j][k] = G[i][k][j] = G[j][i][k] = G[j][k][i] = G[k][i][j] = G[k][j][i] = g
                if g > max_g:
                    max_g = g

                coords = (i, j, k)
                weight = _multinomial_orbit_size(coords)
                if g == 0:
                    p_count += weight

                gnim = nim_grundy_value(coords, s)
                layer = i + j + k
                if g != gnim:
                    g_mismatch_count += weight
                    cand = (layer, coords, g, gnim)
                    if first_g_defect is None or cand[:2] < first_g_defect[:2]:
                        first_g_defect = cand
                if (g == 0) != (gnim == 0):
                    p_mismatch_count += weight
                    cand = (layer, coords, g, gnim)
                    if first_p_defect is None or cand[:2] < first_p_defect[:2]:
                        first_p_defect = cand

    summary = GridSolveSummary(
        d=3,
        s=s,
        box_L=L,
        total_nodes=total_nodes,
        canonical_nodes=canonical_nodes,
        p_count=p_count,
        g_mismatch_count=g_mismatch_count,
        p_mismatch_count=p_mismatch_count,
        max_g=max_g,
        first_g_defect=first_g_defect,
        first_p_defect=first_p_defect,
    )
    return (G if return_grid else None), summary


def solve_bounded_diagonal_nim_nd(
    d: int, s: Optional[int], box_L: int
) -> Tuple[Dict[Tuple[int, ...], int], GridSolveSummary]:
    """
    Exact S_d-symmetric d-dimensional Sprague-Grundy solver on [0, box_L]^d
    storing canonical non-decreasing tuples 0 <= x_1 <= ... <= x_d <= box_L.
    """
    d = int(d)
    L = int(box_L)
    step_cap = L if s is None else int(s)

    # Sort canonical states by L^1 sum so every predecessor is already evaluated.
    canonical_states = list(combinations_with_replacement(range(L + 1), d))
    canonical_states.sort(key=lambda t: (sum(t), t))

    G_canon: Dict[Tuple[int, ...], int] = {}
    p_count = 0
    g_mismatch_count = 0
    p_mismatch_count = 0
    max_g = 0
    first_g_defect: Optional[Tuple[int, Tuple[int, ...], int, int]] = None
    first_p_defect: Optional[Tuple[int, Tuple[int, ...], int, int]] = None

    for coords in canonical_states:
        seen = 0
        # Single-pile moves (skip duplicate coordinate values for speed)
        prev_val = -1
        for idx, val in enumerate(coords):
            if val == prev_val:
                continue
            prev_val = val
            rmax = min(step_cap, val)
            for r in range(1, rmax + 1):
                nxt = list(coords)
                nxt[idx] = val - r
                nxt.sort()
                seen |= 1 << G_canon[tuple(nxt)]

        # Main-diagonal moves (preserve sorted order automatically!)
        rmax_diag = min(step_cap, coords[0])
        for r in range(1, rmax_diag + 1):
            seen |= 1 << G_canon[tuple(x - r for x in coords)]

        g = ((~seen) & (seen + 1)).bit_length() - 1
        G_canon[coords] = g
        if g > max_g:
            max_g = g

        weight = _multinomial_orbit_size(coords)
        if g == 0:
            p_count += weight

        gnim = nim_grundy_value(coords, s)
        layer = sum(coords)
        if g != gnim:
            g_mismatch_count += weight
            cand = (layer, coords, g, gnim)
            if first_g_defect is None or cand[:2] < first_g_defect[:2]:
                first_g_defect = cand
        if (g == 0) != (gnim == 0):
            p_mismatch_count += weight
            cand = (layer, coords, g, gnim)
            if first_p_defect is None or cand[:2] < first_p_defect[:2]:
                first_p_defect = cand

    summary = GridSolveSummary(
        d=d,
        s=s,
        box_L=L,
        total_nodes=(L + 1) ** d,
        canonical_nodes=len(canonical_states),
        p_count=p_count,
        g_mismatch_count=g_mismatch_count,
        p_mismatch_count=p_mismatch_count,
        max_g=max_g,
        first_g_defect=first_g_defect,
        first_p_defect=first_p_defect,
    )
    return G_canon, summary
