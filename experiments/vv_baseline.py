"""Gradient method against baselines with a fair stopping rule (10 m, no hold)."""
import numpy as np

from experiments.monte_carlo import run_batch
from experiments.run_one import SimConfig
from nav.ins import NavParams

if __name__ == "__main__":
    log = open("vv_baseline_results.txt", "a", encoding="utf-8")
    for imu in ("tactical", "consumer"):
        for method in ("imu_only", "heading_aided", "geomag_a"):
            cfg = SimConfig(method=method, imu_grade=imu, calibration="perfect",
                            nav=NavParams(map_mode="oracle", hover_tol_m=10.0, hold_s=0.0))
            r = run_batch(cfg, range(200), n_workers=4)
            e = r["err"]
            line = (f"{imu:8s} {method:13s} median {np.median(e):7.1f} m  95th "
                    f"{np.percentile(e, 95):7.1f} m  within 50 m {100 * np.mean(e <= 50):3.0f}%  "
                    f"timed out {100 * r['timed_out'].mean():3.0f}%")
            print(line, flush=True)
            log.write(line + "\n")
            log.flush()