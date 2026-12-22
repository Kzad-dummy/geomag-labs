"""Parallel batch runner for Monte Carlo trials.

Each trial is a pure function of (cfg, seed), so batches parallelise trivially and give
identical numbers for any worker count. On Windows, call run_batch from inside an
`if __name__ == "__main__":` block (processes are spawned, not forked).
"""
from __future__ import annotations
import os
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from experiments.run_one import SimConfig, run_trial


def _one(args):
    cfg, seed = args
    r = run_trial(cfg, seed)
    return (r.final_error_m, r.p_final[0], r.p_final[1], r.timed_out,
            bool(r.info.get("homing", False)), bool(r.info.get("observable") or False))


def run_batch(cfg: SimConfig, seeds, n_workers: int | None = None, chunksize: int = 4) -> dict:
    """Run cfg once per seed. n_workers=1 runs serially in-process; None uses all cores.
    Returns arrays aligned with `seeds`: err, x, y, timed_out, homing, observable."""
    seeds = list(seeds)
    jobs = [(cfg, int(s)) for s in seeds]
    n_workers = os.cpu_count() or 1 if n_workers is None else n_workers
    if n_workers <= 1 or len(jobs) == 1:
        rows = [_one(j) for j in jobs]
    else:
        with ProcessPoolExecutor(max_workers=n_workers) as ex:
            rows = list(ex.map(_one, jobs, chunksize=chunksize))      # map keeps seed order
    a = np.array(rows, dtype=float)
    return dict(seeds=np.array(seeds), err=a[:, 0], x=a[:, 1], y=a[:, 2],
                timed_out=a[:, 3].astype(bool), homing=a[:, 4].astype(bool),
                observable=a[:, 5].astype(bool))
