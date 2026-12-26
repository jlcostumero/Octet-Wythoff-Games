# Exact 2-Adic P-Position Preservation and Sprague–Grundy Perturbations in Step-Bounded Odd-Pile Diagonal Nim (`OP-2026-10`)

[![License: CC BY 4.0](https://img.shields.io/badge/License-CC%20BY%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by/4.0/)
[![Code License: MIT](https://img.shields.io/badge/Code%20License-MIT-blue.svg)](LICENSE)

**Author:** José Luis Costumero Burgos ([ORCID: 0009-0009-6913-6954](https://orcid.org/0009-0009-6913-6954))  
**Study ID:** `OP-2026-10` (Octet-Pascal-Research Cluster; parent study `OP-2026-01`, Concept DOI [`10.5281/zenodo.25465861`](https://doi.org/10.5281/zenodo.25465861))

---

## Overview

This repository archives the complete manuscript, exact arbitrary-precision Python integer engines, dual `unittest`/`pytest` verification suites, exact CSV/JSON datasets, publication-grade vector figures, and SHA-256 cryptographic manifest for:

> **Exact $2$-Adic $\mathcal{P}$-Position Preservation and Sprague–Grundy Perturbations in Step-Bounded Odd-Pile Diagonal Nim**

In the impartial game $\Gamma_{d,s}$ played on an odd number of heaps $d = 2m+1 \ge 3$ with step bound $s \ge 1$, a player may remove $r \in \{1,\dots,s\}$ tokens from a single heap or remove the same number $r \in \{1,\dots,s\}$ simultaneously from all $d$ heaps. Writing $s + 1 = k \cdot 2^j$ with $k \ge 1$ odd and $j \ge 0$, we prove:

1. **Theorem 3.2 ($\mathcal{P}$-Position Preservation, all odd $d \ge 3$):** $\mathcal{P}_{d,s} = \mathcal{Q}_{d,s}$ if and only if $k \in \{1, 3, 5, 7\}$ (OEIS `A029750` / `A385396`).
2. **Theorem 3.4 (Sprague–Grundy Preservation, all odd $d \ge 3$):** $G_{d,s} \equiv G_{\mathrm{Nim},d,s}$ if and only if $k = 1$ ($s = 2^j - 1$, Mersenne step bounds).
3. **Theorem 3.6 (Closed Form for $d = 3, s = 2$):** $G_{3,2}(i,j,k) = 3 + (\min(i,j,k)\bmod 3)$ on $\{i\bmod 3, j\bmod 3, k\bmod 3\} = \{0,1,2\}$ and $G_{\mathrm{Nim},3,2}(i,j,k)$ otherwise, reconciling eventual $1$D period-$3$ locking with the absence of any global single-axis period in $\mathbb{Z}_{\ge 0}^3$.

---

## Repository Structure

```text
.
├── core/                  # Shared exact arithmetic & OEIS lookup modules
├── config/                # Frozen parametric specification (variants.yaml)
├── data/                  # Exact JSON/CSV datasets and summary_metrics.json (SSOT)
├── scripts/               # Exact integer Sprague-Grundy engine, T-015/T-020 compute & figure scripts
├── tests/                 # Dual unittest / pytest mathematical invariant test suite
├── audit/                 # Independent brute-force recalculation & SHA-256 manifest tools
├── kb/                    # Verified CrossRef/DataCite YAML registry & OEIS audit JSON
├── publication/
│   ├── paper_op2026_10.pdf    # Compiled manuscript (11 pages, Tectonic 0.17.0)
│   ├── paper_op2026_10.tex    # LaTeX source (amsthm, MSC 2020, 100% SSOT macros)
│   ├── metrics_macros.tex     # Auto-generated alphabetical TeX macros from data/summary_metrics.json
│   ├── references.bib         # 25 live-verified CrossRef/DataCite BibTeX entries
│   ├── manifest.json          # Cryptographic SHA-256 manifest
│   └── figures/               # Vector PDF + 300 dpi PNG figures (Fig. 1–4)
├── CITATION.cff
├── .zenodo.json
└── LICENSE
```

---

## Quick Reproduction

```bash
# 1. Run the dual unittest / pytest mathematical invariant suite
python -m unittest discover -s tests -v
# (or: pytest tests/)

# 2. Regenerate all 4 vector figures directly from archived exact JSON data (< 3 s)
python scripts/t020_build_figures.py --plot-only

# 3. Re-run the full exact integer computation ([0, 120]^3 + s <= 36 catalog + d = 5, ~27 s)
python scripts/t020_full_compute.py

# 4. Run independent brute-force QA recalculation (0 discrepancies)
python audit/t030_independent_recalc.py
```
