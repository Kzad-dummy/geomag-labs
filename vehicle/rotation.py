"""Small SO(3) helpers shared by the vehicle, sensors and navigation layers."""
import numpy as np


def skew(v):
    return np.array([[0.0, -v[2], v[1]],
                     [v[2], 0.0, -v[0]],
                     [-v[1], v[0], 0.0]])


def vee(S):
    return np.array([S[2, 1], S[0, 2], S[1, 0]])


def exp_so3(w):
    """Rotation matrix for rotation vector w (rad)."""
    th = np.linalg.norm(w)
    K = skew(w)
    if th < 1e-9:
        return np.eye(3) + K
    return np.eye(3) + (np.sin(th) / th) * K + ((1.0 - np.cos(th)) / th**2) * (K @ K)


def log_so3(R):
    """Rotation vector of R (inverse of exp_so3), valid away from 180 deg."""
    c = np.clip((np.trace(R) - 1.0) / 2.0, -1.0, 1.0)
    th = np.arccos(c)
    v = vee(R - R.T)
    if th < 1e-9:
        return 0.5 * v
    return (th / (2.0 * np.sin(th))) * v


def orthonormalise(R):
    u, _, vt = np.linalg.svd(R)
    return u @ vt


def cross3(a, b):
    """Fast 3-vector cross product (np.cross has large per-call overhead)."""
    return np.array([a[1] * b[2] - a[2] * b[1],
                     a[2] * b[0] - a[0] * b[2],
                     a[0] * b[1] - a[1] * b[0]])
