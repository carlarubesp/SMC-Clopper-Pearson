# Plot replication figures — Bu & Sun (2024), IEEE TSE
# Adapted settings: eps/delta from CSV metadata, p_step as in source data
# Inputs:  ex-A1-results.csv, ex-A2-results.csv, ex-B-results.csv
# Outputs: figures/fig2_avg_simulations.png, fig3_soundness.png,
#          figB_case_studies.png, figB_savings.png, fig_summary.png
# Usage:   python plot_results.py
#          python plot_results.py --a1 path/a1.csv --a2 path/a2.csv --b path/b.csv --out figures/

import argparse
import json
import os
import sys

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

# Style — colours approximate the paper's Fig. 2 / Fig. 3 palette
COLORS = {
    "okamoto":  "#2ca02c",
    "simple":   "#d62728",
    "adaptive": "#1f77b4",
    "massart":  "#ff7f0e",
}
LABELS = {
    "okamoto":  "Okamoto bound",
    "simple":   "Simple (Bu & Sun)",
    "adaptive": "Adaptive (Bu & Sun)",
    "massart":  "Massart sequential",
}
LINESTYLES = {
    "okamoto":  "solid",
    "simple":   "dashed",
    "adaptive": "solid",
    "massart":  "dashdot",
}
MARKERS = {
    "okamoto":  "s",
    "simple":   "o",
    "adaptive": "^",
    "massart":  "D",
}

plt.rcParams.update({
    "font.family":       "sans-serif",
    "font.size":         10,
    "axes.titlesize":    11,
    "axes.labelsize":    10,
    "legend.fontsize":   9,
    "xtick.labelsize":   9,
    "ytick.labelsize":   9,
    "axes.spines.top":   False,
    "axes.spines.right": False,
    "figure.dpi":        150,
})

ALGO_ORDER = ["okamoto", "simple", "adaptive", "massart"]


# Helpers
def _read_csv_skip_comments(path):
    return pd.read_csv(path, comment="#")


def _read_meta(path):
    meta = {}
    with open(path) as f:
        for line in f:
            if not line.startswith("#"):
                break
            line = line.lstrip("# ").strip()
            # A header line can hold several comma-separated key=value pairs
            # (e.g. "eps=0.1, delta=0.1, round_num=1000")
            for pair in line.split(","):
                if "=" not in pair:
                    continue
                k, v = pair.split("=", 1)
                try:
                    meta[k.strip()] = float(v.strip())
                except ValueError:
                    meta[k.strip()] = v.strip()
    return meta


def _savefig(fig, out_dir, name):
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, name)
    fig.savefig(path, bbox_inches="tight")
    print(f"  Saved: {path}")
    plt.close(fig)


