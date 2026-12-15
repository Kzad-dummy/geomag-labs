"""Success metrics for the evaluation layer (Testing Plan section 3)."""
import numpy as np
from env.p4_bound import CEP50_FACTOR, R95_FACTOR


def cep(errors, q=0.5):
    """Empirical radius containing a fraction q of final horizontal errors (m)."""
    return float(np.quantile(np.asarray(errors, float), q))


def success_rate(errors, radius_m):
    return float(np.mean(np.asarray(errors, float) <= radius_m))


def bootstrap_ci(errors, stat=cep, n_boot=1000, ci=0.95, seed=0):
    rng = np.random.default_rng(seed)
    e = np.asarray(errors, float)
    s = [stat(rng.choice(e, size=len(e), replace=True)) for _ in range(n_boot)]
    lo, hi = np.quantile(s, [(1 - ci) / 2, 1 - (1 - ci) / 2])
    return float(lo), float(hi)


def summarise(errors, radii=(10.0, 25.0, 50.0)):
    out = dict(n=len(errors), cep50=cep(errors, 0.5), cep95=cep(errors, 0.95),
               cep50_ci=bootstrap_ci(errors))
    for r in radii:
        out[f"success_{int(r)}m"] = success_rate(errors, r)
    return out
