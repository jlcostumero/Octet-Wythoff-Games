#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_op10_invariants.py — Dual unittest / pytest Mathematical Invariant Test Suite
for OP-2026-10: Step-Bounded Odd-Pile Diagonal Nim.

Compatible with both `python -m unittest` (Windows without pytest) and `pytest`.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

STUDY_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = STUDY_DIR.parents[1] if len(STUDY_DIR.parents) >= 2 else STUDY_DIR
SCRIPTS_DIR = STUDY_DIR / "scripts"
for p in (str(STUDY_DIR), str(REPO_ROOT), str(SCRIPTS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import tests.test_core_invariants as core_tests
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
    theorem1_necessity_witness,
    theorem2_necessity_witness,
)


class TestCoreMonorepoRegression(unittest.TestCase):
    """Ensure shared core/recurrence_engine.py invariants remain 100% PASS."""

    def test_core_classic_pascal_alpha_zero(self):
        core_tests.test_classic_pascal_alpha_zero()

    def test_core_kummer_lucas_mod2(self):
        core_tests.test_kummer_lucas_mod2_baseline()

    def test_core_alpha_4_positivity(self):
        core_tests.test_alpha_4_layer_sum_and_positivity()

    def test_core_alpha_5_sign_nucleation(self):
        core_tests.test_alpha_5_sign_nucleation()

    def test_core_dual_fluorite_scaling(self):
        core_tests.test_dual_fluorite_pure_and_exact_scaling()


class TestOP10BoundedDiagonalNimInvariants(unittest.TestCase):
    """Exact integer invariant tests for OP-2026-10 (Theorems 1-3, Lemma 0, OEIS)."""

    def test_boundary_reduction_and_s3_symmetry(self):
        """On x_d = 0, diagonal moves are blocked so G reduces identically to (d-1)-pile s-step Nim."""
        for s in (1, 2, 4, 8):
            G, _ = solve_bounded_diagonal_nim_3d(s, 18, return_grid=True)
            assert G is not None
            m = s + 1
            for i in range(19):
                for j in range(19):
                    expected = (i % m) ^ (j % m)
                    self.assertEqual(G[i][j][0], expected)
                    self.assertEqual(G[i][0][j], expected)
                    self.assertEqual(G[0][i][j], expected)
            # Full S_3 permutation symmetry
            for i in range(10):
                for j in range(10):
                    for k in range(10):
                        v = G[i][j][k]
                        self.assertEqual(G[i][k][j], v)
                        self.assertEqual(G[j][i][k], v)
                        self.assertEqual(G[j][k][i], v)
                        self.assertEqual(G[k][i][j], v)
                        self.assertEqual(G[k][j][i], v)

    def test_berge_kernel_property_of_p_positions(self):
        """P-positions must satisfy internal independence and external domination under M_{3,s}."""
        for s in (1, 2, 3, 4, 8, 9):
            L = 16
            G, _ = solve_bounded_diagonal_nim_3d(s, L, return_grid=True)
            assert G is not None
            for i in range(L + 1):
                for j in range(L + 1):
                    for k in range(L + 1):
                        opts = []
                        for r in range(1, min(s, i) + 1):
                            opts.append(G[i - r][j][k])
                        for r in range(1, min(s, j) + 1):
                            opts.append(G[i][j - r][k])
                        for r in range(1, min(s, k) + 1):
                            opts.append(G[i][j][k - r])
                        for r in range(1, min(s, i, j, k) + 1):
                            opts.append(G[i - r][j - r][k - r])
                        if G[i][j][k] == 0:
                            self.assertNotIn(0, opts, f"Internal stability failed at s={s}, {(i,j,k)}")
                        else:
                            self.assertIn(0, opts, f"External domination failed at s={s}, {(i,j,k)}")

    def test_lemma0_unbounded_odd_pile_nim_rigidity(self):
        """Lemma 0: for s = infinity, G_{d,inf}(x) == XOR(x) on d=3 [0,32]^3 and d=5 [0,5]^5."""
        _, sum3 = solve_bounded_diagonal_nim_3d(None, 32, return_grid=False)
        self.assertEqual(sum3.g_mismatch_count, 0)
        self.assertEqual(sum3.p_mismatch_count, 0)

        _, sum5 = solve_bounded_diagonal_nim_nd(5, None, 5)
        self.assertEqual(sum5.g_mismatch_count, 0)
        self.assertEqual(sum5.p_mismatch_count, 0)

    def test_theorem1_sufficiency_d7_and_parity_supports(self):
        """Theorem 1 sufficiency for ALL odd d >= 3: exhaustive d=7 and parity-support check for k in {1,3,5,7}."""
        expected_set_counts = {1: 1, 3: 1, 5: 2, 7: 8}
        for k in (1, 3, 5, 7):
            odd_sets, parity_cols = find_parity_support_collisions(k)
            self.assertEqual(len(odd_sets), expected_set_counts[k])
            self.assertEqual(len(parity_cols), 0, f"Unexpected parity collision at k={k}")
            # Exhaustive d=7 tuple check (covers all odd d >= 3 by pair cancellation/embedding)
            d7_cols = find_modular_p_collisions(k, d=7)
            self.assertEqual(len(d7_cols), 0, f"Unexpected d=7 collision at k={k}")

    def test_theorem1_necessity_universal_witness_all_odd_d(self):
        """Theorem 1 necessity: universal witness (3,4,7,0,...,0)*2^j with r=6*2^j for odd k >= 9 and odd d >= 3."""
        for d in (3, 5, 7, 9):
            for k in range(9, 102, 2):
                for j in range(0, 7):
                    p, r, q = theorem1_necessity_witness(d, k, j)
                    s = (k << j) - 1
                    self.assertEqual(len(p), d)
                    self.assertEqual(nim_grundy_value(p, s), 0)
                    self.assertEqual(nim_grundy_value(q, s), 0)
                    self.assertTrue(1 <= r <= s)

    def test_theorem2_mersenne_sufficiency_and_universal_necessity_witness(self):
        """Theorem 2: G_{d,s} == G_{Nim,d,s} iff k = 1 (s = 2^j - 1) for odd d >= 3."""
        # Sufficiency in d = 3, 5, 7
        for s in (1, 3, 7, 15):
            _, s3 = solve_bounded_diagonal_nim_3d(s, 24, return_grid=False)
            self.assertEqual(s3.g_mismatch_count, 0)
            self.assertEqual(s3.p_mismatch_count, 0)
        for s in (1, 3):
            _, s5 = solve_bounded_diagonal_nim_nd(5, s, 4)
            self.assertEqual(s5.g_mismatch_count, 0)
            _, s7 = solve_bounded_diagonal_nim_nd(7, s, 3)
            self.assertEqual(s7.g_mismatch_count, 0)

        # Necessity witness across odd d in {3,5,7,9}, odd k in [3..101], j in [0..6]
        for d in (3, 5, 7, 9):
            for k in range(3, 102, 2):
                for j in range(0, 7):
                    p, r, q, val = theorem2_necessity_witness(d, k, j)
                    m = k << j
                    self.assertEqual(val, m)
                    self.assertEqual(nim_grundy_value(p, m - 1), m)
                    self.assertEqual(nim_grundy_value(q, m - 1), m)
                    self.assertEqual(r, 1 << (j + 1))

    def test_theorem3_closed_form_d3_s2_and_periodicity_structure(self):
        """Theorem 3: exact closed form G_{3,2} on [0, 40]^3, 1D period 3, (3,3,3) period, no axial period."""
        L = 40
        G, summary = solve_bounded_diagonal_nim_3d(2, L, return_grid=True)
        assert G is not None
        self.assertEqual(summary.p_mismatch_count, 0)
        self.assertEqual(summary.max_g, 5)
        for i in range(L + 1):
            for j in range(L + 1):
                for k in range(L + 1):
                    self.assertEqual(G[i][j][k], closed_form_g_d3_s2(i, j, k))
        # Exact (3,3,3) diagonal periodicity
        for i in range(L - 2):
            for j in range(L - 2):
                for k in range(L - 2):
                    self.assertEqual(G[i + 3][j + 3][k + 3], G[i][j][k])
        # Eventual 1D period 3 for fixed (j, k) when i >= min(j, k)
        for j in range(0, 15):
            for k in range(0, 15):
                m_jk = min(j, k)
                for i in range(m_jk, L - 2):
                    self.assertEqual(G[i + 3][j][k], G[i][j][k])
        # Non-periodicity under any single-axis shift (T, 0, 0) on [6, L]^3 for T in {3,6,9,12,15,18}
        for T in (3, 6, 9, 12, 15, 18):
            diffs = sum(
                1
                for i in range(6, L + 1 - T)
                for j in range(6, L + 1)
                for k in range(6, L + 1)
                if G[i + T][j][k] != G[i][j][k]
            )
            self.assertGreater(diffs, 0, f"Unexpected single-axis period T={T} in s=2")

    def test_oeis_baselines_and_kummer_observation(self):
        """Verify OEIS A029750, A385396 (Kummer remark), A236305, and A010872."""
        a029750_expected = [1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 14, 16, 20, 24, 28, 32]
        a029750_actual = [m for m in range(1, 33) if odd_part(m) in (1, 3, 5, 7)]
        self.assertEqual(a029750_actual, a029750_expected)

        a385396_expected = [1, 2, 3, 4, 5, 6, 7, 9, 11, 13, 15, 19, 23, 27, 31]
        a385396_actual = [s for s in range(1, 32) if is_p_preserving_step(s)]
        self.assertEqual(a385396_actual, a385396_expected)

        # Observation 1 (Kummer): max_r v_2(binom(s, r)) == floor(log2(odd(s+1))) < 3 <=> is_p_preserving_step(s)
        for s in range(1, 129):
            k = odd_part(s + 1)
            v2_max = max_binomial_v2(s)
            self.assertEqual(v2_max, k.bit_length() - 1)
            self.assertEqual(v2_max < 3, is_p_preserving_step(s))

        # OEIS A236305: |{(a,b,c) in [0, M-1]^3 : a^b^c = 0}|
        a236305_expected = [1, 4, 7, 16, 19, 28, 43, 64, 67, 76, 91, 112]
        for idx, expected_cnt in enumerate(a236305_expected, start=1):
            _, s3 = solve_bounded_diagonal_nim_3d(idx - 1 if idx > 1 else None, idx - 1, return_grid=False)
            if idx > 1 and is_p_preserving_step(idx - 1):
                self.assertEqual(s3.p_count, expected_cnt)

        # OEIS A010872: G_{3,2}(m, m, m) = m mod 3
        G2, _ = solve_bounded_diagonal_nim_3d(2, 20, return_grid=True)
        assert G2 is not None
        self.assertEqual([G2[m][m][m] for m in range(21)], [m % 3 for m in range(21)])


if __name__ == "__main__":
    unittest.main()