# Fig. 2 — Average simulation count  (replicates Fig. 2 of the paper)
# Source: ex-A1-results.csv
def plot_fig2_avg_simulations(csv_path, out_dir):
    df   = _read_csv_skip_comments(csv_path)
    meta = _read_meta(csv_path)
    eps   = meta.get("eps",   0.1)
    delta = meta.get("delta", 0.1)

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    fig.suptitle(
        f"Fig. 2 (replicated) — Average simulation count\nε = {eps}, δ = {delta}",
        fontsize=12, y=1.02,
    )

    # left panel: absolute counts
    ax = axes[0]
    for algo in ALGO_ORDER:
        if algo not in df.columns:
            continue
        ax.plot(df["p"], df[algo],
                color=COLORS[algo], linestyle=LINESTYLES[algo],
                linewidth=1.6, marker=MARKERS[algo], markersize=4,
                label=LABELS[algo])

    if "okamoto" in df.columns:
        ax.axhline(df["okamoto"].iloc[0], color=COLORS["okamoto"],
                   linewidth=0.8, linestyle="--", alpha=0.4)

    ax.set_xlabel("Probability p")
    ax.set_ylabel("Average simulation count")
    ax.set_title("Absolute count")
    ax.set_xlim(-0.02, 1.02)
    ax.yaxis.set_major_locator(mticker.MaxNLocator(integer=True))
    ax.legend(loc="upper center", framealpha=0.85)
    _annotate_paper_values(ax, eps, delta)

    # right panel: ratio vs Okamoto bound
    ax2 = axes[1]
    ok_series = df["okamoto"] if "okamoto" in df.columns else pd.Series([1] * len(df))
    for algo in ALGO_ORDER:
        if algo not in df.columns or algo == "okamoto":
            continue
        ax2.plot(df["p"], df[algo] / ok_series * 100,
                 color=COLORS[algo], linestyle=LINESTYLES[algo],
                 linewidth=1.6, marker=MARKERS[algo], markersize=4,
                 label=LABELS[algo])

    ax2.axhline(100, color=COLORS["okamoto"], linewidth=1.2, linestyle="--",
                label=LABELS["okamoto"] + " (100 %)")
    ax2.set_xlabel("Probability p")
    ax2.set_ylabel("% of Okamoto bound")
    ax2.set_title("Ratio relative to Okamoto bound")
    ax2.set_xlim(-0.02, 1.02)
    ax2.yaxis.set_major_formatter(mticker.PercentFormatter())
    ax2.legend(loc="upper center", framealpha=0.85)

    fig.tight_layout()
    _savefig(fig, out_dir, "fig2_avg_simulations.png")

    # print summary statistics
    print("\n── Statistics table (Experiment A1) ──")
    stats = {}
    ok_mean = df["okamoto"].mean() if "okamoto" in df.columns else 1
    for algo in ALGO_ORDER:
        if algo not in df.columns:
            continue
        s = df[algo]
        stats[algo] = {
            "mean":       round(s.mean(), 1),
            "max":        round(s.max(),  1),
            "min":        round(s.min(),  1),
            "ratio_mean": f"{s.mean() / ok_mean * 100:.1f}%",
        }
    print(pd.DataFrame(stats).T.to_string())
    print()


def _annotate_paper_values(ax, eps, delta):
    # Reference values from Table II of the paper
    TABLE_II = {
        (0.1,   0.1):   {"okamoto": 150,    "simple": 76,    "adaptive_avg": 87,   "massart_avg": 131},
        (0.05,  0.05):  {"okamoto": 738,    "simple": 402,   "adaptive_avg": 380,  "massart_avg": 580},
        (0.05,  0.01):  {"okamoto": 1060,   "simple": 680,   "adaptive_avg": 625,  "massart_avg": 827},
        (0.01,  0.05):  {"okamoto": 18445,  "simple": 9701,  "adaptive_avg": 7662, "massart_avg": 12825},
        (0.01,  0.01):  {"okamoto": 26492,  "simple": 16684, "adaptive_avg": 12881,"massart_avg": 18342},
        (0.005, 0.005): {"okamoto": 119830, "simple": 78990, "adaptive_avg": 57893,"massart_avg": 81325},
    }
    ref = TABLE_II.get((eps, delta))
    if ref is None:
        return
    txt = (
        "Paper (Table II)\n"
        f"Okamoto: {ref['okamoto']}\n"
        f"Simple:  {ref['simple']}\n"
        f"Adaptive avg: {ref['adaptive_avg']}\n"
        f"Massart avg:  {ref['massart_avg']}"
    )
    ax.text(0.02, 0.98, txt, transform=ax.transAxes, verticalalignment="top",
            fontsize=8, bbox=dict(boxstyle="round,pad=0.4", fc="lightyellow",
                                  ec="gray", alpha=0.85))


