"""Phase 1 deliverable: field maps for three scenarios + comparison with P4 thresholds.

Run from the repo root:  python -m analysis.plot_field_maps
Writes results/field_maps.png and prints gradient statistics.
"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from env import fields as F
from env import p4_bound as p4

SEED = 42
HALF = 500.0          # map half-width (m)
N = 51                # grid points per side
B0 = F.ned_from_fid(41934.0, -9.17, 0.04)       # Puchong, WMM2025 (validated)
REGIONAL = np.array([[0, 3.0, 0], [3.0, 0, 0], [0, 0, 0]])   # nT/km, symmetric traceless
MOMENT = 200.0        # median dipole moment, A m^2 (ASSUMPTION - see docs/assumptions.md)

# P4 thresholds (nT/km) at sensor noise 5 nT
THRESH_CEP = p4.nt_per_m_to_nt_per_km(p4.required_gradient_cep(5.0))
THRESH_R100 = p4.nt_per_m_to_nt_per_km(p4.required_gradient_capture(5.0, 100.0))


def build_scenarios():
    rng = np.random.default_rng(SEED)
    smooth = F.MagneticEnvironment(B0, REGIONAL)
    p, m = F.random_buried_dipoles(rng, 8, 700.0, 15.0, MOMENT)
    sparse = F.MagneticEnvironment(B0, REGIONAL, p, m)
    p, m = F.random_buried_dipoles(rng, 60, 700.0, 5.0, MOMENT)
    dense = F.MagneticEnvironment(B0, REGIONAL, p, m)
    return {"Smooth (regional gradient only)": smooth,
            "Sparse (8 dipoles, 15 m deep)": sparse,
            "Dense (60 dipoles, 5 m deep)": dense}


def evaluate(env):
    xs = np.linspace(-HALF, HALF, N)
    dT = np.zeros((N, N)); geff = np.zeros((N, N))
    b0n = np.linalg.norm(B0)
    for i, y in enumerate(xs):
        for j, x in enumerate(xs):
            pos = [x, y, 0.0]
            dT[i, j] = np.linalg.norm(env.field(pos)) - b0n
            geff[i, j] = 1000.0 * p4.effective_gradient(env.horizontal_jacobian(pos))
    return xs, dT, geff


def main():
    scen = build_scenarios()
    fig, axes = plt.subplots(2, 3, figsize=(15, 8.5), constrained_layout=True)
    print(f"P4 thresholds at 5 nT noise: CEP goal {THRESH_CEP:.1f} nT/km, "
          f"95% within 100 m {THRESH_R100:.0f} nT/km\n")
    for k, (name, env) in enumerate(scen.items()):
        xs, dT, geff = evaluate(env)
        lim = np.percentile(np.abs(dT), 98)
        im = axes[0, k].pcolormesh(xs, xs, dT, cmap="RdBu_r", vmin=-lim, vmax=lim, shading="auto")
        axes[0, k].set_title(name); axes[0, k].set_aspect("equal")
        axes[0, k].set_ylabel("North (m)") if k == 0 else None
        fig.colorbar(im, ax=axes[0, k], label="Total-field anomaly (nT)")
        im2 = axes[1, k].pcolormesh(xs, xs, np.log10(geff + 1e-3), cmap="viridis", shading="auto")
        axes[1, k].set_aspect("equal"); axes[1, k].set_xlabel("East (m)")
        axes[1, k].set_ylabel("North (m)") if k == 0 else None
        cs = axes[1, k].contour(xs, xs, geff, levels=[THRESH_CEP, THRESH_R100],
                                colors=["white", "red"], linewidths=1.2)
        fig.colorbar(im2, ax=axes[1, k], label="log10 effective gradient (nT/km)")
        frac_cep = (geff >= THRESH_CEP).mean(); frac_r = (geff >= THRESH_R100).mean()
        print(f"{name}\n  median effective gradient {np.median(geff):7.1f} nT/km | "
              f"area meeting CEP goal {100*frac_cep:5.1f}% | meeting R_c=100 m {100*frac_r:5.1f}%")
    fig.suptitle("Phase 1 magnetic environments (flight plane, Puchong WMM2025 background).  "
                 "Contours: white = CEP goal, red = 95% @ 100 m (5 nT noise)", fontsize=11)
    os.makedirs("results", exist_ok=True)
    fig.savefig("results/field_maps.png", dpi=130)
    print("\nSaved results/field_maps.png")


if __name__ == "__main__":
    main()