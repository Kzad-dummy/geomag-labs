import numpy as np
from env.p4_bound import fisher_position_cov

def fi(B, F0):
    """[F, F0*inclination] in nT, for an (n, 3) array of NED fields."""
    F = np.linalg.norm(B, axis=1)
    I = np.arctan2(B[:, 2], np.hypot(B[:, 0], B[:, 1]))
    return np.column_stack([F, F0 * I])

def fi_jacobian(B0, G):
    F, H = np.linalg.norm(B0), np.hypot(B0[0], B0[1])
    u = B0 / F
    v = np.array([-B0[2]*B0[0]/H, -B0[2]*B0[1]/H, H]) / F
    return np.vstack([u, v]) @ G

def cep_from_cov(cov, n=200_000, seed=0):
    p = np.random.default_rng(seed).multivariate_normal([0, 0], cov, n)
    return np.median(np.linalg.norm(p, axis=1))

def compare(B0, G, sigma_b, trials=20_000, seed=1):
    B0, G = np.asarray(B0, float), np.asarray(G, float)
    rng = np.random.default_rng(seed)
    F0 = np.linalg.norm(B0)
    J = fi_jacobian(B0, G)
    home = fi(B0 + rng.normal(0, sigma_b, (trials, 3)), F0)
    ret = fi(B0 + rng.normal(0, sigma_b, (trials, 3)), F0)
    p = (ret - home) @ np.linalg.pinv(J).T   # true position is (0, 0)
    sim = np.median(np.linalg.norm(p, axis=1))
    theory = cep_from_cov(2 * fisher_position_cov(J, sigma_b))
    return sim, theory, sim / theory

if __name__ == "__main__":
    # Placeholder values: swap in your own from env/fields.py and magnetometer.py
    B0 = [40700, -100, -9500]                    # north, east, down (nT)
    G = [[1.0, 0.2], [0.1, 0.8], [0.3, -0.5]]    # nT/m
    sigma_b = 300.0                              # nT per axis

    sim, theory, ratio = compare(B0, G, sigma_b)
    print(f"sim CEP50    : {sim:.1f} m")
    print(f"theory CEP50 : {theory:.1f} m")
    print(f"ratio        : {ratio:.3f}")