"""Tune the breadcrumb filter on seeds 0-99, then report on unseen seeds 1000-1199."""
import numpy as np

from experiments.phase6_breadcrumbs import SUCCESS_M, report, run

CASE = dict(scene="mixed", alt=30, grade="ideal", mode="vec", dist=1000.0)

if __name__ == "__main__":
    results = []
    for q_mult in (1, 2, 4, 8):
        for conf in (1.0, 0.7, 0.4):
            e = run(**CASE, q_mult=q_mult, conf=conf)
            report(f"tune  noise x{q_mult}  conf {conf}", e)
            results.append((np.mean(e <= SUCCESS_M), -np.percentile(e, 95), q_mult, conf))

    _, _, q_mult, conf = max(results)          # best success rate, then best 95th
    print(f"\nChosen: noise x{q_mult}, conf {conf}. Fresh seeds:")
    fresh = dict(n=200, first_seed=1000)
    report("INS only", run(**CASE, use_mag=False, **fresh))
    report("breadcrumbs, original settings", run(**CASE, **fresh))
    report("breadcrumbs, tuned", run(**CASE, q_mult=q_mult, conf=conf, **fresh))