"""Is the limit the signal or the filter? Tuned filter, more objects, three heights."""
from experiments.phase6_breadcrumbs import report, run

BASE = dict(scene="mixed", grade="ideal", mode="vec", dist=1000.0, n=200, first_seed=2000)

if __name__ == "__main__":
    report("INS only", run(alt=30, use_mag=False, **BASE))
    for alt in (10, 20, 30):
        for density in (1, 2, 3):
            e = run(alt=alt, density=density, q_mult=2, conf=0.4, **BASE)
            report(f"{alt} m  objects x{density}", e)