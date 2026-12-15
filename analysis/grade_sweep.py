"""Phase 2a: how much of each scenario map meets the P4 thresholds, per magnetometer grade.

Run from the repo root:  python -m analysis.grade_sweep
Writes results/grade_sweep.png and prints a table.
"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from env import p4_bound as p4
from analysis.plot_field_maps import build_scenarios, evaluate
from sensors.magnetometer import GRADES

RC_M = 100.0   # capture radius for the 95% criterion, same as Phase 1

# 5 nT row is the Phase 1 reference: it must reproduce 0 / 1.9 / 17.7 %
SIGMAS = [("reference", 5.0)] + [(k, g.sigma_nT) for k, g in GRADES.items()]


def thresholds(sigma_nT):
    cep = p4.nt_per_m_to_nt_per_km(p4.required_gradient_cep(sigma_nT))
    r95 = p4.nt_per_m_to_nt_per_km(p4.required_gradient_capture(sigma_nT, RC_M))
    return cep, r95


def main():
    # The gradient grids do not depend on the sensor, so compute each once.
    grids = {}
    for name, env in build_scenarios().items():
        _, _, geff = evaluate(env)
        grids[name] = geff

    print(f"{'grade':10} {'sigma':>6} {'CEP thr':>9} {'R95 thr':>9}  "
          + "  ".join(f"{n.split()[0]:>7}" for n in grids))
    results = {}   # grade -> list of % meeting CEP goal per scenario
    for label, sigma in SIGMAS:
        cep, r95 = thresholds(sigma)
        pct = [100.0 * (g >= cep).mean() for g in grids.values()]
        results[label] = pct
        print(f"{label:10} {sigma:6.0f} {cep:9.1f} {r95:9.0f}  "
              + "  ".join(f"{p:6.1f}%" for p in pct))

    # Bar chart: % of map meeting CEP goal, by grade and scenario
    fig, ax = plt.subplots(figsize=(8, 4.5), constrained_layout=True)
    labels = list(results)
    scen = [n.split()[0] for n in grids]
    w = 0.25
    x = np.arange(len(labels))
    for k, s in enumerate(scen):
        ax.bar(x + (k - 1) * w, [results[l][k] for l in labels], w, label=s)
    ax.set_xticks(x)
    ax.set_xticklabels([f"{l}\n({dict(SIGMAS)[l]:.0f} nT)" for l in labels])
    ax.set_ylabel("Map area meeting CEP goal (%)")
    ax.set_title("P4 CEP goal vs magnetometer grade (placeholder sensor specs)")
    ax.legend()
    os.makedirs("results", exist_ok=True)
    fig.savefig("results/grade_sweep.png", dpi=130)
    print("\nSaved results/grade_sweep.png")


if __name__ == "__main__":
    main()