# Fig. 3 — Soundness / error rates  (replicates Fig. 3 of the paper)
# Source: ex-A2-results.csv
def plot_fig3_soundness(csv_path, out_dir):
    df   = _read_csv_skip_comments(csv_path)
    meta = _read_meta(csv_path)
    eps   = meta.get("eps",   0.05)
    delta = meta.get("delta", 0.05)

    fig, ax = plt.subplots(figsize=(7, 4.5))
    fig.suptitle(
        f"Fig. 3 (replicated) — Empirical error rate (soundness)\nε = {eps}, δ = {delta}",
        fontsize=12,
    )

    col_map = {
        "failure_rate_adaptive": ("adaptive", COLORS["adaptive"]),
        "failure_rate_simple":   ("simple",   COLORS["simple"]),
    }
    for col, (algo, color) in col_map.items():
        if col not in df.columns:
            continue
        ax.plot(df["p"], df[col], color=color, linewidth=1.8,
                marker=MARKERS[algo], markersize=4, label=LABELS[algo])

    ax.axhline(delta, color="#2ca02c", linewidth=1.6, linestyle="--",
               label=f"δ = {delta} (threshold)")
    ax.axhspan(delta, max(ax.get_ylim()[1], delta * 1.5),
               alpha=0.07, color="red", label="Not sound")

    ax.set_xlabel("Probability p")
    ax.set_ylabel("Empirical error rate")
    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(bottom=0)
    ax.legend(loc="upper right", framealpha=0.85)

    note = (
        "Paper (Fig. 3):\n"
        "Both algorithms always\n"
        "stay below δ.\n"
        "Near p=0.5 they approach\n"
        "the ideal (δ) more closely."
    )
    ax.text(0.02, 0.98, note, transform=ax.transAxes, verticalalignment="top",
            fontsize=8, bbox=dict(boxstyle="round,pad=0.4", fc="lightyellow",
                                  ec="gray", alpha=0.85))

    fig.tight_layout()
    _savefig(fig, out_dir, "fig3_soundness.png")


# Fig. B — Case studies: avg simulations + running time
# Partial replication of Table V / Fig. 2 of the paper
# Source: ex-B-results.csv

# Property → true p mapping (Tables III and IV of the paper)
ZEROCONF_P = {
    "(0.988564, 0.99, 1000)": 0.001,
    "(0.99016, 0.99, 1000)":  0.005,
    "(0.990852, 0.99, 1000)": 0.01,
    "(0.992489, 0.99, 1000)": 0.05,
    "(0.993231, 0.99, 1000)": 0.1,
    "(0.994036, 0.99, 1000)": 0.2,
    "(0.994572, 0.99, 1000)": 0.3,
    "(0.995012, 0.99, 1000)": 0.4,
    "(0.995415, 0.99, 1000)": 0.5,
}
ZEROCONF_LABELS = {k: f"P{i+1}\np={v}" for i, (k, v) in enumerate(ZEROCONF_P.items())}

GRIDWORLD_P = {
    "(0.5, 0.5, 0.4, ['time', 1000])": ("P10", 0.96, "time≤1000"),
    "(0.5, 0.5, 0.5, ['time', 1000])": ("P11", 0.61, "time≤1000"),
    "(0.5, 0.5, 0.6, ['time', 1000])": ("P12", 0.18, "time≤1000"),
    "(3.0, 0.5, 0.4, ['meet'])":       ("P13", 0.56, "MEET"),
    "(0.8, 0.5, 0.5, ['meet'])":       ("P14", 0.89, "MEET"),
    "(0.5, 0.5, 0.6, ['meet'])":       ("P15", 0.98, "MEET"),
}
GRIDWORLD_LABELS = {k: f"{v[0]}\np≈{v[1]}" for k, v in GRIDWORLD_P.items()}


def _bar_group(ax, labels, data_dict, ylabel, title, paper_ref=None):
    present_algos = [a for a in ALGO_ORDER if a in data_dict]
    n_algos = len(present_algos)
    bar_w   = 0.18
    offsets = np.linspace(-(n_algos - 1) / 2, (n_algos - 1) / 2, n_algos) * bar_w
    x       = np.arange(len(labels))

    for i, algo in enumerate(present_algos):
        ax.bar(x + offsets[i], data_dict[algo], width=bar_w * 0.9,
               color=COLORS[algo], label=LABELS[algo], alpha=0.88, zorder=3)
        if paper_ref and algo in paper_ref:
            ax.bar(x + offsets[i], paper_ref[algo], width=bar_w * 0.9,
                   color="none", edgecolor=COLORS[algo],
                   linewidth=2, linestyle="--", zorder=4)

    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8)
    ax.set_ylabel(ylabel)
    ax.set_title(title, fontsize=10)
    ax.yaxis.set_major_locator(mticker.AutoLocator())
    ax.grid(axis="y", linewidth=0.5, alpha=0.5, zorder=0)
    ax.set_axisbelow(True)

    handles, _ = ax.get_legend_handles_labels()
    extra = [Line2D([0], [0], color="gray", linewidth=2, linestyle="--",
                    label="Paper (outline)")] if paper_ref else []
    ax.legend(handles=handles + extra, fontsize=7, loc="upper right",
              framealpha=0.85, ncol=2)


