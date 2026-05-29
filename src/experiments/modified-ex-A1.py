# Experiment A1 - Average Simulation Count
# Adapted settings: round_num=1000, p_step=0.05 (original: 100, 0.01)

import math
import time
import sys
import os
import csv
import datetime
import numpy as np

src_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(src_root)
from core.util import okamoto, cp_int, interval_sensitive_bound

np.random.seed(42)

eps = 0.1
delta = 0.1
delta1 = 0.05 * delta
round_num = 1000
p_step = 0.05

M = okamoto(eps, delta)
n1 = interval_sensitive_bound(eps, delta, 0, 1)

print(f"Okamoto bound M = {M}")
print(f"Interval-sensitive bound n1 = {n1}")
print(f"Running {round_num} rounds per p, p in [0,1] step {p_step}\n")

p_list = np.arange(0.0, 1.0 + p_step / 2, p_step)

p_xx = np.zeros_like(p_list)
p_yy = np.zeros_like(p_list)
p_oo = np.ones_like(p_list) * M
p_kk = np.ones_like(p_list) * n1

# Precompute loop-invariant constants
n2 = max(min(math.ceil(0.01 * n1), 100), 10)
n_list = [round((i + 1) * n1 / 100) for i in range(20)]
massart_log_term = math.log(2 / (delta - delta1)) * 2
massart_denom = 9 * eps * eps


# Adaptive estimation algorithm
print("Adaptive estimation algorithm")
t_start = time.perf_counter()

for ii in range(len(p_list)):
    p = p_list[ii]
    count = 0
    for kk in range(round_num):
        count += n2
        count_1 = np.random.binomial(n2, p, 1)[0]
        p_1 = count_1 / n2

        N_num = n_list.copy()
        for i in range(len(n_list)):
            n3 = n_list[i]
            Np = round(n3 * p_1)
            cp_l, cp_h = cp_int(n3, Np, delta1)
            N_num[i] += interval_sensitive_bound(eps, (delta - delta1) / (1 - delta1), cp_l, cp_h)

        m = min(N_num)
        if m > n1:
            count += n1
        else:
            n4 = n_list[N_num.index(m)]
            count += n4
            Np = np.random.binomial(n4, p, 1)[0]
            cp_l, cp_h = cp_int(n4, Np, delta1)
            count += interval_sensitive_bound(eps, (delta - delta1) / (1 - delta1), cp_l, cp_h)

    p_xx[ii] = count / round_num
    print(f"  p={p:.2f}  avg_sims={p_xx[ii]:.1f}")

t_adaptive = time.perf_counter() - t_start
print(f"Done in {t_adaptive:.2f}s\n")


# Massart bound-based algorithm
print("Massart bound-based algorithm")
t_start = time.perf_counter()

for ii in range(len(p_list)):
    p = p_list[ii]
    count = 0
    for kk in range(round_num):
        k = 0
        m = 0
        nk = M
        cp_l = 0
        cp_h = 1

        while k < nk:
            k += 1
            m += np.random.binomial(1, p, 1)[0]
            cp_l, cp_h = cp_int(k, m, delta1)

            if cp_l <= 0.5 <= cp_h:
                nk = M
            elif cp_h < 0.5:
                nk = math.ceil(massart_log_term * (3 * cp_h + eps) * (3 - 3 * cp_h - eps) / massart_denom)
            else:
                nk = math.ceil(massart_log_term * (3 - 3 * cp_l + eps) * (3 * cp_l - eps) / massart_denom)
            nk = min(nk, M)

        count += k
    p_yy[ii] = count / round_num
    print(f"  p={p:.2f}  avg_sims={p_yy[ii]:.1f}")

t_massart = time.perf_counter() - t_start
print(f"Done in {t_massart:.2f}s\n")


# Save results to CSV
project_root = os.path.dirname(src_root) 
data_dir = os.path.join(project_root, "results", "data")
os.makedirs(data_dir, exist_ok=True)
csv_path = os.path.join(data_dir, "ex-A1-results.csv")

with open(csv_path, "w", newline="") as f:
    f.write(f"# Experiment A1 - Average Simulation Count\n")
    f.write(f"# Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    f.write(f"# eps={eps}, delta={delta}, round_num={round_num}\n")
    f.write(f"# M_okamoto={M}, n1_interval_sensitive={n1}\n")
    f.write(f"# time_adaptive_s={t_adaptive:.2f}, time_massart_s={t_massart:.2f}\n")
    writer = csv.writer(f)
    writer.writerow(["p", "okamoto", "simple", "adaptive", "massart"])
    for p_val, oka, simp, adapt, massart in zip(p_list, p_oo, p_kk, p_xx, p_yy):
        writer.writerow([f"{p_val:.2f}", f"{oka:.2f}", f"{simp:.2f}", f"{adapt:.2f}", f"{massart:.2f}"])

print(f"Adaptive min avg sims: {p_xx.min():.1f} (at p={p_list[p_xx.argmin()]:.2f})")
print(f"Massart  min avg sims: {p_yy.min():.1f} (at p={p_list[p_yy.argmin()]:.2f})")
print(f"Results saved to: {csv_path}")