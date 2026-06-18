# Clopper-Pearson Algorithms for Efficient SMC Estimation
This repository contains the replica and refactorization of the original code from the paper *"Clopper-Pearson Algorithms for Efficient Statistical Model Checking Estimation"* (Hao Bu & Meng Sun, 2024).

---

## Overview

Statistical Model Checking (SMC) is a formal verification technique for estimating the probability that a stochastic system satisfies a given property. Its central challenge is determining the minimum number of simulation runs required to produce a statistically valid result within a specified precision bound ε and confidence level 1 − δ.
 
The classical solution — the **Okamoto bound** — computes a single fixed sample size `M` that is valid for any unknown probability `p ∈ [0, 1]`. While sound by construction, this bound is inherently conservative: it is calibrated for the hardest case (`p = 0.5`) and therefore wastes computational resources when the true `p` lies near 0 or 1, where estimation is much easier.
 
This project replicates and refactors the experiments from the paper above, which proposes algorithms based on the **Clopper-Pearson exact confidence interval** to derive tighter, problem-specific sample sizes. These algorithms reduce the number of simulations by up to ~50% while preserving the same formal correctness guarantees.
 
The codebase has been reorganized into a modular structure that separates system models, core statistical utilities, and experimental scripts, making it easier to understand, reproduce, and extend.

---

## Algorithms
 
| Algorithm | Strategy | Global avg. simulations (ε = δ = 0.1) | Reduction vs. Okamoto || Parameter | Original | This replication | Notes |

|-----------|----------|--------------------------------------|----------------------|
| Okamoto bound | Fixed conservative bound; always uses `M` samples regardless of `p` | 150 | — |
| **Simple** | Computes an interval-sensitive Clopper-Pearson bound; exploits a known prior constraint `[a, b]` on `p` to derive a tighter sample size | 76 | **49.3%** |
| **Adaptive** | Draws a small pilot sample to estimate `p`, then selects the most efficient sample size from a precomputed grid | 86 | **42.5%** |
| Massart sequential | Sequential algorithm; updates its target sample size at each step based on the current Clopper-Pearson interval. Efficient near the extremes (p ≈ 0 or p ≈ 1), but degrades near p = 0.5 | 128 (avg; range: 65–150) | 14.5% (highly variable) |
 
The **Simple** and **Adaptive** algorithms are the primary contributions of the paper. The Massart algorithm serves as a sequential baseline for comparison.

---

## Project Structure

The repository has been organized to logically separate system models, core algorithms, original scripts, and the newly refactored experiments:

```text
.
├── docs/
│   ├── Clopper-Pearson Algorithms for Efficient Statistical Model Checking Estimation.pdf
│   └── derivative of CI.pdf
├── src/
│   ├── core/
│   │   └── util.py                   # Statistical utilities: Okamoto bound, Clopper-Pearson intervals, validation
│   ├── experiments/
│   │   ├── original/                  # Unmodified original experimental scripts
│   │   ├── modified-ex-A1.py          # Experiment A1 — Average simulation count
│   │   ├── modified-ex-A2.py          # Experiment A2 — Soundness verification
│   │   ├── modified-ex-B.py           # Experiment B — Real-world case studies
│   │   └── plot_results.py            # Visualization and plotting
│   └── models/
│       ├── grid_world.py              # Grid World stochastic navigation model
│       └── zeroconf.py                # IPv4 Zeroconf protocol model
├── results/
│   ├── data/                          # Experiment outputs (CSV for A1/A2, JSON for B)
│   └── plots/                         # Generated figures
├── requirements.txt
└── README.md
```

---

## Installation

### Prerequisites

- Python 3.8 or higher
- A virtual environment is strongly recommended to avoid dependency conflicts

### Setup

```bash
# Navigate to the project root
cd SMC-Clopper-Pearson
 
# Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
 
# Install dependencies
pip install -r requirements.txt
```

---

## Running the Experiments
 
Run each script from the project root with the virtual environment active. Results are saved automatically to `results/data/`.
 
```bash
# Experiment A1 — Average simulation count
python src/experiments/modified-ex-A1.py
 
# Experiment A2 — Soundness verification
python src/experiments/modified-ex-A2.py
 
# Experiment B — Real-world case studies
python src/experiments/modified-ex-B.py
 
# Generate all plots from the saved results
python src/experiments/plot_results.py
```
 
---

## Adapted experiments

The primary goal of this repository is to modernize, refactor, and modularize the original experimental code for improved readability and extensibility.