def plot_fig_case_studies(json_path, out_dir):
    with open(json_path) as f:
        data = json.load(f)

    params = data.get("params", {})
    eps    = params.get("eps",   0.1)
    delta  = params.get("delta", 0.1)

    # Reference values from Table V of the paper (eps=0.1, delta=0.1)
    PAPER_SIMS_ZC = {
        "okamoto":  [150] * 9,
        "simple":   [76]  * 9,
        "adaptive": [80, 81, 81, 88, 89, 87, 87, 86, 86],
        "massart":  [66, 67, 70, 91, 111, 138, 149, 150, 150],
    }
    PAPER_TIME_ZC = {
        "okamoto":  [0.19, 0.22, 0.23, 0.27, 0.29, 0.29, 0.27, 0.26, 0.23],
        "simple":   [0.10, 0.11, 0.12, 0.14, 0.15, 0.15, 0.14, 0.13, 0.12],
        "adaptive": [0.12, 0.14, 0.15, 0.18, 0.19, 0.19, 0.18, 0.17, 0.16],
        "massart":  [0.08, 0.10, 0.11, 0.16, 0.21, 0.26, 0.27, 0.26, 0.23],
    }
    PAPER_SIMS_GW = {
        "okamoto":  [150] * 6,
        "simple":   [76]  * 6,
        "adaptive": [86, 86, 88, 86, 88, 84],
        "massart":  [85, 150, 132, 150, 111, 77],
    }
    PAPER_TIME_GW = {
        "okamoto":  [0.14, 0.49, 2.22, 0.08, 0.37, 2.28],
        "simple":   [0.07, 0.25, 1.11, 0.04, 0.20, 1.13],
        "adaptive": [0.11, 0.30, 1.32, 0.07, 0.24, 1.30],
        "massart":  [0.09, 0.49, 2.01, 0.08, 0.28, 1.17],
    }

    zc_keys = list(ZEROCONF_P.keys())
    gw_keys = list(GRIDWORLD_P.keys())

    def _extract(model_data, keys, field):
        out = {a: [] for a in ALGO_ORDER}
        for k in keys:
            entry = model_data.get(k, {})
            for algo in ALGO_ORDER:
                algo_data = entry.get(algo, {})
                value = algo_data.get(field, 0)
                if field == "time_s":
                    # time_s is the total over all rounds; Table V reports the
                    # average time of one estimation, so divide by round_num
                    value = value / max(len(algo_data.get("estimates", [])), 1)
                out[algo].append(value)
        return out

    zc_sims  = _extract(data["zeroconf"],   zc_keys, "avg_sims")
    zc_times = _extract(data["zeroconf"],   zc_keys, "time_s")
    gw_sims  = _extract(data["grid_world"], gw_keys, "avg_sims")
    gw_times = _extract(data["grid_world"], gw_keys, "time_s")

    zc_xlabels = [ZEROCONF_LABELS[k] for k in zc_keys]
    gw_xlabels = [GRIDWORLD_LABELS[k] for k in gw_keys]

    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    fig.suptitle(
        f"Experiment B — Case studies (ε={eps}, δ={delta})\n"
        "Filled bars = replication  |  Dashed outline = paper (Table V, different hardware)",
        fontsize=12, y=1.01,
    )

    _bar_group(axes[0, 0], zc_xlabels, zc_sims,
               ylabel="Average simulations", title="IPv4 Zeroconf — Simulations",
               paper_ref=PAPER_SIMS_ZC)
    _bar_group(axes[0, 1], zc_xlabels, zc_times,
               ylabel="Time per estimation (s)", title="IPv4 Zeroconf — Running time per estimation",
               paper_ref=PAPER_TIME_ZC)
    _bar_group(axes[1, 0], gw_xlabels, gw_sims,
               ylabel="Average simulations", title="Grid World — Simulations",
               paper_ref=PAPER_SIMS_GW)
    _bar_group(axes[1, 1], gw_xlabels, gw_times,
               ylabel="Time per estimation (s)", title="Grid World — Running time per estimation",
               paper_ref=PAPER_TIME_GW)

    fig.tight_layout()
    _savefig(fig, out_dir, "figB_case_studies.png")

    _plot_savings(data, zc_keys, gw_keys, out_dir)


