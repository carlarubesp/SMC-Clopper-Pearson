# Experiment A2 - Soundness Check
# Adapted settings: eps=0.05, delta=0.05, round_num=1_000, p_step=0.05 (original: 0.01, 0.01, 100_000, 0.01)

import math
import time
import sys
import os
import csv
import datetime
import numpy as np

src_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(src_root)
from core.util import okamoto, cp_int, interval_sensitive_bound, validate

np.random.seed(42)

eps = 0.05
delta = 0.05
delta1 = 0.05 * delta
round_num = 1_000
p_step = 0.05

M = okamoto(eps, delta)
n1 = interval_sensitive_bound(eps, delta, 0, 1)

print(f"Okamoto bound M = {M}")
print(f"Interval-sensitive bound n1 = {n1}")
print(f"Running {round_num} rounds per p, p in [0,1] step {p_step}")
print(f"Soundness threshold: failure rate must stay below delta = {delta}\n")

p_list = np.arange(0.0, 1.0 + p_step / 2, p_step)

# Precompute loop-invariant constants
n2 = max(min(math.ceil(0.01 * n1), 100), 10)
n_list = [round((i + 1) * n1 / 100) for i in range(20)]
length = len(n_list)


def estimate(n, delta, a, b, eps, p_true):
    if n == 0:
        return (a + b) / 2
    if not validate(n, delta, a, b, eps):
        n_oka = okamoto(eps, delta)
        return np.random.binomial(n_oka, p_true) / n_oka
    success = np.random.binomial(n, p_true)
    lb, ub = cp_int(n, success, delta)
    if ub < a:
        return a
    elif lb > b:
        return b
    return (max(lb, a) + min(ub, b)) / 2


# Adaptive estimation algorithm
print("Adaptive estimation algorithm")
t_start = time.perf_counter()

p_xx = np.zeros_like(p_list)

for ii in range(len(p_list)):
    p = p_list[ii]
    count_fail = 0
    for kk in range(round_num):
        count_1 = np.random.binomial(n2, p, 1)[0]
        p_1 = count_1 / n2

        N_num = n_list.copy()
        for i in range(length):
            n3 = n_list[i]
            Np = round(n3 * p_1)
            cp_l, cp_h = cp_int(n3, Np, delta1)
            N_num[i] += interval_sensitive_bound(eps, (delta - delta1) / (1 - delta1), cp_l, cp_h)

        m = min(N_num)
        if m > n1:
            est = estimate(n1, delta, 0, 1, eps, p)
            if est < p - eps or est > p + eps:
                count_fail += 1
        else:
            n4 = n_list[N_num.index(m)]
            Np = np.random.binomial(n4, p, 1)[0]
            cp_l, cp_h = cp_int(n4, Np, delta1)
            num = interval_sensitive_bound(eps, (delta - delta1) / (1 - delta1), cp_l, cp_h)
            est = estimate(num, (delta - delta1) / (1 - delta1), cp_l, cp_h, eps, p)
            if est < p - eps or est > p + eps:
                count_fail += 1

    p_xx[ii] = count_fail / round_num
    print(f"  p={p:.2f}  failure_rate={p_xx[ii]:.4f}  {'OK' if p_xx[ii] <= delta else 'FAIL'}")

t_adaptive = time.perf_counter() - t_start
print(f"Done in {t_adaptive:.1f}s")
print(f"Max failure rate: {p_xx.max():.4f}  (must be <= {delta})\n")


# Simple estimation algorithm
print("Simple estimation algorithm")
t_start = time.perf_counter()

p_yy = np.zeros_like(p_list)

l = [0.] * (n1 + 1)
h = [0.] * (n1 + 1)
for i in range(n1 + 1):
    l[i], h[i] = cp_int(n1, i, delta)

for ii in range(len(p_list)):
    p = p_list[ii]
    count_fail = 0
    tmp = np.random.binomial(n1, p, round_num)
    for kk in range(round_num):
        result = tmp[kk]
        if abs((l[result] + h[result]) / 2 - p) > eps:
            count_fail += 1
    p_yy[ii] = count_fail / round_num
    print(f"  p={p:.2f}  failure_rate={p_yy[ii]:.4f}  {'OK' if p_yy[ii] <= delta else 'FAIL'}")

t_simple = time.perf_counter() - t_start
print(f"Done in {t_simple:.1f}s")
print(f"Max failure rate: {p_yy.max():.4f}  (must be <= {delta})\n")


# Summary
print("--- Summary ---")
print(f"  Adaptive : max={p_xx.max():.4f}  -> {'SOUND' if p_xx.max() <= delta else 'NOT SOUND'}")
print(f"  Simple   : max={p_yy.max():.4f}  -> {'SOUND' if p_yy.max() <= delta else 'NOT SOUND'}")


# Save results to CSV
project_root = os.path.dirname(src_root) 
data_dir = os.path.join(project_root, "results", "data")
os.makedirs(data_dir, exist_ok=True)
csv_path = os.path.join(data_dir, "ex-A2-results.csv")

with open(csv_path, "w", newline="") as f:
    f.write(f"# Experiment A2 - Soundness Check\n")
    f.write(f"# Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    f.write(f"# eps={eps}, delta={delta}, round_num={round_num}\n")
    f.write(f"# M_okamoto={M}, n1_interval_sensitive={n1}\n")
    f.write(f"# soundness_threshold={delta}\n")
    f.write(f"# time_adaptive_s={t_adaptive:.2f}, time_simple_s={t_simple:.2f}\n")
    writer = csv.writer(f)
    writer.writerow(["p", "failure_rate_adaptive", "failure_rate_simple"])
    for p_val, fa, fs in zip(p_list, p_xx, p_yy):
        writer.writerow([f"{p_val:.2f}", f"{fa:.6f}", f"{fs:.6f}"])

print(f"Results saved to: {csv_path}")