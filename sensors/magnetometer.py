"""Magnetometer sensor model. Inputs/outputs in nT. See docs/assumptions.md (A13+)."""
from __future__ import annotations
from dataclasses import dataclass, replace
import numpy as np


@dataclass(frozen=True)
class MagGrade:
    name: str
    sigma_nT: float          # white noise, RMS per axis (x, y)
    lsb_nT: float            # quantization step
    scale_err: float         # 1-sigma fractional scale-factor error per axis
    misalign_deg: float      # 1-sigma axis misalignment
    hard_iron_nT: float      # 1-sigma hard-iron offset per axis
    soft_iron: float         # 1-sigma fractional soft-iron distortion
    temp_drift_nT_per_C: float
    sigma_z_nT: float | None = None  # white-noise RMS on z axis; None = same as sigma_nT


# PLACEHOLDER values from memory of datasheets. Mark VERIFY in assumptions.md
# and replace with figures from the current datasheets.
GRADES = {
    "consumer": MagGrade("consumer (QMC5883L-class)", 200.0, 8.3, 0.02, 1.0, 2000.0, 0.03, 21.0),
    "good":     MagGrade("good (BMM350-class)",       190.0, 6.3, 0.01, 0.5, 25000.0, 0.02, 200.0, 450.0),
    "ideal":    MagGrade("ideal (RM3100-class)",       15.0, 13.0, 0.002, 0.1, 200.0, 0.005, 1.0),
}


class Magnetometer:
    """One physical sensor instance: errors are drawn once, noise is drawn per sample."""

    def __init__(self, grade: MagGrade, seed: int = 0, T0_C: float = 25.0):
        self.grade = grade
        self.T0 = T0_C
        self.rng = np.random.default_rng(seed)
        g = grade
        # Fixed per-instance errors
        scale = np.diag(1.0 + self.rng.normal(0, g.scale_err, 3))
        small = np.deg2rad(g.misalign_deg) * self.rng.normal(0, 1, (3, 3))
        np.fill_diagonal(small, 0.0)
        soft = np.eye(3) + g.soft_iron * self.rng.normal(0, 1, (3, 3))
        soft = 0.5 * (soft + soft.T)  # soft-iron matrix is symmetric
        self.M = scale @ (np.eye(3) + small) @ soft
        self.b_hard = self.rng.normal(0, g.hard_iron_nT, 3)
        self.b_temp = self.rng.normal(0, g.temp_drift_nT_per_C, 3)

    def measure(self, B_enu, R_body_to_enu=None, T_C=None):
        g = self.grade
        B_enu = np.atleast_2d(np.asarray(B_enu, float))
        n = B_enu.shape[0]

        # 1. Rotate ENU -> body frame (row-vector form of R^T b)
        R = np.eye(3) if R_body_to_enu is None else np.asarray(R_body_to_enu, float)
        B_body = B_enu @ R

        # 2. Scale, misalignment, soft-iron
        out = B_body @ self.M.T

        # 3. Hard-iron offset
        out = out + self.b_hard

        # 4. Temperature drift
        if T_C is not None:
            dT = np.broadcast_to(np.asarray(T_C, float) - self.T0, (n,))
            out = out + dT[:, None] * self.b_temp

        # 5. White noise, per axis
        sz = g.sigma_nT if g.sigma_z_nT is None else g.sigma_z_nT
        sigma = np.array([g.sigma_nT, g.sigma_nT, sz])
        out = out + self.rng.normal(0.0, 1.0, out.shape) * sigma

        # 6. Quantization
        return np.round(out / g.lsb_nT) * g.lsb_nT


def ideal_version(grade: MagGrade, **overrides) -> MagGrade:
    """Copy of a grade with chosen terms zeroed, for isolated tests."""
    return replace(grade, **overrides)