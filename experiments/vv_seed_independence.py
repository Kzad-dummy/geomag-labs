"""V&V check: metrics must be stable across independent batches of seeds.

Runs the same configuration on disjoint seed batches, then tests (i) whether the batches
look like draws from one distribution (Kruskal-Wallis) and (ii) whether the spread of the
per-batch CEP50 matches the sampling error predicted by bootstrapping the pooled data.

  python -m experiments.vv_seed_independence run  <config> <batch> [<batch> ...]
  python -m experiments.vv_seed_independence report <config>
"""
import os, sys
import numpy as np
from scipy import stats
from experiments.run_one import SimConfig
from experiments.monte_carlo import run_batch
from analysis.metrics import cep, success_rate, bootstrap_ci

B0 = (0.0, 40000.0, -2000.0)
HIGH = ((4000.0, 2000.0, 0.0), (2000.0, -2500.0, 0.0), (0.0, 0.0, -1500.0))
BASE = dict(imu_grade="tactical", mag_grade="good", background_enu=B0,
            regional_gradient_nt_per_km=HIGH, outbound_distance_m=300)
CONFIGS = {"imu_only": SimConfig(method="imu_only", **BASE),
           "geomag_a": SimConfig(method="geomag_a", **BASE)}
N_PER_BATCH = 50
DATA = os.path.join(os.path.dirname(__file__), "vv_data")


def run_unit(name, batch, n=N_PER_BATCH, workers=1):
    os.makedirs(DATA, exist_ok=True)
    seeds = range(1000 * batch, 1000 * batch + n)      # disjoint seed ranges per batch
    res = run_batch(CONFIGS[name], seeds, n_workers=workers)
    np.savez(os.path.join(DATA, f"{name}_{batch}.npz"), **res)


def load(name):
    files = sorted(f for f in os.listdir(DATA) if f.startswith(name + "_"))
    return [np.load(os.path.join(DATA, f))["err"] for f in files]


def report(name):
    batches = load(name)
    pooled = np.concatenate(batches)
    k = len(batches)
    h = stats.kruskal(*batches)
    ceps = np.array([cep(b) for b in batches])
    rng = np.random.default_rng(0)
    n = len(batches[0])
    pred_se = np.std([cep(rng.choice(pooled, n)) for _ in range(2000)])
    lo, hi = bootstrap_ci(pooled)
    print(f"[{name}] {k} batches x {n} trials = {len(pooled)}")
    print(f"  per-batch CEP50 (m): {np.round(ceps, 1).tolist()}")
    print(f"  pooled CEP50 {cep(pooled):.1f} m, 95% CI [{lo:.1f}, {hi:.1f}]")
    print(f"  batch-to-batch SD of CEP50 {ceps.std(ddof=1):.1f} m vs predicted sampling SE {pred_se:.1f} m")
    print(f"  Kruskal-Wallis across batches: p = {h.pvalue:.3f} (p > 0.05 -> consistent with one distribution)")
    print(f"  success within 25 m / 50 m: {success_rate(pooled, 25):.2f} / {success_rate(pooled, 50):.2f}")
    print(f"  per-batch success within 50 m: {[round(success_rate(b, 50), 2) for b in batches]}")


if __name__ == "__main__":
    cmd, name = sys.argv[1], sys.argv[2]
    if cmd == "run":
        for b in sys.argv[3:]:
            run_unit(name, int(b))
    else:
        report(name)