def _plot_savings(data, zc_keys, gw_keys, out_dir):
    prop_names = [f"P{i+1}" for i in range(len(zc_keys))] + [GRIDWORLD_P[k][0] for k in gw_keys]

    def _savings(model_data, keys):
        out = {a: [] for a in ["simple", "adaptive", "massart"]}
        for k in keys:
            entry = model_data.get(k, {})
            ok = entry.get("okamoto", {}).get("avg_sims", 1) or 1
            for algo in ["simple", "adaptive", "massart"]:
                sims = entry.get(algo, {}).get("avg_sims", ok)
                out[algo].append((ok - sims) / ok * 100)
        return out

    zc_sv = _savings(data["zeroconf"],   zc_keys)
    gw_sv = _savings(data["grid_world"], gw_keys)
    combined = {a: zc_sv[a] + gw_sv[a] for a in ["simple", "adaptive", "massart"]}

    # Paper reference computed from Table V (eps=0.1, delta=0.1)
    paper_ok   = [150] * 9 + [150] * 6
    paper_sims = {
        "simple":   [76]  * 9 + [76]  * 6,
        "adaptive": [80, 81, 81, 88, 89, 87, 87, 86, 86] + [86, 86, 88, 86, 88, 84],
        "massart":  [66, 67, 70, 91, 111, 138, 149, 150, 150] + [85, 150, 132, 150, 111, 77],
    }
    paper_sv = {
        a: [(paper_ok[i] - paper_sims[a][i]) / paper_ok[i] * 100
            for i in range(len(paper_ok))]
        for a in ["simple", "adaptive", "massart"]
    }

    algos_sv = ["simple", "adaptive", "massart"]
    n        = len(prop_names)
    y        = np.arange(n)

    fig, axes = plt.subplots(1, 3, figsize=(15, 7), sharey=True)
    fig.suptitle(
        "Simulation reduction vs Okamoto bound (%)\n"
        "Filled = replication  |  White outline = paper",
        fontsize=12,
    )

    for ax, algo in zip(axes, algos_sv):
        ax.barh(y - 0.18, combined[algo], height=0.35,
                color=COLORS[algo], alpha=0.85, label="Replication")
        ax.barh(y + 0.18, paper_sv[algo], height=0.35,
                color="white", edgecolor=COLORS[algo], linewidth=1.5, label="Paper")
        ax.axvline(0, color="black", linewidth=0.8)
        ax.set_yticks(y)
        ax.set_yticklabels(prop_names, fontsize=9)
        ax.set_xlabel("Reduction (%)")
        ax.set_title(LABELS[algo], fontsize=10)
        ax.legend(fontsize=8)
        ax.grid(axis="x", linewidth=0.5, alpha=0.5)
        ax.set_axisbelow(True)
        for i, (rv, pv) in enumerate(zip(combined[algo], paper_sv[algo])):
            ax.text(rv + 0.5, i - 0.18, f"{rv:.1f}%", va="center", fontsize=7)
            ax.text(pv + 0.5, i + 0.18, f"{pv:.1f}%", va="center", fontsize=7, color="gray")

    fig.tight_layout()
    _savefig(fig, out_dir, "figB_savings.png")