### Experiment A1

**Goal:** Measure and compare the average number of simulations required by each algorithm to produce a valid estimate, as a function of the true probability `p ∈ [0, 1]`.
 
This experiment simulates a synthetic Bernoulli process (an abstract coin with bias `p`) and runs each algorithm over 1,000 independent rounds per value of `p`. The output is the average simulation count — a direct proxy for computational cost. In real verification scenarios (e.g., estimating failure probabilities in a safety-critical system or a communication protocol), every simulation corresponds to a full model execution that may take seconds or minutes of CPU time. An algorithm that achieves the same confidence guarantee with fewer simulations delivers a direct and measurable efficiency gain.
 
The Simple and Adaptive algorithms exploit the Clopper-Pearson interval to derive a tighter upper bound on the required sample size than the Okamoto formula, without relaxing any soundness guarantee.
 
**Settings:** `ε = 0.1`, `δ = 0.1`, `round_num = 1,000`, `p_step = 0.05`  
*(Adapted from original: `round_num = 100`, `p_step = 0.01`)*
 
| Algorithm | Global avg. simulations | Min | Max | Reduction vs. Okamoto |
|-----------|------------------------|-----|-----|-----------------------|
| Okamoto bound | 150 | 150 | 150 | — |
| Simple | 76 | 76 | 76 | 49.3% |
| Adaptive | 86 | 79 | 89 | 42.5% |
| Massart sequential | 128 | 65 | 150 | 14.5% (avg) |
 
The Simple algorithm achieves a flat, near-constant ~49% reduction across all values of `p` because it uses a fixed interval `[0, 1]` to compute the bound once and always draws the same number of samples. The Adaptive algorithm is slightly less efficient on average (it needs a pilot sample), but gains the ability to adapt to the problem instance. The Massart algorithm is highly competitive when `p` is near 0 or 1, but its sequential nature causes it to approach — and occasionally reach — the Okamoto bound as `p` approaches 0.5.
 
> **Associated figure:** `results/plots/fig2_avg_simulations.png`
 
---

### Experiment A2

**Goal:** Verify empirically that the reduction in simulation count does not lead to statistically invalid outputs — i.e., that the algorithms keep their formal correctness guarantee.
 
Both the Simple and Adaptive algorithms promise that the output estimate falls within `[p − ε, p + ε]` with probability at least `1 − δ`. This experiment measures the **empirical failure rate** — the fraction of rounds in which the estimate falls outside that interval — across the full range of `p`. An algorithm is considered **sound** if this failure rate never exceeds `δ` for any value of `p`.
 
**Settings:** `ε = 0.05`, `δ = 0.05`, `round_num = 1,000`, `p_step = 0.05`  
*(Adapted from original: `ε = 0.01`, `δ = 0.01`, `round_num = 100,000`, `p_step = 0.01`)*
 
**Outcome:** Both the Simple and Adaptive algorithms are confirmed sound. The empirical failure rate remains strictly below the threshold `δ = 0.05` for all tested values of `p`. As predicted by theory, the failure rate peaks near `p = 0.5` — where estimation is hardest — and approaches zero at both extremes.
 
> **Associated figure:** `results/plots/fig3_soundness.png`
 
---

### Experiment B

**Goal:** Demonstrate that the simulation savings quantified in Experiment A1 translate into measurable reductions in **wall-clock execution time** when the algorithms are applied to realistic stochastic models.
 
**Settings:** `ε = 0.1`, `δ = 0.1`, `round_num = 100` (fast simulations) / `20` (slow simulations)
 
Two stochastic system models are used:
 
#### IPv4 Zeroconf Protocol
 
The Zeroconf protocol enables network devices to self-assign link-local IPv4 addresses without a central DHCP server. The model estimates the **probability that two or more hosts in the same network select the same address** (a collision event), across nine parameter configurations (P1–P9). The estimated true probabilities range from approximately 0.001 to 0.5, providing a broad sweep of operating conditions.
 
#### Grid World
 
A robot moves stochastically through a discretized grid environment, subject to probabilistic transitions at each step. The model supports two types of property queries:
 
- **`time` query:** the probability that the robot reaches a target cell within a fixed time horizon
- **`meet` query:** the probability that the robot encounters another agent in the grid
Six parameter configurations are tested (P10–P15), covering a range of motion dynamics and return probabilities.
 
**Outcome:** The simulation savings from Experiment A1 translate directly into proportional reductions in runtime across both models:
 
