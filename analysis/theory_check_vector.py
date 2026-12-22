import numpy as np
from env.fields import MagneticEnvironment, wmm_background
from experiments.run_one import DEFAULT_GRADIENT_NT_PER_KM

if __name__ == "__main__":
    b0 = wmm_background(3.0, 101.6, 0.05, 2026.96)
    s = np.array([190.0, 190.0, 450.0])
    W = np.diag(1 / s**2)
    rng = np.random.default_rng(1)

    for k in (1, 3, 10, 30):
        env = MagneticEnvironment(b0, np.array(DEFAULT_GRADIENT_NT_PER_KM) * k)
        G = env.horizontal_jacobian(np.zeros(3))
        C = np.linalg.inv(G.T @ W @ G)
        read = lambda: b0 + rng.normal(0, 1, (20000, 3)) * s
        p = (read() - read()) @ (C @ G.T @ W).T
        sim = np.median(np.linalg.norm(p, axis=1))
        ref = rng.multivariate_normal([0, 0], 2 * C, 200000)
        theory = np.median(np.linalg.norm(ref, axis=1))
        print(k, round(sim), round(theory), round(sim / theory, 3))