# Summary figure — global replication overview (not in the paper)
def plot_summary_comparison(a1_csv, a2_csv, b_json, out_dir):
    df1   = _read_csv_skip_comments(a1_csv)
    meta1 = _read_meta(a1_csv)
    eps   = meta1.get("eps",   0.1)
    delta = meta1.get("delta", 0.1)

    ok_mean   = df1["okamoto"].mean() if "okamoto" in df1 else 150
    rep_means = {a: df1[a].mean() for a in ALGO_ORDER if a in df1.columns}

    # Table II reference (eps=0.1, delta=0.1)
    paper_means = {"okamoto": 150, "simple": 76, "adaptive": 87, "massart": 131}

    df2   = _read_csv_skip_comments(a2_csv)
    meta2 = _read_meta(a2_csv)
    d2    = meta2.get("delta", 0.05)

    with open(b_json) as f:
        bdata = json.load(f)

    zc_keys = list(ZEROCONF_P.keys())
    zc_rep_savings = {}
    for algo in ["simple", "adaptive", "massart"]:
        sv = []
        for k in zc_keys:
            entry = bdata["zeroconf"].get(k, {})
            ok  = entry.get("okamoto", {}).get("avg_sims", 150)
            alg = entry.get(algo,      {}).get("avg_sims", ok)
            sv.append((ok - alg) / ok * 100 if ok else 0)
        zc_rep_savings[algo] = np.mean(sv)

    fig = plt.figure(figsize=(14, 10))
    fig.suptitle("Replication summary vs paper", fontsize=13, y=1.01)
    gs = fig.add_gridspec(2, 2, hspace=0.45, wspace=0.35)

    # panel A: global means from A1
    ax0 = fig.add_subplot(gs[0, 0])
    algos_plot = [a for a in ALGO_ORDER if a in rep_means]
    x_pos = np.arange(len(algos_plot))
    rvals = [rep_means[a]          for a in algos_plot]
    pvals = [paper_means.get(a, 0) for a in algos_plot]
    bars1 = ax0.bar(x_pos - 0.18, rvals, 0.32,
                    color=[COLORS[a] for a in algos_plot], alpha=0.85, label="Replication")
    bars2 = ax0.bar(x_pos + 0.18, pvals, 0.32,
                    color=[COLORS[a] for a in algos_plot], alpha=0.35,
                    edgecolor=[COLORS[a] for a in algos_plot], linewidth=1.5, label="Paper")
    ax0.set_xticks(x_pos)
    ax0.set_xticklabels([LABELS[a].replace(" ", "\n") for a in algos_plot], fontsize=8)
    ax0.set_ylabel("Average simulations")
    ax0.set_title(f"A1 — Global mean (ε={eps}, δ={delta})", fontsize=10)
    ax0.legend(fontsize=8)
    ax0.grid(axis="y", linewidth=0.5, alpha=0.4)
    ax0.set_axisbelow(True)
    for bar in bars1:
        ax0.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.5,
                 f"{bar.get_height():.0f}", ha="center", fontsize=7)
    for bar in bars2:
        ax0.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.5,
                 f"{bar.get_height():.0f}", ha="center", fontsize=7, color="gray")

    # panel B: simulation curves vs p (A1)
    ax1 = fig.add_subplot(gs[0, 1])
    for algo in ALGO_ORDER:
        if algo not in df1.columns:
            continue
        ax1.plot(df1["p"], df1[algo], color=COLORS[algo],
                 linewidth=1.6, label=LABELS[algo])
    ax1.set_xlabel("Probability p")
    ax1.set_ylabel("Simulations")
    ax1.set_title(f"A1 — Simulations by p (ε={eps}, δ={delta})", fontsize=10)
    ax1.legend(fontsize=7)
    ax1.set_xlim(-0.02, 1.02)

    # panel C: error rates (A2)
    ax2 = fig.add_subplot(gs[1, 0])
    col_map = {
        "failure_rate_adaptive": ("adaptive", COLORS["adaptive"]),
        "failure_rate_simple":   ("simple",   COLORS["simple"]),
    }
    for col, (algo, color) in col_map.items():
        if col not in df2.columns:
            continue
        ax2.plot(df2["p"], df2[col], color=color, linewidth=1.8,
                 marker=MARKERS[algo], markersize=3, label=LABELS[algo])
    ax2.axhline(d2, color="#2ca02c", linewidth=1.5, linestyle="--", label=f"δ={d2}")
    ax2.set_xlabel("Probability p")
    ax2.set_ylabel("Error rate")
    ax2.set_title(f"A2 — Soundness (ε={meta2.get('eps', 0.05)}, δ={d2})", fontsize=10)
    ax2.legend(fontsize=7)
    ax2.set_xlim(-0.02, 1.02)
    ax2.set_ylim(bottom=0)

    # panel D: simulation savings in case studies (B)
    ax3 = fig.add_subplot(gs[1, 1])
    algos_sv = ["simple", "adaptive", "massart"]
    x_sv  = np.arange(len(algos_sv))
    rep_sv = [zc_rep_savings[a] for a in algos_sv]
    paper_sv_ref = {
        "simple":   (150 - 76)  / 150 * 100,
        "adaptive": (150 - 87)  / 150 * 100,
        "massart":  (150 - 131) / 150 * 100,
    }
    pap_sv = [paper_sv_ref[a] for a in algos_sv]
    ax3.bar(x_sv - 0.18, rep_sv, 0.32,
            color=[COLORS[a] for a in algos_sv], alpha=0.85, label="Replication (Zeroconf)")
    ax3.bar(x_sv + 0.18, pap_sv, 0.32,
            color=[COLORS[a] for a in algos_sv], alpha=0.35,
            edgecolor=[COLORS[a] for a in algos_sv], linewidth=1.5, label="Paper (Table II mean)")
    ax3.set_xticks(x_sv)
    ax3.set_xticklabels([LABELS[a].replace(" ", "\n") for a in algos_sv], fontsize=8)
    ax3.set_ylabel("Reduction vs Okamoto (%)")
    ax3.set_title("B — Mean savings (Zeroconf)", fontsize=10)
    ax3.legend(fontsize=7)
    ax3.grid(axis="y", linewidth=0.5, alpha=0.4)
    ax3.set_axisbelow(True)
    ax3.yaxis.set_major_formatter(mticker.PercentFormatter())

    fig.tight_layout()
    _savefig(fig, out_dir, "fig_summary.png")


