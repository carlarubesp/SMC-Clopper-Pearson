# Experiment B - Case Study
# Adapted settings: round_num configurable per model, both models run in sequence,
#                   results saved to .json, per-algorithm timing reported

import math
import time
import json
import sys
import os
import random
import numpy as np

# Both RNGs are seeded: the models (zeroconf, grid_world) use Python's `random`,
# while exponential waiting times in grid_world use NumPy.
SEED = 42
random.seed(SEED)
np.random.seed(SEED)

src_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(src_root)
from core.util import okamoto, cp_int, interval_sensitive_bound, validate
from models.zeroconf import zeroconf
from models.grid_world import grid_world

eps = 0.1
delta = 0.1
delta1 = 0.05 * delta

ROUND_NUM_FAST = 100  # for all params where one sim < ~1ms
ROUND_NUM_SLOW = 20   # for grid_world 'time' with return_p=0.6 (~6ms/sim)

M = okamoto(eps, delta)
M2 = interval_sensitive_bound(eps, delta, 0, 1)
print(f"Okamoto bound M = {M}")
print(f"Interval-sensitive bound M2 = {M2}\n")


def estimate(n, delta, a, b, eps, smc_model, para_list):
    if n == 0:
        return (a + b) / 2
    if not validate(n, delta, a, b, eps):
        est_count = 0
        n1 = okamoto(eps, delta)
        for i in range(n1):
            if smc_model(para_list):
                est_count += 1
        return est_count / n1
    else:
        est_count = 0
        for i in range(n):
            if smc_model(para_list):
                est_count += 1
        lb, ub = cp_int(n, est_count, delta)
        if ub <= a:
            return a
        elif lb >= b:
            return b
        else:
            return (max(lb, a) + min(ub, b)) / 2


def run_experiment(model_name, smc_model, para_list, round_num_map):
    print(f"  Model: {model_name}")

    all_results = {}

    for para_num in range(len(para_list)):
        round_num = round_num_map(para_list[para_num])
        print(f"\n  Params: {para_list[para_num]}  (round_num={round_num})")
        results = {}

        # Okamoto bound
        a_time = time.perf_counter()
        okamoto_result = []
        for i in range(round_num):
            M = okamoto(eps, delta)
            count = 0
            for j in range(M):
                if smc_model(para_list[para_num]):
                    count += 1
            okamoto_result.append(count / M)
        b_time = time.perf_counter()

        t_oka = b_time - a_time
        results["okamoto"] = {
            "estimates": okamoto_result,
            "mean": float(np.mean(okamoto_result)),
            "std":  float(np.std(okamoto_result)),
            "avg_sims": M,
            "time_s": t_oka,
        }
        print(f"    Okamoto    : mean={results['okamoto']['mean']:.4f}"
              f"  std={results['okamoto']['std']:.4f}"
              f"  sims={M}"
              f"  time={t_oka:.1f}s")

        # Simple estimation
        simple_result = []
        for i in range(round_num):
            M2 = interval_sensitive_bound(eps, delta, 0, 1)
            simple_result.append(estimate(M2, delta, 0, 1, eps, smc_model, para_list[para_num]))
        c_time = time.perf_counter()

        t_simple = c_time - b_time
        results["simple"] = {
            "estimates": simple_result,
            "mean": float(np.mean(simple_result)),
            "std":  float(np.std(simple_result)),
            "avg_sims": M2,
            "time_s": t_simple,
            "saving_vs_okamoto_pct": round((1 - M2 / M) * 100, 1),
        }
        print(f"    Simple     : mean={results['simple']['mean']:.4f}"
              f"  std={results['simple']['std']:.4f}"
              f"  sims={M2}"
              f"  time={t_simple:.1f}s"
              f"  (-{results['simple']['saving_vs_okamoto_pct']}% sims)")

        # Adaptive estimation
        adaptive_result = []
        simulation_num = 0
        for kk in range(round_num):
            n1 = interval_sensitive_bound(eps, delta, 0, 1)
            n2 = max(min(math.ceil(0.01 * n1), 100), 10)
            simulation_num += n2
            count_1 = 0
            for j in range(n2):
                if smc_model(para_list[para_num]):
                    count_1 += 1
            p_1 = count_1 / n2

            n_list = [round((i + 1) * n1 / 100) for i in range(20)]
            length = len(n_list)
            cost = n_list.copy()
            for i in range(length):
                n3 = n_list[i]
                Np = round(n3 * p_1)
                cp_l, cp_h = cp_int(n3, Np, delta1)
                cost[i] += interval_sensitive_bound(eps, (delta - delta1) / (1 - delta1), cp_l, cp_h)
            m = min(cost)
            if m > n1:
                adaptive_result.append(estimate(n1, delta, 0, 1, eps, smc_model, para_list[para_num]))
                simulation_num += n1
            else:
                n4 = n_list[cost.index(m)]
                simulation_num += n4
                count_2 = 0
                for j in range(n4):
                    if smc_model(para_list[para_num]):
                        count_2 += 1
                cp_l, cp_h = cp_int(n4, count_2, delta1)
                n5 = interval_sensitive_bound(eps, (delta - delta1) / (1 - delta1), cp_l, cp_h)
                simulation_num += n5
                adaptive_result.append(
                    estimate(n5, (delta - delta1) / (1 - delta1), cp_l, cp_h, eps, smc_model, para_list[para_num]))

        d_time = time.perf_counter()

        t_adaptive = d_time - c_time
        avg_sims_adaptive = simulation_num / round_num
        results["adaptive"] = {
            "estimates": adaptive_result,
            "mean": float(np.mean(adaptive_result)),
            "std":  float(np.std(adaptive_result)),
            "avg_sims": avg_sims_adaptive,
            "time_s": t_adaptive,
            "saving_vs_okamoto_pct": round((1 - avg_sims_adaptive / M) * 100, 1),
        }
        print(f"    Adaptive   : mean={results['adaptive']['mean']:.4f}"
              f"  std={results['adaptive']['std']:.4f}"
              f"  sims={avg_sims_adaptive:.1f}"
              f"  time={t_adaptive:.1f}s"
              f"  (-{results['adaptive']['saving_vs_okamoto_pct']}% sims)")

        # Massart bound-based algorithm
        massart_result = []
        simulation_num_massart = 0
        for kk in range(round_num):
            M = okamoto(eps, delta)
            k = 0
            m = 0
            nk = M
            cp_l = 0
            cp_h = 1
            while k < nk:
                k += 1
                if smc_model(para_list[para_num]):
                    m += 1
                cp_l, cp_h = cp_int(k, m, delta1)
                if cp_l <= 0.5 <= cp_h:
                    nk = M
                elif cp_h < 0.5:
                    nk = math.ceil(
                        math.log(2 / (delta - delta1)) * 2 * (3 * cp_h + eps) * (3 - 3 * cp_h - eps) / (9 * eps * eps))
                else:
                    nk = math.ceil(
                        math.log(2 / (delta - delta1)) * 2 * (3 - 3 * cp_l + eps) * (3 * cp_l - eps) / (9 * eps * eps))
                nk = min(nk, M)
            simulation_num_massart += k
            massart_result.append(m / k)

        e_time = time.perf_counter()

        t_massart = e_time - d_time
        avg_sims_massart = simulation_num_massart / round_num
        results["massart"] = {
            "estimates": massart_result,
            "mean": float(np.mean(massart_result)),
            "std":  float(np.std(massart_result)),
            "avg_sims": avg_sims_massart,
            "time_s": t_massart,
            "saving_vs_okamoto_pct": round((1 - avg_sims_massart / M) * 100, 1),
        }
        print(f"    Massart    : mean={results['massart']['mean']:.4f}"
              f"  std={results['massart']['std']:.4f}"
              f"  sims={avg_sims_massart:.1f}"
              f"  time={t_massart:.1f}s"
              f"  (-{results['massart']['saving_vs_okamoto_pct']}% sims)")

        all_results[str(para_list[para_num])] = results

    return all_results


