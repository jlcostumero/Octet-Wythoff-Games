#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
t020_build_figures.py — Publication-Grade Vector Figures (PDF + 300 dpi PNG) for OP-2026-10.

Supports `--plot-only` (default behavior: reads strictly from salidas/full_compute_data.json
so figures can be regenerated in < 3 seconds without recomputing the [0, 120]^3 tensors).
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

STUDY_DIR = Path(__file__).resolve().parents[1]
SALIDAS = (STUDY_DIR / "data" if (STUDY_DIR / "data").exists() else STUDY_DIR / "salidas")
FIG_DIR = STUDY_DIR / "publication" / "figures"

# Clean academic typography & Okabe-Ito colorblind-safe palette
plt.rcParams.update({
    "font.family": "serif",
    "font.size": 9.5,
    "axes.titlesize": 10.5,
    "axes.labelsize": 9.5,
    "legend.fontsize": 8.2,
    "xtick.labelsize": 8.5,
    "ytick.labelsize": 8.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.06,
    "pdf.fonttype": 42,
})

C_BLUE = "#0072B2"
C_ORANGE = "#E69F00"
C_VERM = "#D55E00"
C_GREEN = "#009E73"
C_PURPLE = "#CC79A7"
C_GREY = "#555555"


def strip_png_text_chunks(png_path: Path) -> None:
    """Remove all eXIf/tEXt/iTXt/zTXt metadata chunks from a PNG file deterministically."""
    data = png_path.read_bytes()
    out = bytearray(data[:8])
    pos = 8
    while pos < len(data):
        ln = struct.unpack(">I", data[pos:pos + 4])[0]
        ctype = data[pos + 4:pos + 8]
        chunk = data[pos:pos + 12 + ln]
        pos += 12 + ln
        if ctype not in (b"eXIf", b"tEXt", b"iTXt", b"zTXt"):
            out.extend(chunk)
    png_path.write_bytes(bytes(out))


def save_dual(fig: plt.Figure, stem: str) -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / f"{stem}.pdf", format="pdf", metadata={"Creator": "", "Producer": "", "Title": ""})
    png_path = FIG_DIR / f"{stem}.png"
    fig.savefig(png_path, format="png", dpi=300, metadata={"Software": None})
    strip_png_text_chunks(png_path)
    plt.close(fig)
    print(f"[FIG] Saved {stem}.pdf and {stem}.png (0 PNG metadata chunks)")


