"""P4 analytic bound: required magnetic gradient vs. position error (CEP).

Units: field in nT, distance in m, gradient in nT/m unless a name says _km.
Source: "P4 - Gradient and CEP Bound (GeoMag Labs)".
Best-case bound: ignores filter lag, attitude error, map error, diurnal variation.
"""
import numpy as np

CEP50_FACTOR = np.sqrt(2.0 * np.log(2.0))   # ~1.1774 (50% circle, Rayleigh)
R95_FACTOR = np.sqrt(2.0 * np.log(20.0))    # ~2.4477 (95% radius, Rayleigh)


def sigma_position(sigma_b, grad, n_eff=1.0):
    """Step 1: 1-sigma position error per axis (m) = sigma_B / (|grad| sqrt(N_eff))."""
    if grad <= 0:
        return np.inf  # zero gradient: position unobservable (known failure case)
    return sigma_b / (grad * np.sqrt(n_eff))


def cep50(sigma):
    """Step 2: 50% circular error probable (m) for equal per-axis sigma."""
    return CEP50_FACTOR * sigma


def r95(sigma):
    """Step 2: 95% radius (m) for equal per-axis sigma."""
    return R95_FACTOR * sigma


def required_gradient_cep(sigma_b, baseline_cep_m=1000.0, reduction=0.70, n_eff=1.0):
    """Steps 3-4: gradient (nT/m) so CEP <= (1 - reduction) * baseline CEP."""
    target_cep = (1.0 - reduction) * baseline_cep_m
    sigma = target_cep / CEP50_FACTOR
    return sigma_b / (sigma * np.sqrt(n_eff))


def required_gradient_capture(sigma_b, capture_radius_m, n_eff=1.0):
    """Step 4: gradient (nT/m) so 95% of returns land within capture_radius_m."""
    return R95_FACTOR * sigma_b / (capture_radius_m * np.sqrt(n_eff))


def nt_per_m_to_nt_per_km(g):
    return g * 1000.0


def effective_gradient(G):
    """Worst-direction gradient (nT/m) from a 3x2 Jacobian G of the field vector
    w.r.t. horizontal position: sqrt of the smaller eigenvalue of G^T G."""
    G = np.asarray(G, dtype=float)
    return float(np.sqrt(np.linalg.eigvalsh(G.T @ G).min()))


def fisher_position_cov(G, sigma_b):
    """Refinement: J = G^T G / sigma_B^2; returns the Cramer-Rao covariance J^-1 (m^2).
    Singular J (no gradient along some direction) returns an infinite matrix."""
    G = np.asarray(G, dtype=float)
    J = G.T @ G / sigma_b**2
    if np.linalg.eigvalsh(J).min() <= 0:
        return np.full((2, 2), np.inf)
    return np.linalg.inv(J)