| Algorithm | Mean time reduction vs. Okamoto (Zeroconf) |
|-----------|-------------------------------------------|
| Simple | ~49% |
| Adaptive | ~41–47% (varies by parameter configuration) |
| Massart sequential | Highly variable: near 0% for mid-range `p`, up to ~56% near extremes |
 
Results are consistent with the values reported in Table V of the original paper, validating both the correctness of the replication and the practical applicability of the proposed algorithms.
 
> **Associated figures:** `results/plots/figB_case_studies.png` and `results/plots/figB_savings.png`
 
---

## Plots & Interpretation

After running all experiments, calling `plot_results.py` produces the following figures.
 
### `fig2_avg_simulations.png` — Average Simulation Count (A1)
 
Two side-by-side panels showing average simulation count as a function of `p`:
 
- **Left panel (absolute count):** The Okamoto bound is a flat line at 150. The Simple algorithm is a flat line at 76. The Adaptive algorithm hovers between 79 and 89. The Massart algorithm describes an arc, peaking at 150 near `p = 0.5` and dipping to ~65 at the extremes.
- **Right panel (ratio to Okamoto):** Normalizes all curves relative to the 100% Okamoto baseline, making the relative savings immediately visible.
### `fig3_soundness.png` — Empirical Error Rate (A2)
 
The empirical failure rate of both algorithms across all tested values of `p`, with the soundness threshold `δ = 0.05` marked as a dashed green line and the "not sound" region shaded in red. Both algorithms remain in the valid region for all `p`. The bell-shaped curve — low near the extremes, peaking near `p = 0.5` — matches the theoretical prediction and mirrors Figure 3 of the original paper.
 
### `figB_case_studies.png` — Case Study Results (B)
 
Four subplots (two per model):
 
- **Top row (IPv4 Zeroconf):** average simulation count and total running time for P1–P9
- **Bottom row (Grid World):** average simulation count and total running time for P10–P15
Filled bars represent replication results; dashed outlines represent values reported in the original paper. The match is close across all configurations, confirming the fidelity of the replication.
 
### `figB_savings.png` — Simulation Reduction Summary (B)
 
Horizontal bar charts showing the percentage reduction in simulation count relative to the Okamoto baseline, for each algorithm and each parameter configuration (P1–P15). The Simple algorithm achieves a perfectly consistent 49.3% across all cases. The Adaptive algorithm ranges from ~41% to ~47%. The Massart algorithm is highly inconsistent: it achieves over 50% savings for configurations where `p` is near 0 or 1 (e.g., P1–P3), but effectively zero savings for configurations where `p` is near 0.5 (e.g., P6–P9, P11, P13).
 
### `fig_summary.png` — Replication Summary
 
A four-panel overview comparing all experiments to the original paper's reported values, including global mean simulation counts from A1, soundness curves from A2, and mean savings for the Zeroconf case study from B. Replication bars are shown alongside paper reference values for direct visual comparison.
 
---
 
## Adaptation Notes
 
The experiment parameters were adjusted from the original paper's values to allow the full test suite to complete in a reasonable time on standard hardware. All qualitative conclusions hold despite these reductions, and quantitative results closely match those reported in the paper.
 
| Parameter | Original | This replication | Notes |
|-----------|----------|-----------------|-------|
| `round_num` (A1) | 100 | 1,000 | Increased for more stable average estimates |
| `p_step` (A1) | 0.01 | 0.05 | Coarser sweep; reduces number of `p` values tested |
| `ε`, `δ` (A2) | 0.01 | 0.05 | Relaxed bounds; reduces required `n1` from ~14,000 to ~402 |
| `round_num` (A2) | 100,000 | 1,000 | Reduced to compensate for the larger `n1` in the original |
| `p_step` (A2) | 0.01 | 0.05 | Coarser sweep |
| `round_num` (B, fast) | 100 | 100 | Unchanged; sufficient for consistent per-run statistics |
| `round_num` (B, slow) | 100 | 20  | Reduced for Grid World `time` query with `return_p ≥ 0.6` (~6 ms/sim) |
 
The random seed is fixed to `42` across all experiments for reproducibility.
 
---
 
## Reference
 
If you use or build upon this work, please cite the original paper:
 
```
Hao Bu & Meng Sun (2024).
Clopper-Pearson Algorithms for Efficient Statistical Model Checking Estimation.
```
 
---
 
## License
 
This repository is intended for academic and educational purposes. Please refer to the original authors' licensing terms when using or redistributing the described algorithms.