# Clopper-Pearson Algorithms for SMC Estimation: Reproduction

Reproduction and adaptation of the code from **Bu & Sun (2024), "Clopper-Pearson Algorithms for Efficient Statistical Model Checking Estimation"** ([IEEE TSE, DOI 10.1109/TSE.2024.3392720](https://doi.org/10.1109/TSE.2024.3392720)), done for the course *Automated Verification of Cyber-Physical Systems* (Master in Advanced Software Engineering).

The algorithms and the original experiment scripts are by the paper's authors ([original code on Zenodo](https://doi.org/10.5281/zenodo.10654358)). My work was to get the code running on my machine, restructure it, adapt the experiments so they finish in reasonable time on a laptop, re-run them and compare the results with the paper. I also presented the paper in class.

![Average simulation count vs p](docs/figures/fig2_avg_simulations.png)

---

## The problem in one paragraph

Statistical Model Checking (SMC) estimates the probability `p` that a stochastic system satisfies a property by running simulations. The user asks for a precision `ε` and a confidence `1 − δ`, and the question is how many simulations are needed. Most model checkers (PRISM, UPPAAL, COSMOS) use the **Okamoto bound**, `n = ⌈ln(2/δ) / (2ε²)⌉`. It is sound for any `p`, but conservative, because it comes from a bound for any bounded variable and ignores `p`. Bu & Sun propose two algorithms based on the exact **Clopper-Pearson** confidence interval:

| Algorithm | Idea |
|---|---|
| **Simple** (interval-sensitive bound) | Replaces Okamoto with the smallest `n` for which every Clopper-Pearson interval is narrower than `2ε`. Fixed sample size, same guarantee. |
| **Adaptive** | Runs ~1% pre-simulations to locate `p` roughly, then picks the cheapest strategy for that region (much cheaper when `p` is near 0 or 1). |
| Massart sequential (baseline from the literature) | Sequential algorithm that recomputes the sample size as it goes. Very good near 0 and 1, no better than Okamoto near 0.5. |

---

## What I changed with respect to the original code

- **Structure:** split the original flat scripts into `src/core` (statistical utilities), `src/models` (Zeroconf and Grid World models) and `src/experiments`. The untouched originals are kept in [`src/experiments/original/`](src/experiments/original/) for comparison.
- **Lighter parameters** so every experiment runs on a laptop (table below).
- **Outputs:** results are saved to CSV (A1, A2) and JSON (B) instead of only being printed, with per-algorithm timing in B.
- **Plots:** new [`plot_results.py`](src/experiments/plot_results.py) that redraws Fig. 2 and Fig. 3 of the paper and compares experiment B with Table V.
- **Reproducibility:** fixed seed (`42`) for NumPy and Python's `random` in every experiment.

| Parameter | Paper | This reproduction | Why |
|---|---|---|---|
| A1 `round_num` | 100 | 1,000 | More stable averages (A1 is cheap) |
| A1 `p` step | 0.01 | 0.05 | 21 values of `p` instead of 101 |
| A2 `ε`, `δ` | 0.01, 0.01 | 0.05, 0.05 | Sample size per run drops from 16,684 to 402 (simple algorithm) |
| A2 `round_num` | 100,000 | 1,000 | Runtime; error rates are therefore noisier (± ~0.007) |
| A2 `p` step | 0.01 | 0.05 | Runtime |
| B `round_num` | 100 | 100, or 20 for Grid World P12 | P12 takes ~6 ms per simulation |
| B `(ε, δ)` | six combinations | (0.1, 0.1) only | Runtime |

---

## Results compared with the paper

All numbers below were produced by running the scripts in this repository with seed 42.

### A1: average number of simulations (ε = δ = 0.1)

| Algorithm | Paper (Table II) avg [min–max] | This reproduction avg [min–max] |
|---|---|---|
| Okamoto | 150 | 150 |
| Simple | 76 | 76 |
| Adaptive | 87 [79–90] | 86.3 [79–89.2] |
| Massart | 131 [65–150] | 128.2 [65–150] |

The Simple algorithm needs **49% fewer simulations** than Okamoto for every `p`; Adaptive needs about 42% fewer. The small differences in the averages come from sampling `p` every 0.05 instead of every 0.01.

### A2: soundness (ε = δ = 0.05)

Both algorithms stay below the error threshold `δ = 0.05` for every `p` tested (maximum error rate: 0.046 for Adaptive, 0.048 for Simple), with the peak near `p = 0.5`, as in Fig. 3 of the paper. With 1,000 rounds instead of 100,000 this is a weaker check than the paper's, but it agrees with it.

![Empirical error rate vs p](docs/figures/fig3_soundness.png)

### B: case studies (ε = δ = 0.1)

Average simulations per estimation, averaged over the properties of each model:

| Model | Algorithm | Paper (Table V) | This reproduction | Time vs Okamoto (here) |
|---|---|---|---|---|
| IPv4 Zeroconf (P1–P9) | Simple | 76 | 76 | 53% |
| | Adaptive | 85.0 | 84.8 | 64% |
| | Massart | 110.2 | 110.2 | 75% |
| Grid World (P10–P15) | Simple | 76 | 76 | 52% |
| | Adaptive | 86.3 | 87.2 | 72% |
| | Massart | 117.5 | 117.2 | 78% |

Simulation counts match the paper closely. Running times are not directly comparable (different hardware), but the savings in simulations do translate into time savings on real models. Adaptive saves less time than simulations because its pre-simulation step has a fixed overhead, which matters when one simulation is very cheap (the paper discusses this in Section V-C).

![Case studies vs Table V](docs/figures/figB_case_studies.png)

---

## How to run

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

python src/experiments/modified-ex-A1.py   # ~3 min
python src/experiments/modified-ex-A2.py   # ~4 min
python src/experiments/modified-ex-B.py    # ~10 min
python src/experiments/plot_results.py     # figures in results/plots/
```

Results go to `results/data/` and figures to `results/plots/` (both git-ignored). Times are approximate.

## Project structure

```text
├── docs/
│   ├── derivative of CI.pdf      # Note on the monotonicity of the Clopper-Pearson interval
│   └── figures/                  # Figures shown in this README
├── src/
│   ├── core/util.py              # Okamoto bound, Clopper-Pearson intervals, interval-sensitive bound
│   ├── models/                   # zeroconf.py, grid_world.py
│   └── experiments/
│       ├── original/             # Original scripts by Bu & Sun, unmodified
│       ├── modified-ex-A1.py     # A1: average simulation count
│       ├── modified-ex-A2.py     # A2: soundness
│       ├── modified-ex-B.py      # B: case studies
│       └── plot_results.py       # Figures
└── requirements.txt
```

## Reference

```bibtex
@article{bu2024clopper,
  author  = {Bu, Hao and Sun, Meng},
  title   = {Clopper-Pearson Algorithms for Efficient Statistical Model Checking Estimation},
  journal = {IEEE Transactions on Software Engineering},
  volume  = {50},
  number  = {7},
  pages   = {1726--1746},
  year    = {2024},
  doi     = {10.1109/TSE.2024.3392720}
}
```

The algorithms and original code belong to their authors; this repository is for academic and educational purposes.