def build_fig1(data: dict) -> None:
    """Fig 1: Exact 2-adic (j, k) classification map + discrepancy fractions rho_G and rho_P on [0, 120]^3."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0), gridspec_kw={"width_ratios": [1.05, 1.15]})

    # Panel (a): (j, k) 2-adic grid for M = s + 1 = k * 2^j <= 64
    j_vals = list(range(0, 7))
    k_vals = list(range(1, 20, 2))
    for j in j_vals:
        for k in k_vals:
            M = k << j
            s = M - 1
            if s < 1 or s > 64:
                continue
            if k == 1:
                col, mk, sz = C_BLUE, "o", 95
            elif k in (3, 5, 7):
                col, mk, sz = C_ORANGE, "s", 90
            else:
                col, mk, sz = C_VERM, "^", 85
            ax1.scatter(j, k, color=col, marker=mk, s=sz, edgecolors="black", linewidths=0.6, zorder=4)
            ax1.text(j, k + 0.55, f"$s={s}$", ha="center", va="bottom", fontsize=6.6, color="#222222")

    ax1.axhline(8.0, color=C_VERM, linestyle="--", linewidth=1.1, alpha=0.85, zorder=2)
    ax1.text(3.35, 8.35, r"Collapse threshold $k \geq 9$ ($s^* = 8$)", fontsize=7.8, color=C_VERM, fontweight="bold")
    ax1.set_xticks(j_vals)
    ax1.set_yticks(k_vals)
    ax1.set_xlim(-0.5, 6.5)
    ax1.set_ylim(0.0, 20.5)
    ax1.set_xlabel(r"$2$-adic valuation $j = v_2(s+1)$")
    ax1.set_ylabel(r"Odd part $k = \operatorname{odd}(s+1)$")
    ax1.set_title(r"(a) Exact $2$-adic classification ($s+1 = k\cdot 2^j$, all odd $d \geq 3$)")
    ax1.grid(True, linestyle=":", alpha=0.35)
    handles = [
        mpatches.Patch(color=C_BLUE, label=r"Regime I ($k=1$): $G \equiv G_{\mathrm{Nim}}$ and $\mathcal{P}=\mathcal{Q}$"),
        mpatches.Patch(color=C_ORANGE, label=r"Regime II ($k\in\{3,5,7\}$): $\mathcal{P}=\mathcal{Q}$, $G \neq G_{\mathrm{Nim}}$"),
        mpatches.Patch(color=C_VERM, label=r"Regime III ($k\geq 9$): $\mathcal{P} \neq \mathcal{Q}$ and $G \neq G_{\mathrm{Nim}}$"),
    ]
    ax1.legend(handles=handles, loc="upper right", frameon=True, framealpha=0.92)

    # Panel (b): rho_G and rho_P on [0, 120]^3 for s in {1..16, 20}
    res = data["d3_deep_results"]
    xs = np.arange(len(res))
    s_labels = [str(r["s"]) for r in res]
    rho_g = [r["rho_G"] for r in res]
    rho_p = [r["rho_P"] for r in res]
    bar_cols = [C_BLUE if r["regime"] == "I" else (C_ORANGE if r["regime"] == "II" else C_VERM) for r in res]

    ax2.bar(xs - 0.18, rho_g, width=0.36, color=bar_cols, edgecolor="black", linewidth=0.5, label=r"$\rho_G(s; L=120)$")
    ax2.bar(xs + 0.18, rho_p, width=0.36, color="#333333", edgecolor="black", linewidth=0.5, hatch="//", label=r"$\rho_{\mathcal{P}}(s; L=120)$")
    ax2.set_xticks(xs)
    ax2.set_xticklabels(s_labels)
    ax2.set_xlabel(r"Step bound $s$")
    ax2.set_ylabel(r"Discrepancy fraction on $[0, 120]^3$")
    ax2.set_title(r"(b) Exact discrepancy fractions ($d=3$, $1{,}771{,}561$ nodes)")
    ax2.set_ylim(0, max(rho_g) * 1.18)
    ax2.grid(True, axis="y", linestyle=":", alpha=0.4)
    ax2.legend(loc="upper left", frameon=True, framealpha=0.92)

    fig.tight_layout()
    save_dual(fig, "fig1_classification_map")


def build_fig2(data: dict) -> None:
    """Fig 2: Theorem 3 closed-form geometry for d=3, s=2 (cone crease + 1D eventual period-3 locking)."""
    s2 = data["slices_for_plotting"]["2"]
    G_slice = np.array(s2["G"], dtype=int)[:49, :49]
    k_fix = s2["k_fixed"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.1), gridspec_kw={"width_ratios": [1.05, 1.15]})

    # Panel (a): Heatmap of G_{3,2}(i, j, k=18) highlighting values 3, 4, 5 and cone creases
    cmap = matplotlib.colors.ListedColormap(["#F5F5F5", "#B3CDE3", "#6497B1", "#FDBF6F", "#FF7F00", "#B10026"])
    bounds = [-0.5, 0.5, 1.5, 2.5, 3.5, 4.5, 5.5]
    norm = matplotlib.colors.BoundaryNorm(bounds, cmap.N)
    im = ax1.imshow(G_slice.T, origin="lower", cmap=cmap, norm=norm, interpolation="nearest")
    # Draw cone creases i = j (for i <= k_fix), i = k_fix (for j >= k_fix), j = k_fix (for i >= k_fix)
    ax1.plot([0, k_fix], [0, k_fix], color="black", linestyle="--", linewidth=1.2)
    ax1.plot([k_fix, k_fix], [k_fix, 48], color="black", linestyle="--", linewidth=1.2)
    ax1.plot([k_fix, 48], [k_fix, k_fix], color="black", linestyle="--", linewidth=1.2)
    ax1.text(4.5, 37, r"$\min = i$", fontsize=8.2, bbox=dict(boxstyle="round,pad=0.2", fc="white", alpha=0.85))
    ax1.text(33, 6.5, r"$\min = j$", fontsize=8.2, bbox=dict(boxstyle="round,pad=0.2", fc="white", alpha=0.85))
    ax1.text(28, 37, r"$\min = k=18$", fontsize=8.2, bbox=dict(boxstyle="round,pad=0.2", fc="white", alpha=0.85))
    cbar = fig.colorbar(im, ax=ax1, ticks=[0, 1, 2, 3, 4, 5], fraction=0.046, pad=0.04)
    cbar.set_label(r"$G_{3,2}(i, j, 18)$")
    ax1.set_xlabel(r"Pile $i$")
    ax1.set_ylabel(r"Pile $j$")
    ax1.set_title(r"(a) Exact slice $G_{3,2}(i, j, 18)$ and $\min(i,j,k)$ cone creases")

    # Panel (b): 1D lines i -> G_{3,2}(i, j, k) showing finite transient i < min(j, k) and exact period-3 tail
    lines = s2["lines_1d"]
    configs = [
        ("j7_k11", r"$(j,k)=(7,11)$, $\min(j,k)=7$", 7, C_BLUE, 0.0),
        ("j13_k20", r"$(j,k)=(13,20)$, $\min(j,k)=13$", 13, C_ORANGE, 6.5),
        ("j19_k25", r"$(j,k)=(19,25)$, $\min(j,k)=19$", 19, C_GREEN, 13.0),
    ]
    xs = np.arange(49)
    for key, label, mjk, col, offset in configs:
        ys = np.array(lines[key], dtype=float) + offset
        ax2.step(xs, ys, where="mid", color=col, linewidth=1.35, label=label)
        ax2.axvline(mjk, color=col, linestyle=":", linewidth=1.1, alpha=0.8)
        ax2.scatter([mjk], [ys[mjk]], color=col, s=36, zorder=5, edgecolors="black", linewidths=0.5)

    ax2.set_xlabel(r"Free pile $i$")
    ax2.set_ylabel(r"$G_{3,2}(i, j, k)$ (vertically offset by $+6.5$ per curve)")
    ax2.set_title(r"(b) Eventual $1$D period-$3$ locking for $i \geq \min(j,k)$")
    ax2.set_xlim(0, 48)
    ax2.set_ylim(-0.5, 19.8)
    ax2.grid(True, axis="x", linestyle=":", alpha=0.35)
    ax2.legend(loc="upper right", frameon=True, framealpha=0.92)

    fig.tight_layout()
    save_dual(fig, "fig2_theorem3_s2_geometry")


def build_fig3(data: dict) -> None:
    """Fig 3: First-defect catalog for all non-Mersenne 2 <= s <= 36."""
    cat = data["defect_catalog_d3"]
    s_all = [e["s"] for e in cat]
    g_layers = [e["first_g_layer"] for e in cat]
    thm2_ub = [e["thm2_witness_layer"] for e in cat]
    p_entries = [e for e in cat if e["first_p_layer"] is not None]
    s_p = [e["s"] for e in p_entries]
    p_layers = [e["first_p_layer"] for e in p_entries]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))

    # Panel (a): Minimal L1 layers vs s + Theorem 3.4 upper bound 3(s+1)
    ax1.plot(s_all, thm2_ub, linestyle="--", color=C_GREY, linewidth=1.1, label=r"Thm. 3.4 witness layer $3(s+1)$")
    ax1.plot(s_all, g_layers, marker="o", markersize=4.5, color=C_BLUE, linewidth=1.3, label=r"1st $G$-defect layer $n_{\min}^{\mathcal{G}}(s)$")
    ax1.plot(s_p, p_layers, marker="^", markersize=5.0, color=C_VERM, linewidth=1.3, label=r"1st $\mathcal{P}$-collapse layer $n_{\min}^{\mathcal{P}}(s)$")
    ax1.set_xlabel(r"Non-Mersenne step bound $s \in [2, 36]$")
    ax1.set_ylabel(r"Minimal $L^1$ layer $i+j+k$")
    ax1.set_title(r"(a) First defect and $\mathcal{P}$-collapse layers ($d=3$)")
    ax1.grid(True, linestyle=":", alpha=0.4)
    ax1.legend(loc="upper left", frameon=True, framealpha=0.92)

    # Panel (b): Grundy value vs baseline Nim value at first G-defect
    g_vals = [e["first_g_actual"] for e in cat]
    gnim_vals = [e["first_g_nim"] for e in cat]

    ax2.scatter(s_all, g_vals, color=C_BLUE, s=38, zorder=4, label=r"Actual $G_{3,s}$ at 1st defect")
    ax2.scatter(s_all, gnim_vals, color=C_ORANGE, marker="x", s=36, zorder=4, label=r"Baseline $G_{\mathrm{Nim},3,s}$")

    # Annotate s=8, 16, 20 jumps (clean non-overlapping placement)
    for target_s, dx, dy in [(8, 0.9, -4.5), (16, -6.2, -7.0), (20, 2.8, -5.5)]:
        e = next(x for x in cat if x["s"] == target_s)
        ax2.annotate(
            f"$s={target_s}$: $G={e['first_g_actual']}$",
            xy=(target_s, e["first_g_actual"]),
            xytext=(target_s + dx, e["first_g_actual"] + dy),
            fontsize=7.6,
            arrowprops=dict(arrowstyle="->", color=C_VERM, lw=0.9),
            color=C_VERM,
        )

    ax2.set_xlabel(r"Non-Mersenne step bound $s \in [2, 36]$")
    ax2.set_ylabel(r"Sprague–Grundy value at 1st defect")
    ax2.set_title(r"(b) Sprague–Grundy values at first $G$-defect")
    ax2.set_ylim(0, max(g_vals) * 1.18)
    ax2.grid(True, linestyle=":", alpha=0.4)
    ax2.legend(loc="upper left", frameon=True, framealpha=0.92)

    fig.tight_layout()
    save_dual(fig, "fig3_defect_catalog_and_scaling")


def build_fig4(data: dict) -> None:
    """Fig 4: Regime II (s=4, 9) vs Regime III (s=8) 2D slices at k=30 + M4 shift-mismatch rates."""
    slices = data["slices_for_plotting"]
    pdiags = data["periodicity_diagnostics_d3"]

    fig, axes = plt.subplots(1, 4, figsize=(12.2, 3.2), gridspec_kw={"width_ratios": [1, 1, 1, 1.35]})

    cmap_3 = matplotlib.colors.ListedColormap(["#F7F7F7", "#FDBF6F", "#D55E00"])
    norm_3 = matplotlib.colors.BoundaryNorm([-0.5, 0.5, 1.5, 2.5], cmap_3.N)

    for ax, s_key, title in [
        (axes[0], "4", r"(a) $s=4$ (Reg. II, $k=5$)"),
        (axes[1], "8", r"(b) $s=8$ (Reg. III, $k=9$)"),
        (axes[2], "9", r"(c) $s=9$ (Reg. II, $k=5$)"),
    ]:
        dg = np.array(slices[s_key]["delta_G"], dtype=int)
        dp = np.array(slices[s_key]["delta_P"], dtype=int)
        # 0 = matches Nim, 1 = G-only defect, 2 = P-position collapse
        code = np.where(dp > 0, 2, np.where(dg > 0, 1, 0))
        ax.imshow(code.T, origin="lower", cmap=cmap_3, norm=norm_3, interpolation="nearest")
        ax.set_xlabel(r"$i$")
        ax.set_ylabel(r"$j$" if s_key == "4" else "")
        ax.set_title(title)

    # Panel (d): Axial shift (M,0,0) vs Diagonal shift (M,M,M) mismatch rates on [2s, 120]^3
    ax4 = axes[3]
    xs = np.arange(len(pdiags))
    labels = [str(p["s"]) for p in pdiags]
    diag_rates = [p["diagonal_shift_M_rate"] for p in pdiags]
    ax1_rates = [p["axial_shifts"][str(p["M"])]["rate"] for p in pdiags]

    ax4.bar(xs - 0.18, ax1_rates, width=0.36, color=C_BLUE, edgecolor="black", linewidth=0.5, label=r"Axial $(s+1,0,0)$")
    ax4.bar(xs + 0.18, diag_rates, width=0.36, color=C_GREEN, edgecolor="black", linewidth=0.5, label=r"Diagonal $(s+1,s+1,s+1)$")
    ax4.set_xticks(xs)
    ax4.set_xticklabels(labels)
    ax4.set_xlabel(r"Step bound $s$")
    ax4.set_ylabel(r"Shift-mismatch rate on $[2s, 120]^3$")
    ax4.set_title(r"(d) Joint $3$D shift mismatches")
    ax4.grid(True, axis="y", linestyle=":", alpha=0.4)
    ax4.legend(loc="upper left", frameon=True, framealpha=0.92, fontsize=7.6)

    # Legend strip for panels (a)-(c)
    p_handles = [
        mpatches.Patch(facecolor="#F7F7F7", edgecolor="black", label=r"$G = G_{\mathrm{Nim}}$"),
        mpatches.Patch(facecolor="#FDBF6F", edgecolor="black", label=r"$G \neq G_{\mathrm{Nim}}$ ($\mathcal{P}$ inv.)"),
        mpatches.Patch(facecolor="#D55E00", edgecolor="black", label=r"$\mathcal{P}$-collapse"),
    ]
    axes[1].legend(handles=p_handles, loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=3, frameon=False, fontsize=8.0)

    fig.tight_layout()
    save_dual(fig, "fig4_slices_and_periodicity_regimes")


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate OP-2026-10 publication figures from T-020 JSON.")
    ap.add_argument("--plot-only", action="store_true", help="Plot directly from salidas/full_compute_data.json.")
    _ = ap.parse_args()

    data_path = SALIDAS / "full_compute_data.json"
    if not data_path.exists():
        print(f"ERROR: {data_path} not found. Run scripts/t020_full_compute.py first.", file=sys.stderr)
        return 1
    data = json.loads(data_path.read_text(encoding="utf-8"))

    build_fig1(data)
    build_fig2(data)
    build_fig3(data)
    build_fig4(data)
    print("All 4 vector figures (PDF + 300 dpi PNG) generated cleanly.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
