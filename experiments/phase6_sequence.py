"""Old matching vs dense breadcrumbs + sequence matching, on unused seeds 3000-3199."""
from experiments.phase6_breadcrumbs import report, run

BASE = dict(scene="mixed", grade="ideal", mode="vec", dist=1000.0, n=200,
            first_seed=3000, q_mult=2, conf=0.4)
NEW = dict(every=5, seq=20, beta=0.2)      # 2 m breadcrumbs, match the last 20 s

if __name__ == "__main__":
    report("INS only", run(alt=30, use_mag=False, **BASE))
    for alt in (10, 30):
        report(f"{alt} m  old matching", run(alt=alt, **BASE))
        report(f"{alt} m  sequence matching", run(alt=alt, **BASE, **NEW))
        