"""Magnetometer calibration: m_cal = W (m_raw - b). See docs/assumptions.md (A41+).

perfect : exact inverse of the true error model (upper bound on calibration quality).
fit     : onboard ellipsoid fit from a simulated tumble in a field of known magnitude.
          It recovers the offset and the soft-iron/scale distortion up to an unknown
          rotation, so a small residual axis-rotation error remains (realistic).
identity: no calibration.
"""
from __future__ import annotations
import numpy as np
from scipy.spatial.transform import Rotation


class Calibration:
    def __init__(self, b, W, kind="custom"):
        self.b, self.W, self.kind = np.asarray(b, float), np.asarray(W, float), kind

    def apply(self, m):
        return self.W @ (np.asarray(m, float) - self.b)

    @classmethod
    def identity(cls):
        return cls(np.zeros(3), np.eye(3), "identity")

    @classmethod
    def perfect(cls, mag):
        return cls(mag.b_hard, np.linalg.inv(mag.M), "perfect")

    @classmethod
    def fit(cls, mag, B_site_enu, rng, n=400):
        """Tumble the sensor through n random orientations in a field B_site_enu (known
        magnitude F), then fit an ellipsoid. Uses the sensor's own noise stream."""
        F = float(np.linalg.norm(B_site_enu))
        Rs = Rotation.random(n, random_state=rng).as_matrix()
        raw = np.array([mag.measure(B_site_enu, R)[0] for R in Rs])
        return cls(*fit_ellipsoid(raw, F), kind="fit")


def fit_ellipsoid(m, F):
    """Least-squares fit of x'Qx + 2p'x = 1. Returns (b, W) with |W (m - b)| ~ F."""
    c0 = m.mean(axis=0)            # tumbling averages the field out, so the mean ~ the offset;
    m = m - c0                     # centring keeps the origin well inside the ellipsoid
    x, y, z = m[:, 0], m[:, 1], m[:, 2]
    D = np.column_stack([x * x, y * y, z * z, 2 * x * y, 2 * x * z, 2 * y * z, 2 * x, 2 * y, 2 * z])
    c, *_ = np.linalg.lstsq(D, np.ones(len(m)), rcond=None)
    Q = np.array([[c[0], c[3], c[4]], [c[3], c[1], c[5]], [c[4], c[5], c[2]]])
    p = c[6:9]
    Qinv_p = np.linalg.solve(Q, p)
    b = -Qinv_p + c0
    A = Q / (1.0 + p @ Qinv_p)
    lam, U = np.linalg.eigh(A)
    if lam.min() <= 0:
        raise ValueError("Ellipsoid fit failed (non-positive-definite shape matrix)")
    W = F * (U * np.sqrt(lam)) @ U.T
    return b, W