# Zeroconf
zeroconf_params = [
    (0.988564, 0.99, 1000), (0.990160, 0.99, 1000), (0.990852, 0.99, 1000),
    (0.992489, 0.99, 1000), (0.993231, 0.99, 1000), (0.994036, 0.99, 1000),
    (0.994572, 0.99, 1000), (0.995012, 0.99, 1000), (0.995415, 0.99, 1000),
]

zeroconf_results = run_experiment(
    model_name="Zeroconf (IPv4 address collision probability)",
    smc_model=zeroconf,
    para_list=zeroconf_params,
    round_num_map=lambda _: ROUND_NUM_FAST,
)

# Grid World
grid_world_params = [
    (0.5, 0.5, 0.4, ['time', 1000]),
    (0.5, 0.5, 0.5, ['time', 1000]),
    (0.5, 0.5, 0.6, ['time', 1000]),  # slow
    (3.0, 0.5, 0.4, ['meet']),
    (0.8, 0.5, 0.5, ['meet']),
    (0.5, 0.5, 0.6, ['meet']),
]


def gw_round_num(para):
    spec, return_p = para[3], para[2]
    if spec[0] == 'time' and return_p >= 0.6:
        return ROUND_NUM_SLOW
    return ROUND_NUM_FAST


grid_world_results = run_experiment(
    model_name="Grid World (robot navigation probability)",
    smc_model=grid_world,
    para_list=grid_world_params,
    round_num_map=gw_round_num,
)


# Save results to JSON
def make_serialisable(d):
    if isinstance(d, dict):
        return {k: make_serialisable(v) for k, v in d.items()}
    if isinstance(d, list):
        return [make_serialisable(x) for x in d]
    if isinstance(d, (np.floating, np.integer)):
        return d.item()
    return d


all_results = {
    "zeroconf": make_serialisable(zeroconf_results),
    "grid_world": make_serialisable(grid_world_results),
    "params": {"eps": eps, "delta": delta, "M": M, "M2": M2},
}

project_root = os.path.dirname(src_root) 
data_dir = os.path.join(project_root, "results", "data")
os.makedirs(data_dir, exist_ok=True)
json_path = os.path.join(data_dir, "ex-B-results.json")
with open(json_path, "w") as f:
    json.dump(all_results, f, indent=2)
print(f"\nResults saved to: {json_path}")

# Summary table
print("\n--- Simulation count summary (avg sims per algorithm) ---")
print(f"  Baseline Okamoto = {M} sims")
print(f"  {'Model':<45}  {'Simple':>8}  {'Adaptive':>10}  {'Massart':>9}")
print(f"  {'-'*45}  {'-'*8}  {'-'*10}  {'-'*9}")
for _, results in [("Zeroconf", zeroconf_results), ("Grid World", grid_world_results)]:
    for key, r in results.items():
        short_key = key[:44]
        s = r["simple"]["avg_sims"]
        a = r["adaptive"]["avg_sims"]
        m = r["massart"]["avg_sims"]
        print(f"  {short_key:<45}  {s:>8.1f}  {a:>10.1f}  {m:>9.1f}")