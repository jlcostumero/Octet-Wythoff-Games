#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tests/test_core_invariants.py — Baseline Mathematical Invariant Tests for core/recurrence_engine.py.
"""
import math
from fractions import Fraction

from core.recurrence_engine import extract_sequences, run_unified_recurrence


def test_classic_pascal_alpha_zero():
    """For (gamma=1, beta=0, alpha=0): S_0(n) = 3^n and C_0(m) = (3m)! / (m!)^3."""
    summaries, layers = run_unified_recurrence(max_n=18, gamma=1, beta=0, alpha=0, store_layers={6, 12})
    s_seq, c_seq = extract_sequences(summaries)

    for n, val in enumerate(s_seq):
        assert val == 3**n, f"Layer {n}: expected {3**n}, got {val}"

    for m, val in enumerate(c_seq):
        expected = math.factorial(3 * m) // (math.factorial(m) ** 3)
        assert val == expected, f"Central m={m}: expected {expected}, got {val}"

    # Verify exact S_3 permutation symmetry on layer 12
    layer12 = layers[12]
    for (i, j), v in layer12.items():
        k = 12 - i - j
        assert layer12[(j, i)] == v
        assert layer12[(i, k)] == v
        assert layer12[(k, j)] == v


def test_kummer_lucas_mod2_baseline():
    """For alpha=0, p=2: N_{0,2}(n) = 3^(popcount(n))."""
    summaries, _ = run_unified_recurrence(max_n=32, gamma=1, beta=0, alpha=0, modulus=2)
    for s in summaries:
        expected = 3 ** bin(s.n).count("1")
        assert s.nonzero_count == expected, f"n={s.n}: expected {expected}, got {s.nonzero_count}"


def test_alpha_4_layer_sum_and_positivity():
    """
    For alpha=4:
      1. S_4(n) satisfies S_4(n) = 3 S_4(n-1) - 4 S_4(n-3) with closed form ((3n+5)*2^n + 4*(-1)^n)/9?
         Check exact 1D recurrence for all n >= 3.
      2. By Szego / Gillis-Reznick-Zeilberger, all V_4(i,j,k) >= 0 (no negative entries).
    """
    summaries, _ = run_unified_recurrence(max_n=21, gamma=1, beta=0, alpha=4)
    s_seq, _ = extract_sequences(summaries)
    for n in range(3, len(s_seq)):
        assert s_seq[n] == 3 * s_seq[n - 1] - 4 * s_seq[n - 3]
    for s in summaries:
        assert s.negative_count == 0, f"Unexpected negative entry at n={s.n} for alpha=4"


def test_alpha_5_sign_nucleation():
    """For alpha=5 > 4, negative entries must nucleate in the pyramid."""
    summaries, _ = run_unified_recurrence(max_n=24, gamma=1, beta=0, alpha=5)
    total_neg = sum(s.negative_count for s in summaries)
    assert total_neg > 0, "Expected negative entries to nucleate for alpha=5"


def test_dual_fluorite_pure_and_exact_scaling():
    """
    For SPEC_01 (gamma=1, beta=1, alpha=0): S_O(n) = 3 S_O(n-1) + 3 S_O(n-2).
    For critical beta_c = -3/4: exact integer scaling (gamma=2, beta=-3) must equal
    (gamma=1, beta=-3/4) * 2^n identically!
    """
    sum_pure, _ = run_unified_recurrence(max_n=15, gamma=1, beta=1, alpha=0)
    s_pure, _ = extract_sequences(sum_pure)
    for n in range(2, len(s_pure)):
        assert s_pure[n] == 3 * s_pure[n - 1] + 3 * s_pure[n - 2]

    sum_frac, _ = run_unified_recurrence(max_n=12, gamma=Fraction(1), beta=Fraction(-3, 4), alpha=Fraction(0))
    sum_int, _ = run_unified_recurrence(max_n=12, gamma=2, beta=-3, alpha=0)
    for sf, si in zip(sum_frac, sum_int):
        assert sf.layer_sum * (2**sf.n) == si.layer_sum
        if sf.central_value is not None:
            assert sf.central_value * (2**sf.n) == si.central_value