# Entry point
def main():
    # Automate path detection based on the 'src' layout
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    data_dir = os.path.join(base_dir, "results", "data")
    plot_dir = os.path.join(base_dir, "results", "plots")

    parser = argparse.ArgumentParser(
        description="Generate replication figures comparable to Bu & Sun (2024)."
    )
    
    # Corrected default paths and the .json extension
    parser.add_argument("--a1",  default=os.path.join(data_dir, "ex-A1-results.csv"))
    parser.add_argument("--a2",  default=os.path.join(data_dir, "ex-A2-results.csv"))
    parser.add_argument("--b",   default=os.path.join(data_dir, "ex-B-results.json"))
    parser.add_argument("--out", default=plot_dir)
    args = parser.parse_args()

    missing = [p for p in [args.a1, args.a2, args.b] if not os.path.isfile(p)]
    if missing:
        print(f"ERROR — files not found:\n" + "\n".join(missing), file=sys.stderr)
        sys.exit(1)

    print(f"\nGenerating figures in '{args.out}/'...")

    print("\n[1/4] Fig. 2 — Average simulation count (Experiment A1)")
    plot_fig2_avg_simulations(args.a1, args.out)

    print("\n[2/4] Fig. 3 — Soundness / error rates (Experiment A2)")
    plot_fig3_soundness(args.a2, args.out)

    print("\n[3/4] Fig. B  — Case studies: simulations and times (Experiment B)")
    plot_fig_case_studies(args.b, args.out)

    print("\n[4/4] Summary figure — global replication vs paper")
    plot_summary_comparison(args.a1, args.a2, args.b, args.out)

    print(f"\nDone. {len(os.listdir(args.out))} figures saved in '{args.out}/'.")


if __name__ == "__main__":
    main()